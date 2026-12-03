# Look-ahead review: IDEA-1041 (strategies/idea_1041_overnight_inventory_drift_us_index.py @ e3280852318e), card v1
Reviewer: lookahead-reviewer agent, 2026-11-19 08:15 screen run, synthetic bars and a synthetic VIX series only.

**PASS** — no look-ahead, no tick volume, no anchored average (A17.3: two closes per date, log return / trailing 250-day SD; nothing averaged since an anchor), code matches the card.

- Truncation at 120 cut points (truncated and longer VIX): 0 differences in side, sl_dist, hold_ms. Rescaling later closes, or all non-09:30/16:00 closes: no change.
- Independent re-implementation matched side and sl_dist exactly. First possible entry after exactly 200 recorded days.
- VIX via engine.series.align: no 16:00 bar saw a value released at or after its close or on the same NY day; same-day VIX ×5 changed nothing at or before that bar.
- Hold: exits at exactly X:00 NY next day for X = 3, 5, 9, incl. US-only DST weeks.
- bars["vol"] never read. No file / calendar access. first_ms respected.

Findings (none a fail):
- F1: a 16:00 entry on the last session before a holiday closure (Maundy Thursday, Mon–Thu 31 Dec) is dropped by the engine's 2-h pre-close block (blocked_entry), not filtered by the module; optional card v2 line.
- F2: VIX used whatever its age (no max age_ms); matches the card as written; optional wording.
- F3: no holiday table: a cash holiday / early close on which the CFD prints both 09:30 and 16:00 bars would be recorded (card says days without both bars are skipped).
- F4: X / k validation wider than the grid; no fix needed.
Open on real bars: count of F1 drops; whether F3 days exist; VIX holes.

VERDICT: PASS
