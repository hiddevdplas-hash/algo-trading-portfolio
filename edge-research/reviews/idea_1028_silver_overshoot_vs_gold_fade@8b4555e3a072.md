VERDICT: PASS

Module: strategies/idea_1028_silver_overshoot_vs_gold_fade.py (last changed in 8b4555e, no working-tree changes)
Card: ideas/cards/IDEA-1028-silver-overshoot-vs-gold-fade.md (v2, b61fd6f)
Previous review: reviews/idea_1028_silver_overshoot_vs_gold_fade@8b4555e3a072.md (FAIL, card/module mismatch)

Judged from code only; no market data or results read. No file under ledger/, results/ or queue/ names IDEA-1028, which agrees with the card's "no result exists", so the card-side fix was the right option.

## The previous fail (F1) is resolved
- Card v2, lines 57-59 now states the rule the code applies at module line 99 (`Lcnt == L`): all L one-bar pairs of bars i-L+1 … i must exist, otherwise there is no z at bar i, so no entry and no z-exit.
- Pair definition matches lines 75-82: no market break in either metal, gold fresh at each bar and the one before.
- The v1 → v2 card diff is only that: the version row and the three added lines. No rule, default, grid or window changed.
- Notes N1 and N2 also closed: the card now says σ is the population SD (lines 94-95) and ATR(24) is a simple mean of the true range (lines 102-106).
- `idx >= L` (line 99) is not a hidden rule: bar 0 never has a return, so `Lcnt == L` already implies it.

## Notes (not fails)
- N-a. Module docstring line 1 says "card …, v1"; the card is now v2. Comment only; correct it the next time the module is touched for another reason.
- N-b. Line 111 (unchanged from the last review): on early-close days the engine's pre-close block covers bars closing 11:00 and 12:00 New York; the module still emits entries there, so a few a year add to the dropped-signal count. No change asked (the API says not to code engine blocks into the strategy).
- N-c. Line 115: `np.nan_to_num(z)` is redundant but harmless; the mask already requires `np.isfinite(z)`.

## Per area
1. Bar timing: clean. Returns use c[j] and c[j-1]; `_rsum` is a trailing prefix-sum difference ending at i; β, σ, e, z and ATR at bar i use bars ≤ i. No negative shift, centred window or last-element read. Market order with the stop as a distance.
2. Full-period statistics: clean. β and σ over the trailing 500 bars with at least 400 pairs.
3. Higher timeframes: clean. h1 only; other timeframes refused (line 56).
4. Calendar and news: clean. No calendar read.
5. Data range: clean. No file, network or loader access; only bars, ctx and engine.timeutil.local_ms.
6. Card match: clean. Defaults k = 2.5, L = 4; grids 2.0/2.5/3.0 and 2/4/8 (grid size 9); fixed 500/400 window, ATR 24, 8 h hold, no target; entry window bars closing 04:00-12:00 New York Mon-Fri; sell at z ≥ k, buy at z ≤ -k; stop max(|e| × close, ATR24); exits z ≥ 0 for longs, z ≤ 0 for shorts.
7. Prop rules: clean apart from N-b. Every entry has a finite positive stop or is skipped; one market intent per bar; no grid or martingale.
8. Tick volume: clean. bars["vol"] never read.
9. Context symbols: clean. Only ctx["context"]["XAUUSD"], matching the card's row; gold never traded or used as price/stop/target; only aligned arrays at index ≤ i; requires gcl == cms with finite positive price at bar i and both ends of every gold return plus contiguity; NaN / -1 convention makes fresh False → no entry, no exit; all comparisons guarded by isfinite; no forward-fill. Outside series: none.
10. Currency-strength indices: not applicable.
