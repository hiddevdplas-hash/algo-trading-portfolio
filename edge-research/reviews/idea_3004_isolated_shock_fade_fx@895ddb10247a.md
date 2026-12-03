VERDICT: PASS

# Look-ahead review: IDEA-3004 isolated-shock fade FX

- Module: `<repo>/strategies/idea_3004_isolated_shock_fade_fx.py`. Last changed in 895ddb1 and unchanged at HEAD 22c1a3f.
- Card: `<repo>/ideas/cards/IDEA-3004-isolated-shock-fade-fx.md` (v1). After 895ddb1 the card changed only in its flag rows (d164dba, 5a10ae8): the seen family, data-mined, source overlap and grid size rows. The rules, parameters and grid are the same as at 895ddb1.
- Interface: `<repo>/engine/STRATEGY-API.md`. I also checked the entry blocks in `engine/rules.py`.
- I reviewed the code only. No backtests were run, no results were read and no data was read.

## Areas
1. **Bar timing:** clean.
   - The loop runs strictly forward (L44-64). At bar i it uses only `c[i]` and state built from bars up to i-1: the filter estimate `e`, the error mean `m` and the variance `s2`.
   - `m` and `s2` are updated with bar i's error only after bar i's decision (L60-64).
   - The prediction is `p = e(i-1)`. The filter update `e = p + g*v` runs after z is computed and does not feed the decision.
   - The continuity check `om[i] == cm[i-1]` looks backward only.
   - There is no shift, no negative index, no centred window and no `.iloc[-1]`. Highs and lows are not used at all.
2. **Full-period statistics:** clean. The mean and variance are recursive exponentially weighted values, so each bar's value depends only on earlier bars. No array is normalised or ranked over the whole sample.
3. **Higher timeframes:** clean. The module uses only the job's bars, with no resampling.
4. **Calendar and news:** clean. The module never reads the calendar.
5. **Data range:** clean.
   - There is no file, network or path access. The module reads only `bars`, `params` and `ctx`.
   - Decisions are limited to `om[i] >= first_ms` (L53).
   - There is no hard-coded date.
6. **Card match:** clean.
   - The defaults match the card: Z=2.5, H=6, L=20 (L22-24). The grid {2,2.5,3} x {3,6,12} x {10,20,40} works with the code, since every value is cast to float.
   - The fixed constants are on the card: damping 0.05 (`_DAMP`), error gain 2/101 (`_B`), isolation 24 bars (`_ISO`) and warm-up 300 bars (`_WARM`).
   - Filter: a = 2/(L+1); p = e(i-1); v = c - p; z = (v - m)/s from the i-1 state; the outlier gain is a/(1+0.05 z²). All as on the card.
   - Clipping is at m(i-1) ± Z·s(i-1), as on the card.
   - Start values are e = first close, m = 0 and s² = (c1-c0)² floored at tick², as on the card.
   - Isolation: `i - last_out > 24` means no outlier in i-24 … i-1. Outliers on warm-up bars and gap bars also count, which matches "no outlier among bars i-24 … i-1".
   - Warm-up: `i >= 300` leaves 300 bars before the first possible trade.
   - Continuity: a bar after a gap is never traded, but the filter still updates on it. As on the card.
   - Direction: sell if z > Z, buy if z < -Z.
   - Stop = target = |v(i)| from the fill, and the time exit is H·3600000 ms. As on the card.
   - Nothing on the card is missing from the code.
   - **Tick volume:** `bars["vol"]` is not used anywhere. The module uses only `c`, `open_ms` and `close_ms`.
7. **Prop rules:** clean.
   - Every intent has `sl_dist = tp_dist = |v| > 0`, guarded by `abs(v) > 0` at L53.
   - There is one market intent per bar. There is no grid, no martingale and no pyramiding. The engine enforces one position per symbol.
   - Class flats, entry blocks and news modes are not coded into the module, which follows the API.

## Notes (not leaks, no fix required for a PASS)
- **L52-57, entries in blocked windows:** the module places intents at any hour. Some will land on bars that close inside the engine's entry blocks:
  - the nightly block, 22:45 → 00:15 Amsterdam (for example h1 closes at 23:00 and 00:00 Amsterdam);
  - the 2 h before the Friday close.

  The engine drops these and counts them. That inflates the dropped-signal count somewhat, so read that count with this in mind. Signals on bars that close at 21:00-22:00 Amsterdam enter, but the class-A flat at 22:45 cuts their H-hour hold short. The card does not restrict entry hours, and the API forbids coding class rules into the module, so this is not a mismatch.
- **L64, small floors not on the card:** s² is floored at tick² and at 1e-18 on every update, not only at the start as the card says. On h1 FX majors this never binds: hourly error² is about 1e-6 against tick² of about 1e-10 for EURUSD. It does not affect results. If the card should be exact, add one line to its Fixed list: "s² floored at tick² throughout". Do not change the module.
- **L54, sign of z versus v:** the direction follows z, as the card says, but the stop and target use |v|. If the trend-centring mean `m` grows larger than Z·s (a strong one-way drift, more likely with L=40), then z and v can have opposite signs. In that case the "target = back to the prediction" story would not hold for that trade. The rule is as written on the card, so this is behaviour, not a finding. It is rare given that s also follows the drift.
- **Distances from the fill:** the stop and target are distances measured at the bar close, and the engine applies them from the actual fill, as in the 3003 review. So the target is not exactly at p(i).
- **No timeframe guard:** the module does not check `ctx["timeframe"] == "h1"`. Jobs must declare `"timeframe": "h1"`, because `_ISO`, `_WARM` and the 2/101 gain are bar counts that assume h1.
- **Path dependence on history length:** the starting values of the filter and the variance depend on where the bars array begins. That influence fades after the 300-bar warm-up (gain 2/101 gives about 100 bars of memory). Different amounts of pre-period history across walk-forward windows can still change the earliest signals slightly. This is not a leak.