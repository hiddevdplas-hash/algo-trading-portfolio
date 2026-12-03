VERDICT: PASS

# Look-ahead review: strategies/idea_3017_vix_curve_inversion_index_rebound.py @ b01a047 (card IDEA-3017 v1, amber V1 `contango_exit`)

Reviewer: lookahead-reviewer, 2026-11-19, after the PASS at 6bd3261. Nothing committed, no file in the repo edited (tree clean before and after; HEAD moved ca2c059 -> bcec292 during the review through another session's commit, which does not touch the module, the card, `engine/series.py`, `engine/sessions.py` or `engine/kernel.py`). Run from the gatekeeper chat; the gatekeeper saved this report from the reviewer's hand-back.

- **Scope:** code read and probed on synthetic h1 random walks, hand-made bars and synthetic VIX / VIX3M release lists only. No market data, series store, backtest, result or ledger was read.
- **Imports during the probes:** the two module versions, `engine.sessions`, and `engine.series` for its pure functions `align` and `ny_ms` only (`outside`, `series` and `_load`, which read the store, were never called).
- **Anchored average (check 8a): no.** No average of prices; the cash open is only a clock, and V1 adds a difference of two outside values.
- **One finding that differs from the card's wording (finding 1, float tie at a quoted spread of exactly 3.00) and one that bears on what V1 measures (finding 2, V1 also filters entries at `ratio_in` 0.90 and 0.95).** Neither is look-ahead; both are for the gatekeeper to decide before the row is read.

## Version check
- The module's history is 6bd3261, b01a047; the worktree file equals b01a047 (`cmp`).
- `git diff 6bd3261 b01a047` on the module is the V1 change only (13 insertions):
  - docstring lines 14-16;
  - line 28, constant `CONTANGO_EXIT = 3.0`;
  - lines 49-51 read `contango_exit` (default `"off"`, only `"off"` / `"on"` accepted);
  - lines 80-85, the V1 branch: `cexit = fresh & ok_vals & ((v3 - v) > 3.0)`, `enter &= ~cexit`, `exit_long = cexit`, `exit_short` all False.
- The card's change since 6bd3261 is the three amber rows only. No base rule, parameter, default or grid changed.

## 1. Param absent or off reproduces 6bd3261: confirmed
- Byte-identical (same key set, dtype, shape and bytes on all 7 arrays) in 6,914 of 6,914 comparisons.
- That covers all 9 grid points x US500 and USTEC, 4 spans holding US-only DST weeks (Feb-Apr 2024, Sep-Dec 2024, Feb-Apr 2021, Oct-Nov 2015), 3 seeds, clean and dirty series, bars on the hour and offset by 30 minutes, with and without Saturday bars, 2 values of `first_ms`, and the param absent, `"off"`, `"OFF"` and `" Off "`. Empty params and empty bars also matched.
- The base module emitted 29,268 entry intents across these runs, so the comparison is not empty.
- With the param off the output has no `exit_long` / `exit_short` keys, as at 6bd3261.
- **Param values:** `"on"`, `"ON"` and `"on "` turn V1 on. `True`, `False`, `1`, `0`, `"true"`, `"yes"` and `None` all raise ValueError. A job must pass the string `"on"`; a JSON boolean fails loudly instead of running the wrong branch.

## 2. Series timing: confirmed
- **How the engine stamps the values (code read):**
  - `tools/series/build_vix.py:34` stamps every VIX-family row at 16:15 New York on its own date through `series.ny_ms` (zoneinfo, so DST is handled). Both VIX and VIX3M get the same stamp for the same date.
  - `engine/series.py:146` (`align`) gives bar i the latest as-of value among those released strictly before bar i's close (`searchsorted(..., side="left") - 1`), NaN / -1 before the first one.
  - `engine/runner.py:441` builds `ctx["series"]` from the traded bars' `close_ms`. This matches `engine/STRATEGY-API.md` and DESIGN A14 §2.1.
- **The pair used at bar i was released before bar i's close.** Hand-made weeks, in each of 5 weeks (EST 2024-02-26, US-only DST spring 2024-03-11 and 2021-03-15, US-only DST autumn 2024-10-28, after both changes 2024-11-04):
  - A pair released Tuesday 16:15 New York with a 5-point spread first flags the bar closing Tuesday 17:00 New York (bars on the hour) or 16:30 (bars offset 30 minutes). The bar closing at or before 16:15 has no flag.
  - Flags run on exactly the bars closing after Tuesday 16:15 up to Thursday 16:15 (48 bars), which are the bars whose latest pair is Tuesday's or Wednesday's.
  - A release stamped exactly at bar k's close is not visible at k and is visible at k+1. One stamped 1 ms earlier is visible at k.
- **"Fresh pair" in the code** (line 75, unchanged from base): `rel >= 0`, `rel == rel3` (identical release millisecond), `0 <= age <= 100 h`, plus `ok_vals` (both finite and > 0, and the bar's close finite and > 0).
  - **Same day:** identical release time implies the same date. A VIX3M stamped one minute later on the same date is treated as not fresh (0 flags in the probe). The store stamps both at 16:15, so the card's "same release" and "same date" are the same thing there.
  - **Missing VIX3M (or VIX) for one day:** no exit flag and no entry on the bars closing between that day's 16:15 and the next day's 16:15; flags resume with the next complete pair. An open long waits there for its stop or time exit.
  - **Staleness:** after a last release on Friday 16:15, the last flag is on the bar closing Tuesday 20:00 New York (release + 100 h = Tuesday 20:15); the next bar has none.
  - **NaN, inf, zero, negative:** no exit flag and no entry. A comparison with NaN is False and False maps to "no exit" and "no entry", never to the other side.
  - **Before the first release:** no flag, no entry.
  - **Age** is read from VIX only; the equal release times make VIX3M's age identical (note N6 of the previous review).

## 3. Card match against an independent reference: confirmed
- **Reference:** written from the card's rules and V1 row, with per-bar loops, zoneinfo clocks, the open minute from `SS.session`, and a bisect on the raw synthetic release lists (not the engine's aligned arrays).
- It matched the module on `side`, `sl_dist`, `hold_ms`, `exit_long` and `exit_short` in 432 of 432 V1 runs (4 spans, 3 seeds, clean and dirty series, both symbols, all 9 grid points).
- The same reference with the param off matched the base module in 432 of 432, so the reference itself is sound.
- **Both branches exercised**, summed over the 144 runs per `ratio_in` value (synthetic frequencies, which say nothing about the market):

| `ratio_in` | decision bars | entries kept | entries blocked by the exit condition | exit-flag bars |
|---|---|---|---|---|
| 0.90 | 6,144 | 3,426 | 678 | 49,560 |
| 0.95 | 6,144 | 2,970 | 78 | 49,560 |
| 1.00 | 6,144 | 2,172 | 0 | 49,560 |

- Not-fresh bars covered: 9,912 with unequal release times, 786 stale, 6,882 with a bad value.
- **Exit flags fire only where the spread is > 3:** on every flagged bar the aligned `VIX3M - VIX` is > 3.0 in all 432 runs. A spread of 3.01 flags on 7,101 of 7,101 two-decimal quote pairs.
- **Never on an entry bar:** `exit_long & (side != 0)` is empty in all 432 runs. `exit_short` is all False.
- **Kept entries are unchanged:** stop and hold on kept entries equal the base values exactly (hand-made weeks).
- **"First h1 bar" vs a flag on every such bar:** the module flags every bar whose pair qualifies, in or out of a trade. The kernel (`engine/kernel.py:300`) closes an open long at the first flagged bar close, so the two are the same thing.

## 4. No look-ahead with the param on: confirmed
- **By the code:** the V1 branch is elementwise on the aligned arrays at index i; no shift, window, rank or full-period statistic.
- **Prefix invariance:** 720 cuts (152 on an entry bar, 288 on an exit-flag bar), across 3 spans, 2 seeds, both symbols and 3 grid points.
  - Truncating the bars at the cut and the raw series to releases before the cut bar's close: 0 differences at or before the cut.
  - Rescaling o, h, l and c of every later bar (x0.3 to 3), and rescaling (x0.2 to 5), NaN-ing or dropping every release at or after the cut bar's close in both series, plus adding a release stamped exactly at the cut bar's close: 0 differences at or before the cut.
- **Control:** the same perturbation changed later outputs in 718 of 720 runs, so the test is not blind.

## 5. What the card does not state (non-blocking findings, notes for the gatekeeper)
1. **Float tie at a quoted spread of exactly 3.00** (`strategies/idea_3017_vix_curve_inversion_index_rebound.py:82`).
   - The card says "> 3.0 index points". For two-decimal quotes whose spread is exactly 3.00, the float difference `v3 - v` comes out above 3.0 on 216 of 7,101 pairs (VIX 9.00 to 80.00), below on 216, and equal on the rest. So about 3% of exact-3.00 days would flag an exit the card does not ask for.
   - Deterministic and causal, not look-ahead. How many exact-3.00 days exist in the store only real data could settle; left unanswered.
   - Smallest fix, if wanted: `np.round(v3 - v, 6) > CONTANGO_EXIT`. A module change needs a new review; otherwise one line on the card accepting the tie.
2. **Ratio entry against a point-spread exit: V1 is also an entry filter at two of the three `ratio_in` values.**
   - Entry (R >= `ratio_in`) and exit (VIX3M - VIX > 3) are both true when VIX3M > 3 / (1 - `ratio_in`): VIX3M above 30 (VIX above 27) at 0.90, VIX3M above 60 (VIX above 57) at 0.95, never at 1.00.
   - The card states "no entry on such a bar", so the code matches. But the V1 row also says "entry ... unchanged", which is exact only at the default 1.00.
   - At 0.90 the blocked entries are the high-VIX, mildly-contango days. The row's "rebound vs drift" reading (same entries, shorter holds) is then mixed with a different entry set on the tune rows at 0.90 and, rarely, 0.95.
   - Even at 1.00 the realised trades differ from base beyond the hold length: an earlier exit frees the symbol, so later decision bars that the engine dropped in base can become trades.
3. **The exit level is in points, so it is not scale-free.** 3 points is 25% of a VIX of 12 and 7.5% of a VIX of 40. After a high-VIX entry the exit needs a smaller relative normalisation than after a low-VIX one. It is the source's rule as quoted; the card's own change 1 argues against point spreads for the entry.
4. **Where the exit fills (engine and real bars, not settled here).**
   - The earliest bar that can carry a new pair closes at 17:00 New York (bars on the hour), which is the index CFD's daily break; on a Friday it is the weekend close. The kernel fills an exit at the first tick at or after that bar's close.
   - If no tick exists then, the fill is at the reopen (about 18:00 New York, or Sunday evening), possibly at a wide spread or a gap. Whether the 16:00-17:00 bar exists every day and where the next tick falls needs real bars: unanswered.
   - The shortest possible V1 trade is entry 10:00, exit signal 17:00 New York the same day.
5. **Exit while the pair is not fresh.** On a day with a missing VIX3M, a bad value or a pair older than 100 h, the exit is off and the long waits for the stop or the time exit. The card's "latest fresh pair" covers it; stated here so it is not read as a bug.
6. **News windows.** The kernel defers an exit signal that lands inside a news window (`engine/kernel.py:301`). That is the engine's rule, the same for every module.
7. **Dropped-intent counter.** Entries blocked by the exit condition never reach the engine, so V1's dropped-signal count is not comparable with base at 0.90 and 0.95. Notes N1 to N5 of the 6bd3261 review still apply.
8. **`CONTANGO_EXIT = 3.0`** is a module constant, on the card, not a grid axis and not a parameter. `contango_exit` is the only new name.

## Clean, per area
1. **Bar timing: clean.** See sections 2 and 4; the base path is byte-identical to the reviewed 6bd3261.
2. **Full-period statistics: clean.** None; elementwise on bar i.
3. **Higher timeframes: clean.** h1 only; the daily values come stamped through `ctx["series"]`, no resampling.
4. **Calendar and news: clean.** Not read.
5. **Data range: clean.** No file, path or network access; only `bars`, `ctx` and `engine.sessions`.
6. **Card match: clean, with findings 1 and 2.**
7. **Prop rules: clean.** Every intent has a finite positive stop; long only, one intent per decision bar, no grid or martingale; the added exit only closes.
8. **Tick volume: clean.** `bars["vol"]` is not read.
8a. **Anchored average: clean.** None.
9. **Context symbols and outside series: clean.**
   - Only `vix:VIX:close` and `vix:VIX3M:close`, by name, both in the card's `| outside series |` row.
   - Values only through `ctx["series"]`; staleness (100 h), same-release and NaN handling as the card states.
   - CBOE daily history is not revised, so no vintage statement is owed. No context symbols.
10. **Currency-strength indices: clean.** None read.

## Files
- <repo>/strategies/idea_3017_vix_curve_inversion_index_rebound.py
- <repo>/ideas/cards/IDEA-3017-vix-curve-inversion-index-rebound.md
- <repo>/engine/series.py
- <repo>/tools/series/build_vix.py
- <repo>/engine/kernel.py
- <repo>/reviews/idea_3017_vix_curve_inversion_index_rebound@6bd326112d81.md
- Probe scripts (synthetic bars and series only, outside the repo):
  - <scratchpad> (bar and series builders, grid, loaders)
  - <scratchpad> (check 1)
  - <scratchpad> (check 3, reference from the card)
  - <scratchpad> (check 2: DST weeks, strictness, missing day, stale, NaN, float ties)
  - <scratchpad> (check 4)
  - <scratchpad> and <scratchpad> (the two module versions, from `git show`)

VERDICT: PASS
