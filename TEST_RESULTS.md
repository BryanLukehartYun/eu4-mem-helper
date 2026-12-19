# Test results

Recorded 2026-12-19. Ironman has not been tested yet.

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

## Still to test

- Ironman save for all three options.
- Persistence of written values across ticks for ducats and Monarch power.
