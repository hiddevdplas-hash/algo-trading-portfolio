VERDICT: PASS

# Look-ahead review: IDEA-1009 oil NY first-hour continuation

- Module: `strategies/idea_1009_oil_ny_first_hour_continuation.py` (last touched in commit 2857d92, unchanged at HEAD 73bd17c, tree clean)
- Card: `ideas/cards/IDEA-1009-oil-ny-first-hour-continuation.md` (v1)
- Interface: `engine/STRATEGY-API.md`, `DESIGN.md` §4.1 / §4.2

## Findings by area
1. **Bar timing: clean.** The signal bar i is the m15 bar whose NY close is 10:00 (`close_min == SIGNAL`, l.51). `M = c[i] - o[j]` (l.56), where j is the 09:00-open bar of the same NY day (l.47-49, l.53), with j <= i (l.54). Both values are known at bar i's close. The intent goes live on the first tick after 10:00 NY. There is no shift, no i+1 index, no centred window and no `[-1]` on a full array (`past[-LOOKBACK:]` is a trailing list of earlier days only).
2. **Full-period statistics: clean.** S is the mean of |M| over the previous 20 qualifying days (l.57-58). `past.append` runs after the decision (l.63), so today is excluded and no trade happens until 20 days exist. Warm-up history before `first_ms` feeds S, which the API allows. Decisions are gated on `oms[i] >= ctx["first_ms"]` (l.59).
3. **Higher timeframes: clean.** None are used. Local times come from `engine.timeutil.local_ms`, which converts each bar's own open_ms / close_ms with real NY offsets. That is clock conversion only.
4. **Calendar / news: clean.** No calendar is read. The engine's news modes handle the 10:00 releases and EIA days, as the card states.
5. **Data range: clean.** The module does no file, network or path access. It imports only numpy and `engine.timeutil`, and it has no dates.
6. **Card match: clean.**
   - Symbols XTIUSD / XBRUSD: l.13, with a refusal for any other symbol (l.31-32).
   - First hour 09:00 open → 10:00 close, both bars required: l.16-17, l.53-54.
   - Lookback 20, today excluded: l.19, l.57-63.
   - Threshold |M| >= k·S and side = sign(M): l.59-60.
   - Market order: otype 0 by default.
   - Stop s·S from the fill: l.61.
   - No target: tp NaN.
   - Time exit 4 h after the fill: l.18, l.62.
   - One signal per symbol per day: only one bar per day closes at 10:00.
   - Monday–Friday: `(d+3)%7 < 5`. Epoch day 0 is a Thursday, so Monday = 0, and the check is correct.
   - Defaults k = 1.0, s = 1.0 match (l.12). The fixed constants (09:00, 10:00, 4 h, 20) are all on the card as fixed values. The grids live in the job, not the module.
7. **Prop rules: clean.**
   - Every intent has a stop and there is a single entry per day: no grid, no martingale, no pyramiding.
   - The entry at 10:00 NY (16:00 Amsterdam) and the exit at about 14:00 NY (20:00 Amsterdam) lie outside the 22:45–00:15 block and the class A flat.
   - The oil daily break (about 17:00–18:00 NY) is far from the entry. Nothing relies on the engine to drop entries.

## Notes (not failures)
- l.59: the guards `S > 0` and `m != 0` are not written on the card. They are implied, though: a zero stop distance is not a valid order, and with k > 0 and S > 0 the condition |M| >= k·S already forces M != 0. They change nothing in practice.
- The module does not check `ctx["timeframe"]`. On m5 or h1, M would be the same 09:00→10:00 move, so a wrong timeframe in the job would not leak. Still, an optional `assert ctx["timeframe"] == "m15"` would match the card's stated decision timeframe.
