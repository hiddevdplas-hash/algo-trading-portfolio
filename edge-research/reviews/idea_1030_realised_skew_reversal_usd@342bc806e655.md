VERDICT: PASS

I reviewed `<repo>/strategies/idea_1030_realised_skew_reversal_usd.py` as committed on main, against `<repo>/ideas/cards/IDEA-1030-realised-skew-reversal-usd.md` (v1) and `engine/STRATEGY-API.md`. Nothing leaks and nothing differs from the card. Two notes follow at the end; neither needs a fix.

Per area:
1. **Bar timing:** clean.
   - The decision bar is the h1 bar whose close is 16:00 New York (local time via `engine.timeutil.local_ms`). Its weekday is the New York weekday of the close.
   - The returns use `r[i-w+1 : i+1]`, the 24-bar range uses `h/l[i-23 : i+1]`, and the percentile uses `skews[-250:]`, taken before the current value is appended (lines 92–93). Every value is known at bar i's close.
   - No `shift(-k)`, no centred windows, no `.iloc[-1]`, no forward fill. Orders are market orders that go live from the next tick.
2. **Full-period statistics:** clean. The percentile is trailing (the previous 250 decision bars with a value, current one excluded). D is a trailing mean over 20 decision bars with the current one included, as the card says.
3. **Higher timeframes:** clean. No resampling; the 24-bar range is built from closed h1 bars.
4. **Calendar and news:** clean. No calendar is read.
5. **Data range:** clean. Only the `bars` and `ctx` passed in are used: no file or path access, no dates. Entries are gated on `oms[i] >= first_ms` (line 96).
6. **Card match:** clean. All of these match the card:
   - Symbols USDJPY, AUDUSD and USDCAD only; h1; New York clock.
   - Decision at 16:00 New York. Friday's bar records its RSkew and range but makes no entry; entries only Monday to Thursday.
   - Returns across a market break are left out (`open_ms != previous close_ms`). At least 80% of 24×N returns are needed (`MIN_SHARE` 0.8, rounded up).
   - RSkew = √m·Σr³/(Σr²)^1.5.
   - Percentile over 250 earlier values, strictly below. Sell if P ≥ 1−q, buy if P ≤ q. No trade until 250 values exist.
   - Stop D = mean of the 20 latest 24-bar ranges, current one included. No target. Time exit 48 h after the fill (`hold_ms`).
   - Defaults N=10, q=0.10. The guard (N ≥ 1, 0 < q < 0.5) admits every grid point (N 5/10/20, q 0.05/0.10/0.20).
   - The constants 250, 20, 0.8, 48 h and 16:00 are all on the card as fixed values. There are no hidden constants and no extra filters.
7. **Prop rules:** clean.
   - Every entry has a stop (`sl_dist` = D > 0, and the code checks D is finite).
   - One side per bar. No grid, no martingale, no scaling in.
   - Entries at 16:00 New York are 22:00 Amsterdam (21:00 in the daylight-saving gap weeks), before the 22:45–00:15 block. Friday entries are excluded, so the module does not rely on the engine to drop entries before the weekend close. The FX daily break is shorter than 2 h, so the 2-h pre-close block does not apply.
   - Signals that come while a 48 h position is still open are dropped by the engine's one-position rule. That is the intended overlap the card plans for (about 30 trades a year per symbol), not a blocked-window entry.
8. **Tick volume:** clean. `bars["vol"]` is never read.

Notes (no fix needed):
- **Values counted for the percentile:** the "previous 250" are the previous 250 decision bars that have an RSkew value. Bars that fail the 80% coverage rule (or have Σr² = 0) are skipped. This matches the card's wording ("RSkew values") and is stated in the module docstring (line 12).
- **The 24-bar range on Mondays** reaches back into Friday's bars, because there are no weekend bars. That is consistent with the card's "24 h1 bars ending at a decision bar".