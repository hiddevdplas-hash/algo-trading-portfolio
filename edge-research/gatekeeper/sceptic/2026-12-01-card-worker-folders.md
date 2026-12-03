# Sceptic on the two card-worker folders (A27 section 6 step 3), 2026-12-01

<!-- Saved unedited by the gatekeeper from the oos-sceptic run (Fable 5.2, read-only) on the folders built at commit 109f094. Everything below this comment is the report as written. -->

**Verdict: PASS WITH CONDITIONS** (for launching the workers on these folders). No leak of a result or card of ours found. One fix to the intake slices is needed before launch, and the user must decide on the card-source rule first, because the slices depend on it.

**What I checked, and how far.**
- Read in full: both `BRIEF.md`, `CONVENTIONS.md`, `EXCLUDED-PAIRS.md`, `TEMPLATE.md`, `STRATEGY-API.md`, `MANIFEST.md`, `RUN-LOG.md`, both `INTAKE.md`, and all prose of `cost-in-R.md` (its number tables by pattern).
- Evidence notes: all 74 are byte-identical to the project's checked notes in `concepts/evidence/`. I read 2 in full, every header row, and about 75 lines returned by a word sweep across all 74. I did not read every sentence of all 74.
- I did not run the tests, because they write cache files. Both scripts' `--check` ran clean, and the sources are committed unchanged at `109f094`.

## Findings

**1. MUST FIX BEFORE LAUNCH: the "open markets" column shows closed pairs as open on 6 note rows, and one paper sits with the wrong worker.**
- Cause: when a paper is also on the old shortlist, its markets from that list are merged in without the excluded-pair filter (`gatekeeper/literature_intake.py:170`, `:227-230`).
- Rows affected:

| slice line | paper | row | shown open, but closed |
|---|---|---|---|
| `Card-Worker-2/INTAKE.md:15` | Londono | 12 | US indices |
| `Card-Worker-2/INTAKE.md:19` | Moreira | 13 | US and EU indices |
| `Card-Worker-2/INTAKE.md:26` | Keloharju | 19 | US and EU indices |
| `Card-Worker-1/INTAKE.md:22` | Chen 2013 | 16 | USD majors |
| `Card-Worker-1/INTAKE.md:24` | Chen 2010 | 18 | USD majors |
| `Card-Worker-1/INTAKE.md:28` | Ferraro | 28 | USD majors, gold / silver |

- The slice header does say the column is "a word match, not a check". But on the other 62 note rows it is filtered, so a worker will trust it.
- A card on a closed pair breaks the user's own rule, and A27 step 4 lists no import check that would catch it.
- Wrong worker: Chen-Rogoff-Rossi 2010 (row 18) is open only on indices, gold and oil once the false "USD majors" is removed. A27's rule sends it to worker 2; it is in worker 1.
- Ambiguous: Koijen "Carry" (rows 9 and 18) compares text positions taken from two different notes. It is in worker 1; taking the earliest position across both notes gives worker 2.
- Fix: filter the merged markets by the note's own rows (or drop the column), then rebuild both folders. They are unused, so a rebuild costs nothing.

**2. FOR THE USER TO DECIDE BEFORE LAUNCH: the rule "every source of a card of ours is in neither slice".**
- Counts: 31 papers (37 notes) are sources of a card of ours.
  - 2 papers (2 notes) have every market closed anyway.
  - 3 papers (3 notes: `26-baltussen-2018`, `26-nagel-2012`, `5-Menkhoff-2012`) are closed on their own row; they look open only through the unfiltered merge of finding 1.
  - That leaves **26 papers (32 notes)** removed by this rule alone. The gatekeeper's count of 29 papers (35 notes) includes those 3.
- Of the 26, 12 are open only on JP225, JPY crosses or other FX crosses by loose word match. 14 papers (20 notes) have another open market.
- Without the rule, 15 would go to worker 1 and 11 to worker 2.
- My view: the rule is not needed for blindness, and it is not in the user's words. The user's rule is about concept-and-market pairs.
  - The excluded list plus the headline-market rule already stop most of the 26. Their headline market is the one we carded (Lucca, Boyarchenko, Lou, Etula, Brown, Lo, Zarattini, Moskowitz).
  - My estimate, not checked against the papers: five or fewer would survive to a card. Menkhoff 2012 on row 53 is one example.
- What the rule buys: triage slots. Restored, the note rows become about 49 (worker 1) and 45 (worker 2), against a cap of 40. In row order, the last 9 and 5 notes, all on high untouched rows, would not be triaged.
- A hole if the rule is kept: the workers hold no list of closed papers. A search can return one, and the worker will treat it as new. An import check by paper key is then needed before step 4.

**3. MINOR for launch, but needed before any test: a worker cannot compute the "latest sample end" as A27 section 0 item 2 defines it.**
- A27 says the latest sample end of any note on the concept row. The brief says any note on the row "in `evidence/`" (`BRIEF.md:92-94`).
- Worker 1 holds some but not all notes of the row on 14 rows; worker 2 on 13 rows. Row 1 is an example: worker 2 has 1 of 3 notes.
- A date set too early moves trades from "inside the paper" to "after the paper" in S8.
- Fix: the import script recomputes it over all 123 notes before the card's first commit, and the brief says so.

**4. MINOR: papers with no concept row skip the cross-market rule.**
- Rows from the old shortlist, PAPERS-WANTED and the blocked lists carry no row number, so the "rows 28, 31, 57 go to worker 1" test never fires for them (`literature_intake.py:91`).
- `Card-Worker-2/INTAKE.md:50` says "row 31" in its own text and is in worker 2.
- By title, lines 51, 56, 65, 70 and 72 are also pairs or lead-lag papers (gold-silver, commodities to stocks, commodity pairs, oil to stocks, WTI-Brent spread).
- All 5 note papers on rows 28, 31 and 57 are correctly in worker 1.
- These rows are used only if a search returns the paper. Fix in the same rebuild.

**5. MINOR: 40 papers are "unassigned", a class A27 does not have, and at least 3 are duplicates.**
- 237 rows: 58 in worker 1, 67 in worker 2, 72 closed, 40 unassigned (no market word in their text).
- Duplicates of papers already in a slice under another key: Daniel-Moskowitz "Momentum crashes", Asness "Value and momentum everywhere", Barbon "Gamma fragility". Two rows are blank "same paper" lines.
- So "papers on the intake list at the start" is overstated in the throughput report.
- Both workers could also pick up the same unassigned paper from a search.

**6. MINOR: the leak grep cannot see the lowercase form `idea_NNNN`.**
- `STRATEGY-API.md:140` keeps `strategies/idea_1001_x.py`, while `IDEA-1001` on line 139 was masked. A card 1001 exists.
- It shows a number only, no result. Mask it and add the pattern to the grep.

**7. MINOR (soft isolation): files point at project files the worker does not hold.**
- `TEMPLATE.md`: line 61 `rulebook/DESIGN-CONSTRAINTS.md` (Prop fit), line 23 `lanes/BASKET-WRITER.md` (slot words), line 29 `gatekeeper/literature-pilot/MINING-OVERLAP.json`, line 3 `ideas/cards/`.
- `TEMPLATE.md:3-4` also says "take the next free number in your range", which conflicts with `BRIEF.md:80`.
- `STRATEGY-API.md` names `OPERATIONS.md`, `engine/…` and `../data/series-2014-2024/`.
- Notes name `reports/…` (3 mentions in each folder), `RATINGS.md`, `BLOCKED.md`, and notes absent from the folder: 15 notes (19 mentions) in worker 1, 10 notes (12 mentions) in worker 2.
- None is an instruction to read, none is an absolute path, and `BRIEF.md:23` forbids reading anything else.
- Suggest one brief line: which template rows the gatekeeper fills, and that named files outside the folder are not to be looked for.

**8. MINOR (information): three things the user may not expect.**
- `papers/` is empty in both folders. The project holds no PDF (`papers-inbox/` is empty), so every full read needs a fetch or the PDF list.
- Each note carries its own evidence rating (weak, moderate). The ratings table is absent, as A27 requires; these are the blind lane's ratings of the literature, not results of ours.
- Isolation rests on the brief only. No settings file in either folder restricts reading, and the project and other lane folders sit beside them in `~/Projects`.

## Checked and clean
- **Contents:** each folder holds exactly the A27 1.1 item 1 list, plus `RUN-LOG.md`, `MANIFEST.md` and an empty `out/`. No ledger, report, card, verdict, ratings table, DESIGN, LOG, STATUS, digest, 30 Nov brief, taxonomy or memory. No hidden files or links.
- **Manifest:** 46 of 46 (worker 1) and 44 of 44 (worker 2) hashes match.
- **Leak grep:** 0 hard hits in both; 23 and 24 soft hits, all rule words in the template, the strategy interface, the brief and the cost table (`cost-in-R.md:15` is the screen rule). One number in a paper title.
- **Slices:** no card id, zone, verdict, R or Sharpe of ours, and no count of our tests. Statuses are only `note (checked)`, `note bounced`, `known (old shortlist)`, `blocked for the evidence lane: …`. Carded shortlist rows are absent, not marked.
- **Notes:** no result of ours. "The trend card" appears in 5 lines as taxonomy row wording; it shows a card exists on a row the excluded list already closes. No locked-period number: 6 notes flag `locked period seen: yes`, listings only.
- **Excluded list:** 112 pairs on 36 rows, identical to the project file, no ids or results.
- **Slices against the rule:** no paper and no note is in both folders. `evidence/` equals the checked notes of the slice (38 and 36). All 49 other notes are accounted for: 37 card-source, 12 all markets closed. All 68 note papers match the coded rule; the two that differ from A27's text are in finding 1. The card-source matches I sampled (18 cards) are real citations.
- **Brief against A27:** caps (40 / 8 / 3, 600,000 tokens, 6 papers, 12 rows including re-runs), triage order, full-paper rule, excluded list and headline-market rule, cost statement, the under-2-hours list with 3 × cost, P and A with at most two changes, primary version, fixed rules only, ADDED ASSUMPTION with the stop first, dates, locked-period rule: all present and consistent. The only gap is finding 3.
- **Triage order:** the ratings table runs in concept-row order 1 to 75, so the brief's "concept row number" is the same order.
- **Conventions:** word for word A27 section 2 items 1 to 3a, except the instrument-map pointer; the map equals `MATCH-AND-MAP.md` section 2.
- **Isolation:** nothing names the other worker's folder or project memory. `BRIEF.md:17` names `~/Projects/Algo Trading` as context only, and no file tells a worker to read a project file or offers a way to ask for results.
