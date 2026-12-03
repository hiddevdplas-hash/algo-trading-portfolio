# Look-ahead review: IDEA-1040 @ b34797945d95 (lookahead-reviewer, 2026-11-18 screen 1115)

VERDICT: FAIL (card match only: no future-data leak, no repaint, no A16 lookback or NaN violation)

F1 (the fail): the card's conflict rule ("at most one pair entered each Monday; never holds two positions", card lines 25-27 and 84; docstring line 12) is not what the code does. The runner calls `intents` once per symbol with that symbol's own bars and the index arrays aligned to them (engine/runner.py:401-409), so `lev[cc][i - 24*k]` (line 82) counts bars on the traded pair's own h1 grid. The 28 grids differ slightly (EURUSD 68,204 h1 bars, others 68,154–68,167; thin holiday hours), so each pair ranks S and W on slightly different sample points and can't see other pairs' decisions. The reviewer measured entry intents per Monday through the engine loader (2014-11 → 2024-12; no trades simulated, no P&L, nothing in the ledger): one week with two entries at L=5, d=0.0 (2015-12-28: GBPNZD short and NZDUSD long), none at the other 8 grid points; weeks with no entry from the same cause not counted.
Smallest fix: card v2 (no result exists) plus docstring line 12: a "day" is 24 bars of the traded pair's own h1 grid, so each pair ranks on its own grid; in rare weeks two pairs or none can enter; both positions are then held, covered by the A16 §1.5 measure. A code-side guarantee needs an engine request.

F2 (minor, card match): line 87 `np.std(dchg)` is the population SD (÷ 60); the card says only "SD". Add "population SD (÷ 60)".
F3 (note): guards not on the card: line 88 (s > 0), lines 101-102 (A > 0 and finite).
F4 (note): the SD uses differences of two lagged levels (both j ≤ 1,440), stated on the card; read as inside A16 §1.1 (gatekeeper may confirm).

Per area: bar timing, full-period statistics, higher timeframes, calendar/news, data range, tick volume, context / series (none), currency indices (declared all, j ≤ 1,440 with segment_start checked, NaN → no entry): clean.
