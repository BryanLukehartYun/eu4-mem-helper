# eu4-mem-helper

CLI tool interactively in the terminal that looks for Europa Universalis Iv values by reading and writing `/proc/<pid>/mem` directly. Standard library only, no `scanmem`.

Targets Linux (developed on CachyOS) with the native `eu4` process.

## Setup

Run once as your normal user, so `sudo` does not leave a root-owned `.venv`:

    uv sync

## Run

    sudo $(which uv) run eu4_helper.py

Root is required to access another process's memory. The script exits with
instructions if it is not run as root.

> Requires end user's explicit permission and understanding

## Test plan

Test this on a non-Ironman save to make sure, than repeat on an Ironman save

### 0. Prep

1. Start EU4 and load a save. For the IA test, play an HRE member.
2. Pause the game. Keep it paused except when a step asks for a tick.
3. Confirm `pidof eu4` prints a PID.

### 1. Ducats (option 2), the quickest option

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

### 3. Monarch power (option 3) - Very slow, do not recommend at all

1. Enter the exact points shown for ADM, DIP or MIL (for example `450`).
2. Spend or gain points, then enter the new value, `+` or `-`. Repeat until 1 to
   5 candidates remain.
3. It writes 999. Check the in-game value.

### 4. Ironman

Repeat sections 1 to 3 on a new Ironman save. The helper does not check which
kind of save is loaded and behaves the same either way. Note any differences,
such as the game rejecting the value, resetting it, or crashing.

> [!IMPORTANT]
> Use specific values to do so, it makes it easier to narrow the candidates needed to check.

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
  copies of the same value. `w` writes to all of them once 50 or fewer remain.
- **Scan is slow:** values near 0 to 1 match a lot of memory. Use a displayed
  value further from zero if you can.
- **"EU4 process not found":** the game must be running as a process named `eu4`.

## Fun Optimization Exercise

Iterative set reduction was used, where each step addresses the failed test and keeps the rest, narrowing down until a set of candidates to use. Each feature was treated as a one-variable problem, using terms from Vanderplaats, "Multidiscpline Design Optimization" (vrand.com)

- **Design Variable:** The raw value of the stat in memory, for example ducats was displayed value x 1000.
- **Constraints:** the `tol` window, This addresses make sure that a candidate is within the `displayed +- tol` at every step.
- **Objective:** minimize the number of surviving candidates, each step (tick usually) is treated as one iteration.
- **stopping criterion**: `MAX_FINAL` (5) is the criterion used, at 5 or fewer, the tool will stop narrowing without proving which one is the actual value (assuming the four others are stale), however this is a major todo where the narrowing will narrow down to 1. The `WRITE_ALL_CAP` (50) is a separate safety limit on `w`.

This is the simplest case where the objective is count, and not a smooth function with no gradients to follow.

### Tolerance vs step size

`tol` must be smaller theen the changes in the value between step eg. step size. At 5 or less, the matching stop and the set keeps shrinking. IA hits this with `tol` 500, where the authority tends to change about 0.2 (using Austria). For ducats, an example in the aq qoyunlu run (`tol` 500, changed about 0.35 per step). Four of the candidates is likely stale and is treated as otherwise.

### Cost trade-off

Each extra step costs a game tick and rescanning the survivor, hence why the trade off was made.

A bigger change per step (such as taking OUT the loan to the MOON from the burghers) will get more scan as needed.

## Motivations for why I wanted to do this

Originally, I had a Steam account that I lost access to back in the day, where I was able to hunt for achievements up till the time of the Emperor(s) _pun intended_. Due to research, work, and returning to graduate school, I lost control of the account and had to restart from scratch. Hence why I didn't feel like redoing it all over again and wanted to get a bit of a help only in the beginning which is why I focused on the cash primarily.
My argument for it and this is just for me, if people use it, great not my problem. Is that given how normalized people use the following:

- Alt+F4 those days
- just restart run to get the right rivals or diplomatic situations to cheese
- Exploits which I hardly do not aim to use.

And considering tools like this already exist for Windows or within Gameconqueror. **Plus Ironman has been largely reduced in limitations in Crusader Kings 3 and Victoria 3; hard pass here for not using it when appropriate**

## Alternative, Pre-existing, or other tools

During my research, I didn't find any good native Linux alternative besides PINCE and Gameconqueror with scanmem.

The following below are what I've found and with the exception of the first one, the rest are untested:

- **[EU4ConsolePatcher](https://gh.r-mj.com/steeno/EU4ConsolePatcher)**: The closest match provided in theory (mine) use proton directly to do so, by
  (steeno). Memory patcher that enables the internal developer console in
  Ironman mode. Requires Windows 10 or later. The README never mentions Linux,
  Wine or Proton and never mentions achievements. Supports up to EU4 1.37.0.0
  and "should work with newer versions too". Usage: start EU4, load a game,
  then run `EU4ConsolePatcher.exe` once the game has loaded. MIT license.
  Original repo: <https://github.com/steeno/EU4ConsolePatcher>
- **[Pdx-Unlimiter](https://www.github.com/crschnick/pdx_unlimiter)**. Has
  Linux support (an experimental .rpm and an AUR package). It is a save editor
  with an Ironman converter, so you edit a converted non-Ironman save and lose
  Ironman status. A different approach from live memory editing.
- **[Cheat Engine table for EU4](https://www.gamepressure.com/download/europa-universalis-iv-cheat-table-ct-for-cheat-engine-v20032022/z81494f)**.
  Windows-based. On Linux it would need Wine or Proton. The results do not say
  whether that works. The EU4ConsolePatcher README also mentions a Cheat
  Engine script in its releases section. Havent Tested it.
- **[rxzyx/paradox-developer-commands](https://awesome.ecosyste.ms/projects/github.com%2Frxzyx%2Fparadox-developer-commands)**.
  Claims console access in Ironman and multiplayer. Usage instructions cover
  only a macOS binary (`eu4.app/Contents/MacOS/eu4`), not Linux. Haven't tested it

## AI Disclosure

I did use AI for this, more specifically Claude Sonnet to help with coding as needed. I had already knew how Gameconqueror with scanmem worked, and still had hard time finding it each time basically. This was my way of doing it, with variables and constraints already marked and known (See Fun Optimization Exercise). The use of engineering optimization especially Numerical Optimization (Design Optimization used in mechancial and aerospace) was used in its most basic form to constrain the function as needed.
