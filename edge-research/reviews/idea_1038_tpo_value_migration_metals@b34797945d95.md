# Look-ahead review: IDEA-1038 TPO value migration (metals)

**FAIL** on card match only (check 6). No future-data leak, no repaint, no tick volume. No result exists for this card yet, so nothing is voided.

- Module: `strategies/idea_1038_tpo_value_migration_metals.py`
- Card: `ideas/cards/IDEA-1038-tpo-value-migration-metals.md` (v1)
- Probes (synthetic m30 random walks with a metals-like week, t(4) returns, no market data): `/private/tmp/edge-screen-20261118-1415/1038/probe.py`, `probe2.py`

**Anchored-average classification (8a), for the gatekeeper:** by its code this is not an anchored average under A17.3. The only price statistic since the 16:00 New York anchor is the TPO POC, a mode of time-at-price, used only once the session is final. `A` is a trailing mean of 20 session ranges. The rule trades away from the POC (continuation), so A17.5 does not apply. A17.4 puts a TPO POC in the same family as a TWAP of the same period, so the gatekeeper decides whether the A17.6 hold applies and lists the family matches (the card names 1026 and 3005).

## Finding 1 (FAIL, check 6): holiday sessions do not always break the chain
The card says "holiday sessions are skipped and break chains", and "consecutive complete sessions (no gap of more than 4 days)". The code follows the second and only partly the first.
- `idea_1038_tpo_value_migration_metals.py:105-106`: a session whose last bar is not the 16:00 New York bar is dropped from the session list, not recorded as incomplete (unstated on the card).
- `idea_1038_tpo_value_migration_metals.py:131`: the chain breaks only on a gap of more than 4 days, so a dropped or missing weekday is bridged.

| holiday shape | chain broken? | what the module did |
|---|---|---|
| Short session that still has its 16:00 bar (16 bars) | yes | no entry on Wed or Thu, all three cases |
| Early close, no 16:00 bar (halt 13:00 New York) | no | at N = 1, a Thursday entry in all three cases, comparing Thursday's POC with Tuesday's value area |
| No bars at all that day | no | at N = 1, a Thursday entry in one of three cases |

- At N = 1: 169 entries vs 166 if early-close days broke the chain; N = 2: 86 vs 85.
- A Thursday-to-Monday chain across a Friday with no bars (gap exactly 4 days) is also bridged.
- The early-close day's bars drop out of every profile and out of `A`.

**Smallest fix, either one, before the first run:**
- **Code:** at line 131, break unless `chain[j+1]["day"] - chain[j]["day"] == (3 if the earlier session is a Friday else 1)`; card's "(no gap of more than 4 days)" gets matching wording.
- **Card:** state the code's rule as it is: a session without a 16:00 New York bar, or with no bars, is dropped and bridged when the gap is at most 4 days; only a session under 30 bars that has its 16:00 bar breaks a chain. Remove "holiday sessions … break chains".

The Friday 16:00–17:00 bars form a two-bar "Saturday" session dropped by lines 105-106; the code fix keeps Friday-to-Monday chains working.

## Notes for the gatekeeper (not fails)
- **Pre-close block:** a Thursday 16:00 New York entry before a Friday holiday may fall in the engine's 2-hour pre-close block; dropped and counted. Real trading hours needed: unanswered.
- **How often holidays matter:** real-bar question, unanswered.
- **Stop placement:** `sl_dist` measured from `c[i]`, applied from the fill; covered by "1 R = that distance".
- **Unstated trivial guard:** `A > 0` (line 113).

## Per area
1. **Bar timing: clean.** 60 prefix cuts and 60 future perturbations: 0 mismatches; bar i+1 changes leave bar i unchanged; `first_ms` respected.
2. **Full-period statistics: clean.**
3. **Higher timeframes: clean.** Profiles used only after the session's last bar; DST weeks correct.
4. **Calendar and news: clean.**
5. **Data range: clean.** Only `bars` and `engine.timeutil.local_ms`.
6. **Card match: FAIL** (finding 1). Everything else matches; an independent rebuild reproduced entries, sides and stops exactly (2 seeds × N = 1, 2, 3). Signal rate ≈ 64 / 24 / 10 a year (card 67 / 23 / 8), long share 0.47–0.51.
7. **Prop rules: clean.**
8. **Tick volume: clean.** Price × time profile; A13 does not apply.
8a. **Anchored averages:** classified above.
9. **Context symbols and outside series: clean.**
10. **Currency indices: clean.**

VERDICT: FAIL
