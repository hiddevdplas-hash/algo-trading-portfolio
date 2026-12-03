# Look-ahead review: IDEA-3017 (strategies/idea_3017_vix_curve_inversion_index_rebound.py @ 6bd3261), card v1
Reviewer: lookahead-reviewer agent, 2026-11-19 11:15 screen run, synthetic bars and synthetic VIX / VIX3M only.

**PASS** — no look-ahead, no tick volume, no anchored average (A17.3: no average of prices; the cash open is only a clock), code matches the card.

- Truncation at ~150 cuts and 60 future-perturbation runs (OHLC ×0.3–3, series ×0.2–5): 0 differences.
- Independent re-computation on all 9 grid points matched exactly (09:00–10:00 NY bar, Mon–Fri, R ≥ ratio_in, age ≤ 100 h; stop 2 × c × V/100 × √(hold/365); hold_days × 24 h; long only).
- Same-release rule exact (rel == rel3); NaN / inf / 0 / negative / pre-release values give no trade.
- DST: open from engine.sessions; tested on the 2015 and 2024 US / EU change weeks; one intent per weekday on the 09:00 NY bar.
- bars["vol"] never read; imports numpy and engine.sessions only.

Notes (not failures):
- N1: staleness is a ceiling only; a single missing release day is used silently for one more session (as the card states). Holes in the series store need real data.
- N2: intents on every qualifying bar; most are dropped by the engine during open trades in long inversion spells (inflates the dropped-signal count).
- N3: entry at 10:00 ET coincides with some US releases; news-blocking modes will drop those.
- N4: harmless guards (ratio_in > 0, hold_days > 0, c and sl finite > 0) not on the card.
- N5: US holidays are decision bars if values ≤ 100 h old (card states it); missing 09:00 bars give no fallback entry.
- N6: age checked on VIX only; equal release times make VIX3M's identical.

VERDICT: PASS
