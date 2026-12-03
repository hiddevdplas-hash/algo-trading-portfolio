VERDICT: FAIL

Module: strategies/idea_1033_vix_index_same_sign_day_fade.py (b61fd6f)
Card: ideas/cards/IDEA-1033-vix-index-same-sign-day-fade.md (v1, 8b4555e)
Previous review: reviews/idea_1033_vix_index_same_sign_day_fade@8b4555e3a072.md

No future-data leak, and the F1 fix is correct. The FAIL is a second card/code mismatch (check 6) with the same root cause as F1, missed by the previous review. No ledger, queue or results rows exist for IDEA-1033.
Judged from the code; no backtest. m30 bar timestamps for US500 and USTEC (2014-11 → 2024-12, no prices or results) were read through engine.data.bars to count how often the mismatch occurs.

## F1 from the previous review: fixed
- Line 85 records the cash close inside the 16:00 branch: `prev_cash, cur_cash = cur_cash, (int(cday[i]), float(c[i]))`.
- The decision branch reads cur_cash[1] and prev_cash (lines 90-91) and no longer updates them.
- Line 87 guarantees bar i-1 is the 16:00 bar of the same date, so cur_cash is date t at the decision bar.
- t' is now "the previous date with a 16:00 bar", as the card says.

## Failing finding
F2. The 20-date record leaves out dates that have both values but no 16:30 bar (lines 87-88, 105-107).
- Card: "A_r = mean |r| and A_v = mean |v| over the previous 20 dates with both values (t excluded)". r_t and v_t are defined per date from the 16:00 bar and the VIX release dated t; neither needs a 16:30 bar.
- Code: rec_r / rec_v are appended only inside the decision-bar branch; a date with a 16:00 bar and a VIX release but no bar closing 16:30 never enters the record.
- Frequency: US500 35 of 2,515 dates with a 16:00 bar have no 16:30 bar; USTEC 40 of 2,544. Mostly Fridays (every Friday 2016-11-11 → 2017-03-10), plus 2015-11/12 Fridays, 2015-06/07 midweek dates, 2017-11-06/08, 2021-03-04, the week of 2023-11-06.
- Effect: after each such date A_r and A_v cover a different set of 20 dates than the card's for the next 20 records; roughly 100+ trading days per symbol where the ki / kv thresholds differ from the card's.
- Smallest fix (code): build the record when the release dated t is first seen, not at the decision bar. In the release block (lines 76-81), after updating rel_days: if cur_cash and prev_cash exist, rd == cur_cash[0], len(rel_days) >= 2, rel_days[-2] == prev_cash[0] and both closes and both VIX values > 0, compute r and v; store today = (rd, r, v, rec_r[-LOOKBACK:], rec_v[-LOOKBACK:]); then append abs(r), abs(v) to the records. In the decision branch replace lines 95-107 with a lookup: continue unless today exists and today[0] == t, then use its r, v, hist_r, hist_v. No look-ahead added: the record is written only once the release is visible, and t stays excluded from its own history.
- Alternative (card, before the first run): "the previous 20 dates with both values and a bar closing 16:30 New York" — makes the thresholds depend on data holes, so the code fix is better.

## Findings that do not fail
- N1: a few entries a year (Mon-Thu before a full-day closure) rely on the engine's pre-close block.
- N2: unstated guards with no practical effect (Ar > 0 and Av > 0, r == 0 at line 111, i >= 47 at line 83, len(ranges) < LOOKBACK at line 108).
- N3: VIX release stamped 16:15 NY (tools/series/build_vix.py); live feed must deliver by 16:30 (card Prop fit names this).
- N4: the card has no "Strategy module" note; add it when next touched.

## Per area
1. Bar timing: clean (align searchsorted side=left - 1; release dated t and t' required; history sliced before t appended).
2. Full-period statistics: clean. 3. Higher timeframes: clean. 4. Calendar/news: clean. 5. Data range: clean.
6. Card match: FAIL on F2; the rest matches (defaults kv 1.0, ki 0.5; US500, USTEC, m30, NY clock, Mon-Thu; side = -sign(r); no target; hold 23.5 h; stop D over the last 20 16:00 dates, t included).
7. Prop rules: clean apart from N1. 8. Tick volume: clean. 9. Context / series: clean (vix:VIX:close only). 10. FX indices: n/a.
A fixed version needs a fresh review before any job is queued.
