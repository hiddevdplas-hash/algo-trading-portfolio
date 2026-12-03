<!-- oos-sceptic report, saved unedited by the gatekeeper 2026-11-30; reviewed: gatekeeper/INTRADAY-SCOUT-DRAFT.md v1 (uncommitted) -->

# Sceptic review: INTRADAY-SCOUT-DRAFT v1 (2026-11-30)

*(oos-sceptic. Read-only: I wrote no file in the project, ran no engine job, read no data after 2024-12-31, did not open `runs/sealed/` or `~/cAlgo/Exports/`. I read the draft, DESIGN A22–A25, `lanes/EVIDENCE.md`, `lanes/YOUR-IDEAS.md`, `CLAUDE.md`, the ratings table, `cost-in-R.md`, `engine/costs.py`, `basket_prep.py`, the card list and the 94 real ledger rows. Numbers from the ledger are recomputed inline; nothing saved.)*

## Verdict: PASS WITH CONDITIONS. Do not commit v1.

- Header facts hold: nothing started, the draft is uncommitted, 94 real rows.
- The draft is honest about the result-informed choice of "intraday" (1.2.1). That part is clean.
- Three things are wrong enough to stop v1:
  1. **The "2 or more" count has no unit and no check against cards already tested.** All six reference effects and seven of the eight new classes already have screened process-1 cards.
  2. **The cost comparison is by hour and by the scout's own lookups.** The effects live in single minutes (close, open, fix, daily break), where an hourly median is most wrong.
  3. **The stop rule is not binding** as written ("without a new decision by the user with this result in view").
- A v2 with the conditions below can be committed without another run. Conditions 1, 9 and 10 need the user's choice first.

## The three questions

### 1. Distinct mechanisms, and do the reference effects count?

**No reference effect should count.** Each of the six has been carded and screened in process 1, mostly with the paper's own rule:

| row | effect | cards screened (symbols, timeframe) | before costs, R per trade |
|---|---|---|---|
| 4 | intraday momentum | IDEA-2000 (US500, USTEC, STOXX50, m15); IDEA-2001 (US500, USTEC, m15, plus 2 amber variations) | −0.141; +0.053 |
| 19 | same-slot seasonality | IDEA-1019 (US500, DE40, m30) | −0.048 |
| 22 | overnight drift | IDEA-1041 (US500, USTEC, m30) | +0.002 |
| 23 | FX fixes | IDEA-2006, 2002 (EURUSD, GBPUSD, m15); 2004 (USDJPY, m5); 1022 (AUDUSD, NZDUSD) | +0.009; +0.005; +0.013; −0.145 |
| 29 | FX home-hours drift | IDEA-1018 (EURUSD, USDJPY, m15); 1015 (AUDUSD, NZDUSD) | −0.016; −0.073 |
| 30 | opening-range breakout | IDEA-0002 (six indices, m5, plus 1 amber); 2015 (XTIUSD, m5); 3013 (US indices, m15) | −0.019; −0.032; −0.055 |

- A23 item 2 says red stays final and closed ambers stay closed. `lanes/YOUR-IDEAS.md` refuses a re-skin. A reference rule that "qualifies" can therefore never be carded on those symbols.
- As drafted, two reference rules qualifying on paper would meet "2 or more" and open the card addendum with nothing cardable.

**The new classes have the same problem.** The class list is close to a list of what process 1 already tested:

| class | cards already screened or closed |
|---|---|
| 1 forced end-of-day flows | IDEA-1002, 1016, 1021, 1044 |
| 2 liquidity after a shock | IDEA-1003 |
| 3 settlement windows | IDEA-1001 (oil) |
| 4 session hand-over | IDEA-1008, 1013, 2007 |
| 5 lead-lag | IDEA-1013 in part |
| 6 before announcements | IDEA-2003, closed `unscreened (A23)`, revival all-or-none |
| 7 gaps | IDEA-3001, 3016, 2014 |
| 8 range and volatility states | IDEA-1025, IDEA-2001 |

- The scout cannot know this and must not. So the "already tested" check has to be a gatekeeper script run after the notes are checked, with the matching list fixed before the session.
- No count unit is given. A paper that prints one rule on 17 futures gives 17 scout blocks. US500 and USTEC from one paper would make "2".

**Recommended wording (replace the first two bullets of 1.6 and add to 1.4):**
> "The count is of **distinct new rules**. Distinct: one per mechanism class × market group (indices, FX, metals, oil), at most one per paper; hold, window and direction variants of one rule count once. New: no screened or closed process-1 card shares the class or reference row and the market group. The list of cards per class and per reference row is committed with this addendum (not in the scout's folder) and read by the sceptic; the match is made by script from that list. The six reference rows never count; they are reported in a separate calibration table."

**Use the reference rows as a check of the method, stated in advance:**
> "For each reference rule the report prints the script's verdict beside the screen's before-cost result. If a reference rule qualifies on paper where its screen was negative before costs, that is printed above the table of new rules."

This is the only place the scout's yardstick can be tested against what we already know, at no cost in k.

### 2. Does the cost comparison use the real windows, and show sensitivity?

Not yet. Seven gaps:

1. **Hour medians hide the minutes that matter.** The rules trade at 09:30, 15:30–16:00, 16:00 London, the settlement minute and the 17:00 New York break. Recommended: `cost-in-bp` by **5-minute slot** of the New York day, with half-spread at the entry slot and at the exit slot taken separately, plus commission.
2. **FTMO's hour pattern is measured for FX only.** `engine/costs.py` (docstring, lines 9–10) applies a flat add-on for indices, metals and oil. So an "FTMO cost by hour" for US500 is IC's shape plus a constant. FTMO's own widening at the index open, close and break is not in it. The table must say so per symbol.
3. **The 75th percentile is understated.** The add-on is median minus median, so p75 is IC's p75 plus a median add-on. It also "does not decide" in the draft.
4. **No stress.** G2 uses spread × 1.5. News slippage (one extra spread within 2.5 minutes of a release) and the swap for any hold across 17:00 are not in the ratio. On US500 the 2024 long swap is about 1.1 index points a night (0.162 R × 6.81), about 2 bp. That is the same size as the published overnight drift.
5. **Returns measured at a price a CFD cannot trade.** Draft 1.4's last paragraph lets a rule count when its only flag is "no auction" or "spread at the traded time". A return printed to the closing auction, a settlement price, a fix rate or a 30-minute VWAP "open" (the row 22 note says Lou et al. use one) is not achievable on a dealer quote. That should be a blocker, not a flag.
6. **The scout does its own lookups and conversions.** It picks the "nearest CFD", converts exchange time to New York hours (with daylight-saving shifts), and converts annual figures to per trade. Baltussen et al. print volatility-scaled returns. Long-short portfolio averages, per-leg figures and log returns are other traps. The blind checker sees only notes and the scale, never the PDF, so it checks that a table and page are named, not that the number is right.
7. **"3 × median" and A23 item 4 are different bars.** Item 4 asks for a *measured* move of 3 × the cost in `cost-in-R.md` on the card. The scout uses a *printed* return on another instrument against a new table. A scout pass does not satisfy item 4. If "measured" later means measuring on our data conditional on the signal, that is a test and counts in k.

**How strict is 3 × median?** From the ledger (before-cost edge against total cost, per screen):
- below h1: 1 of 50 cleared 3 × its cost (IDEA-1033, screen Sharpe 0.12);
- h1 and slower: 4 of 30 (IDEA-2008, 1039, 3017, 2017); best Sharpe 0.55; 0 passed G1.
- So 3 × is a futility screen, not a sign of an edge. With half the printed return lost after publication and spread × 1.5, 3 × median is exactly break-even (1.5 − 1.5).

**What 3 × means in bp (my arithmetic from the h1 column of `cost-in-R.md`, cost R × ATR ÷ a mid-sample price; the real table replaces this):**

| CFD | round trip | 3 × bar |
|---|---|---|
| US500 | about 1.9 bp (0.565 points at 3,000) | about 5.7 bp |
| EURUSD | about 0.9 bp (1.0 pip) | about 2.7 bp |
| XAUUSD | about 2 bp ($0.30 at 1,500) | about 6 bp |
| XTIUSD | about 11 bp ($0.075 at $70) | about 32 bp |

**Recommended wording for 1.3 and 1.4 item 3:**
> "1.3: cost per symbol per 5-minute slot of the New York day: half-spread at entry slot + half at exit slot + commission; median, p75, and median with spread × 1.5; swap per night printed separately and added when the hold crosses 17:00 New York. Per symbol the table states whether the FTMO slot pattern is measured or a flat add-on."
> "1.4 item 3: gross ≥ 3 × median cost **and** gross ≥ 2 × the cost at p75 with spread × 1.5, both at the rule's entry and exit slots. Reported beside it, not deciding: the ratio at half the printed gross. The script, not the scout, maps the paper's instrument to a CFD (a fixed map committed with the addendum) and the printed clock times and time zone to slots. `cost-in-bp.md` is **not** in the scout's folder; the scout gets a symbol list with trading hours only."
> "A printed return measured to an auction, settlement, fix or VWAP price is 'on paper only' and does not count."
> "A rule that qualifies only through the scout's own conversion is recomputed by script from the printed inputs. Before the table goes to the user, the sceptic opens the paper for every counted rule and checks rule, number, units and trade count."
> "Passing this is not A23 item 4's showing. The card addendum states how item 4 is met."

Taking `cost-in-bp.md` out of the folder also removes override 4 and the prep-script change, and the scout can no longer shape a conversion with the answer in view.

### 3. Exactly one new rule: can it come back for a backtest decision?

**Yes, legitimately, but only if fixed before the session. Not as v1 is written.**

- v1 says "fewer than 2: the route stops". Carding the one survivor afterwards is a bar change after the table is seen. The table is a selection result even though it is no test.
- **It is not selection on noise in our test.** The scout selects on printed numbers, blind to our data. The card then faces the full pipeline at k = 95. Two caveats: a paper whose sample covers 2014–2024 is "source overlap: yes" (A11.3), and a `locked period seen` mark carries through (A1). Rows 4 and 22 have such notes.
- **It is a bypass of A23 item 1 unless listed as an override.** A published rule carded by Claude is the paused literature lane. It must not be booked as "your ideas". Same point as my A26 condition 12.
- **"Stop there" must not mean the session stops early.** The scout does not know the bar and must not. The class order was written by a gatekeeper who has seen results, so an early stop lets the order pick the rule. The session covers every class; the count comes afterwards.
- **The "2" has no statistical basis.** It is an effort bar. "1 new" is as valid as "2 new" if chosen now.

**What one card is worth (G1 bar about 1.15, about 7 unseen years, sd of a Sharpe about 0.38):** pass chance about 4.5% at a true Sharpe of 0.5, about 35% at 1.0, about 82% at 1.5. Process 1's record is 0 of 80.

**To fix in advance, in this addendum (the user's choice between A and B; either is defensible):**
> "0 new distinct rules: the route stops. 
> **A:** 1 new: the route stops. **B:** 1 or more new: the gatekeeper may propose cards.
> At most 3 cards (1 under B with one rule). Order by script: the ratio against the stressed p75 cost, descending; ties by paper year, older first. Each card is the paper's rule as printed, lane 'literature (scout)', an override of A23 item 1 for these cards only, with source overlap and locked-period marks on the card, a placebo stated, and k = all real rows from 94. A failed card is final; the list is never topped up from the same table. The card addendum still gets its own sceptic review; it may tighten, never widen, what is fixed here."

## The other checks

**Overrides missing from 1.2**
- **A23 item 10** (folder contents): `reference-notes/` is new; Part 2's workspace drops `RATINGS.md` and `reports/`. Say so.
- **A23 item 11 and the note format:** notes are named `<row number>-<author>-<year>` and carry a "Concept row" field; the eight classes have no row and the folder has no table. State the naming, whether the notes enter `concepts/evidence/`, and whether they can move `RATINGS-EVIDENCE.md`. `evidence_ratings.py` parses row numbers.
- **`lanes/EVIDENCE.md` Rules:** `RATINGS-PROPOSED.md` at the session's end is dropped by Part 2 ("your last file is RUN-LOG.md"). Override 2 says no rating change on the six rows, but a new-class note still carries a rating.
- **`lanes/EVIDENCE-CHECKER.md`:** named only in passing in item 3; list it as its own override.
- **`OPERATIONS.md`:** the evidence-lane row (sessions a day, model) and A24 item 12's volume line.
- **A1:** add `locked period seen` to the scout block and to the script table. Three of the reference notes carry the mark.
- **A22 item 3 (copy rule), a cost not stated:** a later scout card closes its concept × symbol × timeframe for baskets.
- Not breached: A23 items 4, 6 and 13, CLAUDE.md's isolated-sessions rule, the locked period.

**Does Part 2 leak or steer?**
- No result is named. No number of ours appears.
- The class list is the gatekeeper's map of ground already covered (table under question 1). That steers toward tested ground, not toward winners, since those screens were negative. It is result-informed and 1.2.1 says so. Keep the sentence; add "seven of eight classes have a screened or closed card".
- "At most two papers per class" × 8 = 16 against a cap of 12: classes 7 and 8 starve by order. Fix: "one paper per class in order, then second papers in the same order until 12".
- The block's fields (2-minute hold, 5 minutes from a release, 5-minute bars) reveal three of the seven conditions. Harmless without the cost table; with it the scout can work out the verdict. Another reason to remove the table.

**Can the qualification be gamed?**
- By conversions and lookups: yes (question 2, gap 6).
- By splitting: yes (question 1).
- By "2010 or later": yes. A 1974–2020 sample passes on its tail with no recent figure. The FX and gold fixes were reformed in 2015. Recommended: "the figure used in condition 3 is printed for a sub-sample starting 2005 or later, in the paper or a checked replication; a rule with only a full-sample figure is reported and does not count."
- By "100 trades a year": pooled over 17 markets, 8 events a year pass. Recommended: "per market, as the paper's rule trades one market".

**Is 1.3 costs-only?** Yes, on these terms: the script is committed and read by the sceptic before it runs; it prints spreads, commission, swap, first dates and break hours only; no price change, range or volatility by slot; data to 2024-12-31 through the engine loader; `engine/costs.json` unchanged (same engine hash). With the table out of the scout's folder it need not run before the session, but its slot definition and the symbol map are committed before.

**Is the stop rule binding?** No. "Without a new decision by the user with this result in view" makes it a default. Recommended: "the route stops. Reopening needs a new dated addendum and a sceptic review; the 3 ×, the 100 trades, the count unit and the bar are not changed for this table." Also missing: what happens to "on paper only" rules (they do not count) and the budget overrun case.

**Budget.** Not realistic as written. The six reference rows hold 17 checked notes; "open the paper again" means up to 17 re-reads before the first new paper. With 12 new papers that is 29 full reads. At 20,000–40,000 tokens a paper read page by page (my estimate, not a logged figure) that is 0.6–1.2 million tokens against a 600,000 stop. The stop would cut the last new classes, the only part that can produce anything new. Fix: one named paper per reference row (six, listed in the addendum), or a separate session for the reference blocks.

## My expectation of the outcome

- **New distinct rules that qualify: most likely 0. One is possible (about 1 in 4). Two or more: about 1 in 10.** These are judgments, not computations.
- Why:
  - Daily rules print a few bp a trade. From memory, to be replaced by the scout's numbers: the last-half-hour rule about 2–3 bp, fix reversals 1–2 bp, overnight drift 1.5–4 bp. The 3 × bars are about 5.7 bp on US500 and 2.7 bp on EURUSD.
  - Rules with large moves per trade are event rules (pre-FOMC, leveraged-fund rebalancing on large-move days, jumps, gaps). They fail 100 trades a year or the release rule.
  - Oil needs about 32 bp a trade.
  - Our own base rate: 1 of 50 ideas below h1 cleared 3 × its cost.
- **The likeliest qualifier on paper is one already tested:** the noise-area intraday momentum paper (IDEA-2001's source, on SSRN, an allowed source). Its card ran on US500 and USTEC at m15 with two amber variations: +0.049 R after costs, Sharpe 0.53, closed. Without the "new" check, the scout's headline would be a closed card.
- The most useful product is the calibration table and a dated statement of how far published intraday returns sit below CFD costs. That is worth one session. It is not likely to yield a card.

## Conditions (numbered)

1. Define the count: distinct (class × market group, one per paper, variants once) and new (script match against a committed card list per class and row). Reference rows never count. *(Wording under question 1.)*
2. Commit that card list with the addendum, outside the scout's folder; the sceptic reads it before the session.
3. Add the calibration table and its pre-stated sentence for the six reference rows.
4. Cost table by 5-minute slot, entry and exit separately, with median, p75, spread × 1.5 and swap; state per symbol whether FTMO's pattern is measured or flat.
5. Decider: gross ≥ 3 × median **and** ≥ 2 × stressed p75 at the rule's slots; report the ratio at half the printed gross.
6. Remove `cost-in-bp.md` from the scout's folder and the cost lines from the scout block; the script maps instrument and clock times from a committed map. Drop override 4.
7. Returns measured to an auction, settlement, fix or VWAP price are "on paper only" and do not count. Replace 1.4's last paragraph.
8. Script recomputes every conversion; the sceptic checks every counted rule against the paper before the table reaches the user.
9. **User's choice:** A (1 new: stop) or B (1 or more new: cards may be proposed). Write the chosen line, the cap, the order rule, the lane label, the override of A23 item 1, k and "never topped up" into this addendum now.
10. **User's choice:** state how A23 item 4 is met for a scout card (printed return against the bp table, or a measurement on our data that counts as a test).
11. Recent-sample condition: a printed sub-sample from 2005 or later, or the rule does not count.
12. 100 trades a year per market.
13. Stop rule: delete "without a new decision by the user with this result in view"; use the wording above.
14. No early stop: the session covers every class; say so in 1.6.
15. Budget: one named paper per reference row or a separate reference session; one paper per class first, then seconds in order.
16. List the missing overrides (A23 items 10 and 11, the lane brief's `RATINGS-PROPOSED.md` and note naming, the checker brief, OPERATIONS, A1's mark in the block and table) and the A22 item 3 cost.
17. 1.3's script: committed and read before it runs; costs only; no price change, range or volatility by slot; data to 2024-12-31; engine hash unchanged.
18. 1.2.1: add "seven of the eight classes have a screened or closed process-1 card".

## May v1 be committed as is?

**No.** Conditions 1, 4–7, 9 and 13 change what counts and what happens next; committed as is, the "2 or more" bar can be met by rules that are already red, and the stop can be undone with the table in view. A v2 with the 18 conditions written in can be committed without another sceptic run, once the user has chosen on 9 and 10.

Files: `<repo>/gatekeeper/INTRADAY-SCOUT-DRAFT.md`; `<repo>/DESIGN.md` (A23, lines 1593–1765); `<repo>/lanes/EVIDENCE.md`; `<repo>/lanes/YOUR-IDEAS.md`; `<repo>/engine/costs.py`; `<repo>/data-checks/cost-in-R.md`; `<repo>/concepts/RATINGS-EVIDENCE.md`; `<repo>/ideas/cards/` (IDEA-2000, 2001, 1019, 1041, 2006, 2002, 2004, 1018, 0002, 2015 and the class cards named above); `<repo>/ledger/`.
