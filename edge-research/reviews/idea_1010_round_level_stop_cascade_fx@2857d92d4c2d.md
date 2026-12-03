VERDICT: FAIL

# Look-ahead review: IDEA-1010 round-level stop cascade (FX)

- Module: `strategies/idea_1010_round_level_stop_cascade_fx.py` (last changed in 2857d92; HEAD 73bd17c, which contains 6de3acc)
- Card: `ideas/cards/IDEA-1010-round-level-stop-cascade-fx.md` (v1)
- Interface: `engine/STRATEGY-API.md`, `DESIGN.md` §4.1
- Only the code was reviewed. No runs, no results.

## Finding 1 (FAIL): the "untouched" test misreads an exact touch at some round levels (card rule not implemented)

**File:line:** `strategies/idea_1010_round_level_stop_cascade_fx.py:49, 78-86`

The card says a level is touched if a bar "traded at or beyond it" (high >= U, low <= D). The module builds levels as
`step * np.ceil(c / step)`, where `step = 50 * 1e-4`, in floating point. The loader returns prices as `int / 10**digits`
(`engine/store.py:356`), so a bar high that sits exactly on the level is the correctly rounded float of the decimal. For many
levels, `step * k` comes out one ulp **above** that float:

| k | `step * k` (module's U) | loader price for the same decimal |
|---|---|---|
| 226 | 1.1300000000000001 | 1.13 |
| 228 | 1.1400000000000001 | 1.14 |
| 230 | 1.1500000000000001 | 1.15 |
| 201 | 1.0050000000000001 | 1.005 |

I checked the levels in each pair's range. In 25 of 180 EURUSD levels and 19 of 150 GBPUSD levels, `step * k` is above the stored price. USDJPY (step 0.5) has none. For those levels, a day whose high so far is **exactly** the level gives `day_hi < up == True`. The module then treats the level as untouched and places a buy stop at U + b, which breaks the card's rule. The same error affects a close that is exactly on such a level: `ceil` returns k, `up` stays one ulp above the close, `du` is about 1e-16, and if the close is the day's high the module places a buy at a level that price already reached. The D side never errs in this direction for these pairs (0 cases), because the bias always runs upward.

This is not a future-data leak. It is a deterministic gap between the card and the code, and it sits where the idea says the effect lives. Per the card (Osler), take-profit orders cluster **at** round levels, so highs that stop exactly on the level should be more common than chance. Affected levels include major EURUSD figures (1.13, 1.14, 1.15).

**Smallest fix:** round each level to the price grid before any comparison, for example after lines 78-79:
```python
dg = ctx["digits"]
up = np.round(step * np.ceil(c[i] / step), dg)
dn = np.round(step * np.floor(c[i] / step), dg)
```
Keep the existing `up <= c[i]` / `dn >= c[i]` steps, but round again after adding or subtracting `step`. Integer arithmetic in points works too. Over k = 1..999, `np.round(step * k, digits)` matches the loader's `int / 10**digits` exactly for both pip sizes (0 mismatches). The entry price `up + b * pip` carries the same one-ulp error, but that is harmless because the engine fills a stop at the first tick that crosses it.

## Areas

1. **Bar timing:** clean. Every input at bar i (c[i], h[i], l[i], ATR[i], the day's running high and low including bar i) is known at bar i's close. The order is a resting stop that goes live from the next tick. There are no shifts, no negative indexing, and no `.iloc[-1]`.
2. **Full-period statistics:** clean. ATR(14) is a causal Wilder recursion seeded with the mean of the first 14 true ranges (`_atr`, lines 30-40). The day high and low are running values, reset at the first bar whose London open-day changes.
3. **Higher timeframes:** clean. Only the m15 bars passed in are used. London clock conversion uses `engine.timeutil.local_ms` (stdlib zoneinfo, clock only). The weekday formula `(day + 3) % 7` gives Monday = 0 (1970-01-01 was a Thursday), so `>= 5` correctly skips Saturday and Sunday. Bars that cross London midnight are skipped and fall outside the window anyway.
4. **Calendar and news:** clean. The module never reads the news calendar. News blocks are left to the engine.
5. **Data range:** clean. There is no file, network or path access, and no hard-coded dates. Decisions are gated on `open_ms >= ctx["first_ms"]`.
6. **Card match:** one finding (Finding 1). Everything else matches the card:
   - symbols and pip sizes;
   - 50-pip levels;
   - the window, closes 08:00-16:00 London inclusive;
   - Monday-Friday;
   - ATR(14) Wilder on m15;
   - approach distance 1 x ATR (`NEAR`, fixed on the card);
   - nearer level wins, a tie places nothing;
   - buy stop at U + b, sell stop at D - b;
   - expiry left at the engine default (next bar's close);
   - stop s x A, target tp x stop, time exit 2 h;
   - defaults b = 2, s = 1.5, tp = 1.5.

   The grid is not coded into the module, which is correct. There are no extra parameters or hidden tuned constants: `STEP_PIPS`, `NEAR`, `FIRST`/`LAST` and `HOLD` are all fixed values stated on the card.

   Minor point, not a failure: the module does not check `ctx["timeframe"] == "m15"`. A job queued on another timeframe would run with a different ATR without warning. Optional fix: raise if the timeframe is not m15.

   Note, consistent with the card: "touched" is judged on bid highs and lows, because the bars are bid. The buy stop itself fills on ask.
7. **Prop rules:** clean. Every order has `sl_dist`. Each bar gives at most one intent and one side. There is no grid, pyramiding or martingale. Entries (09:00-17:15 Amsterdam including order life) never fall in the 22:45-00:15 Amsterdam block. Class A flat times and news modes are left to the engine.

## Consequence
None of this module's results count until a fixed version passes review. Any results produced before the fix stay void.
