VERDICT: PASS

Reviewed `strategies/idea_3015_shanghai_open_metals_range_acceptance.py` as committed on main against `ideas/cards/IDEA-3015-shanghai-open-metals-range-acceptance.md` and `engine/STRATEGY-API.md`. The working tree matches main for both files.

**Checklist**
1. Bar timing: clean. An entry at bar j uses the range bars (all close at or before 01:00, before j), the closes of bars j−K+1…j, and a trailing 14-bar ATR ending at j (lines 42–47). No shift(-k), centred windows, forward fill or next bar.
2. Full-period statistics: clean (trailing ATR(14) only).
3. Higher timeframes: clean (m15 only; close_ms = open_ms + tf, engine/data.py:90).
4. Calendar and news: clean.
5. Data range: clean (no files, no hard-coded dates, entries gated on om >= first_ms, lines 98, 104).
6. Card match: clean. R, K, X defaults 60/2/210 match the card; grid {60,120} × {1,2} × {210,420} works as written. Fixed constants (01:00 open, 03:30 window end, ATR 14, 1.0 floor) are on the card. Range completeness, K consecutive closes in the window, first trigger only, stop max(close − RL + tick, 1×ATR) and mirror, no target, time exit at the bar ending at X with no entry on it, Mon–Fri UTC days: all match.
7. Prop rules: clean. Finite sl_dist on every entry; at most one intent a day; entries 01:00–03:30 UTC do not overlap the engine's nightly or pre-close blocks.
8. Tick volume: clean (`bars["vol"]` never read).

**Minor note (not a fail)**
- Line 75: `if om[j0] != t0 ... continue` skips the day when the m15 bar opening at 01:00 UTC is missing; the card voids a day only when a range bar is missing. Drops slightly more days than the card says, only on data-gap days (very rare in XAUUSD/XAGUSD m15). No look-ahead. Smallest fix if wanted: drop the condition, or add one card line; either before the first run.

No finding voids results.
