# Pilot batch report, 2026-12-03: H2 (IDEA-0003) and H4 (IDEA-0004), one fixed screen each (DESIGN A30)

**User, 3 Dec:** "Bring me one batch report with what ran, results before and after costs, the number of distinct signal dates, and
what each result tells us. Treat any small gross gain as something to investigate before drawing portfolio conclusions. The pilot
should tell us whether this workflow gets distinct, testable ideas into the engine faster and what we learn when they fail."

**Verdict: both red.**
- **H4** lost before costs, in the opposite direction to the hypothesis.
- **H2** was flat before costs; swap made it negative.
- **Real tests 94 → 96.** No candidate, no locked open, no tuning, no engine change, no data purchase.

## 1. What ran
| | H2 · IDEA-0003 | H4 · IDEA-0004 |
|---|---|---|
| idea | follow CFTC TFF asset managers' 4-week net-position change | US cash-session equity shock → USDJPY in Tokyo and London hours |
| symbols · class · timeframe | EURUSD, GBPUSD, AUDUSD, USDJPY, USDCAD · B · h1 | USDJPY (context US500, USTEC) · A · h1 |
| hold | Monday 08:00 London → Friday 11:00 New York | 10:00 Tokyo → 08:00 New York (11–12 h) |
| card · module commit | f2b29c1 (card v1) | fa5d448 (card v1) |
| gates before the screen | sceptic (BLOCK → fixed → PROCEED WITH FLAGS); **TFF revision bound measured: 0 of 45 revised, usable** (A30 item 4); look-ahead review PASS | sceptic (W05: DISTINCT; PROCEED WITH FLAGS); look-ahead review PASS |
| test · engine | T20261203-024908 · 8538a2365493 | T20261203-024907 · 8538a2365493 |
| k at run (real rows) | 95 → 96 | 94 → 95 |
| default | k = 0.75 | k = 1.0 |

Each idea ran as one screen job on M0 at FTMO costs, 2014-11 → 2024-12. The zone comes from `engine.ideas.screen_result` (A30 item 2).
The numbers below come from `gatekeeper/pilot-2026-12/batch_stats.py` (ledger row and M0 trade files).

## 2. Results before and after costs
| | H2 · IDEA-0003 | H4 · IDEA-0004 |
|---|---|---|
| **zone** | **red** | **red** |
| trades · **distinct signal dates** | 915 · **376 Mondays** (2016-02-01 → 2024-12-23) | 510 · **510 days** (2014-12-16 → 2024-12-24) |
| **before costs** (mid), R a trade ± SE | **+0.0025 ± 0.022** (t +0.11) | **−0.047 ± 0.025** (t −1.89) |
| **after costs** (FTMO), R a trade ± SE | **−0.022 ± 0.022** (t −0.99) | **−0.066 ± 0.025** (t −2.63) |
| cost a trade | 0.024 R: spread 0.004, commission 0.003, **swap 0.016** | 0.019 R: spread 0.009, commission 0.009, no swap |
| at IC's costs | −0.012 R | −0.061 R |
| profit factor · daily Sharpe · years positive | 0.92 · −0.27 · 44% | 0.74 · −0.81 · 27% |
| long / short before costs | −0.013 / +0.017 | −0.037 / −0.058 |
| news modes M1 / M2 / M3, after costs | −0.022 / −0.025 / −0.027 | −0.058 / −0.052 / −0.050 |
| green needed (card) | +0.052 R after costs (≈ +0.08–0.10 R before) | +0.066 R after costs (≈ +0.09 R before) |

**Per symbol, H2 before costs:**

| AUDUSD | EURUSD | GBPUSD | USDCAD | USDJPY |
|---|---|---|---|---|
| −0.076 | −0.020 | +0.024 | +0.007 | +0.078 (SE about 0.05 each) |

**By year, before costs:**
- **H2:** 2016 +0.063 · 2017 +0.032 · 2018 −0.014 · 2019 −0.119 · 2020 +0.078 · 2021 −0.038 · 2022 −0.050 · 2023 +0.089 ·
  2024 −0.006.
- **H4:** 2015 −0.078 · 2016 −0.049 · 2017 −0.096 · 2018 −0.162 · 2019 −0.162 · 2020 −0.145 · 2021 +0.123 · 2022 −0.048 ·
  2023 +0.039 · 2024 +0.003. 2014 is 3 trades.

**A30 item 6:** two cards do not test the shape-first method. With a standard error of about 0.022–0.025 R a trade, each screen
can only tell an edge of about +0.05 R or more from nothing.

## 3. The small gross gain, investigated (H2's +0.0025 R)
- **It is not a gain.** At t +0.11 it is noise; a true edge of the +0.08–0.10 R the card needed would sit 3.5–4.5 standard errors
  above it.
- **The slices scatter as noise would:**
  - per symbol from −0.076 to +0.078, each with a standard error of about 0.05;
  - the largest, USDJPY at t ≈ 1.6, is what the best of five noise slices looks like (P(max abs(z) ≥ 1.6 of 5) ≈ 0.44);
  - by year, the sign changes 6 times in 9 years;
  - long and short are on opposite sides of zero.
- **Its costs were mostly financing, not spread:** 0.016 of the 0.024 R was swap over four nights (high in 2022–24). The card's
  derived estimate of 0.025 R all-in was right; the table's d1 rows (0.04–0.055) were too high.
- **No portfolio conclusion follows,** and no slice is carried forward. A slice chosen after the result would be selection on noise,
  and red is final.

## 4. What each result tells us
- **H2: real-money futures positioning carried no next-week signal after its release lag.**
  - This is what the one paper we had read predicted: Klitgaard & Weir, 1993–2003, found weekly COT position changes don't predict
    the next week.
  - Ours used a different group (asset managers), a 4-week change and a 6-day lag. Before costs the effect was about zero.
  - Combined with 1031 (+0.030) and 1043 (+0.026), all three COT cards are about zero before costs. **Concept row 15 has given
    nothing in three tries on our symbols.**
- **H4: USDJPY did not continue the US session's move in Tokyo and London; if anything it partly reversed** (−0.047 R, t −1.89,
  negative on both sides and in 7 of 10 full years).
  - This matches Ranaldo & Söderlind's partial next-day reversal and contradicts our "late real-money execution" mechanism.
  - **The mirror is not a lead.** A30 item 3 bars a fade on this card. Choosing the opposite side after seeing this result would be
    selection on a seen result, close to the barred W05 design, and still under 2 standard errors.
- **Costs were not the problem in either.** H4 cost 0.019 R and H2 0.024 R, both as the cards predicted. Both failed before costs.

## 5. Did the workflow get distinct, testable ideas into the engine faster?
**Yes on speed and on cleanliness; not yet on hit rate.**
- **Speed:**
  - from the user's "Use H2 and H4" to both screens (H4 15:06, H2 15:10 Amsterdam) took under an hour of clock time, including two
    sceptic reads, one bundled decision, the TFF revision check (about 3½ min) and two independent look-ahead reviews;
  - for comparison, the two literature routes of 30 Nov – 1 Dec took about a day of addenda, sceptic reads and worker folders, and
    triaged 94 papers into 0 cards.
- **Distinct and testable:**
  - both cards cleared the W05 / re-skin / revival / mining checks;
  - the input checks done before carding (TFF series, clock check across every DST week) left the look-ahead reviewers nothing to
    fail.
- **Predictions held where they could be checked before any return:**

  | | predicted | actual |
  |---|---|---|
  | H2 trades | 915 (h2_count) | 915 |
  | H4 trades | about 590 | 510 (exact-close rule and holidays) |
  | H2 cost | 0.025 R | 0.024 R |
  | H4 cost | 0.021 R | 0.019 R |

  So "start from the trade we can place" now prices a trade well before it runs.
- **The sceptic paid for itself:** it caught four card errors before any commit (a wrong count, a wrong revision claim, a wrong
  quote, an unread citation), and it pulled in the evidence against that turned out to predict both outcomes.

## 6. What we learn when they fail
1. **Read the evidence against before spending a row.** In both cards the only directly read study pointed against the hypothesis,
   and the screen confirmed it. A card whose only read evidence opposes it should start at about 1%, not 2–5%.
2. **Cost-first design works for costs, but costs were not what failed.** Both failed on effect size. That fits the 80 earlier
   screens (median +0.010 R before costs): in our markets single-mechanism effects are mostly smaller than 0.05 R before costs.
3. **Frequency is not enough.** H2 had about 100 trades a year and the cheapest shape we have, and was still about zero.
4. **No portfolio step is possible:** nothing survived. Losing-day overlap and drawdown near prop limits need survivors.

## 7. Where this leaves the decision (A30 items 1 and 6)
- **No further single-idea card from a gatekeeper proposal** is written without a new dated addendum, H3 and H5 included.
- **No automatic stop** on individual research: the decision is the user's, with the reading above. Real tests 96.
- **Records:**
  - sceptic: `gatekeeper/sceptic/2026-12-03-pilot-cards-0003-0004.md`, `…-recheck.md`;
  - reviews: `reviews/idea_0003_fx_asset_manager_flow@f2b29c18749a.md`, `reviews/idea_0004_us_close_shock_usdjpy@fa5d4480d6af.md`;
  - TFF bound: `data-checks/cot/README.md`;
  - checks: `gatekeeper/pilot-2026-12/`.
