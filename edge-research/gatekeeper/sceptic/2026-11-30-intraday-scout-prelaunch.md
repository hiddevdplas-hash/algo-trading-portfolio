<!-- oos-sceptic report, saved unedited by the gatekeeper 2026-11-30; reviewed: A26 as committed (27cfcb2), gatekeeper/intraday-scout/MATCH-AND-MAP.md, the scout-inputs script (uncommitted at the time) and the folder ~/Projects/Evidence-Scout-01 -->

# Sceptic review: intraday scout, pre-launch pass (2026-11-30)

*(oos-sceptic. Read-only: I wrote no file, ran no engine job, no backtest and no data check, read nothing in `runs/sealed/`, no data after 2024-12-31, nothing in `~/cAlgo/Exports/`. Read: `DESIGN.md` A26 (lines 2016–2179) and A2; `gatekeeper/intraday-scout/MATCH-AND-MAP.md`; `lanes/EVIDENCE-SCOUT.md`, `lanes/EVIDENCE-CHECKER.md`, the head of `lanes/EVIDENCE.md`; the commit diff of 27cfcb2; the uncommitted diff of `gatekeeper/basket_prep.py` and `gatekeeper/tests/test_scout_inputs.py`; every file in `~/Projects/Evidence-Scout-01`; all 85 cards' header, symbols, class and entry/exit lines; the 94 real ledger rows (recounted); `data-checks/cost-in-R.json`; `engine/sessions.py`; the docstring of `engine/costs.py`. Commands run: the leak grep, pytest, shasum, diff, and one in-memory call of `scout_brief()` that writes nothing.)*

## Verdict: READY AFTER FIXES (in the agent's own scale: BLOCK until fixes 1–9 are made; none needs a bar loosened, all tighten or clarify, and no scout note exists yet)

| question | answer |
|---|---|
| 1. Prior-card list | **FAIL.** 6 of the 19 "still new" pairs are wrong on clear cards, 7 more are doubtful, 1 pair is undefined. |
| 2. Instrument map and slot definition | **FAIL as committed** (no wrong mapping of the 39 symbols, but 5 ambiguities in the map and 4 in the slots that decide pass or fail). |
| 3. Built folder, script, tests | **PASS on cards, ids, results, verdicts, cost figures, bars, count, "still new" pairs. FAIL on one surviving project-state sentence, one brief error and one wrong cell in `SYMBOLS.md`.** Tests are structural only. |
| 4a. Swap in both bars | **PASS, two wording gaps** (which swap statistic; both-sides weighting). |
| 4b. Continuation | **PASS in A26; FAIL in the script's continuation brief** (three contradictory lines survive). |
| 4c. `S<class>` notes outside the ratings table | **PASS for S-notes; gap for the six reference outputs** (no name given; the existing import would put them in the ratings table). |
| 18 conditions carried | **All 18 are in A26, none weakened.** Condition 3 is formally met but nearly empty in practice (below). |

Facts confirmed: real ledger rows 94 (45 market logic, 28 literature, 18 public scripts, 3 your ideas), 80 ideas screened, 5 cards closed unscreened (IDEA-2003, 2010, 2018, 3007, 3010), 85 cards in all. `pytest gatekeeper/tests -q`: 28 passed. Leak grep on the folder: hard hits 0, soft hits 0. The folder's 11 file hashes match its `MANIFEST.md`. `BRIEF.md` is byte-identical to `lanes/EVIDENCE-SCOUT.md` below its rule line.

---

## 1. The prior-card list: FAIL

The list was built from my v1 table, which named examples, not a full sweep. A full sweep of the 85 cards finds these.

### Clear corrections (the card plainly shares the class and the group)

| class × group listed as "still new" | card missing | symbols, timeframe, state | why |
|---|---|---|---|
| **3 × metals** | **IDEA-1000** | XAUUSD, XAGUSD, m15, screened | LBMA gold AM and silver noon auction reversal. The class text names "the gold and silver price benchmarks". |
| **2 × FX** | **IDEA-3004** | EURUSD, GBPUSD, USDJPY, h1, class A, screened | fades a lone outlier bar: reversal within the day after a shock |
| 2 × FX | **IDEA-1034** | 7 USD majors, h1, out within 4 h, screened | fades one currency's jump |
| 2 × FX (in part) | IDEA-3012 | EURUSD, GBPUSD, USDJPY, m15, screened | intra-hour deviation fade, liquidity provision |
| **2 × indices** | **IDEA-1021** | JP225, STOXX50, m15, screened | enters against the move from the cash open when it exceeds k × the usual range. Listed under class 1 only; it is also a class 2 rule. |
| 2 × indices (in part) | IDEA-3011, IDEA-3009 | US500, USTEC, US30 m15; XAUUSD, US500, EURUSD h1 | fades on large-move days; swing-exhaustion fade |
| **4 × FX** | **IDEA-1015** | AUDUSD, NZDUSD, m15, screened | the card's own family line reads "session handover: foreign-hours move, home-hours liquidity". Listed only under row 29. |
| 4 × FX | **IDEA-1004** | EURUSD, GBPUSD, m15, screened | the Asian session's range read at the London open |
| **4 × oil** | **IDEA-2016** | XTIUSD, XBRUSD, m15, screened | day D's open-to-close move traded in session D + 1: "what one session's move says about the next" |
| 4 × oil | IDEA-1023 | XTIUSD, XBRUSD, m15, screened | Wednesday's New York move faded on Thursday's European morning |
| **1 × FX** | **IDEA-1006** | EURUSD, USDJPY, m15, screened | dealer option hedging into the 10:00 New York cut. The class text names "hedging of options by dealers". |

Result: **1 × FX, 2 × indices, 2 × FX, 3 × metals, 4 × FX and 4 × oil are not new.** Class 4 then has no new group.

### Doubtful pairs (the gatekeeper and user decide now, before any note exists; my advice is to list every one, since listing can only lower the count)

| pair | card | why it is arguable |
|---|---|---|
| 1 × oil | IDEA-1005 (XTIUSD, XBRUSD) | Friday position squaring into the close: a forced end-of-day flow, though not one of the three the class text names |
| 1 × metals | IDEA-1020 (XAUUSD) | long Friday afternoon into the close on hedge demand |
| 2 × oil | IDEA-1023, IDEA-2016 | shock-conditioned; one is a next-morning fade, the other a continuation (A26 section 5: direction variants count once) |
| 3 × indices | IDEA-1016 (US500, USTEC) | trades 16:00–16:30 New York through the closing auction and the old futures settlement; listed under class 1 only |
| 5 × metals | IDEA-1028 (XAGUSD traded, XAUUSD context, intraday) | silver against gold inside the day; a residual fade, not a strict lead-lag |
| 5 × FX | IDEA-1034, IDEA-1037 (EURUSD with GBPUSD context) | currency-strength indices; non-confirmation between siblings (1037 holds 24–72 h) |
| 8 × oil | IDEA-1027 (XAGUSD, XTIUSD, GBPUSD, h1, 1–3 days) | a daily range pattern with a multi-day hold, the same kind of card as IDEA-1025, which **is** listed. Either both belong or neither. |

**Undefined:** class 3 × FX appears neither as carded nor as new. By the rule as written a paper on a currency-futures settlement window or the option cut would be "new". State that class 3 × FX belongs to reference row 23, or list IDEA-1006 there.

**Firmly new after the sweep, 6 pairs:** 5 × oil, 6 × FX, 6 × metals, 6 × oil, 7 × metals, 7 × oil. If all doubtful pairs are listed, nothing else is new.

### Additions that do not change "still new" (completeness, and the calibration table)
- Class 1 × indices: IDEA-1007 (US500, USTEC; option-expiry dealer hedging), IDEA-1011 (US500, DE40, UK100; month-end rebalancing), IDEA-2018 (US500, US30; closed unscreened).
- Class 4 in part: IDEA-1038 (metals), IDEA-1024 and 1036 (indices), IDEA-1026 (XAUUSD, XTIUSD; prior day's value area read in the next session, a further oil card).
- Class 5 × indices: IDEA-1029 (UK100 from sterling), IDEA-1033 (US500, USTEC from the VIX).
- Class 7 × indices: IDEA-3005 (open outside the prior value area).
- Class 8 × indices and FX: IDEA-3008 (US500, USTEC, EURUSD), IDEA-3003 (US500, USTEC; conditioned on the first hour's range without being a breakout of it, the class text almost word for word), IDEA-3010 (closed unscreened).
- **Row 22: add IDEA-2007.** Its source is Bondarenko and Muravyev's European-open window, 01:30–03:30 New York, the same effect and hours as the Boyarchenko paper named for row 22. It is listed under class 4 only. The calibration table should show its screen beside Boyarchenko's rule, not only IDEA-1041's.
- Row 4: add IDEA-1009 (XTIUSD, XBRUSD; first hour continued to 14:00) and IDEA-3010. Row 30: add IDEA-3015 (XAUUSD, XAGUSD; Shanghai-open range break).

### Wrong class or group
None placed in a wrong group. Three are in one class where they belong in two: IDEA-1021 (1 and 2), IDEA-1015 (row 29 and 4), IDEA-2007 (4 and row 22).

### Can the class × market-group unit be gamed, or is it ambiguous?
- **Yes, by filing.** The match uses the class the scout filed the note under (`S<class>-…`). One rule can fit two classes: a weekend-gap fade in FX is class 7 (carded, IDEA-2014) or class 4 (listed as new). The scout cannot game it on purpose, since it sees no list, but chance decides.
- **Fix (required):** a rule is new only if no listed card shares its market group in **any** class the rule fits; and at step 7 the sceptic, who already opens the paper for every counted rule, also checks the rule against all 85 cards directly. At most a handful of rules will reach that step.
- The market group is that of the **traded** instrument (say so for lead-lag rules across groups).
- The groups themselves are coarse (all 28 pairs are one group, all 7 indices one) and that is conservative. Keep it.

---

## 2. Instrument map and slot definition: FAIL as committed

**The 39 symbols:** 28 pairs, 7 indices, 2 metals, 2 oils. All covered; no symbol maps wrongly. Store start dates in `cost-in-R.json`: DE40 2021-09-07, STOXX50 2014-12-01, XTIUSD and **XBRUSD 2017-07-17**, the rest 2014-11.

### Map: five gaps
1. **Leveraged and inverse ETFs are not excluded.** Class 1 is about leveraged funds; papers there print returns on 2× and 3× funds (and the row 30 authors' earlier paper uses TQQQ). A 3× fund's return against a 1× CFD's cost passes the 3 × bar three times too easily. Add: "a leveraged or inverse fund does not map".
2. **Are the tickers in brackets the whole list or examples?** "S&P 500 (ES, SP, SPX, SPY)" reads as complete; DAX, Euro Stoxx, FTSE and Nikkei name one future or none. Say "any future, cash index or unleveraged ETF on the index".
3. **ETF and cash-index opens and closes against section 4 item 2.** The official close of SPY or of the cash S&P 500 is set in the closing auction; most index papers measure to it. As written, whether "SPY 16:00 close from one-minute bars" is an auction price is a judgment made after the numbers are seen. Fix it now, either way, in one line. My advice: "a return measured to or from the official open or close of a cash index or an ETF is an auction price; a future's last trade or quote at the same clock time is not".
4. **Gold, silver and oil funds (GLD, SLV, USO), Shanghai gold, the dollar index:** not listed, so "no CFD" by the catch-all. Good, but say so by name; GLD papers are likely to turn up.
5. **FX direction.** The example is the wrong way round: CME yen futures are quoted in dollars per yen; "JPY per USD" is the spot convention. The rule must also cover spot papers that quote foreign currency per dollar or sign returns as dollar appreciation (Krohn et al. do). Direction only matters for the swap side; write "direction is taken from the paper's stated base and quote, for spot and futures alike".

Smaller: XBRUSD and STOXX50 lack their start dates in the map (XTIUSD and DE40 have theirs). Brent and WTI are mapped separately, which is right. Spot against futures gold is fine in basis points. DE40's 3.3 years is flagged; a qualifying DAX rule would meet the short-history rule at the card stage.

### Slot definition: four gaps
1. **A New York-clock table pools the wrong minutes for rules anchored elsewhere.** A 16:00 London rule sits at 11:00 New York most of the year and 12:00 in the gap weeks; a 09:55 Tokyo rule sits at 20:55 or 19:55 New York for about a third and two thirds of the year. A median taken per New York slot over ten years dilutes exactly the event minutes (cash opens of DE40, UK100, JP225; the London fix; the LBMA auctions) where the spread is widest. The fourth bullet ("each date's own slot") points the right way but a per-New-York-slot table cannot deliver it. Fix: the cost of a rule is computed from each date's own UTC time for the rule's stated zone (median and 75th percentile across those dates). Section 3's table can stay as a printed summary.
2. **No zone stated and no exchange** (spot FX, spot gold), or a fixed-offset zone ("GMT", "EST") used all year. Add: a fixed-offset zone is taken literally unless the paper says it adjusts for daylight saving; with no zone and no exchange the time is "not stated" and the rule does not count until the sceptic's paper check settles it from the text.
3. **Condition rules.** "The median over the slots in which the paper says it can trigger": say it is taken separately for the median bar and the stressed bar; say what holds when the paper names no window (the paper's stated trading hours); and say the exit slot of a stop or target exit is the median over the slots from entry to the latest exit. Note on the table that breakouts trigger when spreads are wider than the median.
4. **The 17:00 New York slot.** An exit at 17:00 falls in the daily break by the boundary rule. Use the last quoted slot before the break, and state that a position open at 17:00:00 pays the night.

Daylight saving by the tz database, date by date: correct. Entry and exit on different days: handled by slots plus nights, once item 4a's gaps below are closed.

---

## 3. The built folder, the script, the tests

### What the folder holds
`BRIEF.md`, `SCALE.md`, `NOTE-TEMPLATE.md`, `SYMBOLS.md`, `MANIFEST.md`, empty `BLOCKED.md` and `RUN-LOG.md`, empty `notes/` and `papers/`, five `reference-notes/`. No `.claude` folder, no hidden file, no memory folder for that path, no `CLAUDE.md` above it.

### Leak check: PASS, with one sentence to remove
- No card, no card id, no result, no verdict, no ratings table, no taxonomy report, no cost table, no cost figure of ours, no qualification bar, no count, no "still new" pair. Clean.
- The script removed the whole "What CFD price data can and cannot express" section from all five notes, and one sentence naming `cost-in-R.md` from the Baltussen note. I diffed each copy against `concepts/evidence/`: the removed text held every cost figure of ours (US500 "≈ 0.083 R … 1.5–2 bp", EURUSD "0.9–1.1 bp", "0.9 bp round trip") and nothing else was changed. No "my arithmetic" line against CFD costs survives. The two that survive are the papers' own arithmetic (Baltussen 2.7 bp a trade; Boyarchenko's futures tick).
- **Survives and must go:** `reference-notes/4-baltussen-2021.md` line 82: "The row's fit column already notes the 30-minute hold is under the hold floor." It names a column of the ratings table and a project rule, and tells the scout a 30-minute hold is unwanted, which contradicts its brief (holds from a few minutes).
- Survive, low risk, remove while rebuilding: "report 3" twice in `23-Krohn-2024.md` (lines 5 and 30); "a retail CFD spread is wider than EBS interdealer bid/ask" in `29-Breedon-2013.md` line 36 (no figure); "session B2 / B3" in `22-boyarchenko-2022.md`; names of other notes not in the folder (`notes/4-li-2022.md`, `30-holmberg-2013.md`, `29-Ranaldo-2009.md`, `23-Evans-2018*.md`).

### `BRIEF.md` against A26: matches, with two errors
- Order, the eight classes, one paper per class then seconds to 12, 600,000 stop, no early stop, the block's fields, `S<class>` naming, "nothing found": all as A26.
- It does not reveal the 3 × and 2 × bars, the 100 trades, the count needed, or any pair. It does reveal three thresholds through the block's fields (2005, 2 minutes, 5 minutes). Without a cost figure the scout cannot work out a verdict. Accepted, as in v1.
- **Error 1:** line 12 says `reference-notes/` holds "six checked notes"; it holds five (line 23 says five, correctly). A26 section 2 item 4 has the same slip.
- **Error 2:** the brief names S-notes but gives **no file name or form for the six reference outputs**. If the scout rewrites `4-baltussen-2021.md` with blocks under the same name, `checker-inputs` leaves it out (it skips any name already in `concepts/evidence/`) and `evidence-import` skips it too; the sixth note (`19-…`) would be imported into `concepts/evidence/` and read by `evidence_ratings.py`, against A26 section 2 items 2 and 5. Give them a name the ratings script ignores, for example `R<row>-<author>-<year>.md`, and say whether they carry a rating.

### `SYMBOLS.md`: accurate except one cell; no steering
- Start dates match the store. Classes and markets are right. It names no cost, no preference, no order.
- **JP225 reads 09:00–15:30.** The script takes the last row of `engine.sessions.CASH`; the close was 15:00 until 2024-11-05, so 15:30 is wrong for all but two months of the sample. Print "09:00–15:00 (15:30 from 2024-11-05); lunch break 11:30–12:30".

### Row 30's reference paper cannot be costed
Zarattini et al. 2024 was picked by the rule (latest sample end) and tests **single US stocks**; its own note says it tests no index, future or FX. Nothing in it maps to a CFD, so row 30's line in the calibration table is empty by construction, and the scout spends a 27-page re-read on it. See condition 3 below.

### The continuation path
- `--classes` and `--papers` are checked: classes within 1–8, papers at least the number of classes and at most 12; the Limits line states "Stop at 300,000 tokens", "no second papers and no other class"; no `reference-notes/` is built. That part is right.
- **But three lines of the first brief survive in the continuation brief and contradict it** (printed from `scout_brief([6,7,8], 3)`): line 12 "`reference-notes/` (six checked notes)" with no such folder; lines 25–26 "these eight classes … Second pass … until 12 papers in total are read"; line 42 "do not stop early: cover every class". A session can follow either instruction.
- The script cannot check that `--papers` equals 12 minus the papers already read, or that only one continuation is ever built. Both rest on the operator.
- If the first session reads out of order and fewer papers remain than classes, A26 allows a partial continuation and the script refuses. Harmless; say which holds.

### Tests: structural, not adversarial
- They prove the file list, the two token limits, the start dates, the refusals and the absence of nine words and `IDEA-nnnn`.
- **They would pass on a leaking folder.** The "0.0" figure check skips the reference notes; nothing plants a leak and asserts it is removed; `scout_reference_copy` is tested only on today's five notes; the surviving "hold floor" sentence passes; the continuation test does not look for the three contradictory lines; the JP225 cell is not checked.
- The leak grep (`cmd_grep`) finds card ids and zone words only. It is not a cost-figure or project-state check; my reading above is.

### The superseded folder
`~/Projects/Evidence-Scout` differs from `-01` only in four start dates in `SYMBOLS.md` and that file's hash. Confirmed superseded. It sits beside the real folder under a near-identical name; move it to the Trash on the user's word before launch so the session cannot be started in it.

### Process
The folder was built from an **uncommitted** script. Commit the script and tests, then rebuild; the manifest should come from committed code.

---

## 4. The three additions

### (a) Overnight financing in both bars; a credit set to zero: sound
- Consistent with A2 item 1 and G2 ("positive swap = 0"). Closes my v1 gap 4. No contradiction found.
- **Gap 1, decides pass or fail:** the engine's swap moves with policy rates (`engine/costs.py`: P × (carry − markup) / 365). On US500 the long swap was a fraction of a basis point a night in 2015–2021 and about 2 bp in 2023–2024. "The table's swap per night" names no statistic. Fix before the cost script: print the 2014–2024 median and the 2024 mean, and use the higher in both bars.
- **Gap 2:** "the triple-swap night counted as the table prints it". For a rule that holds every weeknight the average is 7/5 of a night per trade. Say so; for a rule on named weekdays, the actual nights.
- **Gap 3, a small loophole:** "a rule that holds both sides takes the mean". With the credit at zero, a rule that is long 95% of the time pays half the long swap. Wording: "weighted by the printed share of long and short trades; if not printed, the costlier side".
- A hold that crosses 17:00 only on some trades: use the paper's stated hold; if it varies, the longest.

### (b) One continuation: sound in A26
- It is bounded: unreached classes only, one paper each, inside the 12, no reference paper, no third session.
- **Wording 1:** make it non-optional. As written the gatekeeper could decide to run it or not after reading the first notes. "It runs whenever the stop came before every class had its first paper and papers remain; no cost is set against any note and the result script does not run before its notes are checked."
- **Wording 2:** 600,000 + 300,000 = 900,000 only if the first session stopped on time. "300,000, or 900,000 minus the first session's logged total if that is lower."
- **Budget, for the user:** the six reference re-reads are about 260 pages (Boyarchenko alone 98) before the first new class. A continuation is likely. That is allowed for, not a fault.
- The script's continuation brief needs the three lines fixed (section 3).

### (c) `S<class>-…` notes in `concepts/evidence/scout/`, outside the ratings table: sound for S-notes
- Verified: `evidence_ratings.py` reads only `concepts/evidence/*.md` and only names starting with a digit and a hyphen. An S-note cannot move a rating.
- **Gap:** the reference outputs (section 3, error 2).
- **Wording:** "a scout note is never cited for a rating or a basket member; a paper the scout read enters the ratings table only through an ordinary evidence-lane note."

### Added at the commit
- **`MATCH-AND-MAP.md`:** sections 1–3 above. Its rules "never copied", "not changed after the scout's notes exist" and "a correction is a dated line here" are right; use them now. `SCOUT_FORBIDDEN` in the script enforces the first.
- **`lanes/EVIDENCE-CHECKER.md`:** the added bounce is right in substance. Two limits: the checker's folder holds no template, so it cannot tell a **missing** block field from a complete block (a script check on the 15 field names must do that; the list `SCOUT_BLOCK` already exists in the code); and it is not told to bounce a block that carries the scout's own cost comparison, verdict or ranking.
- **`OPERATIONS.md` row and `CLAUDE.md` lines:** accurate against A26. Clean.
- **Not amending `lanes/EVIDENCE.md`:** correct. The prep script copies that file whole into every evidence-lane folder; the scout has its own brief and A26 lists the overrides. Nothing in `EVIDENCE.md` reaches the scout's folder.

---

## The 18 conditions in A26 as committed

All present, none weakened: 1 and 2 (section 5), 3 (6), 4 and 17 (3), 5 (4 item 4), 6 and 8 (1 and 4), 7 (4 item 2, widened to opening auctions and TWAP, which is tighter), 9 (7 and 8, option B), 10 (2 item 10), 11 (4 item 3), 12 (4 item 5), 13 and 14 (7), 15 (6 and 7), 16 (2 items 4–8 and the stated cost), 18 (2 item 1).

**One is hollow in practice: condition 3, the calibration table.** Its purpose was to test the yardstick on rules we have already screened. As set up, almost no reference rule can reach the cost comparison: Baltussen prints pooled, annualised figures and a 2000–2020 sub-sample (not 2005 or later); Breedon's sample ends 2007; Krohn's 2014–2019 figures are for a dollar portfolio, not one pair; Zarattini is single stocks. Only Boyarchenko prints a per-market figure for a late sub-sample (1.55 bp, 2011–2020). The pre-stated sentence will then not fire for a reason that says nothing about the yardstick. This changes no bar; see optional improvement 1.

**Nothing in A26 about its own expected outcome has changed my v1 estimate.** With 6 firm new pairs instead of 19, the chance of at least one distinct new qualifying rule is lower than the 1 in 4 I gave: about 1 in 6 (a judgment). The pairs left are pre-announcement drift in FX, metals and oil, gaps in metals and oil, and lead-lag into oil; event rules tend to fail the 100 trades a year.

---

## What is missing downstream, and whether it blocks the launch

| missing | needed by | blocks the launch? |
|---|---|---|
| A checker-inputs path for scout notes (must include same-named reference outputs; must not look only in `concepts/evidence/` root for "already imported") | step 5 | no |
| An import path to `concepts/evidence/scout/` (the existing `evidence-import` copies to the root) | step 5 | no |
| A script check that each scout block has all 15 fields | step 5 | no |
| The cost script (`cost-in-bp`), committed and read by the sceptic before it runs | step 6 | no |
| The result script: map, slots, conversions, the "new" match, the order rule, the calibration table | step 7 | no |
| A name and form for the reference outputs in the brief | the session itself | **yes** |

---

## Required fixes

**Before launch** (all as dated lines in `MATCH-AND-MAP.md`, or in the brief and script; a pointer under A26 section 5's table to the corrected list)
1. Correct the card list: add IDEA-1000 (3 × metals), IDEA-3004, 1034, 3012 (2 × FX), IDEA-1021, 3011, 3009 (2 × indices), IDEA-1015, 1004 (4 × FX), IDEA-2016, 1023 (4 × oil), IDEA-1006 (1 × FX); the completeness additions; IDEA-2007 under row 22; IDEA-1009 and 3010 under row 4; IDEA-3015 under row 30. Rewrite the "still new" line.
2. Decide each of the seven doubtful pairs and write the decision (my advice: list them all). Define class 3 × FX.
3. Add the matching rule: new only if no listed card shares the group in any class the rule fits; the group is the traded instrument's; at step 7 the sceptic checks every counted rule against all 85 cards.
4. Instrument map: exclude leveraged and inverse funds; say whether bracketed tickers are complete; fix the rule for ETF and cash-index opens and closes; name GLD, SLV, USO, Shanghai gold and the dollar index as unmapped; correct the FX direction sentence; add XBRUSD 2017-07 and STOXX50 2014-12.
5. Slot definition: cost from each date's own time in the rule's zone; the no-zone and fixed-offset rule; condition rules and stop or target exits; the 17:00 slot.
6. Reference notes: remove the "row's fit column … hold floor" sentence from the Baltussen copy; remove "report 3", the CFD-spread clause, the session labels and the names of notes not in the folder.
7. Brief (`lanes/EVIDENCE-SCOUT.md`): "five checked notes"; a file name and form for the six reference outputs that the ratings script ignores.
8. `SYMBOLS.md`: JP225 hours as above.
9. Commit the script and tests; add tests that plant a leak (a card id, a cost figure, a project-state sentence in a reference note) and assert it is gone; rebuild into a fresh empty folder; move `~/Projects/Evidence-Scout` to the Trash on the user's word. No new sceptic run is needed if the gatekeeper shows that the rebuilt folder differs from this manifest only in the lines named in fixes 6–8; otherwise I grep it again.

**Before a continuation is built** (if one is needed)
10. Remove the three contradictory lines from the continuation brief and test for them; state the token limit as the lower of 300,000 and 900,000 minus the first session's total; make the continuation non-optional when its condition holds.

**Before the cost check**
11. Fix the swap statistic (2014–2024 median and 2024 mean printed, the higher used); nights per trade for weekly and variable holds; the both-sides weighting.
12. The cost script computes a rule's cost from each date's own time (fix 5), is committed, and is read by the sceptic before it runs, as A26 section 3 already requires.

**Before the result table**
13. Scout checker-inputs, scout import to `concepts/evidence/scout/`, and the 15-field script check (all before step 5).
14. The result script, committed before any cost is set against a note; it applies the corrected list and fix 3.
15. The sceptic's paper check of every counted rule, extended to the direct check against all cards.

## Optional improvements
1. Calibration table: print both cost ratios for every reference rule that has any printed per-trade figure, whether or not it meets the 2005 and 100-trade conditions (reported, not deciding), so the yardstick is actually seen against the earlier screens. Consider naming a second paper for row 30 that tests an index or oil future (the Holmberg or Lundström notes), since the named one maps to no CFD.
2. Checker brief: bounce a scout block that contains a cost comparison, a verdict or a ranking.
3. Script: refuse a second continuation; record the first session's paper count so `--papers` is checked.
4. A26 section 2 item 4: "six named checked notes" should read five.
5. Add to A26 section 2 item 5 that a scout note is never cited for a rating or a basket member.

Files: `<repo>/DESIGN.md` (A26, lines 2016–2179); `<repo>/gatekeeper/intraday-scout/MATCH-AND-MAP.md`; `<repo>/lanes/EVIDENCE-SCOUT.md`; `<repo>/lanes/EVIDENCE-CHECKER.md`; `<repo>/gatekeeper/basket_prep.py` (uncommitted, lines 820–908); `<repo>/gatekeeper/tests/test_scout_inputs.py` (untracked); `<repo>/gatekeeper/evidence_ratings.py` (lines 112–114); `<repo>/engine/sessions.py`; `<repo>/engine/costs.py`; `<repo>/data-checks/cost-in-R.json`; `<repo>/ideas/cards/` (IDEA-1000, 1004, 1005, 1006, 1015, 1016, 1020, 1021, 1023, 1027, 1028, 1034, 2007, 2016, 3004, 3012 are the ones that change the list); `~/Projects/Evidence-Scout-01/` (all files; `reference-notes/4-baltussen-2021.md` line 82); `~/Projects/Evidence-Scout/` (superseded).
