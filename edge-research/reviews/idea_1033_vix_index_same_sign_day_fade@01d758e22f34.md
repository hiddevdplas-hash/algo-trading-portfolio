# Look-ahead review: IDEA-1033 @ 01d758e22f34 (lookahead-reviewer, 2026-11-18 screen 1115)

VERDICT: PASS

F2 fixed: the record (rec_r / rec_v) is built in the release block when the release dated t first becomes visible; `today` stores the previous 20 before t is appended; the decision branch requires today[0] == t. Replaying the record logic against the card's definition on bar timestamps (2014-11 → 2024-12; no prices or results read) gives identical date sets: US500 2,449 / 2,449, USTEC 2,480 / 2,480. F1 still fixed (prev_cash / cur_cash updated in the 16:00 branch).

Non-failing notes:
- N1: Mon–Thu before a full-day closure, 16:30 NY falls in the engine's 2 h pre-close block; the engine drops those intents.
- N2: unstated guards with no practical effect (closes / VIX > 0, Ar, Av > 0, r == 0, i >= 47, 20 ranges).
- N3: VIX stamped 16:15 NY; live it must be on a feed by 16:30 (card's Prop fit names it).
- N4 (cosmetic): module docstring says card v1 (card is v2); card has no "Strategy module" note.
- N5 (theoretical): a release no bar sees would drop t from the module's record; occurs 0 times in 2014-11 → 2024-12.

Per area: bar timing, full-period statistics, higher timeframes, calendar/news, data range, card match (defaults kv 1.0, ki 0.5; grid 9; US500, USTEC; m30; 16:30 NY Mon–Thu; side −sign(r); hold 23.5 h; stop D), prop rules (finite positive sl_dist), tick volume (not read), outside series (only vix:VIX:close via release_ms; NaN → no entry), currency indices (n/a): clean.
