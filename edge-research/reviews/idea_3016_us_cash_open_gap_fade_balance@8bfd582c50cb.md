# Look-ahead review: IDEA-3016 (strategies/idea_3016_us_cash_open_gap_fade_balance.py @ 8bfd582c50cb), card v1
Reviewer: lookahead-reviewer agent, 2026-11-19 08:15 screen run, synthetic bars only.

**PASS** — no look-ahead, no tick volume, no anchored average (A17.3: P is one price; ATR a mean of session ranges, not prices; ER a ratio over 11 closes), code matches the card.

- Truncation: 2,784 cuts, 0 differences. Future perturbation: 960 runs, 0 differences.
- Independent re-implementation from the card text matched side, sl_dist, tp_dist and exit flags on all 12 runs.
- DST: entries open 09:30 NY, exits on the bar closing 16:00 NY, incl. both US-only DST weeks of 2020.
- bars["vol"] trapped: never read. No file / calendar / series access.

Notes (not failures):
- ER = 1.0 when the 10 close-to-close changes sum to 0 (not on the card; only matters at er_max = 1.0).
- atr > 0 and sl/tp > 0 guards cannot change a decision.
- Early-close days have no 16:00 bar, so no strategy exit flag: the trade closes by stop, target or the engine's class A flat (optional card line).
- Distances are from the signal bar's close; the engine applies them from the fill (consistent with "as a distance from the close").
- A "complete" session needs only the close bar; a late-start session enters ATR with an understated range (as the card states).
- Open on real bars: whether 09:30 / 16:00 bars always exist; half days; news-mode share.

VERDICT: PASS
