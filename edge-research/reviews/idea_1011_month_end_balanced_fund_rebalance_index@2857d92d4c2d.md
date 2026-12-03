VERDICT: PASS

# Look-ahead re-review: IDEA-1011 month-end balanced-fund rebalance (US500, DE40, UK100)

- **Module:** `<repo>/strategies/idea_1011_month_end_balanced_fund_rebalance_index.py`. Last changed in 2857d92 and unchanged at HEAD 90d6df6. The lane fixed the finding on the card only, so this is the same code the earlier FAIL review read.
- **Card:** `<repo>/ideas/cards/IDEA-1011-month-end-balanced-fund-rebalance-index.md`. It is now v2 (fd5bbf3, 2026-11-14), status inbox.
- **Prior report:** `<repo>/reviews/idea_1011_month_end_balanced_fund_rebalance_index@2857d92d4c2d.md` (FAIL, F1). The fix is recorded in the 1011 row of `gatekeeper/REVIEW-FIXES.md`.
- **Interface:** `engine/STRATEGY-API.md`. Blocks are applied as in `engine/rules.py` (`preclose_blocks`: [close - 2 h, close) before every break of 2 h or more, daily breaks included).
- **Scope:** code only. I ran nothing, read no results and read no data.

## Prior blocking finding F1: resolved
The FAIL was that Friday and pre-holiday 15:00 New York signals land in the engine's 2-h pre-close block, while v1 claimed Friday entries were possible. Card v2 fixes this as the earlier review suggested:
- **Rules:** card lines 68-71 now say these signals are dropped and counted. They are reported, not worked around, and the module does not code the block, which is correct under STRATEGY-API.
- **Prop fit:** lines 88-90 drop the wrong v1 sentence.
- **Trade estimate:** lowered to 10-13 a year, about 115 over 10 years.

No rule, parameter or grid changed, so the unchanged module still matches the card. No ledger rows existed for IDEA-1011 at the earlier review, so nothing is voided.

## Areas
1. **Bar timing:** clean.
   - The decision at the 15:00 New York bar uses `c[i]` (that bar's close) plus daily closes from 16:00 bars that have already closed.
   - `closes` is appended only when the loop reaches a 16:00 bar, so today's close is excluded, as the card says.
   - There is no `shift(-k)`, no centred window and no forward index. `closes[-(SIG_N + 1):]` is the tail of a list that holds past closes only.
   - The exit flag is on T's 16:00 bar, known at that bar's close.
2. **Full-period statistics:** clean. σ is the std of the last 60 daily log returns, trailing. C0 and m use closes up to the previous day only.
3. **Higher timeframes:** clean. The "daily close" is the h1 bar ending 16:00 New York, used only after it has closed. There is no resampling.
4. **Calendar and news:** clean. No news calendar is read. T (last Mon-Fri of the month) is pure stdlib date arithmetic on the bar's own New York date. `engine.timeutil.local_ms` is clock conversion only.
5. **Data range:** clean. There is no file, network or path access, nothing touches `~/cAlgo/Exports`, and the module reads only `bars`, `params` and `ctx`. Entries are gated on `oms[i] >= ctx["first_ms"]` (line 86).
6. **Card match:** clean.
   - Module `DEFAULTS = {"k": 1.0, "D": 3}` (line 17) equals the card defaults (k 1.0, D 3).
   - The card's grid {0.5, 1.0, 1.5} x {2, 3, 4} gives the stated grid size of 9, and every point works with the code. `1 <= _weekdays_between(d, T) <= D` is the card's "T − D … T − 1".
   - All fixed constants are named on the card: 15:00 entry, 16:00 daily close and exit, 60 returns, stop of 2.0 σ x price, no target, backstop time exit at T 16:00.
   - Symbols are enforced (line 61).
   - Nothing on the card is missing from the code, and the code has no rule the card lacks.
7. **Prop rules:** clean, with one item to confirm (N1 below).
   - Every intent has `sl_dist = 2.0 * σ * c[i] > 0`.
   - There is one position per symbol: re-sent signals are dropped while a position is open, as the card says.
   - There is no grid, martingale or pyramiding.
   - Friday and pre-holiday signals sent into the pre-close block are now declared on the card (F1 resolved).
8. **`bars["vol"]`:** not used. The module reads only `c`, `open_ms` and `close_ms`.

## Notes (not blocking)
- **N1. DE40 daily break: confirm before the screen. This is the old N5, still open and not stated on the card.**
  - LOG.md (A8 rerun note) says "part of DE40" has a regular daily break of 2 h or more.
  - `preclose_blocks` blocks entries before daily breaks too.
  - DE40 never closes later than about 23:00 Amsterdam (17:00 New York) outside the DST-gap weeks. So wherever DE40 has such a break, the window [close − 2 h, close) contains 21:00 Amsterdam, which is the 15:00 New York entry. In those stretches, every DE40 entry would be dropped and counted, not only Fridays.
  - I could not check this without reading data. The engine owner can confirm from `rules.market_breaks`.
  - If confirmed, the smallest fix is one card line before the first run: "DE40 entries in stretches where its daily break is ≥ 2 h fall in the pre-close block and are dropped and counted." Also lower the estimate to match.
  - UK100 is not on the LOG's list of symbols with a long daily break. US500's daily break is 1 h.
- **N2. C0 fallback (line 96).** `j0` is the last daily close in any earlier month, not strictly the previous one. After a whole month with no 16:00 bar, C0 would come from two months back. This is rare and not a leak.
- **N3. σ uses `ddof=1` (line 102).** The card says only "standard deviation". This is immaterial at 60 returns.
- **N4. Timeframe not checked.** `ctx["timeframe"]` is never checked. The job must declare h1. Optional fix: `if ctx["timeframe"] != "h1": raise ValueError(...)`.
- **N5. Docstring (line 2) still says "v1".** This is cosmetic: v2 changed no rule.
- **N6. Backstop on a holiday T** (for example Memorial Day 2021 for US500, or Good Friday). There is no 16:00 bar, so the class B flat before the holiday break closes the position first. `hold_ms` is measured from the bar close rather than the fill, which is harmless.