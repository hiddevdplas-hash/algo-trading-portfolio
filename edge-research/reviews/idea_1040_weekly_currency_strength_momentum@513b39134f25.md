# Look-ahead re-review: IDEA-1040 weekly currency-strength momentum (card v2)

**PASS.** The three card-match findings of the previous review are closed, and the full check is clean on synthetic bars.

- Module: `strategies/idea_1040_weekly_currency_strength_momentum.py` (git blob `2b00e569bb66`, HEAD `1eaa669`)
- Card: `ideas/cards/IDEA-1040-weekly-currency-strength-momentum.md` (v2)
- Previous review: `reviews/idea_1040_weekly_currency_strength_momentum@b34797945d95.md`
- Probe script (outside the repo): `/private/tmp/edge-screen-20261118-1415/1040/probe.py`

No market data was loaded: no research store, no engine loader, no exports. Every probe ran on a synthetic h1 grid of 120 weeks (2019-01 to 2021-04 clocks, random-walk prices and index levels). No repo file was edited.

**Anchored average (check 8a):** not one. No average of prices since a session, day or week anchor; nothing to hold for A17.6.

## Were F1–F3 fixed as the lane says?
Yes. Commit 513b391 changes only docstring lines 2 and 12–13 of the module; lines 18–107 are unchanged.

| finding | card v2 | docstring | code |
|---|---|---|---|
| F1: own-grid days; two pairs or none in rare weeks | Lines 27–29, 67 and 86: a day is 24 bars of the traded pair's own h1 grid; both positions held; A16 §1.5 measure covers it. "Never holds two positions" removed. | lines 12–13 | Lines 83 and 92 index the aligned arrays on the pair's own grid. |
| F2: population SD | Line 64: "population SD (÷ 60)" | line 13 | Line 88 `np.std(dchg)` (ddof 0); independent ÷ 60 recomputation matches. |
| F3: guards | Line 65: no entry when s is not > 0, or A is not > 0 and finite | (in rules) | Lines 89 and 102. |

## Findings (none fails the module)
- **N1, lagged differences (was F4), for the gatekeeper to confirm.** Line 87 takes `level[i-24j] - level[i-24(j+1)]`, not literally `level[i] - level[i-j]`; each is the difference of two permitted differences, every point within 1,440 bars, segment guard (line 80) covers all. Card states it (lines 60–61, 64). Read as inside A16 §1.1.
- **N2, tie-break not on the card.** Lines 95–96 pick the first currency in `CCYS` order on an exact score tie; cannot happen with continuous levels unless all equal (then S = W, nothing trades).
- **N3, missing Friday bar.** No 12:00 New York Friday bar → no exit flag; position runs to the engine's class B Friday flat. Frequency needs real bars: unanswered.
- **N4, two-pair weeks.** On synthetic grids, removing 0.1% of one pair's bars changed its strongest/weakest pair in 8 of 107 weeks (L = 5, d = 0); random indices exaggerate this. Real rate = A16 §1.5 measure. The previous reviewer's research-store count was not repeated.
- **N5, trade estimate slightly low.** ≈ 47 / 33–34 / 11–13 entries a year at d = 0 / 2.5 / 3.5 vs card 48 / 31 / 11.
- **N6, blocked windows.** Entry Monday 10:00 London (11:00 Amsterdam), outside the nightly block; holiday pre-close blocks need real bars.
- **Subset flag (A16 §1.4):** does not apply (all 8 currencies declared and ranked).

## Per area
1. **Bar timing: clean.** Reads `i - 24k`, k ≥ 0; range windows end at bar i; market orders at bar i's close. 180 truncation cuts across 4 pairs: 0 mismatches. Rewriting all later prices and levels: 0 mismatches on 28 pairs. Independent recomputation of side, stop, hold, order type: 0 mismatches on 28 pairs × 9 grid points.
2. **Full-period statistics: clean.** Trailing 60-day SD, trailing 20-day range.
3. **Higher timeframes: clean.**
4. **Calendar and news: clean.** Decision bars always Monday 10:00 London, exits Friday 12:00 New York, including US-only DST weeks 2019 and 2020.
5. **Data range: clean.** Only `open_ms`, `close_ms`, `h`, `l` from `bars`; only `level`, `segment_start` from the indices (key spy).
6. **Card match: clean.** Defaults L = 10, d = 2.5; grid 3 × 3 = 9; constants 24, 60, 20, 1.5, 5 days on the card; guards (lines 50–55) raise as expected.
7. **Prop rules: clean.** Finite positive stop on every entry; at most one entry per symbol per week; on a shared grid at most one of 28 pairs per decision bar; long share 0.53 on 108 random entries.
8. **Tick volume: clean.** `bars["vol"]` never read.
9. **Context symbols and outside series: clean.** None.
10. **Currency indices: clean.** Declared only (all 8 by name, card `all`); lookback ≤ 1,440 bars (segment_start i − 1,440 allows, i − 1,439 blocks); NaN at any of 61 points blocks (122 of 122); infinite level and s = 0 block; no nan-skipping at unused points; stop NaN handling as stated; SD scaling removes volatility ranking (3×-vol currency at an extreme in 27 of 108 weeks, 2-in-8 expected).

VERDICT: PASS
