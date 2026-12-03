VERDICT: PASS

Module: strategies/idea_1035_variance_premium_week_index.py (b61fd6f, first review)
Card: ideas/cards/IDEA-1035-variance-premium-week-index.md (v1, b61fd6f)

No leak and no card mismatch found. Three minor notes at the end, none blocks.

How checked: module read against the card, engine/STRATEGY-API.md, engine/series.py (align) and engine/timeutil.py. Synthetic causality test (random-walk bars and a random VIX series through the real align; no market data, no backtest):
- Truncation: 40 random cuts of the bar array gave 0 mismatches against the full run in side, sl_dist and hold_ms.
- Future perturbation: changing all prices and VIX values after a signal bar left every output up to that bar unchanged.
- Signal bars: all 85 intents on bars closing Monday 16:30 New York, release in force stamped that Monday 16:15.

## By area
1. Bar timing: clean.
   - VIX vs decision (lines 61-63, 101): align uses searchsorted(side="left") - 1, so the value is released strictly before the bar's close; Monday's 16:15 release is in force at the 16:30 close. Line 101 requires the release's NY date = the bar's NY date, so a holiday Monday gives no trade and no record, as the card states.
   - Realised variance (lines 75-83): trailing cumulative-sum window over bars i-1011..i; each return uses c[k], c[k-1]. Returns across a break zeroed and not counted; fewer than 900 → NaN → bar skipped (line 103).
   - Rank (lines 106-110): hist = record[-W:] taken before the current P is appended; only earlier decision bars ranked.
   - Stop (lines 95-97, 117): ranges appended only at bars closing 16:00 from bars i-47..i; Monday 16:00 precedes the 16:30 decision, causal.
   - Order: market from the first tick at or after 16:30. No shift(-k), future indexing, centred windows or full-array last reads.
2. Full-period statistics: clean. Percentile over the previous W records only; D a trailing 20-date mean.
3. Higher timeframes: clean. No resampling.
4. Calendar and news: clean. No calendar read; weekday/time from local_ms(close_ms, America/New_York), DST-safe.
5. Data range: clean. Only bars and ctx["series"]; series store cut at 2025-01-01 by the engine.
6. Card match: clean. Defaults q 0.3, W 104 (line 21); fixed constants all on the card (1,012 bars, min 900 returns, 252/22, 20 range dates, 48-bar range, stop 2.0 × D, hold 96 h, Monday 16:30 decision, US500 and USTEC); buy at p ≥ 1-q, sell at p ≤ q; record includes warm-up before first_ms, entries only at open_ms ≥ first_ms. Guard at line 59 rejects undeclared values only.
7. Prop rules: clean, one note (N1). Every intent has finite positive sl_dist (line 118); at most one intent per week per symbol; 16:30 NY is before the 22:45 Amsterdam nightly block.
8. Tick volume: clean. bars["vol"] never read.
9. Context / outside series: clean. No context; only vix:VIX:close via ctx["series"], release time from release_ms; rel < 0, non-finite / non-positive value or NaN realised variance → continue; no forward-fill.
10. Currency-strength indices: not read; card has no such row.

## Minor notes (no fix required)
- N1 (lines 99-122): a Monday before a full-day closure (likely 2018-12-31) relies on the engine's pre-break block to drop the entry; a handful of signals at most. Watch `dropped` on the screen row.
- N2 (line 95 vs card "Stop"): "the 16:00 New York bar" read as the bar closing 16:00; causal either way. If the card is re-versioned, write "the bar closing 16:00".
- N3 (line 96): a 16:00 bar with fewer than 48 bars before it (first day of history only) adds no range; cannot reach a trade.
Warm-up (information): first possible trade ≈ 2016-12 at W = 104; ≈ late 2017 at W = 156, which shortens the tested span for W = 156 grid points.
