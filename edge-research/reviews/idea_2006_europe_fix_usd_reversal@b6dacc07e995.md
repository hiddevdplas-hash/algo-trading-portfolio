VERDICT: PASS

# Look-ahead review: strategies/idea_2006_europe_fix_usd_reversal.py @ b6dacc0 (card IDEA-2006 v1 at ca2c059, amber V1 `vix_filter`)

Reviewer: lookahead-reviewer, 2026-11-19, after the PASS at db5507f. Nothing committed, no file in the repo edited (tree clean before and after). HEAD moved from ca2c059 to bcec292 during the review (another session's log commit); the module, the card and `engine/` are unchanged between them. Run from the gatekeeper chat; the gatekeeper saved this report from the reviewer's hand-back.

- **Scope:** code read and probed on synthetic m15 random walks and synthetic daily series only. No market data, series store, backtest, result or ledger was read.
- **Imports during the probes:** the two module versions, and `engine.series` for its pure functions `align()` and `ny_ms()` only (no store read).
- **Anchored average (check 8a): no.** The module has no average of prices since an anchor.

## Version check
- The module's history is db5507f, b6dacc0; the worktree file equals b6dacc0.
- `git diff db5507f b6dacc0` on the module is the V1 change only:
  - docstring lines 11-13;
  - constants at lines 27-29 (`_S_VIX`, `_VIX_MEDIAN = 18.0`, `_VIX_MAX_AGE = 100 h`);
  - lines 82-92, which read `vix_filter` and, when on, AND the filter into `ok`.
- The entry and exit lines (93-102) are untouched.
- The card's changes since db5507f are flag rows, the amber rows and the outside-series row. No base rule, parameter, default or grid changed.

## 1. `vix_filter` absent or off reproduces db5507f: confirmed
- All four output arrays were byte-identical (dtype, shape, bytes) to the db5507f module in 10,368 of 10,368 comparisons.
- That covers:
  - 3 spans, each holding US-only DST weeks (Feb-Apr 2024, Sep-Dec 2024, Feb-May 2021);
  - 3 seeds, with and without holes, with and without NaN highs, 2 values of `first_ms`;
  - all 9 grid points;
  - the param absent, `"off"`, `"OFF "` and `"Off"`;
  - ctx with no `series` key, with the aligned VIX series, with `series = {}` and with `series = None`.
- The holes were random single bars, missing entry and exit bars, whole days and 1-4 h gaps.
- Empty params and empty bars also matched.
- By the code, with the param off line 85 is skipped and `ctx["series"]` is never touched.

## 2. Series timing: confirmed, no same-day value
- **How the engine stamps it** (code read, not run on the store):
  - `tools/series/build_vix.py:34` sets each day's release to 16:15 New York on that day, via `ny_ms` with zoneinfo.
  - `engine/series.py:146` (`align`) gives bar i the latest value released strictly before bar i's close.
  - `engine/runner.py:441` aligns to the traded bars' `close_ms`.
  - The module reads only `value`, `release_ms` and `age_ms` at the entry bar's own index (line 92). It applies no shift and rebuilds nothing.
- **Hand-made series, four weeks** (EST 2024-02-26, US-only DST spring 2024-03-11, US-only DST autumn 2024-10-28, after both 2024-11-04): 56 of 56 checks passed.
  - Only Wednesday's close is 30, all others 10: the only entries are Thursday 02:00 (short) and Thursday 11:00 (long). Wednesday's own entries do not see it.
  - The bar closing Wednesday 16:15 still sees the old value; the bar closing 16:30 is the first to see the new one.
  - Only Friday's close is 30: the only entries are the next Monday's two, at 57.75 h and 66.75 h old (58.75 and 67.75 across the autumn clock change).
  - No Monday value (a holiday): Friday's value is used on Monday and Tuesday; Tuesday 11:00 is 90.75 h old.
  - No Monday and no Tuesday value: Wednesday's entries (105.75 h and 114.75 h) are blocked although the value is 30.
  - NaN on Wednesday after 30 on Tuesday: Wednesday's entries are taken, Thursday's are not. There is no fall-back to an older finite value.
  - Every close 18.0 or 18.01: all base entries after the first release are taken. Every close at the float just below 18, 17.99, +inf, -inf or NaN: none.
  - Exit flags equal base even when every entry is blocked.
- **Boundaries by a fake release clock** (5 of 5 passed; these cannot occur with a 16:15 release, they show the direction of the comparisons):
  - exactly 100 h old is taken; 100 h + 1 ms is not;
  - released 1 ms before the close is taken; released at the close, or 1 ms after, is not.
- **Ages seen at entries on the random series:** 9.75 h minimum, 90.75 h maximum.
- **What the module reads** (recording dicts): `open_ms`, `close_ms`, `h`, `l`, `c` from bars; `first_ms` and `series` from ctx; only `vix:VIX:close`, although a second series was offered.
- **`on` without the series raises** `ValueError` in all four cases: no `series` key, `{}`, `None`, and another series only.

## 3. Card match against an independent reference: confirmed
- A reference written from the card matched the module in 192 of 192 runs with the param on, and 192 of 192 with it off. `side` and both exit arrays were exact; `sl_dist` agreed to 1e-12 relative.
  - The reference uses a per-bar loop, zoneinfo clocks and its own h1 Wilder ATR.
  - It picks the latest day among raw releases strictly before the entry bar's close, without using the engine's `align`.
  - The runs span 3 spans, 4 seeds, with and without holes, 4 grid points, and a series that starts before or 12 days after the bars.
- **Both branches exercised**, by entry-candidate bar:

  | outcome | bars |
  |---|---|
  | passed (≥ 18) | 4,704 |
  | of which exactly 18.0 | 540 |
  | below 18 | 3,108 |
  | older than 100 h | 870 |
  | not finite | 528 |
  | no release yet | 846 |
  | no ATR | 7,392 |

  The "no ATR" count is high because half the runs carry my NaN highs, which poison the Wilder ATR from that bar on. That is base behaviour, unchanged.
- Every entry has a finite positive `sl_dist`; it is NaN elsewhere.

## 4. No look-ahead with the param on: confirmed
- **Prefix invariance:** 1,069 cuts, 436 of them on a base entry bar, across 3 spans, 2 seeds, with and without holes, 3 grid points.
  - Truncating the bars at the cut and dropping every release not strictly before the cut bar's close: 0 differences at or before the cut.
  - Perturbing the future: 0 differences at or before the cut. The perturbation rescaled later bars by 0.5 to 2, flipped every later release across 18 or set it to NaN, and added releases at the cut close, 1 ms after and 1 min after.
- **Control:** later outputs changed in 925 of 925 runs, so the test is not blind.
- **Single-value flips:** flipping one day's value across 18 changed an entry in 50 of 50 cases. Every changed bar closed after that value's release and at or before the next one; 0 changed at or before its own release.

## 5. What the card does not state (non-blocking, notes for the gatekeeper)
1. **The V1 row's "Input" sentence is stale.** It still says the card has no outside-series row; ca2c059 added it. Wording only.
2. **The row now binds every later job of this card.** `engine/runner.py:180-183` refuses a job whose `series` differs from the row, so a base-route job (tune, walk-forward, stress) must now carry `series` too.
   - Its `data_hash` would then differ from the base screen row's.
   - The module's output with the param off is byte-identical with or without the series (section 1).
3. **Age is measured from the 16:15 release to the entry bar's close, inclusive at 100 h** (line 92). The card's "at most 100 h old" reads the same way.
   - A three-day weekend passes (90.75 h at most).
   - Two missing trading days in a row block the third day's entries.
4. **A non-finite latest value blocks the entry; the module does not fall back to the previous finite close.** This matches the card's "latest ... finite".
5. **Not settled on synthetic data, left unanswered:**
   - whether the real VIX file has missing days or non-finite values;
   - whether the store's release stamps are 16:15 (I read the builder's code, not the store);
   - how many entries the filter removes, and so the power of V1.
6. **Early-close days:** the store stamps 16:15 although the close is public from about 13:15. That is later, never earlier, and no entry falls between the two times.
7. **Param type:** only the strings `on` and `off` are accepted, in any case and with surrounding spaces. JSON `true`, `false`, `1`, `0`, `""` and `null` raise, so a mistyped job fails loudly.
8. **Empty bars with `on` and no series return empty arrays without raising** (the line 74 return comes before line 86). No effect on a real job.
9. **Notes 1-4 of the db5507f review still apply:** `legs` is not validated, the timeframe is not checked, exit flags are set on warm-up bars, and the ET windows shift against the European fixes in the DST-gap weeks.

## Clean, per area
1. **Bar timing: clean.** Sections 2 and 4; the base path is byte-identical to the reviewed db5507f.
2. **Full-period statistics: clean.** The threshold is the fixed constant 18; no percentile or normalisation of the series.
3. **Higher timeframes: clean.** Unchanged (h1 from closed UTC hours). The daily series is labelled by its own release time.
4. **Calendar and news: clean.** Not read. The VIX series is not the news calendar.
5. **Data range: clean.** No file, path or network access. `align` drops releases from 2025-01-01 on.
6. **Card match: clean, with note 1.**
   - `vix_filter` is the only new name: default off, not a grid axis.
   - The new constants 18 and 100 h are both on the V1 row.
   - `legs`, `k`, windows, stop and exits are unchanged.
7. **Prop rules: clean.** Every intent has a finite positive stop; V1 entries are a subset of base entries with the same side and stop; no grid or martingale.
8. **Tick volume: clean.** `bars["vol"]` is not read.
8a. **Anchored averages: clean.** None.
9. **Context symbols and outside series: clean.**
   - No context symbols.
   - One series, read by name, equal to the card's row.
   - Values come only through `ctx["series"]`, at the entry bar's index.
   - Staleness is as the card states.
   - NaN, ±inf, "no release yet" and a missing series all give no entry or a raise, never "filter passes".
   - The series is a level against a fixed threshold. It is not COT, so the vintage rules do not apply; the builder notes that CBOE does not revise.
10. **Currency-strength indices: clean.** None read.

## Files
- <repo>/strategies/idea_2006_europe_fix_usd_reversal.py
- <repo>/ideas/cards/IDEA-2006-europe-fix-usd-reversal.md
- <repo>/engine/series.py
- <repo>/engine/runner.py
- <repo>/engine/inputs.py
- <repo>/tools/series/build_vix.py
- <repo>/reviews/idea_2006_europe_fix_usd_reversal@db5507f1e1d2.md
- Probe scripts (synthetic bars and series only, outside the repo):
  - <scratchpad> (bar and series builders; the series generator was changed once, before probes b-d, to hover around 18 so both sides occur)
  - <scratchpad> (check 1, raises, param types)
  - <scratchpad> (check 3, reference from the card)
  - <scratchpad> (check 2: hand-made series, DST weeks, weekends, holidays, 100 h, NaN, boundaries, what is read)
  - <scratchpad> (check 4)
  - <scratchpad> and <scratchpad> (the two module versions, from `git show`)

VERDICT: PASS
