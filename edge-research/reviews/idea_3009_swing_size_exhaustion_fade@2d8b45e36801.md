VERDICT: PASS

# Look-ahead review: IDEA-3009 swing-size exhaustion fade

I found no look-ahead and nothing on the card that the code gets wrong. The zigzag only uses a swing once it is confirmed. The defaults match the card, and `bars["vol"]` is never used.

- **Module:** `<repo>/strategies/idea_3009_swing_size_exhaustion_fade.py`. Last changed in 2d8b45e and unchanged at HEAD 90d6df6. This is its first review.
- **Card:** `<repo>/ideas/cards/IDEA-3009-swing-size-exhaustion-fade.md` (v1). Since 2d8b45e it has changed once, in 5a10ae8: two rows were added, `source overlap` and `source overlap, why`. The rules, parameters and grid are the same as at 2d8b45e.
- **Interface:** `<repo>/engine/STRATEGY-API.md`.
- I reviewed the code only. I ran no backtests and read no results or data.

## Areas
1. **Bar timing:** clean.
   - **ATR (L24-31):** a trailing 14-bar mean of the true range over bars i-13 … i. The first bar uses h-l, since there is no previous close.
   - **Zigzag (L58-73):** a single forward loop. At bar i it uses only h[i], l[i], c[i], atr[i] and state built from earlier bars.
   - **Confirmation:** a swing counts as completed only on the bar where extreme - low(i) ≥ k·ATR(i) (the mirror for down swings). Only then is its size added to `hist`.
   - **No trade on the confirming bar:** `continue` (L66/L72) skips it.
   - **The reference** `hist[d][-40:]` (L76) holds only swings confirmed on bars up to i. The negative index is on a list built causally, not on the full array.
   - **The live swing:** its extreme is the running max/min up to and including bar i. S and turn use that extreme, `c[i]` and `atr[i]`, all known at bar i's close.
   - **A swing is never re-dated:** its start is fixed at the old extreme when the previous swing is confirmed.
   - **No other look-ahead:** there is no shift, no centred window, no `.iloc[-1]` on full arrays, and no forward fill.
   - **Before ATR exists:** while ATR is NaN (i < 13), `a > 0` is False, so nothing confirms and nothing trades.
2. **Full-period statistics:** clean. The only statistic is the q-quantile of the last 40 completed same-direction swings, a trailing window. Nothing is normalised or ranked over the whole sample.
3. **Higher timeframes:** clean. The module uses only the job's bars and does no resampling.
4. **Calendar and news:** clean. The module never reads the calendar.
5. **Data range:** clean.
   - The only import is numpy, and there is no file, network or path access.
   - It reads only `bars` (h, l, c, open_ms), `params` and `ctx["first_ms"]`.
   - Decisions are limited to `om[i] >= first_ms` (L74), and there are no hard-coded dates.
   - **Tick volume:** `bars["vol"]` is not used anywhere, so this is clean under DESIGN §5.
6. **Card match:** clean.
   - **Defaults (L35-37):** k = 2.5, q = 0.8, T = 1.5, the same as the card's table.
   - **Grid:** {2.0, 2.5, 3.0} × {0.7, 0.8, 0.9} × {1.0, 1.5, 2.0}, 27 points, matching the card's `grid size | 27` row. Every point works with the code: params are cast to float, and `np.quantile` accepts any q in [0, 1].
   - **Fixed constants:** all are in the card's Fixed list. ATR14 (`_ATR_N`), W = 40 (`_W`), minimum swing 2 ATR (`_MIN_SWING`), turn 0.5 ATR (`_TURN`), stop buffer 0.25 ATR (`_BUF`), time exit 8 h (`_HOLD_MS`).
   - **Zigzag start:** the first bar starts an up swing with start = its low and extreme = its high, as on the card. A completed swing is sized in the ATR of its confirmation bar, and the live swing in the ATR of the decision bar, as on the card.
   - **Quantile:** `np.quantile` defaults to linear interpolation, as the card says. There is no trade until 40 same-direction swings exist.
   - **Short entry:** S ≥ max(Q, 2), (extreme - close)/ATR ≥ 0.5, the swing is not confirmed on this bar, and at most one trade per swing (`traded`, reset at each confirmation). Market at the close. Long entry is the exact mirror. The side is -d, so an up swing gives a sell.
   - **Stop and target (L80, L84):** the stop is extreme + d·0.25·ATR - close, measured from the close, as the card says. The target is T × stop. `hold_ms` is 8 h, which the API applies from the fill, as the card says.
   - Nothing on the card is missing from the code, and the code has no rule the card lacks.
7. **Prop rules:** clean.
   - **Stops are always positive:** for a short, ext ≥ h[i] ≥ c[i]. With turn ≥ 0.5, sl_dist ≥ 0.75·ATR. The `stop > 0` guard (L81) is therefore always met, and `tp_dist = T·stop > 0`.
   - **No pyramiding:** there is one market intent per swing, and no grid or martingale.
   - **Engine rules left to the engine:** the class flat, entry blocks and news modes are not coded in the module, which follows the API.

## Notes (not leaks, no fix required for a PASS)
- **L74-86, entries in blocked windows:** intents are placed at any hour. Some h1 signals will close inside the engine's entry blocks and be dropped and counted, which inflates the dropped-signal count.
  - The blocked windows are 22:45 → 00:15 Amsterdam and the 2 h before a break of 2 h or more. For US500 that includes its daily session break; for all symbols, the Friday close.
  - Signals at 21:00-22:00 Amsterdam enter, but the class-A flat cuts their 8-h hold short.
  - The card does not restrict entry hours, and the API forbids coding class rules, so this is not a mismatch. It is the same situation as in the 3004 review.
- **Intents while a position is open:** with an 8-h hold, a swing in the other direction can confirm and signal while the previous trade is still open. The engine drops that intent under its one-position rule and counts it. Expect some dropped signals from this as well.
- **Same-bar ordering (L61-63, L69-71):** a single bar can both set a new extreme (h[i]) and confirm the reversal (l[i]). Which came first inside the bar is unknown. Everything is known at the bar's close, so this is not a leak, and the card's rule is written the same way. It only blurs the size of the completed swing slightly.
- **Path dependence on history length:** the zigzag state and `hist` depend on where the bars array begins. Walk-forward windows with different amounts of warm-up history can produce slightly different early signals until the paths join, typically within a few swings. This is not a leak.
- **No timeframe guard:** the module does not check that `ctx["timeframe"] == "h1"`. Jobs must declare `"timeframe": "h1"` because the card's trade estimate and the 8-h hold assume h1.
- **Distances from the fill:** stop and target are distances measured at the bar's close, and the engine applies them from the actual fill. So the stop sits about 0.25 ATR beyond the extreme, shifted by the close-to-fill gap (and by the spread for longs), not exactly there. This matches the card's "distance from the close" and the API.