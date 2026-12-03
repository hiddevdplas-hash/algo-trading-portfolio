VERDICT: PASS

# Look-ahead review (re-review): IDEA-2008, RSI(2) pullback on US indices

- Module: `strategies/idea_2008_rsi2_pullback_us_indices.py`, last changed in c491d5d, unchanged at HEAD 22c1a3f, no uncommitted changes.
- Card: `ideas/cards/IDEA-2008-rsi2-pullback-us-indices.md` (v2). Commits d164dba, 4a7ac48, 5a10ae8 after c491d5d touched only the metadata rows (seen family no, data-mined yes, source overlap yes, grid size 9, why rows); rules, parameters and grid unchanged since c491d5d.
- Interface: `engine/STRATEGY-API.md`; kernel same-tick exit/entry handling checked (`engine/kernel.py` 30-43, 193, 276-323).
- Code only: no backtests, no results, no data.

## Previous finding (F1 in reviews/idea_2008_rsi2_pullback_us_indices@4ebb36c17d87.md): resolved
- Line 99 now reads `exl[cc[C > sma_exit]] = True`, exactly the requested fix; only code change since 4ebb36c (plus docstring "v2").
- Kernel: step 3 (bar-close exit) runs before step 4 (new intent); `free_from = ex` (kernel.py:323) lets a new market intent fill on the exit tick; bar-close events start at the first bar whose close is after the fill (kernel.py:193), so the entry bar's exit flag cannot close the position it opens.
- Card v2 exit addendum ("the exit is never suppressed by an entry") matches the code.

## Areas
1. Bar timing: clean. Cash closes = h1 bars with NY close 16:00 Mon-Fri; day high/low from reduceat over (cc[j-1], cc[j]]; RSI, SMA, ATR trailing / causal Wilder; no negative shift, no centred window, no [-1] on full arrays; market entries at the 16:00 close go live next tick.
2. Full-period statistics: clean (no normalisation, percentile or rank).
3. Higher timeframes: clean; daily series from closed h1 bars at the cash close; DST offset per UTC hour.
4. Calendar and news: clean; zoneinfo for clock conversion only.
5. Data range: clean; no file / network / path access; entries gated on open_ms >= first_ms (line 93).
6. Card match: clean. Defaults rsi_lo 10, k 3.0 (lines 56-57) match the card; grids {5,10,15} x {3.0,4.0,5.0} via params; fixed constants (RSI 2, SMA 200, SMA 5, ATR 10 Wilder, 28-day time exit, 16:00 ET close) on the card; luck-bar rows in the exact runner form.
7. Prop rules: clean. Every entry has sl_dist = k x ATR > 0; long only; one intent per cash close; no grid / martingale. Note (not a defect): Friday 16:00 ET and some pre-holiday entries are dropped by the engine's 2 h pre-close block (stated on the card); about 1/5 of signals in blocked_entry.

## Notes (no fix required)
- Wilder seed = simple mean of first n values; RSI 100 when both averages are 0; no effect after the SMA(200) warm-up.
- Warm-up: SMA(200) needs 200 cash closes; early months of the period may have no entries if history starts near 2014-11.
- Results from 4ebb36c stay void; only runs on c491d5d or later count.
