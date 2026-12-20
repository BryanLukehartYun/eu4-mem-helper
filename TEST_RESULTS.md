# Test results

Recorded 2026-12-19. Ironman results are in their own section below.

## Ducats (option 2)

| Save | Initial matches | Scan time | Steps | Result |
|---|---|---|---|---|
| Wurttemberg | 2020 | 3.81s | 2 (`-`, `-`) | 19 candidates, wrote 50000, worked in game |
| Austria | 6002 | 7.29s | 1 (exact value) | 1 candidate, wrote 50000, worked in game |

## Imperial Authority (option 1)

- With `tol` 500 (+-0.5): initial scan 239575 to 269076 matches. Narrowing
  with `+` or exact values stalled, because the monthly IA change (about 0.2)
  was smaller than the tolerance, so unchanged addresses kept matching.
- With `tol` 10: initial scan 124 matches in 1.75s. One exact-value step
  isolated 1 candidate. Wrote 100000 and re-wrote it repeatedly; it worked in
  game.
- The game displays IA truncated to 2 decimals (raw 20856 shows as 20.85).

## Monarch power (option 3)

- Initial scan: 17503 matches in 1.68s (value 126, shared by ADM and DIP).
- One exact-value step (126 to 133) left 35 candidates.
- Wrote 999 to all 35 with `w`. The in-game value changed to 999.
- Not confirmed: whether the 35 writes touched unrelated memory, and whether
  the value survives a tick. A second exact-value step before `w` should leave
  far fewer candidates and is the safer approach.

## Ironman (Austria, new save)

- **IA:** initial scan 412 matches in 1.76s. One exact-value step (20.21 to
  20.42 after a month tick) isolated 1 candidate (raw 20428). Wrote 100000,
  read back 100000, and re-wrote it 9 more times without trouble.
- **Ducats:** initial scan 6141 matches in 7.26s (59.81 displayed). One
  exact-value step (63.80) isolated 1 candidate (raw 63800). Wrote 50000, read
  back 50000.000, and it worked in game.
- **Achievements:** the in-game trophy indicator in the upper right (the
  documented way to check) still showed achievements as valid after the
  writes. This was checked "so far" only, shortly after the writes. It does not
  show what happens later in the campaign.
- Both were done within about two months of game time.
- Monarch power was not tested on Ironman.

## Persistence and achievements

- Written ducats and IA values persisted across ticks, and the in-game
  achievement indicator still showed valid. This was only observed for a short
  stretch (about two months of game time), because the Ironman run ended when
  Bohemia, a rival, left the Empire.

## Still to test

- Persistence of written values over a longer campaign (years, not months).
- Whether the achievement indicator stays valid later in the campaign.
- Monarch power on Ironman.
