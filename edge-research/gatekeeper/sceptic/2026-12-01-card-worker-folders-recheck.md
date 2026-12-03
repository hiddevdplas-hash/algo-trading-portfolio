# Sceptic re-check of the rebuilt card-worker folders (A27 section 6 step 3), 2026-12-01

<!-- Saved unedited by the gatekeeper from the oos-sceptic run (Fable 5.2, read-only) on the folders rebuilt at commit d703cc5. Everything below this comment is the report as written. -->

**Verdict: PASS** (for launching the workers on the rebuilt folders, with the card-source rule as A27 has it). Nothing must be fixed before launch. Two things must be in the import script before any test (findings 1 and 2). Five findings are minor.

**What I checked, and how far.**
- Read in full: the earlier report, A27, the code diff `109f094..d703cc5`, `literature_intake.py`, both `BRIEF.md`, both `INTAKE.md`, `EXCLUDED-PAIRS.md`, and the head of `TEMPLATE.md`.
- Recomputed with my own read-only scripts: every slice row against the excluded list, the worker of every paper, the notes in `evidence/`, the manifests, the merges and the card-source counts.
- I did not run the tests (they write cache files); the log's "42 pass" is not verified by me.
- I did not re-read the 74 notes. They are byte-identical to the project's notes, which did not change between the two commits. I swept them again for leak words.
- Both scripts' `--check` and the leak grep ran clean. The slices in the folders equal the committed `INTAKE-W1.md` and `INTAKE-W2.md`. No tracked file is modified since `d703cc5` except the log.

## Status of the earlier findings

| earlier finding | status | evidence |
|---|---|---|
| 1. Closed markets shown open; wrong worker | **Fixed** | 0 of 78 note rows (68 checked, 10 bounced) show a market that the list closes on every concept row of the paper. All 6 rows named before are clean. Chen-Rogoff-Rossi 2010 is now with worker 2 (`Card-Worker-2/INTAKE.md:27`). Every one of the 136 slice rows has the worker the code gives it; no paper on rows 28, 31 or 57 is with worker 2. |
| 3. Latest sample end cannot be computed in a folder | **Partly fixed** | The brief now says the gatekeeper recomputes it at import (`BRIEF.md:96-99`). The import script does not exist yet. See finding 1 below. |
| 4. Papers without a row skip the cross-market rule | **Partly fixed** | 3 of the 6 papers named before moved to worker 1 (crude-oil stat arb, commodity pairs, WTI-Brent spread). 3 stayed with worker 2. See finding 4 below. |
| 5. "Unassigned" class and duplicates | **Partly fixed** | Unassigned 40 → 21. The three named duplicates are merged. List 237 → 229 papers. See finding 5 below. |
| 6. `idea_NNNN` not masked | **Fixed** | `STRATEGY-API.md:140` now reads `idea_NNNN_x.py`. The grep now catches the lowercase form. No `IDEA-dddd` or `idea_dddd` in either folder except the workers' own number ranges in `BRIEF.md:83`. |
| 7. Files named but not held | **Fixed** | `BRIEF.md:27-29` (do not look for them; gatekeeper-filled rows stay blank) and `BRIEF.md:84-85` (the brief's numbers replace the template's ranges). |

**Koijen "Carry"** (ambiguous before): now with worker 2, by the new rule "the note on the lowest concept row with an open market decides". The row-9 note names US indices first. This is a reasonable reading of A27, not a breach.

## Card-source rule: counts in this build (not re-argued)
- 72 papers are `closed to the pilot`: 60 are sources of a card of ours, and 12 are note papers with every market closed (12 notes).
- Of the 60 card sources, 31 have notes (37 notes) and 29 have none.
- Of the 31 with notes, 5 (5 notes) have every market closed on their own row anyway. **The rule alone removes 26 papers (32 notes)**: 15 would go to worker 1 and 11 to worker 2. 12 of the 26 are open only on JP225, JPY crosses or other FX crosses.
- Of the 29 without notes, 11 would otherwise be in a slice (5 to worker 1, 6 to worker 2); 18 name no market.
- The 49 project notes in neither folder are exactly these: 37 card-source and 12 all-closed.
- These match the earlier report's 26 papers and 32 notes.

## Findings

**1. MINOR for launch, needed before any test: the latest sample end still depends on an import script that does not exist.**
- Worker 1 holds only part of the notes on 14 of its 25 concept rows; worker 2 on 14 of 28.
- The brief's new line is consistent with A27 section 0 item 2 (the date is on the card before its first commit).
- The promise lives only in the brief and the log. A27 step 4 does not list it.
- What would settle it: the import script computes the date by script over all 123 notes, with a test, before the first card is committed.

**2. MINOR for launch, needed before any test: nothing stops a worker from carding a paper its search returns that the rule keeps out.**
- The folders hold no list of the 60 card-source papers, by design. A search can return one, and the worker will treat it as new.
- The 21 unassigned papers are in neither slice, so both workers could card the same one.
- The cost if it happens: one of a worker's 3 card slots is used on a card the import must refuse.
- What would settle it: the import script checks each card's sources by paper key against the project's full list and against the other worker's cards.

**3. MINOR: the cap of 40 does not say whether it counts notes or papers.**
- `BRIEF.md:32` says "40 notes or abstracts", as A27 1.2 does.
- Worker 2 has 41 notes on 37 paper rows. Counted by note, it stops one note short (row 64, `Card-Worker-2/INTAKE.md:46`) and never searches. Counted by paper, it has 3 slots for new papers.
- Worker 1 has 33 notes on 31 rows, so 7 or 9 slots.
- Either reading stays inside A27's cap. One brief line ("the cap counts intake rows") would make the two workers and the throughput report consistent.

**4. MINOR: three cross-market papers without a concept row are still with worker 2.**
- `Card-Worker-2/INTAKE.md:53` (gold and silver long-run relationship), `:61` (commodity futures as barometers of the economy), `:67` (oil predicting stock returns).
- Their titles hold none of the new trigger words.
- By A27's letter the cross-market rule names rows 28, 31 and 57 only, and these papers have no row, so this is not a breach.
- They matter only if a search returns them.

**5. MINOR: about three duplicates remain, all inside one slice or outside both.**
- `Card-Worker-1/INTAKE.md:53` holds two papers on one row (copied so from the old shortlist): a 2025 working paper and "Business Cycles and Currency Returns". The second is also on `:44`.
- `Card-Worker-1/INTAKE.md:59` ("Currency anomalies", discussion-paper version) is, by the blocked list's own words, the paper of the note on `:39`.
- Among the unassigned, the Halloween paper by Zhang and Jacobsen appears on two rows.
- No duplicate across the two slices. No row merges two different papers except `:53`.
- So "papers on the intake list at the start" (229, of which 136 in slices) is overstated by about 3.

**6. MINOR (information): two placements follow the code but may surprise.**
- "Momentum crashes" is with worker 1 (`Card-Worker-1/INTAKE.md:10`), because its note names currencies before indices.
- The currency-value note `11-Asness-2013.md` is with worker 2, because the paper's row-3 note decides.

**7. MINOR (carried over, unchanged):**
- `papers/` is empty in both folders.
- Isolation rests on the brief only; no settings file restricts reading.
- `mask_ids` has a duplicated `if code: return text` line (`basket_prep.py:505-510`). Harmless: the folders hold no code file.

## Checked and clean
- **No overlap:** no paper key and no note is in both folders. No duplicate key inside a slice.
- **Evidence folders:** `evidence/` equals the checked notes of the slice exactly (33 and 41, 74 in all). Each file is byte-identical to the project's note. No note of a bounced, blocked or closed row is present.
- **Merges:** all 11 multi-note papers are one paper each (same title and DOI or NBER number). The two Goulding papers, the two Baltussen 2021 papers and the two Menkhoff 2012 papers stay apart correctly.
- **Manifest:** 41 of 41 (worker 1) and 49 of 49 (worker 2) hashes match. Only `MANIFEST.md` itself is unlisted.
- **Leak grep:** 0 hard hits in both. 23 and 24 soft hits, all judged: rule words in the template, the strategy interface, the brief and the cost table (`cost-in-R.md:15` is the screen rule), and one number in a paper title (`evidence/58-hirshleifer-2003.md:5`).
- **Slices:** no card id, result, zone word, verdict or count of our tests. Statuses are only `note (checked)`, `note bounced (unchecked): read the paper itself`, `known (old shortlist)` and `blocked for the evidence lane: …`. The horizon, sample dates, stop reason and card columns are blank on every row.
- **Notes sweep:** no result of ours. "The trend card" appears as taxonomy row wording, as before. Mentions of 2025 or 2026 are `locked period seen` flags and listed titles, with no numbers.
- **Folder contents:** the A27 1.1 item 1 list plus `RUN-LOG.md`, `MANIFEST.md`, empty `out/` and empty `papers/`. No hidden file, no link, no path to the project, the other worker or the superseded build.
- **Excluded list:** 112 pairs on 36 rows, identical in both folders and to the project file.
- **Brief against A27:** identical in both folders except the first line, and identical to `lanes/CARD-WORKER.md`. Caps 40 / 8 / 3, 600,000 tokens, 6 papers, 12 rows with re-runs included: present. The three new lines (`:27-29`, `:84-85`, `:98-99`) contradict nothing in A27 and open no hole beyond findings 1 and 3.
- **Card numbers:** IDEA-2101 to 2103 and 2201 to 2203 clash with no existing card.
- **Shared files:** `CONVENTIONS.md`, `TEMPLATE.md`, `STRATEGY-API.md`, `cost-in-R.md` are the same in both folders.
