# Sceptic on the A28 commit and the Route A folders (A28 section 8), 2026-12-01

<!-- Saved unedited by the gatekeeper from the oos-sceptic run (Fable 5.2, read-only) on commit 5fcb91a and ~/Projects/Route-A-Worker-1 and -2. Everything below this comment is the report as written. -->

**Verdict: PASS WITH CONDITIONS** (for launching the two workers on these folders under A28 as committed). The commit matches what the user approved. The folders are clean of results, card ids and project files. Three things must be fixed or decided before launch; all three are small. Expect 0 cards as the likely outcome.

**What I checked, and how far.** Read in full: the `5fcb91a` diff of all 20 files; DESIGN A28; draft v3 (`b5689e6`) diffed line by line against A28; my v2 report; `route_a_targets.py`, `literature_intake.py`, `pilot_import.py`, `cmd_route_a_inputs`, `mask_ids`, the Route A test file; `lanes/CARD-WORKER.md`; `ideas/TEMPLATE.md`; `RATINGS-EVIDENCE.md` (every row's rating cell); every file in both folders except that I skimmed `cost-in-R.md` and `STRATEGY-API.md` (diffed against their sources instead). Read in part: A27 (the convention table and the re-enacted items as copied into `CONVENTIONS.md`), `pilot_shortlist.py` (caps, mark, pilot-row count). Recomputed with read-only scripts: the 25 pairs, the 240 / 237 merge, the two labels, the manifest hashes, the leak grep, the import matcher on made-up cards. I ran the four `--check` commands (all pass). I did not run pytest, so "each tested, 88 pass" is the gatekeeper's claim, not mine. Nothing sealed, nothing after 2024.

## Findings

**1. MUST FIX BEFORE LAUNCH. Ten "seen, skip" rows carry no title and no author, and two of them are the main card sources on target rows.**
- `REPEATS.md` has 10 rows whose "paper" column is just the key again (e.g. `REPEATS.md:148` `doi:10.2469/faj.v64.n2.11 | doi:10.2469/faj.v64.n2.11`; `:126` `doi:10.1017/s0022109022000783`). A28 4.2 promises "keys, titles and authors".
- These 10 are exactly the rows seeded only as "card source" (`literature_intake.py`, step 6, `paper=k`). So they are also the one place where the list tells a card source from a triaged paper: a row with no bibliography is a card source.
- Two matter directly. `faj.v64.n2.11` is Xu & McConnell (2008), "Equity Returns at the Turn of the Month": row 20, a target row for both workers, and the paper prints other countries. `s0022109022000783` is Bondarenko & Muravyev (2023), "Market Return around the Clock": row 22, a target row for both. Others: Melvin & Prins 2015, Ito & Yamada (NBER 22820), Caporale & Plastun 2017, Harvey et al. (NBER 33554). Four are arXiv ids a card only mentions in passing.
- The worker cannot match another version of these (no title, no authors). Nor can the import check: these rows have only the identifier as key, no title key, no author-year key. I tested a made-up card citing a different identifier and a title: no match. This is the pilot's leak (my v2 finding 3) left open for 10 of the 60 card sources.
- Cost if left: a worker spends its one card on a repeat and the milestone is lost on a refusal by hand, or not caught at all on an open market group.
- Also: `doi:10.3386/w33554` and `nber:w33554` are the same paper under two key forms; the script treats them as different.
- Fix: give the 10 rows their authors and title (the cards hold them), regenerate `REPEATS.md`, rebuild both folders. Then no row differs in form.

**2. MUST FIX BEFORE LAUNCH. The brief drops half of A28's genuine-trade rule, and that half decides 18 of the 25 pairs.**
- A28 2.4 (`DESIGN.md:2667-2669`): "Renewing an unchanged position at a rebalance, **or re-entering the same position after a time exit with no change of signal**, is not a new trade."
- The brief (`lanes/CARD-WORKER.md:69-70`; `BRIEF.md:71-72` in both folders) keeps only the rebalance part. "Time exit" appears nowhere in the folders' rules. The template row says only "flat or on the other side".
- Rows 19, 20 and 22 (seasonality, turn-of-month, overnight drift) are 18 of the 25 pairs. All are clock rules: enter on a date or hour, leave on a timer, signal never changes. Read literally, A28's second clause gives an always-long overnight rule about 1 genuine trade. Read by the first sentence (flat just before), it gives about 250 a year. The worker will use the lenient reading; the gatekeeper at import may use the other. The card is then lost after it is spent.
- Fix: the user says in one line how a calendar rule's trades count, and the brief carries A28's sentence with that reading. This is a clarification before any result, not a loosening after one.

**3. MUST FIX BEFORE LAUNCH (a one-line decision). The target script misreads row 12, so two pairs are missing without A28 saying so.**
- Row 12 (VIX timing of indices), `RATINGS-EVIDENCE.md:25`: "unchanged from session B2's proposal; `12-londono-2019` now counts as **weak** (a working paper) ⟵ … **moderate, with "sample-dependent…"** — level unchanged". The row's rating is moderate. The "weak" is about one note.
- `route_a_targets.py:55` switches to the earlier text only when "level unchanged" stands before the arrow. Here it stands after. So the script takes "weak" and drops the row.
- By A28 3's own rule, 12 × EU indices and 12 × JP225 are open targets (VIX is a supported input; 12 × US indices is closed). Both would go to worker 2: 12 pairs, not 10; 27 in all.
- A28 3 lists every other drop (rows 1, 9, 14, 23, 29, 5, 26, 3, 11, 56). Row 12 is not named. The user approved "25 pairs" on the claim that a stated rule made them.
- I see no sign of intent, and my own v2 count (14 rows by first word) had the same blind spot. But the list cannot change after launch. Decide now: add the two pairs, or record in A28 that row 12 is left out and why (its own cell says "negative in Japan").

**4. MINOR. Other places where "by a stated rule" is softer than it reads.**
- The five qualifier patterns (`route_a_targets.py:28-32`) are written to fit this table: each matches exactly the rows A28 names. That is a hand cut written as patterns. It is disclosed in A28 3, so the user has seen it.
- 31 × oil is in the list, but row 31's name names "index, metal, FX pairs", not oil. The script gives a row all groups when its name has both "index" and "FX" (`:71`). By the rule's own words it should be out: 24 pairs.
- Row 31's "moderate" is for US single-stock pairs. The lane's reason says no read paper tests index or FX pairs (`RATINGS-EVIDENCE.md:44`), and the note in worker 1's folder says the same (`evidence/31-Gatev-2006.md:49`). The script reads the rating cell, not the reason column. So 6 of worker 1's 15 pairs rest on stock evidence.
- Row 22 reads "moderate (gross, replicated); negative at full spread" and stays in; rows 23 and 29 read "moderate pattern / weak strategy" and go out. A fine line.
- Rows 3 and 56 are dropped as "not computable" by a hand table. Disclosed. A two-index relative-strength rule could arguably run within 1 + 3 symbols.

**5. MINOR. Several target pairs are closed or nearly closed by neighbouring rows of the excluded list.**
- `EXCLUDED-PAIRS.md` says a rule fitting two rows is stopped by either, and "a drift row covers any session or overnight drift". Row 29 × USD majors is closed. So 22 × USD majors (worker 1, pair 7) is closed by the folder's own words.
- Row 21 (day-of-week, pre-holiday, Halloween) is closed for USD majors, JPY crosses, other FX crosses, gold / silver and oil. So the weekday part of row 19 is closed on 5 of its 6 target pairs. Month-of-year and time-of-day remain.
- Row 24 (month-end rebalancing) is closed for USD majors: it shadows 20 × USD majors.
- The script subtracts only same-row pairs. The brief does say "in doubt, stop", so the behaviour is defined. The user should know that 25 pairs overstates the open ground.

**6. MINOR. The order and the per-pair stop: no result-driven bias, but a known tilt.**
- Row number order is arbitrary, not chosen on results. With "first card ends the batch", low rows win ties. Calendar rows come first for both workers.
- Worker 1 must work through 9 currency calendar pairs (up to 27 empty searches) before it reaches row 31. Worker 1's first 9 pairs are where the evidence in its own notes is about stocks and indices.
- Worker 2's first pair, 13 × JP225, is close to impossible under 2.4: volatility-managed exposure is a resized permanent long, so genuine trades are near zero.
- Turn-of-month on one window a month: 12 × 8.17 years = 98 trades a symbol. JP225 alone: 98. Gold + silver: 196. Oil: about 188. All under 200. So worker 2's pairs 1, 5, 6 and 7 (4 of 10) cannot pass eligibility unless the paper's rule fires more often.
- The per-pair stop does what the user approved. It costs searches and tokens on these pairs; it cannot produce a card that should not exist.

**7. MINOR. The repeat list: counts right, a few lane notes left in.**
- 229 seeded + 11 pilot additions = 240 rows; 3 merges on first author + title; 237. The three merges are right: Krohn-Mueller-Whelan (BoC 2021-48 into `jofi.13306`), Breedon-Ranaldo (SNB 2011-04 into `jmcb.12032`), Ranaldo (SNB 2007-03 into Ranaldo 2009). The other 8 are new studies.
- Labels: 149 "seen, skip" (80 triaged in the pilot, 72 closed, 60 with a card; overlapping) and 88 "listed, not yet triaged" (35 old shortlist, 22 blocked, 21 unassigned, 10 bounced). Matches A28 4.2. All 68 note papers are "seen".
- No card id, no result word, no "row N", no status in the file. Checked by script and by eye.
- Left in, against "nothing else": 17 rows end in "via alphaXiv / OpenAlex / Quantocracy" (two say "via alphaXiv search (result 2)", which marks the pilot's own additions); "not confirmed by me" (`:8`); "not confirmed (possibly an early Breedon–Ranaldo version)" (`:234`); "(note on Jeanneret & Sokolovski…" (`:44`); "per EconPapers listing" (`:162`). `SCRUB` only strips these inside brackets or after a dash. None is a result. Clean them when the list is regenerated for finding 1.
- Three citation styles show which list a row came from. A worker does not know our lists, so this tells it nothing by itself.

**8. MINOR. The import check: caps and numbers right; four soft spots.**
- Right: IDEA-2104 / IDEA-2204 only; 1 card a worker, 2 in all; the two new required rows; a card citing a card source is refused; version matching by first author plus 70% of title words works for titled rows. `worker_of` reads the brief line, so the new folder names work.
- A repeat of a triaged (non-card) paper is refused only if the paper's identifier, title or author-year is in the card's first line or the first part of its "sample dates" row (`pilot_import.py`, `primary_text`). The template does not ask for that. Otherwise it is a warning. The gatekeeper must read warnings as possible refusals.
- A retitled version is not matched. A28 2.3 says "same authors and same subject"; the script matches first author and title. The hand check is the only guard.
- A legitimate new card can be refused: I tested a card on a new paper that says it "extends Lou, Polk & Skouras (2019)". Refused, because that paper is a card source. The classic references on rows 19, 20 and 22 are all card sources. The brief does not warn the worker. It costs the one revision turn. Add a line to the brief: name only the papers the rule is taken from.
- The 200 / 50 eligibility is not checked by the script: the "expected genuine trades" row only has to be non-empty. A28 2.4 says the gatekeeper recomputes the sample end at import; the 50 must then be rechecked by hand.
- `fill()` writes the lane as "literature pilot (A27; worker N)" (`pilot_import.py:363`). Should say A28. Needed before a card is placed, not before launch.

**9. MINOR. One contradiction inside the folders.**
- `CONVENTIONS.md:32` (both folders): any ranking beyond one symbol plus 3 context symbols "cannot be run; the paper is stopped". `BRIEF.md` item 1 and A28 2.1 allow a ranking of the 8 currencies as one currency-index card. The brief says "everything in CONVENTIONS.md applies". Worker 1 stopped such papers in the pilot. Low impact on these target rows; one line fixes it.

**10. MINOR. The brief against A28: complete on the main points, small gaps.**
- Present and right: 30 / 25 new / 5 listed; 10 checks; 6 reads; 1 card; 400,000 tokens with subagents; fixed order with logged departures; successful searches only; three empty in a row closes a pair; 10 failed requests stop; seven checks; 200 / 50 with 30 a year as a guide; replication-only leads; the long-only excess-return check; card rules; the six stops; "if the gatekeeper ends the batch, stop".
- Gaps: A28 4.5 gives the other worker's sources as a fallback; the brief gives all sources to both from the start (looser, harmless). "A check that cannot find them stops the paper with the missing item as its reason" is not said. "Notes are background, read only when a new paper falls on their row" is not said. The example query ("overnight returns Nikkei futures trading strategy") is a ready query for worker 2's pair 9.

**11. MINOR. Ratings in the folders.**
- `TARGETS.md` carries no rating: confirmed in both.
- The background notes carry their own rating line, as in the pilot. Two also name the row's rating: `evidence/13-Cederburg-2020.md:46` ("the row's moderate rating for equity-index exposure") and `evidence/31-Gatev-2006.md:49` ("the rating for row 31 is weak, not moderate"). These are evidence ratings, not our results.

**12. MINOR. Residual exposure.**
- `~/Projects/Card-Worker-1` and `-2` (the pilot's triage) sit next to the new folders. Nothing in the new folders names them. The brief forbids reading anything else on the computer; that is the only guard, as in A27.
- `TEMPLATE.md` names `gatekeeper/literature-pilot/MINING-OVERLAP.json` and `ideas/cards/`; `BRIEF.md:16` names `~/Projects/Algo Trading`. Paths only, and the brief says they are not the worker's to find.

## Answers to the seven questions, in one line each
1. Yes. A28 is draft v3 with the header, the approval quote, the per-pair stop attributed to the user, and one added clause ("237 distinct studies…"). Nothing else changed. The [S n] conditions sit where section 9 says.
2. 25 pairs and the 15 / 10 split re-derived. One real misread (row 12, finding 3), one pair in against the wording (31 × oil), and the qualifiers are hand-fitted but disclosed (4). Order tilt in 6.
3. 240 / 237, merges right, labels 149 / 88 right, no card id or result. Ten bare rows break "titles and authors" and mark card sources (1). Lane notes left in (7). `INTAKE-W1/2.md` and `PRIOR-PAPER-EXCLUSIONS.md` are unchanged since `5c8552e`; the `--check` passes.
4. Numbers, caps and rows right. A repeat can slip through on the 10 bare rows, on a retitled version, or as a warning only. A new card can be refused for naming a classic reference (8).
5. Complete on caps, order, stops and checks. One clause of the genuine-trade rule is missing and matters (2). Small gaps in 10.
6. Contents exactly as the script intends: 18 and 17 files, every manifest hash matches, `out/` and `papers/` empty, no hidden files or links. Leak grep: 0 hard hits, 23 soft in each, all template and interface vocabulary ("amber", "green", "IDEA-NNNN", "carded") with no result behind them. No note of a card-cited paper is present (13-Harvey, 19-Baltussen, 20-etula, both row-22 notes are correctly held back; neither worker has a row-22 note).
7. Findings 1, 2 and 3.

## Checked and clean
- Commit against approval: no rule differs from v3; A27's text changed only by the corrected citation in section 0 item 7.
- Working tree: no tracked file modified since `5fcb91a`; all four `--check` commands pass, so the committed lists are what the scripts produce.
- `BRIEF.md` in each folder equals `lanes/CARD-WORKER.md` plus the one worker line. `REPEATS.md` and `EXCLUDED-PAIRS.md` are byte-identical to the committed files. Notes are byte-identical to `concepts/evidence/`.
- No ledger, result, verdict, card id of ours, ratings table, DESIGN text, log, status, digest, taxonomy or memory in either folder. The only ids are IDEA-2104 and IDEA-2204 in the brief.
- 112 excluded pairs; worker split follows A27's topic rule (currency groups and all of row 31 to worker 1).
- `CAP_ROWS = 4`; the version-A mark reads "knowledge runs into 2025–26"; k stays at most 98.
- No session, test or schedule was started by the commit. Launch and any test remain the user's separate word.
