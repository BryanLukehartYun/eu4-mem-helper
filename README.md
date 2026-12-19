# eu4-mem-helper

Interactive CLI that finds and edits Europa Universalis IV values by reading
and writing `/proc/<pid>/mem` directly. Standard library only, no `scanmem`.

Targets Linux (developed on CachyOS) with the native `eu4` process.

## Setup

Run once as your normal user, so `sudo` does not leave a root-owned `.venv`:

    uv sync

## Run

    sudo $(which uv) run eu4_helper.py

Root is required to access another process's memory. The script exits with
instructions if it is not run as root.

## Test plan

Work through these in order. Use a non-Ironman save first so a bad write
costs nothing, then repeat on a fresh Ironman save.

### 0. Prep

1. Start EU4 and load a save. For the IA test, play an HRE member.
2. Pause the game. Keep it paused except when a step asks for a tick.
3. Confirm `pidof eu4` prints a PID.

### 1. Ducats (option 2), the quickest check

1. Enter your current ducats exactly as displayed (for example `145.5`).
2. Note the initial scan time and match count.
3. Let a month pass or buy something, then enter `+`, `-` or the new amount.
4. Repeat until 1 to 5 candidates remain.
5. It writes 50,000 ducats. Unpause or tick once and check the in-game treasury.

### 2. Imperial Authority (option 1)

1. Enter the displayed IA (for example `21.28`).
2. Let 1 month tick, then enter `+`, `-`, `=` or the new IA. Repeat until 1 to 5
   candidates remain.
3. It writes 100.00 IA. Check the in-game value.
4. Pass an HRE reform, then press Enter to re-write without re-scanning.
   Enter `q` to return to the menu.

### 3. Monarch power (option 3)

1. Enter the exact points shown for ADM, DIP or MIL (for example `450`).
2. Spend or gain points, then enter the new value, `+` or `-`. Repeat until 1 to
   5 candidates remain.
3. It writes 999. Check the in-game value.

### 4. Ironman

Repeat sections 1 to 3 on a new Ironman save. The helper does not check which
kind of save is loaded and behaves the same either way. Note any differences,
such as the game rejecting the value, resetting it, or crashing.

## What to record

- Initial scan time and match count for each option.
- Number of narrowing steps needed.
- Whether the value changed in game and stayed changed after a tick.
- Anything that looks wrong: no candidates found, values reverting, crashes.

## Troubleshooting

- **No candidates after the first scan:** the value may not be stored the way
  the script assumes. Monarch power is assumed to be an unscaled int. IA and
  ducats are assumed to be the displayed value times 1000.
- **Candidates vanish while narrowing:** you probably gave the wrong direction
  or value. Type `q` and start the option again.
- **Many candidates that never reduce (`w` option):** these are likely mirrored
  copies of the same value. `w` writes to all of them once 25 or fewer remain.
- **Scan is slow:** values near 0 to 1 match a lot of memory. Use a displayed
  value further from zero if you can.
- **"EU4 process not found":** the game must be running as a process named `eu4`.
