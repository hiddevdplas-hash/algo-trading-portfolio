VERDICT: PASS

# Look-ahead review: IDEA-1006 (NY-cut strike pin, EURUSD / USDJPY)

- Module: `strategies/idea_1006_ny_cut_strike_pin_fx.py` (last changed in 13a61f1, an ancestor of HEAD 73bd17c; 6de3acc is also an ancestor)
- Card: `ideas/cards/IDEA-1006-ny-cut-strike-pin-fx.md` (v1, same commit)
- Interface: `engine/STRATEGY-API.md`, `DESIGN.md` §4.1
- Method: I read the code. I also ran one synthetic causality check: made-up random-walk m15 bars over 30 days, including the 2020-03-08 US DST change, with no real data and no backtest. Changing every bar after index k left all outputs at indices <= k unchanged. Signals fell only on Mon-Fri bars closing at 09:00 New York, on both sides of the DST change.

## Findings

No blocking findings.

Note (not blocking), line 63: `np.round` rounds a half to the nearest even integer. When close/step lands exactly on .5 (a close exactly halfway between two levels, for example 1.10250 at G = 50), the direction depends on that tie rule and on floating-point error in `c[i] / step`. The card writes `round(close / G)` and gives no tie rule. This is deterministic and has no look-ahead. It affects only rare exact-midpoint closes at 5 digits, so it is not a rule change of substance. If the engine owner or the lane wants it explicit, the smallest fix is to skip ties (`if abs(abs(d) - step/2) < tick/2: continue`) or to state the tie rule on the card. Neither is needed for a PASS.

## Per area
1. **Bar timing:** clean. The signal uses `c[i]` and `atr[i]` of the bar closing at 09:00 NY (`lmin` comes from `close_ms`). It is a market order (otype 0) that goes live at the first tick after that close. There is no shift(-k), negative indexing, `.iloc[-1]` or forward fill. `pc = np.r_[c[0], c[:-1]]` is a lag, not a lead.
2. **Full-period statistics:** clean. Wilder ATR(14) is recursive and causal. It is seeded from the first 14 TRs of the passed history, which sits in the warm-up before `first_ms`.
3. **Higher timeframes:** clean. Only m15 bars are used, with no resampling.
4. **Calendar and news:** clean. The news calendar is never read. The `engine.timeutil.local_ms` import (zoneinfo) only converts the clock.
5. **Data range:** clean. There is no file, network or loader access, no `~/cAlgo/Exports` path and no hard-coded dates. Decisions are only on bars with `open_ms >= first_ms`.
6. **Card match:** clean.
   - Symbols: EURUSD and USDJPY, with the card's pips (1e-4 / 1e-2). Other symbols raise an error.
   - Signal: the bar closing at 09:00 NY, Mon-Fri. The weekday is `(lday + 3) % 7`, where 0 is Monday, and is correct. There is no holiday filter, as the card says.
   - Levels: L = step × round(close / step) and d = L − close.
   - Filter: 0.5·A <= |d| <= dmax·A.
   - Orders: side toward L, stop s·A, target |d|, time exit 75 min after the fill.
   - Defaults: G 50, dmax 2.0, s 1.5, as on the card.
   - Hidden constants: none. DMIN 0.5, ENTRY 09:00, HOLD 75 min and ATR 14 Wilder are the card's fixed values. The grids are not in the module, which is correct: they go in the job.
   - "One trade per symbol per day": met, because exactly one bar per NY day closes at 09:00.
7. **Prop rules:** clean.
   - Every intent has a finite `sl_dist`, because ATR is checked for being finite before the order.
   - There is one intent per day per symbol, with no grid, no martingale and no pyramiding.
   - 09:00 NY (15:00 / 14:00 Amsterdam) is outside the nightly 22:45-00:15 Amsterdam block and the pre-close blocks, so no systematic entries are left for the engine to drop.
   - News blocks at 09:00 NY events and 10:00 NY releases inside the hold depend on the news mode and are the engine's job, as the card says.
   - Gatekeeper check carried over from the card: at the s = 1.0 grid point, compare the stop distance with the firms' minimum stop distances.
