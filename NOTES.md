# Notes and tuning ideas

Based on the 2026-12-19 test session (see `TEST_RESULTS.md`).

## Reliability ranking

1. **Ducats.** Isolated to 1 to 19 candidates in 1 to 2 steps on both saves.
2. **Imperial Authority.** Reliable once `tol` was tightened to 10. Before
   that it never narrowed.
3. **Monarch power.** Shakiest. A 3-digit int matches a lot of unrelated
   memory, and the one step left 35 candidates, so `w` wrote to all of them.

None of this answers the main question, which is whether it works on an
Ironman save. That is most of the point of the tool and is still untested.

## How to choose `tol` (raw units, displayed value x scale)

Two constraints, and `tol` has to sit between them:

- **Lower bound:** at least the display rounding error. IA is shown truncated
  to 2 decimals (raw 20856 shows as 20.85), so the raw value can be up to
  about 9 above what you type. `tol` 10 covers that. `tol` 5 would not.
- **Upper bound:** well under the smallest real change between two entries.
  If `tol` is larger than the change, addresses that did not change still
  match and the count never drops. IA moves about 0.2 a month (200 raw), which
  is why the old 500 failed and 10 works. Ducats changed by about 4 between
  entries, so 500 was fine.

### Ideas per option

- **Ducats:** keep `tol` 500 if you type the decimals. If you only type whole
  ducats read off the top bar, the raw value may be up to 999 above what you
  type, so `tol` 1000 would be needed. I have not checked how the top bar
  rounds. A big change between entries (a loan, a purchase) keeps the filter
  strong even with a wider `tol`.
- **IA:** 15 or 20 would also work, with slightly more false matches in the
  first scan. 10 gave 124 matches in 1.75s, so there is little reason to raise
  it.
- **Monarch power:** `tol` 0 is correct for an unscaled int. Narrow with a
  second exact step before `w` so you write to a handful of addresses, not 35.
  Pick a start value that is not small, since small ints match more memory.

## Write cap

`WRITE_ALL_CAP` is the largest number of candidates `w` will write to at once.
It is 50. It is a safety limit against blind writes, not a narrowing setting.
Prefer exact-value steps until you are at 1 to 5 candidates, and use `w` last.

## Other ideas

- Turn on `keep_alive` for ducats if you want to top up with one keypress
  instead of re-scanning (about 7 seconds).
- Add a check that re-reads the written addresses after a tick, to confirm the
  value persists.
- On Ironman, record: scan time, match count, steps, whether the game rejects
  the value, resets it or crashes, and whether it survives a tick.

## TODO

- Stop auto-writing at 2 to 5 candidates. In `narrow()`, show the candidates
  and ask for Enter to write, or a value or `+`/`-`/`=` to narrow more. Only
  auto-write at exactly 1 candidate. Reason: in the Aq Qoyunlu ducat run, the
  per-step change (about 0.35) was smaller than the ducat `tol` of 500, so
  stale copies stayed in and 5 candidates were written to without a prompt.
