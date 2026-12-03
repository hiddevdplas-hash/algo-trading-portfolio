# Sceptic review: literature pilot draft v2 (`gatekeeper/LIT-PILOT-DRAFT.md`, commit `ea17235`)

Reviewed 30 Nov 2026, cold. Read-only: no file written in the project, no engine job, no backtest, no data after 2024-12-31, `runs/sealed/` and `~/cAlgo/Exports/` not touched. Real tests: 94.

**Bottom line.** The direction is sound and the draft is honest in many places. v2 is not committable as written. It has one wrong number source, one misstated existing requirement, several undefined terms, and three real holes: beta and carry are not screened, a published effect that died is admitted far more often than the quoted 1%, and the watchlist plus the "portfolio stage" form a soft route around the bars. All can be fixed by wording, plus one written answer from the engine owner.

## What I read and what I ran

- **Read:** the draft in full; `null/SHORTLIST-CALIBRATION.md`, the plan, the script in full, and every count in the JSON that the draft quotes; `DESIGN.md` §6–7, A10, A11, A12, A23 in full, A24 part A, A26; `engine/thresholds.json`; `engine/pipeline.py` 120–250; `engine/runner.py` (A20 check); `ledger/README.md`; `lanes/LITERATURE.md`; `ideas/TEMPLATE.md`; `BRIEF-2026-11-30.md`; `concepts/RATINGS-EVIDENCE.md` rows 1–27; one evidence note; git log and file times.
- **Own arithmetic,** on the stored null trade files only (M0, the engine owner's own loader and bar functions, nothing written to the project). The scripts are:
  - `<scratchpad>`
  - `<scratchpad>`
- **Not verified:** whether the runner can run two versions of one card without an engine change; `null/REPORT.json`; ratings rows 28–67; the cost table beyond its h1 headline.

## Checks that came out clean

- **The draft's 3.5 numbers match the JSON.** Zero edge 0 / 10 / 2 / 3 at T 0.54; the T rows; kept edge 16 (14), 53 (50), 49 (27), 92 (65), 177 (140); watchlist 418 and 31; the S5 check 96% of 933, 30 against 8. My own re-run of the hard case gives 11 without the S8 stand-in and 10 with it, as the JSON says.
- **Order of the calibration.** Plan file 22:31:35, script 22:35:49, result 22:36:17, report 22:37 (file times and commits agree). The T grid, the buckets and the S6 variants were fixed in the plan. The script has an `--out` option, so an earlier trial run to another path cannot be excluded. It matters little: nothing was tuned by the script, and the data are nulls.
- **The walk-forward fault (section 2 item 7) is described correctly.** `wf_pick` keeps a trade when `entry_t` is in the training window (`pipeline.py:170`) and sums its final P&L (`:173`). A trade that enters before the cut-off and exits after it brings test-window P&L into the pick. The function spans lines 161–179, not 161–170. `wf_stitch` takes test trades by entry, so nothing is counted twice. Keeping the pilot fixed-rule avoids the fault.
- **The count.** Two rows per card, both in k, is conservative for the luck bar (P and A are correlated, so their effective count is below 2).
- **The locked period** is not touched by anything in the draft as written today. The risk is in what 3.7 announces (question 1).

## Answers to the ten questions

### 1. Does the shortlist weaken G1, or open a back door?

Not on paper. In practice there are four leaks.

1. **3.7 announces a second route to the locked period.** "The locked period is opened once, for what that stage selects." That is a locked open without G1's luck bar at k = all rows (about 1.17 at k = 106). Process 2 built such a route with sealed member results, a matched null and its own luck bar. Here every strategy's result is seen, unsealed, before the portfolio rule is written. The draft's own number: kept strategies have a median Sharpe 0.3–0.5 above their population. A portfolio picked from them has no valid in-window test at all.
2. **"Before combined results are seen" protects little.** Once each daily stream is known, the combined result is one sum away. The draft already lists P and A "with their correlation".
3. **The watchlist is the soft door.** A version that fails S1–S8 is still "looked at again at the portfolio stage". Then S1–S8 are not bars. 42% of zero-edge strategies meet the watchlist's conditions once costs do not help.
4. **"If it ever goes for candidate" is an after-the-fact choice.** The clean form: every pilot version's report prints its G1 result at k = all real rows, mechanically. Nothing else can move it.

Also missing: a sentence that no shortlist or watchlist entry goes to a demo, a bot test, an evaluation or a cBot build.

**Names.** "Shortlist" already means the paper list `lanes/literature-shortlist.md`. "Watch list" already means A12's IC list. Two meanings each will blur reports.

### 2. Is 0.54 defensible?

**The source line is wrong.** The frozen process-1 luck bar at k = 1 is 0.354 × 1.645 = **0.582**, since A11.4 set μ0 to 0. 0.542 was A10's value with μ0 = −0.039, now superseded. 0.544 is the basket bar (σ0 0.331). The engine's bar also scales with √(8.17 / years) and with √VR for serial correlation. A flat 0.54 drops both. A DE40-only route with 1.3 years would face 0.54 instead of about 1.46.

**Empirically 0.54 is still about the 96th percentile of one costless zero-edge strategy** (S1 alone passes 42 of 1,000). So the choice is defensible as a triage filter. It is not a multiplicity-adjusted bar. For scale, the same formula gives 0.85 for the best of 6 and 0.93 for the best of 12, and 1.17 at k = 106.

**False-admission arithmetic I accept.**

| case | per version | over 12 versions |
|---|---|---|
| Random entries at real costs | 0 of 1,000 (upper limit 0.37%) | under 0.05. **Not the reference**: a paper passes a cost check first |
| Random entries, costs removed (hard case) | 10 of 1,000 = 1.0% (upper limit 1.8%) | 0.12 expected; about 6–11% chance of at least one |
| Same, slow bucket, among those with ≥ 200 trades | 3 of 211 = 1.4% (4 of 211 = 1.9% without the stand-in; upper limit 4–5%) | 0.17–0.23 expected; up to about 0.5 |
| **A published effect that is real inside its sample and dead after** (my arithmetic below) | **6% to 19%** | **0.7 to 2.2 if every paper is of that kind** |

**The last row is the case the user asked to keep apart, and the draft has no number for it.** I added a constant edge to the costless nulls before a sample end and nothing after it. Admitted by the full rule with S8 as drafted, of 1,000:

| sample end | +0.05 R inside, 0 after | +0.10 R inside, 0 after | +0.05 R throughout (real) | +0.10 inside, +0.05 after |
|---|---|---|---|---|
| 2018-12 | 31 | 66 | 179 | 241 |
| 2020-12 | 61 | 131 | 177 | 288 |
| 2022-12 | 91 | 187 | 168 | 320 |

A dead effect with +0.10 R in a sample ending 2022 is shortlisted **more often (18.7%) than a real, lasting +0.05 R edge (16.8%)**. So a shortlist entry separates a rule from random entries at about 15 : 1. It separates a lasting edge from a dead published one at about 1 : 1 to 3 : 1. This is the same finding as A23's "1.7 : 1".

**The "under 50 trades a year" bucket is a partial stand-in only.**
- Its median hold is 20 hours (90th percentile 8 days). The entries are random and two-sided (long share 50%). The exits are fixed multiples.
- 103 of its 314 strategies have under 200 trades and cannot pass S2 at all. The honest base is 211. A paper rule under 24.5 trades a year is shut out by S2 whatever its edge.
- **S5 is inert there.** The slow bucket admits 4 with S5 and 4 without it. The draft's sentence "what binds is the cost stress and the profit factor" holds for fast strategies only. For a slow rule S1 is nearly the whole test.
- **It says nothing about a long-biased rule.** Worker 2's topic is indices and gold. Buy-and-hold on US500 over the window has a Sharpe near 0.75. A rule that is long a random 30% of the time has an expected Sharpe near 0.41, and clears 0.54 about **36%** of the time from drift alone, against 4% for a two-sided null. The shortlist has no drift bar, no side bar and no "positive swap set to zero", though G2 has the last two and A18 has a frozen drift definition (over 65% one-sided on an index or metal).

### 3. The best-trades bar

- **It is not new.** G2 already has "without the best year, and without the top 5 trades: still positive" (`DESIGN.md:361`). The calibration says it used the engine's own code. The draft's "new" label is wrong.
- **Keep it.** It costs nothing on the planted edges. It is inert on the nulls because their exits are fixed multiples, so no trade can be very large. A trend rule with a trailing exit is where it will bite. The nulls cannot calibrate that.
- **A cheap strengthening:** "the best 5 trades or the best 2% of trades, whichever is more". Hard case 10 → 7 (my run of both together: 11 → 8). Planted 16 → 16 and 53 → 53. +0.05 R costless 177 → 163. I agree the 5% form removes edge as fast as noise.
- **Missing for "unusually good trades":** a multi-symbol rule can put seven index trades on one day, so "best 5 trades" can be one event. "Without the best 5 trading days" would cover that. It is not calibrated, so I list it for the user, not as a condition. Report lines without 2020-02 → 2020-04 and without 2022 would help too.
- **The larger gap is not lumpiness.** It is beta and carry (question 2).

### 4. Section 0 and S8

Section 0 is the best part of the draft. The three kinds are defined correctly and "judged window" is the right name. It can still blur in five ways.

1. **Which sample end.** A card has several sources. If the worker cites a 2012 paper (sample to 2009) and knows a 2023 replication (sample to 2021), the whole window counts as "after the paper" and S8 is empty. My table shows it: with a 2018 end S8 removes nothing. The rule must be: **the latest sample end of any source cited on the card or in any evidence note on that concept row, replications included.** It is written before the run, read from the card's first commit, and checked against the paper by someone other than the worker.
2. **S8 as drafted is a coin toss.** "Net R above 0 on 50 trades" is passed by about half of dead effects. It cuts the dead +0.10 R case from 297 to 187. A stricter form does more for little cost:

   | S8 form (sample end 2022-12) | dead, +0.10 inside | real, +0.05 throughout | half kept (+0.05 → +0.025) |
   |---|---|---|---|
   | as drafted | 187 | 168 | 131 |
   | net R per trade after the sample at least half of the value inside it | 74 | 133 | 90 |
   | t of at least 1 after the sample | 71 | 117 | 75 |

   The half-decay form uses the lane's own anchor (McLean and Pontiff, in `lanes/LITERATURE.md`).
3. **The adaptation.** For version A the months after the paper are not "paper did not see". The model that writes A knows them. A's split should carry the mark on every line.
4. **The 2014-11 → 2016-10 trades.** If the run is a normal screen row, it covers the full period and gives a zone. Those two years are seen and the draft does not say what they are.
5. **Papers with data after 2024.** Worker 2's sources (recent arXiv) will include samples through 2025. Such a paper has no months after its sample, and its parameters carry locked-period knowledge (A1). The draft has no rule. It should stop them at triage.

S8's count must say in which news mode the 50 trades are counted and that the split is by entry date.

### 5. Paired cards

- **Two counts are enough for k.**
- **"Each judged alone" is mechanical, not free of selection.** If exactly one version qualifies, the card goes forward on the better of two tries. That is fine if stated: the rate per card is up to twice the rate per version.
- **"One strategy with two forms" defers a choice.** Which form trades later? Name the primary version on the card before the run.
- **P is already an adaptation.** Papers rarely state a stop, a timeframe or a sizing rule. The engine needs a broker-side stop, and the stop sets R and the cost in R. Without a fixed convention for those open choices, P has many paths, chosen by a model that knows the period.
- **"If A beats P no more often than chance, adaptations stop" is not testable at six pairs.** By chance A wins at least 5 of 6 in 11% of pilots, and 6 of 6 in 1.6%. If A truly wins 70% of the time, it gets 6 of 6 only 12% of the time. Also "beats" is undefined. And A is written with hindsight on 2016–2024, so A beating P in the window is the expected result even with no forward value. A24 says the same: a 0.2 Sharpe difference gives t of 0.3–0.9 on our history. Only data after 2024 can answer this.
- **Order of the reviews.** Both versions should pass the look-ahead review before either is queued.

### 6. Starting from the 123 notes, and where the workers sit

- **The notes themselves are clean.** They were written blind and checked blind. 0 of 127 files name a card or a test of ours.
- **The choice among them is not.** The gatekeeper and the user know which concept rows carry our positive results. `BRIEF-2026-11-30.md` lists them as the sibling-barred rows: 12, 13, 22, 23, 26. That bar exists for baskets only. Under this draft a "new paper" on exactly those rows can be carded. The flag "earlier card on this concept and market group: yes" shows the draft expects it. A flag does not undo selection with a known sign. It also reopens "red is final" by another name. "Duplicate" is not defined anywhere in the draft.
- **"Do not open ledger / batches / runs" is not enough.** A worker in the project folder also meets:
  - `DESIGN.md`, which it must read: A23's "Why" prints the five literature h1 Sharpes and names IDEA-2012 as amber and positive after costs;
  - `concepts/TAXONOMY.md` (card ids beside concepts at line 55; "the 7 red profile cards" at line 77);
  - `STATUS.md`, `LOG.md`, `DIGEST.md`, the brief, `gatekeeper/IC-WATCH.md`;
  - the status field of all 85 cards;
  - the project memory, which loads by itself.

  The draft borrows A24 part A's limits for the adaptation but not its condition that the writer is blind to every result. Then "not from any result of ours" (section 2 item 1) cannot be checked.
- **A prepared folder is needed.** The script and the precedent exist (`gatekeeper/basket_prep.py`; evidence lane, A23 item 10). Contents: the notes, the cost table, the card template, the strategy API, the brief, the duplicates list without results. Cards and modules come back by the script.
- **Triage order.** "At most 40 notes" leaves the worker to choose which 40. A23 item 12 fixed a reading order by rule. The pilot should too, or log each choice.

### 7. The calibration and the draft's reading of it

The method is what it says. Overstated or missing in the draft's reading:

1. **The real-cost row leads the table.** It is not the reference for a rule that has passed a cost check.
2. **"Where a paper rule mostly sits"** oversells the slow bucket (question 2).
3. **"At 12 tests about 0.1 false entries"** holds for random entries only. The decayed-paper case is 6–19% per version.
4. **Power.** "1 in 6 at +0.05 R" comes from a constant edge in every trade and year. In R terms, a published Sharpe of 0.3 at 40 trades a year is about +0.036 R. A true Sharpe of 0.3 clears S1 alone 25% of the time. Expect 10–15% kept for a typical published effect, before decay. The draft's "an empty shortlist is the likely outcome" is right and should stay prominent.
5. **The S5 approximation** was checked mostly on planted strategies over the whole stored period. Its error is one-sided in the tail (95th percentile +0.29 in profit factor). It is lenient, so false-admission counts are if anything high and power a little high. Acceptable for a calibration. For a real pilot result the law must say whether S5 is this arithmetic or a real stress run. A real run is refused by the runner today without a G1 record (`runner.py`, A20 item 4), and it would add ledger rows, so "12 tests" would no longer hold.
6. **"Worst of the card's named news modes"** lets the card pick its own strictness. M0 alone admits 10; all four modes admit 2.

**The watchlist is not worth having as a status.** Zero edge meets it 42% of the time; a +0.05 R edge 67%. That is a likelihood ratio of 1.6. The draft says it "carries no evidence", and then gives it a second look at the portfolio stage. Keep the facts as a line in the report. Give it no status and no later use. One label is worth keeping apart: "replication only" for a version that passes S1–S7 with too few trades after the sample.

### 8. The continuation rule (1.5)

It is fixed in advance, so it is not a loop by itself. Three faults.

1. **The second test is met by noise.** "At least one version on the watchlist or shortlist": for costless zero-edge rules that is about 96% over six pairs. Even for random entries at real costs it is 17–31%. The decision then rests on the funnel counts alone. Say so, or require a shortlist entry.
2. **"1 time in 70" is overstated.** It treats 12 versions as independent. With six pairs it is 0.7^6 = 12%, about 1 in 8. The 9-of-30 base rate is for h1. Below h1 it was 4 of 50.
3. **"Without a fix we can name"** is an open door. After the pilot the natural "fix" is a looser card filter. The rule should say that a continuation changes no S-bar and no card filter on the pilot's results, and needs its own addendum and the sceptic.

### 9. Below one hour: are the "existing requirements" complete and right?

**No. The cost multiple is wrong.** The draft says twice the cost. The rules on record say three times:
- A23 item 4: "a measured move of at least 3 × its cost";
- the hold floor of 19 Nov in `lanes/LITERATURE.md`: no card with a median hold under 2 hours unless a source's measured gross move is at least 3 × the round-trip cost;
- A26 section 4 (parked): 3 × the median cost and 2 × the stressed cost.

So the draft's 2 × for sub-hour cards is a loosening, in the week after results showed 1 of 11 literature cards and 4 of 50 of all cards under h1 positive after costs. Section 5 item 3 also cites "A23's one hour or slower" for literature cards. A23 has no such rule for them; it paused the lane. The rule being relaxed is the hold floor.

**The draft's "hold floor" is the wrong rule.** "No more than 10% of trades under 2 minutes" is G1's safety bar. The lane's hold floor is the 2-hour rule above.

**Missing from the list:**
- overnight financing in the cost when a hold crosses 17:00 New York (a credit counted as zero);
- the proxy flag: FTMO's index, metal and oil spreads through the day are IC's pattern plus a flat add-on, so costs at the open, the close and the daily break are understated;
- averaged prices (VWAP, TWAP) as untradable, next to auction, fix and settlement;
- no entry or exit that must fall within 5 minutes of a high-impact release;
- class A flat before every market break of 2 hours or more (A8);
- a printed return from a sub-sample starting 2005 or later, and a trade-count floor (A26 section 4);
- a reason for m5 (card template), and the firm-feed check later (G3).

### 10. Section 5

1. **A bar change in disguise:** item 3, as above (3 × to 2 × below one hour).
2. **A route removed without saying so.** Under §6.3–6.5 and A18 a green screen earns tuning and an amber one earns three variations and an exit variation. The draft says "no amber variation in the pilot". That is stricter, and fine, but it must be listed as an override, and it must name A18. Otherwise someone will claim the budget for a pilot card after its result.
3. **How two versions run is not stated.** The runner knows the routes base and V1–V3, and V1 is an amber route. The card template has one rule set. Either this is an engine change (new hash, logged) or it is two cards. "Not changed: the engine" cannot be confirmed from the draft.
4. **Who computes S1–S8, and with what code.** No pipeline stage does. It needs a script committed and tested before the first job, as `ic_watch.py` was for A12.
5. **A cost to process 2, unstated.** Under A22 item 3 every pilot card closes its concept, symbol and timeframe for baskets, and a positive result bars its siblings. "Process 2 is left as written" hides that the pilot uses up the few concepts still open for a basket.
6. **Files missing from item 6:** `ideas/TEMPLATE.md` (versions, sample dates, flags, primary), `CLAUDE.md` (the new statuses; the isolated-folder rule if adopted), `ledger/README.md` if a route name is added, `lanes/FAMILIES.md`.
7. **The cost check for swing cards** ("twice the cost" from `cost-in-R.md`) leaves out swap. The table lists swap apart. An h1-sized stop on a US index long pays about 0.16 R a night.
8. **Small:** the draft is dated 2026-12-01 and was committed on 30 Nov; item 7's line range.

## Conditions

**Before commit (wording in the addendum):**

1. **S1's source and definition.** Remove "0.54 is the frozen luck bar for one test". Either (a) S1 is the engine's own luck bar at k = 1, which is 0.582 × √(8.17 / years) × max(1, √VR), or (b) 0.54 stays as an empirical choice with the correct source (42 of 1,000 costless nulls) and the same two scalings. State the Sharpe (the engine's daily Sharpe, entries 2016-11 → 2024-12). State the modes: a pass in each of M0, M2 and M3, never "the card's named modes".
2. **The decayed-paper case in the law.** Add the 6–19% arithmetic beside the 1%. Add the sentence that a shortlist entry separates a rule from random entries, not from a published effect that died.
3. **S8.** Sample end is the latest sample end of any source cited on the card or in any evidence note on its concept row; written before the run; read from the card's first commit; split by entry date; 50 trades in every scored mode. The user chooses the form (as drafted, or half-decay).
4. **Beta and carry.** Add: positive swap set to zero for class B and C (G2's rule, arithmetic on the trade file). Add: a version over 65% one-sided on an index or metal (A18's definition) is judged on its drift-adjusted stream, or cannot be shortlisted. Report each side's net R per trade.
5. **Watchlist.** No status and no later use. A report line only. Keep "replication only" as a label.
6. **Fence around the shortlist.** Add:
   - entries are seen results under any later rule (A12 item 4's wording), never clean;
   - no demo, bot test, evaluation or cBot build from the shortlist;
   - no combined stream, cross-card correlation or portfolio statistic before the portfolio addendum, which needs the sceptic;
   - the locked period opens only for a G1 candidate or under that addendum;
   - every pilot version's G1 result at k = all real rows is printed mechanically, and "if it ever goes for candidate" is deleted.
7. **Duplicates.** Define them: the pilot cards only a concept row × market group with no screened or closed card (list made by script, committed, read by the sceptic), as A26 section 5 did. Or, if the user wants those rows open, such cards are report-only and cannot be shortlisted.
8. **Paired cards.**
   - the primary version is named before the run;
   - a fixed convention table for what papers leave open (stop, timeframe, sizing), committed with the addendum and the same for P and A;
   - both versions pass the look-ahead review before either is queued;
   - the per-card rate is stated as up to twice the per-version rate;
   - replace "if A beats P no more often than chance, adaptations stop" with "the pilot cannot decide this; A against P is reported, not judged".
9. **Below one hour.** Restore 3 × (or record the user's choice of 2 × as a loosening, with the 1-of-11 and 4-of-50 figures beside it). Name the hold floor correctly. Add the missing requirements from question 9. Correct section 5 item 3's citation.
10. **Cost check.** The cost includes swap for the nights held, a credit counted as zero.
11. **Overrides and gaps listed in section 5.** No tuning, no amber budget and no A18 exit variation for a pilot card whatever its screen zone; what the 2014-11 → 2016-10 trades are; papers with data after 2024-12 stopped at triage (A1); the cost to baskets (A22 item 3); the files of question 10 item 6.
12. **Continuation rule.** Drop the watchlist from the second test, or say the test is met by noise. Correct "1 in 70" to about 1 in 8. Add: a continuation changes no S-bar and no card filter on the pilot's results, and needs its own addendum and the sceptic.
13. **Text corrections in 3.3 and 3.5.** S6 is G2's existing bar, not new. S5 is inert for slow rules. The slow bucket is 211 eligible strategies with a median hold of 20 hours, two-sided. The real-cost row is not the reference.

**Before the pilot starts:**

14. **Workers in a prepared folder outside the project,** made by the gatekeeper's script, without results; the sceptic greps it first. If the user keeps them in the project folder, every card carries the flag "adaptation written with result access: yes", and section 2 item 1's "not from any result of ours" is deleted.
15. **Triage order fixed by rule** (the table's order within each topic), or every choice logged with its reason.

**Before any test:**

16. **The engine owner's written answer:** how P and A run (stage and route names, engine hash changed or not); that k rises by exactly 2 per card; how S5 is computed (the arithmetic, stated as lenient, or a real run and its rows); whether the drift-adjusted stream is available for a process-1 card.
17. **The shortlist script** (S1–S8 and the new bars, the split by sample end) is committed and unit-tested before the first job. It reads the dates and the primary version from the card's first commit.
18. **Each card's sample dates, first public date and "locked period seen"** are checked against the paper by the gatekeeper before its job is queued.

A v3 with conditions 1–13 written in as given can be committed without another full review, once the user has decided the points below. Condition 14's folder check and conditions 16–18 still come before the start and before the first test.

## Decisions that are the user's

1. **S1:** the engine's luck bar at k = 1 (0.58, scaled) or 0.54 as an empirical bar. My view: the first. It reuses frozen law and costs little (hard case 10 → 8; +0.05 R kept 177 → 167; planted 16 and 53 unchanged at 0.60).
2. **S8:** as drafted, or the half-decay form. As drafted, a dead effect gets through about as often as a real small one.
3. **S6:** "best 5 trades and best block" as G2 has it, or with "or the best 2% of trades" added.
4. **Concept rows that already carry a result of ours:** barred from the pilot, or carded as report-only.
5. **Workers:** a prepared folder, or the project folder with the result-access flag.
6. **Below one hour:** 3 × as the record has it, or 2 × as a stated loosening.
7. **The watchlist:** dropped as a status (my view), or kept with no later use.
8. **Acceptance of the price:** with six papers the likely outcome is an empty shortlist, and a single entry is about as likely to be a dead published effect as a lasting edge. Only the locked period and live trading can tell them apart.

VERDICT: PASS WITH CONDITIONS
