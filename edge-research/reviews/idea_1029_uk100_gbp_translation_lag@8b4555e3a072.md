VERDICT: PASS

Module: <repo>/strategies/idea_1029_uk100_gbp_translation_lag.py (committed in 8b4555e)
Card: <repo>/ideas/cards/IDEA-1029-uk100-gbp-translation-lag.md (v1, committed in 342bc80)
Reviewed by reading the code only, against engine/STRATEGY-API.md and engine/timeutil.py; no market data read, no backtest run.

## Findings (none failing)

1. **Staleness rule is not given as a number on the card (line 66 of the module, card line 49).** The card says the values must be "present and not stale at those bars". The module reads that as age 0: the context bar's `close_ms` must equal the UK100 bar's `close_ms`. This is the strictest reading and cannot leak, so it is not a fail. Smallest fix, before the first run: add "not stale = the context bar closed at the same time as the UK100 bar (age_ms = 0)" to the card's rule.

2. **R20 warm-up is implied, not stated (line 112).** The module also needs 20 earlier session ranges before it trades. The card states "no trade until 20 exist" only for A. A stop cannot be set without R20, so this is harmless; one clause on the card would close it.

3. **"Previous 20 weekdays" means the previous 20 weekdays that have data (lines 84-86, 109-111).** For R20, weekdays with no UK100 bar inside 08:00-16:30 (holidays) are skipped, and shortened sessions count with their shortened range. For A, days without a G are skipped, as the card says. Through the FX quarantine (May-Jul 2015) no G exists, so in August 2015 A is built from roughly April 2015 days. This follows the card's wording; it matters for the fx2015 stress run.

4. **Guards that are not on the card but cannot create a trade:** `cc > 0` (line 66), `A > 0` (line 117), `R20 > 0` and finite (line 120), and the symbol, timeframe and parameter-range checks (lines 48-53). All of them only suppress entries or raise an error.

5. **Time exit runs from the fill (line 124).** `hold_ms = X − 11:00` starts at the first tick at or after 11:00, so the exit lands at X plus the fill delay (seconds on UK100). This matches the card's "hold = X − 11:00".

## Per area

1. **Bar timing:** clean. The entry is set on the bar closing 11:00 London (line 122) from context closes at the 08:00 and 11:00 bars (line 103). `prevA` is taken before today's |G| is appended (lines 109-110). A day's session range is appended only when the day changes (lines 90-91), so R20 never includes the current day. No `shift(-k)`, negative look-forward index or centred window.
2. **Full-period statistics:** clean. A and R20 are trailing 20-value means over earlier days only.
3. **Higher timeframes:** clean. No resampling; the day statistics come from closed m30 bars of earlier days. London time comes from `engine.timeutil.local_ms`, and the weekday formula on line 74 is correct (0 = Monday).
4. **Calendar and news:** clean. No calendar read.
5. **Data range:** clean. No file, network or path access; only `bars` and `ctx`.
6. **Card match:** clean apart from findings 1-3.
   - Defaults k = 2.0 and X = 16:30, and the 3 × 3 grid of 9, match the card.
   - Fixed values match: 08:00 and 11:00 window, 20-day lookback, stop 0.5 × R20, session 08:00-16:30.
   - G = (g_E − g_U) / 2, the sign-agreement rule, |G| ≥ k × A, buy on G > 0 and sell on G < 0 all match.
   - No target; at most one trade a day, since only one bar a day closes at 11:00.
7. **Prop rules:** clean. Every intent carries `sl_dist`; one market order a day; no grid or martingale. The 11:00 London entry is outside the nightly and pre-close blocks, so it does not rely on the engine to drop entries.
8. **Tick volume:** clean. `bars["vol"]` is never read.
9. **Context symbols:** clean.
   - Only EURGBP and GBPUSD are read, by name from a fixed tuple (lines 24, 63-67), matching the card's row.
   - Neither is traded, used as a price, stop or target, or made a parameter.
   - Values come from the aligned arrays at indices `a_idx` and `b`, both ≤ i; nothing is rebuilt.
   - NaN or stale values make `all(np.isfinite(eg))` false, which skips the day with no entry and no |G| added (lines 104-105). No forward-fill, `nan_to_num` or comparison that turns NaN into a side.
   - All four values share the UK100 bar's close time.
   - No outside series.
10. **Currency-strength indices:** not used; `ctx["fx_index"]` is never read.