VERDICT: PASS

# Look-ahead review (re-review): strategies/null_random.py

- **Reviewed:** `strategies/null_random.py` at commit e91a95a8ef41 (sha256 a5b1a6ce56e0…; same file at HEAD cddddf5), 2026-11-18.
- **Method:** code only. No backtest run, no results read, no market data loaded.
- **Card:** none (null module). Judged against DESIGN A18 item 6, "A18 definitions" item 4, and the checks of `reviews/null_random@440792ac1fdf.md`.
- **Change since the last review** (440792a, sha256 20af08099885…): the `long_share` parameter (l.39-42) and two docstring lines (l.13-14). Nothing else differs.
- **Probes:** synthetic random-walk bars only, comparing the old module (from `git show 440792ac1fdf:…`) against the new one.
- Reviewer: lookahead-reviewer agent, run from the gatekeeper chat. The gatekeeper saved this report from the reviewer's hand-back.

**Verdict: PASS.** The side draw reads no bar data, entry moments don't depend on `long_share`, and leaving it absent or setting it to 0.5 reproduces the old module byte for byte.

## The five requested checks
1. **Side draw uses no bar data: confirmed.**
   - l.39-42 read only `params["long_share"]`, the seeded generator and `n`.
   - Completely different prices on the same `open_ms` gave identical `side` at 0.65.
   - Multiplying all prices after bar k by 1.37 changed no `side` value and no `sl_dist` up to k.
2. **Entry moments unchanged: confirmed.**
   - `u` is drawn at l.38, before the side draw, so the entry mask cannot move.
   - Tested on 60 runs (4 symbols × 5 seeds × 3 entry variants, 200,000 h1 bars) at `long_share` 0, 0.2, 0.35, 0.5, 0.65, 0.72 and 1.0.
   - The nonzero-side mask equalled the old module's in every run. `sl_dist`, `tp_dist` and `hold_ms` were byte-identical.
3. **Absent and 0.5 are bit-identical: confirmed.**
   - 25,920 comparisons, 0 mismatches, on dtype and bytes of all four output arrays.
   - Covered: 5 bar sets (10 to 20,000 bars, h1 and h4, including the ATR warm-up edge), 3 symbols, 3 seeds, 3 entry variants, 2 frequencies, 4 exit shapes, and the stop and exit multipliers.
   - Each run compared `long_share` absent, 0.5, "0.5", np.float64(0.5) and 1/2.
4. **`long_share` = 0.65 gives about 65% longs: confirmed.**
   - 354,388 longs of 545,874 entries = 64.92% (z = −1.2). Single runs ranged from 63.9% to 66.1%.
   - Other values: 0.2 gave 19.93%, 0.35 gave 34.96%, 0.72 gave 71.96%; 0 and 1 are exact.
   - Correlation of side with the next bar's return at entries: −0.016 over 9,092 entries (noise).
5. **Invalid values raise: confirmed.**
   - `ValueError` for −0.01, 1.01, 65, −1, NaN, ±inf, "abc" and "65%".
   - `TypeError` for None and [0.65].
   - Accepted: 0, 1, True, False and "0.65".

## Per area
All clean:
- bar timing;
- full-period statistics (N1 and N2 unchanged);
- higher timeframes;
- calendar and news;
- data range (imports are `zlib` and `numpy` only);
- card match: A18 item 6 and definitions item 4 (N6-N8);
- prop rules: every intent has a stop, one market intent per bar;
- tick volume, anchored averages, context symbols, outside series and currency indices: none read.

## Notes (not blocking)
- **N1-N5:** unchanged from the last review. The N5 docstring wording is still not fixed.
- **N6:** any value other than 0.5 draws sides with `rng.random(n) < q`, a different stream from `rng.choice`.
  - A biased strategy shares its entry bars with its 50/50 twin, but not its sides.
  - The draw is discontinuous at 0.5.
  - This is consistent with A18 and has no look-ahead. It matters only for trade-by-trade comparisons with the twin.
- **N7:** 65% is the expected long share, not the realised one. The realised share scatters by ±2 points (1 sd) at 500 entries and ±4 at 150, so about half the arm's symbols sit above the drift limit. This is relevant when reading item 7's "with the limit applied" result.
- **N8:** an explicit `long_share: None` raises a `TypeError` instead of meaning "absent". It fails loud, so it is safe. If a fix is wanted, use an explicit `is None` test, not `or 0.5`, which would turn 0 into 0.5.
- **N9:** whether `long_share` is ever a grid axis was not checked; as a job-level constant it is harmless.

## Ledger note (gatekeeper)
- The 9,043 A18 calibration rows (T20261118-012926 … -021968) carry review `{id: None, verdict: pending}` because they ran before this review.
- The ledger is append-only, so those rows stay as written. This PASS, at the same module commit e91a95a, is their review.
