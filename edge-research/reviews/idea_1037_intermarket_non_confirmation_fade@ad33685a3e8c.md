# Look-ahead review: IDEA-1037 @ ad33685a3e8c (lookahead-reviewer, 2026-11-18 screen 1115)

VERDICT: PASS

Findings (none blocking):
- F1. Sibling windows K and W' are index slices of the aligned arrays; a stale aligned value at the start of K may be a sibling bar that closed at or before t − 24 h. Not look-ahead (fewer signals only). Optional card sentence: "sibling windows are the aligned values at the traded bars in K and W', stale values as they are; only bar i must be fresh".
- F2. Entries in the engine's blocked windows rely on the engine to drop them; a dropped first break bar is lost (fresh-break rule). Matches the card.
- F3. Guards not on the card with no effect on real data: N + 1 days of history for W' (line 85), `A > 0` (line 94), `ks > i` (line 76).
- F4. A data hole in the traded symbol shortens W without blocking (line 65); the card defines windows by close time, so it matches.

Per area: bar timing, full-period statistics, higher timeframes, calendar/news, data range, card match (apart from F1/F3), prop rules (every intent has sl_dist ≥ 0.5 × A > 0), tick volume (not read), context symbols (only the sibling's h, l, age_ms; age_ms != 0 → no signal; NaN → continue, no nan-skipping), currency indices (none): clean.
