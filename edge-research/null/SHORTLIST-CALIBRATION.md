# Shortlist rule on the existing null trade files (engine owner, 2026-11-30)

For the gatekeeper, the user and the sceptic. Draft rule: `gatekeeper/LIT-PILOT-DRAFT.md` §3 (not in force). Plan
`null/PLAN-SHORTLIST-CALIBRATION.md` (6699a06), script `null/shortlist_calibration.py` (96bf09f), **one run** at about 22:30 Amsterdam
time (system clock), 24 seconds, result `null/SHORTLIST-CALIBRATION.json` (written once; every count with its n is there).
**Stored trade files only: no strategy run, no queue job, no ledger row, no engine change (8538a2365493); real tests stay 94.**
No threshold is proposed here.

Judged window: entries 2016-11 → 2024-12 (8.17 years), each null strategy's **default path** (no grid, no walk-forward
selection, no amber variation), FTMO costs. "M0" = the stored screen files; "worst mode" = the rule must pass in **all four**
news modes M0–M3 (from the A22 Stage A re-run files), the strictest reading.

## 1. How often zero edge gets on the shortlist (draft S6 = best 5 trades and best block, S2 ≥ 200, S8 stand-in on)

| T (S1 Sharpe) | 0.30 | 0.40 | 0.50 | **0.54** | 0.60 | 0.70 | 0.80 |
|---|---|---|---|---|---|---|---|
| random, real costs, M0 (n 1,000) | 0 | 0 | 0 | **0** | 0 | 0 | 0 |
| random, costs removed, M0 (n 1,000) | 25 | 21 | 16 | **10** | 8 | 5 | 3 |
| random, costs removed, worst mode | 8 | 7 | 3 | **2** | 2 | 1 | 1 |
| costs removed, M0, **under 50 trades a year** (n 314) | 16 | — | — | **3** | — | — | 0 |

- At real costs nothing passes at any T (upper 95% limit 0.3%); at S2 ≥ 100, 3 of 1,000 pass at T 0.30 and 0.40, none above.
- In the hard case (costs removed) the full rule admits **1.0% at T 0.54** in M0 and 0.2% in the worst mode. The draft's §3.5 figure
  of 5.2% came from `null/COST-NEUTRAL.json`, which counted amber variations as extra routes and had no S5–S7. On one fixed path
  S1 alone at 0.54 passes 4.2% and S5 alone 7.7%; **S5 (cost stress) and S3 remove most of what S1 lets through.**
- **The slow bucket is where T matters.** Under 50 trades a year (the bucket a paper rule mostly sits in): 16 of 314 (5.1%) at
  T 0.30, 3 (1.0%) at 0.54, 0 at 0.80. In the faster buckets the full rule is nearly flat in T because S3 and S5 already decide.

## 2. Each bar alone (M0; n 1,000 random, 100 planted)

| bar | random, real | random, no costs | edge05 | edge10 | no costs + 0.02 | + 0.03 | + 0.05 |
|---|---|---|---|---|---|---|---|
| net R > 0 | 48 | 477 | 89 | 98 | 717 | 785 | 888 |
| S1, T 0.54 | 0 | 42 | 56 | 78 | 202 | 308 | 509 |
| S2 ≥ 200 trades | 897 | 897 | 86 | 92 | 897 | 897 | 897 |
| S3 PF ≥ 1.15 | 18 | 78 | 52 | 85 | 183 | 267 | 472 |
| S4 ≥ 60% blocks positive | 31 | 351 | 75 | 92 | 553 | 644 | 772 |
| **S5 cost stress PF ≥ 1.05** | 25 | 77 | **34** | 67 | 143 | 192 | 304 |
| S6 best 5 + best block | 5 | 185 | 79 | 87 | 463 | 568 | 723 |
| S7 without best symbol (191 single-symbol pass) | 212 | 383 | 70 | 87 | 559 | 625 | 774 |
| S8 stand-in (from 2021-01) | 73 | 470 | 90 | 97 | 654 | 711 | 822 |

- **S6 hardly binds once S1–S5 hold.** At T 0.54 every S6 variant gives the same count except "without the best 5% of trades"
  (zero edge, no costs: 10 → 3 of 1,000; edge05: 16 → 7; edge10: 53 → 35; + 0.05: 177 → 92). Best 1, 3, 5, 10 trades, best 1%,
  2% and best block change nothing or one or two strategies.
- **S8 stand-in:** every null has ≥ 50 trades from 2021-01, so the two readings (fewer than 50 passes / fails) give the same
  counts; dropping S8 changes the full rule by 0 to 2 in every cell. It is not calibrated by this run.

## 3. How much modest edge is kept (full rule, T 0.54, M0; worst mode in brackets)

| population | n | net R per trade, median | achieved Sharpe q25 / median / q75 | kept | Sharpe of those kept, median |
|---|---|---|---|---|---|
| edge05 planted | 100 | +0.052 | 0.36 / 0.59 / 0.88 | **16 (14)** | 0.88 |
| edge10 planted | 100 | +0.105 | 0.58 / 1.12 / 1.85 | **53 (50)** | 1.62 |
| no costs + 0.02 R (arithmetic) | 1,000 | +0.018 | −0.05 / 0.23 / 0.49 | **49 (27)** | 0.72 |
| no costs + 0.03 R (arithmetic) | 1,000 | +0.028 | 0.05 / 0.34 / 0.62 | **92 (65)** | 0.80 |
| no costs + 0.05 R (arithmetic) | 1,000 | +0.048 | 0.23 / 0.55 / 0.90 | **177 (140)** | 0.96 |

- Across T 0.30 → 0.80: edge05 20 → 9; edge10 55 → 48; + 0.03: 109 → 46; + 0.05: 197 → 125 (all of 100 or 1,000).
- **What is kept is the luckiest part:** the kept strategies' median Sharpe is 0.3–0.5 above their population's median. Any
  shortlisted Sharpe is inflated by selection and needs shrinking at the portfolio stage (as the draft says).
- **By trades a year** (+ 0.05 R, M0, T 0.54): under 50: 60 of 314 (19%); 50–150: 95 of 434 (22%); over 150: 22 of 252 (9%).
  Fast strategies with a small edge per trade fail S5 (30 of 252 pass it alone) and S3, whatever their Sharpe (median 1.02).
  Under 50 a year, + 0.03 R: T 0.30 keeps 49 of 314, T 0.54 keeps 33, T 0.80 keeps 6.

## 4. Watchlist (net R > 0, ≥ 100 trades, ≥ half the blocks positive, full rule failed; T 0.54)
- Random at real costs: 31 of 1,000 (worst mode 16). **Random with costs removed: 418 of 1,000** (worst mode 318); under 50 trades
  a year 127 of 314. Edge05: 71 of 100; edge10: 40; + 0.05: 670 of 1,000.
- So **the watchlist's own conditions are met by about four in ten zero-edge strategies** once costs are not in the way: it does
  not separate edge from no edge. It changes little with T (403–425 of 1,000 across T).

## 5. S5 was computed, not run: how good is that
The trade files hold each trade's spread and swap cost, not a fill at a 1.5 × spread. S5 here = net + 0.5 × spread cost
(+ 0.5 × swap for class B and C), profit factor ≥ 1.05. Checked against the **933 stored stress-cost runs** that have a base
run of the same job, engine and data (63 ideas, mostly planted): profit factor difference (approximation − run) median +0.009,
5th–95th percentile −0.025 to +0.29; **the 1.05 bar agrees in 96%**; the approximation passes where the run fails in 30 cases
and the reverse in 8. So S5 here is slightly lenient: the S5 counts above are, if anything, too high.

## 6. What is and is not comparable to a fixed paper rule
**Comparable:** the window (the same 2016-11 → 2024-12 a pilot card is judged on), FTMO costs from the same cost model, the
default path with nothing selected (as a fixed rule), the engine's own G1 / G2 code for S1–S4, S6 (block, best 5) and S7, and
every news mode.
**Not comparable, or only partly:**
- **The entries are random on the null card profiles** (mostly m15 / h1, 1–4 FX, index and metal symbols, fixed stop and exit
  multiples). A paper rule's trades a year, holding time and stop size differ; spread cost in R, and so S3 and S5, depend on
  those. Read the **under-50-a-year** rows for a slow paper rule; that bucket has 314 random strategies and 35 / 40 planted.
- **One try per strategy.** If pilot cards get amber variations or more than one version, each extra version is another try;
  the rates above are per version tested.
- **The planted edges are a constant per trade, every year** (no decay, no regime). Real edges are uneven, so the S4, S6 and S8
  pass rates of populations 3 and 4 are optimistic. Population 4 adds the constant to every trade, which also turns small losses
  into wins and lifts PF mechanically.
- **S8 cannot be calibrated** (no paper sample end); the stand-in is not binding on these nulls.
- **S7** passes all single-symbol strategies (191 of 1,000 random, 10 / 19 planted), as G2 does.
- **The worst-mode rows** require all four modes; a card naming fewer modes sits between the M0 and worst-mode rows.
- **No screen.** The draft's §3.5 says the nulls went through the screen first; here every default path is judged with no
  screen, so these are rates per fixed rule tested, the comparison the gatekeeper asked for.
