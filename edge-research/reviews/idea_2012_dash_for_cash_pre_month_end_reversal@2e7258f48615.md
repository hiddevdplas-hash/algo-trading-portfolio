VERDICT: PASS

Reviewed: <repo>/strategies/idea_2012_dash_for_cash_pre_month_end_reversal.py (as on main, HEAD f077fec) against <repo>/ideas/cards/IDEA-2012-dash-for-cash-pre-month-end-reversal.md (v1) and engine/STRATEGY-API.md. The working tree has no changes to either file.

## Per area
1. **Bar timing: clean.**
   - Entry is at bar `i_e = dc[je]`, the daily-close bar itself. Everything it uses comes from bars at or before `i_e`: C[je], C[jb], returns r[je-59..je], and atr[je], whose high/low come from `reduceat` segments ending at dc[j] (lines 174-183).
   - The ATR excludes tr[0]. No shift(-k), no centred windows, no `.iloc[-1]` on full arrays.
   - The exit flag (lines 196-200) is set at the first bar with close_ms >= T-1's daily-close time, and the engine closes at that bar's close. This matches the card.
   - The business-day calendar runs 40 days past the data (line 157). It is built only from fixed date rules, never from future bars, so T is known in advance as in reality.
   - `mod == close_min` relies on close_ms = open_ms + timeframe, which the API guarantees.
2. **Full-period statistics: clean.** σ uses the trailing 60 returns (ddof=1) and ATR is a trailing 20-day simple mean. Nothing is normalised over the whole sample.
3. **Higher timeframes: clean.** The daily bars are built from closed h1 bars that end exactly at the cash-close bar (16:00 NY / 16:00 London / 17:00 Frankfurt, local time and DST-aware via zoneinfo). Each segment runs from after the previous daily close up to and including this one. No bar is used before it closes.
4. **Calendar and news: clean.** The news calendar is never read. The exchange-holiday rules are computed from the date, as the card specifies.
5. **Data range: clean.** No file, network or Exports access; only `bars`/`ctx` are used. Entries are gated on `open_ms >= ctx["first_ms"]` (line 206).
6. **Card match: clean.**
   - Every rule on the card is in the code: symbols and close times, the NYSE/LSE/Xetra holiday rules (Christmas/New Year observance checked against the card for every weekday case), T, the settlement table (US 3 → 2 on 2017-09-05 → 1 on 2024-05-28, taken at T; UK/DE 2), E = T-(s+1), the 5-day R_sp, the 60-day σ, the thr test, the k × ATR(20) stop with no target, the exit at T-1's close and the 7-day backstop.
   - Defaults are thr=99 and k=1.5. The other constants (5, 60, 20, 7 days, the close times, the settlement dates) are all declared fixed on the card.
   - Minor note, not a fail: line 213 uses `thr < 50` as the "always" sentinel. This constant is not on the card, but for the declared grid {99, 0, -0.5} it behaves exactly as the card says. Optional fix: test `thr != 99`, or document 50 on the card.
   - Minor note, not a fail: on a business day with no 16:00 bar (NYSE early closes on 3 Jul, the day after Thanksgiving and 24 Dec), the next daily return and true range cover two days (lines 174-184). This follows the card's own definition, "bars after the previous daily close". It is not a leak and affects about 3 days a year on US500 only.
7. **Prop rules: clean, with one disclosed note.**
   - Every entry has a stop (sl_dist = k × ATR > 0, checked at line 209). There is one entry a month per symbol, held at most 7 days, so no stacking, grid or martingale.
   - Note, as the checklist asks: US500 entries on a Friday, or before an early CFD close, land at 16:00 NY, inside FTMO's 2-hour pre-close block. They are emitted and the engine drops them, about 1 month in 5 on US500. The card says so itself ("dropped by the engine, not filtered in the module"), and the API forbids coding blocks into modules. The gatekeeper should still read the dropped-signal count for US500 with that in mind; the drops are expected, not a fault.
8. **Tick volume: clean.** `bars["vol"]` is never read.

The symbol keys US500, UK100 and DE40 match the names in the research store.

No fix is required. The module's results count.