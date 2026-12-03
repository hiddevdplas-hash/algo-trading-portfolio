**PASS**

Module `strategies/idea_0003_fx_asset_manager_flow.py` at `f2b29c1` (identical to the working tree), card `ideas/cards/IDEA-0003-fx-asset-manager-flow.md` v1 at the same commit. No look-ahead, no repaint, no rule missing from the card. Not an anchored average (8a does not apply): the only averages are a 104-report trailing SD and a Wilder ATR of completed days.

Judged by reading the code and by a synthetic test: random-walk h1 bars 2014-01 → 2024-12 and a synthetic weekly TFF series released through `engine.series.cot_release_ms` and aligned with `engine.series.align`. No market data, store or run output was read. Script: `<scratchpad>`.

## Findings (none is a fail; all are notes for the gatekeeper)

1. **`idea_0003_fx_asset_manager_flow.py:113-122`: a report that never reaches a bar is silently left out of the sequence.**
   - Two ways this happens: a bar hole that spans two releases, or a NaN in one of the three values.
   - The next four D4 values then span 5 weeks, and the 104-window shifts by one. The 4–10-day gap rule skips only the first week after.
   - This is causal (no future data) and matches the card's wording ("four reports earlier", "recorded through bars").
   - Synthetic: a 9.5-day bar hole lost 1 report and 2 of 179 entries; one NaN report lost 1 entry.
   - Whether the real h1 bars have a hole spanning two releases only real bars can settle; I did not check. Releases are at least about 1 day apart (2017-06-01 → 06-02, 2019-10-24 → 10-25).
   - Smallest fix if wanted: none in the module; a card line stating it.

2. **`:118`: open interest ≤ 0 gives A = NaN, which blocks entries for a long stretch.**
   - The NaN sits in the D4 history until it leaves the 104-window. Synthetic: one such report gave a 777-day gap between entries.
   - NaN leads to no entry, never to a trade, so this is not a leak. The card doesn't state it. Real open interest is never 0, so it should never fire.

3. **`:125` with `:113`: the first possible entry depends on where the bar history starts.**
   - 109 reports must be recorded through bars. Synthetic first entries: history from 2013-01 → 2015-02-23; from 2014-01 → 2016-01-25; from 2015-03 → 2017-03-27.
   - Side and timing agreed on every common entry (179/179, 164/164, 150/150), so only availability changes, never a value.
   - The card states this ("first possible entry 2016-02-01", history from 2014-01-07).
   - Any job handed a shorter warm-up would lose its early trades without an error.
   - The Wilder ATR (`:53-70`) is also seeded at the history start; the effect is negligible after two years.

4. **A14 §2.3(b): the signal is a 4-report change against a threshold, not a level or percentile.**
   - The card says so and argues it (z-scored on 104 reports; the G2 ±1% COT stress applies). "Prefers" is not a ban, so this is not a fail.
   - With abs(z) ≥ k the ±1% stress will flip marginal weeks.

5. **`:101-103`: exit flags are set on every Friday 11:00 New York bar, including bars before `first_ms`.** Harmless and as the card states.

6. **Revised weeks are handled conservatively.**
   - `engine/series.py` releases a revised week at its revision date. The module then sees that report late and skips the following Monday on the gap rule (synthetic: 2017-04-10, 2017-06-05, 2019-04-08, 2019-10-28 skipped).
   - In real time the unrevised report was public on the normal Friday, so the backtest trades fewer weeks than live would. No leak.

## Clean, per area

- **1 Bar timing: clean.**
  - Truncation at 28 cut points (including on and just after entry bars) gave identical `side`, `sl_dist` and exit flags.
  - Multiplying all prices after an entry bar and changing every series value released at or after it left everything up to that bar unchanged.
  - No negative shift, no `iloc[-1]`, no centred window.
- **2 Full-period statistics: clean.**
  - The SD uses `d4[-1-WINDOW:-1]`: exactly the 104 previous values, current excluded, population SD. z = D4 ÷ SD with no mean removed, as on the card.
  - An independent reference implementation matched every entry and stop at k = 0.5, 0.75 and 1.0 (251, 179 and 130 entries).
- **3 Higher timeframe (daily ATR): clean.**
  - `dailybars.aligned` gives the last completed New York day. At Monday 08:00 London that is the day ending Friday 17:00 New York; the day in progress is never used.
  - Wilder ATR(14) × 2.0 matched an independent rebuild to 1e-12.
- **4 Calendar and news: clean.** No calendar read.
- **5 Data range: clean.** No file, network or loader access. Imports are only `engine.dailybars` and `engine.timeutil`.
- **6 Card match: clean.**
  - On the card and in the code: k 0.75 with grid 0.5 / 0.75 / 1.0, M 2.0, ATR 14, window 104, lag 4, age ≤ 4 days, gap 4–10 days, the five contract codes, market order, no target, no hold time.
  - Extras in the code are guards only: `k >= 0`, symbol and h1 checks, D4 = 0 → no trade.
- **7 Prop rules: clean.**
  - Every intent has a finite stop > 0. At most one entry per symbol per week, no grid.
  - Every entry closes at Monday 09:00 Amsterdam (07:00 or 08:00 UTC, London clock followed). None falls in the 22:45 → 00:15 Amsterdam block or the 2 h pre-weekend block, so nothing relies on the engine to drop it.
  - Exits fall at Friday 11:00 New York on all 573 synthetic Fridays: 17:00 Amsterdam normally, 16:00 in the US-only DST weeks (checked March and November 2021). That is before the class-B flat.
- **8 Tick volume: clean.** The module never reads `bars["vol"]`. `dailybars.daily` sums it if present, but the module doesn't use `d_vol`.
- **8a Anchored averages: not applicable.**
- **9 Outside series: clean.**
  - **Declared list:** only `ctx["series"]` is read, three names fixed by the symbol's code. TFF, Asset_Mgr long / short and Open_Interest_All, futures-only, current vintage are all stated on the card. No context symbols.
  - **Release times:** age and gap come from `release_ms` only; no as-of date is used. `align` shows a value only when released strictly before the bar's close.
  - **Three series together:** a report is recorded only when all three share one `release_ms` and are finite. The entry needs the in-force release to equal the last recorded one, so a partly-NaN report gives no trade.
  - **Monday-delayed releases:** skipped as old (synthetic: 2017-11-13, 2017-11-27, 2023-11-13, 2023-11-27, age about 9.5 days). The week after trades, with a gap of exactly 4.0 days.
  - **Catch-up weeks:** the 2019 shutdown and the 2023 ION weeks are all skipped on age or gap.
  - **2023-03-06:** eligible (age 2.48 days, gap 7.0 days, report as of 2023-02-07), as the card says.
  - **Age at entries:** 2.48–2.52 days across all 179 synthetic entries; the in-force report was always a Friday 15:30 New York release.
  - **Sign:** USDJPY and USDCAD gave exactly the negated sides of EURUSD, GBPUSD and AUDUSD, with identical stops.
- **10 Currency indices: not applicable.**
