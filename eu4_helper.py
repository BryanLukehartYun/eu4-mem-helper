#!/usr/bin/env python3
"""EU4 memory helper.

Reads and writes Europa Universalis IV memory directly through
/proc/<pid>/maps and /proc/<pid>/mem (os.pread / os.pwrite).
Standard library only. Must be run as root:

    sudo $(which uv) run eu4_helper.py

All values are handled as 32-bit signed little-endian integers ('<i').
"""

import os
import re
import struct
import subprocess
import sys
import time

CHUNK = 16 * 1024 * 1024  # bytes read per pread; multiple of 4096 and of 4
MAX_FINAL = 5  # narrowing stops automatically at <= this many candidates
WRITE_ALL_CAP = 25  # 'w' (write to everything left) allowed up to this many

MAPS_RE = re.compile(
    r"^([0-9a-fA-F]+)-([0-9a-fA-F]+)\s+(\S+)\s+\S+\s+\S+\s+\S+\s*(.*)$"
)

# Feature definitions. scale/tol are in raw units (displayed * scale).
FEATURES = {
    "1": {
        "name": "Imperial Authority",
        "label": "IA",
        "scale": 1000,
        "tol": 500,
        "integer_only": False,
        "write": 100000,
        "keep_alive": True,
        "initial_prompt": "Current displayed IA (e.g. 21.28 or 21)",
        "step_prompt": (
            "Let 1 month tick in EU4, then enter + (increased), - (decreased), "
            "= (unchanged) or the new displayed IA"
        ),
    },
    "2": {
        "name": "Ducats",
        "label": "ducats",
        "scale": 1000,
        "tol": 500,
        "integer_only": False,
        "write": 50000000,
        "keep_alive": False,
        "initial_prompt": "Current displayed ducats (e.g. 145.5)",
        "step_prompt": (
            "Let a tick pass or buy/sell something, then enter + (increased), "
            "- (decreased), = (unchanged) or the new ducat amount"
        ),
    },
    "3": {
        "name": "Monarch Power (ADM / DIP / MIL)",
        "label": "points",
        "scale": 1,
        "tol": 0,
        "integer_only": True,
        "write": 999,
        "keep_alive": False,
        "initial_prompt": "Current exact point value (e.g. 450)",
        "step_prompt": (
            "Spend or gain points, then enter + (increased), - (decreased), "
            "= (unchanged) or the new exact value"
        ),
    },
}


# --------------------------------------------------------------------------
# Process / maps helpers
# --------------------------------------------------------------------------

def find_pid():
    try:
        out = subprocess.run(
            ["pidof", "eu4"], capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        print("Error: `pidof` not found on this system.")
        return None
    pids = out.stdout.split()
    if not pids:
        return None
    if len(pids) > 1:
        print(f"Multiple eu4 processes found ({', '.join(pids)}); using {pids[0]}.")
    return int(pids[0])


def read_regions(pid):
    """Return [(start, end)] for rw-p regions that are anonymous or [heap]."""
    regions = []
    with open(f"/proc/{pid}/maps", "r") as f:
        for line in f:
            m = MAPS_RE.match(line.rstrip("\n"))
            if not m:
                continue
            start, end, perms, path = m.groups()
            if perms != "rw-p":
                continue
            if path not in ("", "[heap]"):
                continue
            regions.append((int(start, 16), int(end, 16)))
    return regions


# --------------------------------------------------------------------------
# Scanning
# --------------------------------------------------------------------------

def build_needles(lo, hi):
    """Turn a signed int32 range into byte-search groups.

    Each group is (needle, offset, b0_lo, b0_hi): find `needle` in a buffer,
    the candidate dword starts at (hit - offset), and its low byte must lie in
    [b0_lo, b0_hi]. Single-value groups use the full 4-byte needle; ranged
    groups search the 3 high bytes and check the low byte afterwards.
    """
    lo = max(lo, -(2**31))
    hi = min(hi, 2**31 - 1)
    if lo > hi:
        return []
    if lo < 0 <= hi:
        intervals = [(lo + 2**32, 2**32 - 1), (0, hi)]
    elif hi < 0:
        intervals = [(lo + 2**32, hi + 2**32)]
    else:
        intervals = [(lo, hi)]

    groups = []
    for ulo, uhi in intervals:
        if (uhi >> 8) - (ulo >> 8) > 4096:
            raise ValueError("range too wide for byte-prefix scan")
        for p in range(ulo >> 8, (uhi >> 8) + 1):
            b0_lo = ulo & 0xFF if p == ulo >> 8 else 0
            b0_hi = uhi & 0xFF if p == uhi >> 8 else 255
            hi3 = bytes((p & 0xFF, (p >> 8) & 0xFF, (p >> 16) & 0xFF))
            if b0_lo == b0_hi:
                groups.append((bytes([b0_lo]) + hi3, 0, b0_lo, b0_hi))
            else:
                groups.append((hi3, 1, b0_lo, b0_hi))
    return groups


def scan_range(fd, regions, lo, hi):
    """Scan regions for 4-byte aligned '<i' values in [lo, hi].

    Returns a sorted list of (address, value).
    """
    groups = build_needles(lo, hi)
    hits = []
    for start, end in regions:
        addr = start
        while addr < end:
            n = min(CHUNK, end - addr)
            want = min(n + 3, end - addr)
            try:
                buf = os.pread(fd, want, addr)
            except OSError:
                addr += n
                continue
            blen = len(buf)
            for needle, off, b0_lo, b0_hi in groups:
                i = buf.find(needle)
                while i != -1:
                    s = i - off
                    if (
                        0 <= s < n
                        and (s & 3) == 0
                        and s + 4 <= blen
                        and b0_lo <= buf[s] <= b0_hi
                    ):
                        hits.append((addr + s, struct.unpack_from("<i", buf, s)[0]))
                    i = buf.find(needle, i + 1)
            addr += n
    hits.sort()
    return hits


def read_i32(fd, addr):
    data = os.pread(fd, 4, addr)
    if len(data) != 4:
        raise OSError("short read")
    return struct.unpack("<i", data)[0]


def write_i32(fd, addr, value):
    os.pwrite(fd, struct.pack("<i", value), addr)


# --------------------------------------------------------------------------
# Input helpers
# --------------------------------------------------------------------------

def ask(prompt):
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise SystemExit(0)


def parse_raw(text, cfg):
    """Parse user text into a raw int, or None if invalid."""
    try:
        if cfg["integer_only"]:
            return int(text)
        return int(round(float(text) * cfg["scale"]))
    except ValueError:
        return None


def fmt(raw, cfg):
    if cfg["scale"] == 1:
        return str(raw)
    return f"{raw / cfg['scale']:.3f}"


def show_candidates(cands, cfg):
    for addr, val in cands:
        print(f"  0x{addr:x}  raw={val}  ({fmt(val, cfg)})")


# --------------------------------------------------------------------------
# Narrowing
# --------------------------------------------------------------------------

def refine(fd, cands, mode, lo=0, hi=0):
    out = []
    for addr, prev in cands:
        try:
            cur = read_i32(fd, addr)
        except OSError:
            continue
        if mode == "+":
            keep = cur > prev
        elif mode == "-":
            keep = cur < prev
        elif mode == "=":
            keep = cur == prev
        else:
            keep = lo <= cur <= hi
        if keep:
            out.append((addr, cur))
    return out


def narrow(fd, cands, cfg):
    """Interactively narrow candidates down to 1..MAX_FINAL. None = aborted."""
    while True:
        n = len(cands)
        if n == 0:
            print("No candidates left. Start over from the menu.")
            return None
        if n <= MAX_FINAL:
            print(f"{n} candidate(s) isolated:")
            show_candidates(cands, cfg)
            return cands

        print(f"{n} candidates remain.")
        cmd = ask(f"{cfg['step_prompt']} [w = write to all, q = cancel]: ").lower()
        if cmd == "q":
            return None
        if cmd == "w":
            if n <= WRITE_ALL_CAP:
                return cands
            print(f"Too many candidates to write blindly (limit {WRITE_ALL_CAP}).")
            continue
        if cmd in ("+", "-", "="):
            cands = refine(fd, cands, cmd)
            continue
        raw = parse_raw(cmd, cfg)
        if raw is None:
            print("Couldn't understand that. Use +, -, =, a number, w or q.")
            continue
        cands = refine(fd, cands, "range", raw - cfg["tol"], raw + cfg["tol"])


# --------------------------------------------------------------------------
# Workflows
# --------------------------------------------------------------------------

def write_all(fd, cands, value, cfg):
    for addr, _ in cands:
        try:
            write_i32(fd, addr, value)
            back = read_i32(fd, addr)
            print(f"  0x{addr:x} <- {value} (read back {back}, {fmt(back, cfg)})")
        except OSError as e:
            print(f"  0x{addr:x} write failed: {e}")


def run_feature(cfg):
    print(f"\n=== {cfg['name']} ===")
    text = ask(f"{cfg['initial_prompt']} [q = back]: ").lower()
    if text == "q":
        return
    raw = parse_raw(text, cfg)
    if raw is None:
        print("Couldn't parse that value.")
        return

    pid = find_pid()
    if pid is None:
        print("EU4 process not found (pidof eu4 returned nothing). Is the game running?")
        return

    try:
        regions = read_regions(pid)
    except OSError as e:
        print(f"Could not read /proc/{pid}/maps: {e}")
        return
    total_mb = sum(e - s for s, e in regions) / (1024 * 1024)
    print(f"PID {pid}: scanning {len(regions)} regions ({total_mb:.0f} MiB)...")

    try:
        fd = os.open(f"/proc/{pid}/mem", os.O_RDWR)
    except OSError as e:
        print(f"Could not open /proc/{pid}/mem: {e}")
        return

    try:
        t0 = time.monotonic()
        cands = scan_range(fd, regions, raw - cfg["tol"], raw + cfg["tol"])
        print(f"Initial scan: {len(cands)} matches in {time.monotonic() - t0:.2f}s.")

        cands = narrow(fd, cands, cfg)
        if cands is None:
            return

        print(f"\nWriting {cfg['write']} ({fmt(cfg['write'], cfg)} {cfg['label']}):")
        write_all(fd, cands, cfg["write"], cfg)

        if cfg["keep_alive"]:
            print(
                "\nAddresses locked in. Press Enter to re-write "
                f"{cfg['write']} (e.g. after an HRE reform), or q to return to the menu."
            )
            while True:
                if ask("[Enter = re-write, q = menu]: ").lower() == "q":
                    break
                write_all(fd, cands, cfg["write"], cfg)
    except OSError as e:
        print(f"Memory access failed (did the game exit?): {e}")
    finally:
        os.close(fd)


def main():
    if os.geteuid() != 0:
        print("Error: this tool needs root to access /proc/<pid>/mem.")
        print("Run it with:  sudo $(which uv) run eu4_helper.py")
        sys.exit(1)

    while True:
        print("\nEU4 Memory Helper")
        print("  [1] Imperial Authority (set to 100.00)")
        print("  [2] Ducats (set to 50,000)")
        print("  [3] Monarch Power - ADM / DIP / MIL (set to 999)")
        print("  [q] Quit")
        choice = ask("> ").lower()
        if choice in ("q", "quit", "exit"):
            break
        if choice in FEATURES:
            run_feature(FEATURES[choice])
        else:
            print("Pick 1, 2, 3 or q.")


if __name__ == "__main__":
    main()
