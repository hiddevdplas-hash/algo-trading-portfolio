VERDICT: PASS

# Look-ahead review: IDEA-1014 oil CTA breakout flow (re-review after the hold fix)

The fix is right. Brent now decides on the h1 bar that closes at 14:00 New York, outside the pre-close entry block, and WTI stays at 15:00. The module and the card agree. I found no leaks and nothing that differs from the card.

- **Module:** `<repo>/strategies/idea_1014_oil_cta_breakout_flow.py`, reviewed at fd5bbf3. It is unchanged at HEAD 90d6df6.
- **Card:** `<repo>/ideas/cards/IDEA-1014-oil-cta-breakout-flow.md`, v2 at fd5bbf3. After fd5bbf3, only the header rows changed (seen family, data-mined, source overlap and grid size 27, per A11.3). No rule, default or grid changed.
- **Prior review:** `<repo>/reviews/idea_1014_oil_cta_breakout_flow@7629dcf6c02f.md`. That PASS had one open item, O1: Brent entries fell inside the pre-close block. Fix row: `gatekeeper/REVIEW-FIXES.md:54`.
- **Interface:** `engine/STRATEGY-API.md` (`close_ms = open_ms + timeframe`) and `engine/rules.py:134` (`preclose_blocks`: [close − 2 h, close) before every break of 2 h or more).
- I reviewed the code only. I ran no backtests, read no results and read no data.

## What changed since 7629dcf
- **Module:** the only logic change is at l.20 and l.44. `CLOCK` is now a dict per symbol, `{"XTIUSD": 900, "XBRUSD": 840}` in New York minutes, and the bar pick uses `CLOCK[ctx["symbol"]]`. The docstring also changed and says v2.
- **Card:** the Clock, the Entry and the fixed-values paragraph now give WTI 15:00 and Brent 14:00 New York. There is a dated v2 note and a card-version row. No parameter or grid changed.

## Areas
1. **Bar timing:** clean.
   - The decision bar is the h1 bar whose `close_ms` is 14:00 New York (Brent) or 15:00 New York (WTI). Its close `c[i]` is known at that time, and the order goes live from the next tick.
   - The channels `P[j-N:j]` and `P[j-1-N:j-1]` (l.53-54) and the volatility window `P[j-20:j] / P[j-21:j-1]` (l.59) all end at or before `P_d`. The volatility window leaves today out, as the card says.
   - There is no `shift(-k)`, centred window, `.iloc[-1]` or forward fill.
2. **Full-period statistics:** clean. Every statistic is a trailing window over the daily `P` series.
3. **Higher timeframes:** clean.
   - The daily series picks one closed h1 bar per New York day, with no resampling.
   - With `close_ms = open_ms + 1 h`, `mnt == 840` selects the bar from 13:00 to 14:00 New York.
   - `local_ms` handles DST. The weekday formula `(day + 3) % 7` is correct (epoch day 0 was a Thursday).
4. **Calendar and news:** clean. The module reads no calendar.
5. **Data range:** clean.
   - The module reads only `bars`, `params` and `ctx`. It opens no file, network or path, and has no hard-coded dates.
   - It skips bars with `oms[i] < ctx["first_ms"]` (l.51).
   - **`bars["vol"]` is not used anywhere.** Only `c`, `open_ms` and `close_ms` are read (l.35-37).
6. **Card match:** clean.
   - **Defaults:** `DEFAULTS = {"N": 20, "H": 2, "s": 1.5}` (l.15) matches the card's defaults table (N 20, H 2, s 1.5).
   - **Grid:** the card's grid {20,40,60} × {1,2,3} × {1.0,1.5,2.0}, 27 points, matches its grid-size row of 27. Every value works with the code, and the grid belongs in the job, not the module.
   - **Fixed values:** the clocks, now per symbol, match the card's v2 clocks and the fixed-values paragraph. `VOL_DAYS` 20 and no target are on the card.
   - **Rules:** the fresh-break rule and its mirror, Monday–Thursday entries only, one bar a day, `hold_ms = H × 24 h` and the market order all match the card. The Friday flat is left to the engine.
   - **Warm-up:** `j >= max(N+1, 21)` matches "no trade until N + 1 and 20 days exist".
   - **v2 clock arithmetic:** with Brent's daily close at 16:58–16:59 New York, the block starts at 14:58–14:59. An intent that goes live at 14:00 is therefore outside it, while a 15:00 one would be inside, as the card says. The card's Amsterdam and London conversions (20:00 / 19:00 and 19:00 / 18:00) are correct for normal weeks and the DST-gap weeks.
7. **Prop rules:** clean.
   - Every intent has `sl_dist = s × D × P > 0`, guarded by `D <= 0` (l.61).
   - There is one market order per signal, with no grid, martingale or pyramiding. Overlaps from multi-day holds are left to the engine's one-position rule.
   - **Entries the engine will drop (no fix needed, but they will show in the dropped-signal count):**
     - Brent entries in the parts of two winters where Brent closed at 15:59 New York, which puts the block from 13:59.
     - WTI or Brent Monday–Thursday entries before a holiday early close.
   - Both are stated on the card (v2 note) or were noted in the prior review. They are now a small share, not about 94% of Brent days.

## Notes (not leaks, no fix required)
- **N1 (carried over), l.64, stop base:** the stop is `s × D × P[j]`, using the clock bar's close, while the card says "× entry price from the fill". The distance has to be fixed at decision time, so the bar's close is the only usable stand-in. The gap is under 1% of the stop. Optionally, reword the card.
- **N2 (carried over), l.61:** the `D <= 0` guard is not on the card. It cannot fire on real oil prices and is harmless.
- **No timeframe guard:** the module does not check `ctx["timeframe"] == "h1"`, so the job must declare `"timeframe": "h1"`.