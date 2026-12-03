# Sceptic on the rebuilt Route A folders (A28 section 8 step 3), 2026-12-01

<!-- Saved unedited by the gatekeeper from the oos-sceptic run (Fable 5.2, read-only) on ~/Projects/Route-A-Worker-1 and -2 at commit 72bb82f. Everything below this comment is the report as written. -->

**Verdict: PASS** (for launching the two workers on the rebuilt folders `~/Projects/Route-A-Worker-1` and `-2` at `72bb82f`). Nothing must change before launch. All three earlier must-fix findings are closed, one of them with a small leftover (finding 1 below, minor). Expect 0 cards as the likely outcome; the two new row-12 pairs add little real ground.

**What I checked, and how far.** Read in full: my earlier report; `git show 67e648e` and `72bb82f` (every code, brief, template and DESIGN hunk); `gatekeeper/route_a_targets.py`; `cmd_route_a_inputs`; the import matcher (`pilot_import.py:95-120`); worker 2's `BRIEF.md`, `EXCLUDED-PAIRS.md`, `CONVENTIONS.md`, `TARGETS.md`; the head and field tables of the three row-12 notes. Checked by read-only script: every one of the 236 `REPEATS.md` rows (form, label, leak words); the 26 pairs re-derived from `RATINGS-EVIDENCE.md`; old rule against new rule on all 67 rows; every folder file compared with what the script should write from HEAD; all manifest hashes; my own leak grep over every file in both folders plus `basket_prep.py grep --verbose`; our cards for the note authors. Ran the three `--check` modes (all pass). Not run: pytest (the "tests pass" claim is the gatekeeper's). Nothing sealed, nothing after 2024. The tracked tree has no uncommitted change, so the folders match `72bb82f`.

## Findings

**1. MINOR. Earlier finding 1 (bare "seen, skip" rows): fixed in substance, one row still lacks its title.**
- No row is a bare key any more (0 of 236; the test now asserts it). `REPEATS.md` is byte-identical in both folders and the project copy (sha1 `99ae7e78…`).
- The two that mattered are right: `REPEATS.md:` `doi:10.2469/faj.v64.n2.11` now "Xu & McConnell (2008), "Equity Returns at the Turn of the Month""; `doi:10.1017/s0022109022000783` now "Bondarenko & Muravyev (2023), "Market Return around the Clock: A Puzzle"". Both carry a title key and an author-year key, so the import check matches other versions. Melvin & Prins 2015 and Caporale & Plastun 2017 likewise. The NBER number and DOI of Harvey, Mazzoleni & Melone are one row (`:175`), full bibliography, both cards kept.
- Left over: `REPEATS.md:169` `nber:w22820 | Ito & Yamada (2016), NBER Working Paper 22820`. Our card has the title ("Puzzles in the Forex Tokyo 'Fixing': Order Imbalances and Biased Pricing by Banks"); the row does not, and it has no title key. The 2017 journal version would not be matched by the script. Why minor: the paper is a Tokyo-fix rule on USDJPY, and that is stopped twice anyway (`EXCLUDED-PAIRS.md` row 23 × USD majors; brief check 7, fix prices). Add the title at the next regeneration.
- Four arXiv rows have no title because our cards record none (they are passing mentions): `2306.12434` (Pandey & Joshi), `2607.19497` (Sepp & Lucic), `2605.04004` and `2611.04533` ("title not recorded"). The arXiv id is itself matchable. Acceptable.
- Does anything still tell a card source from a triaged paper? Not in a usable way. Four rows share a short style (two surnames, year, quoted title, no journal) and two say "title not recorded". There are already four other citation styles in the list. No word in the file says what any style means. Leak words in the file: `IDEA-` 0, "row N" 0, "via" 0, "not confirmed" 0, "EconPapers" 0, "card" 1 (inside a paper's own text), result words 1 (a paper title).
- Scrub artefacts, cosmetic: `:8` starts ", A hidden Markov model…" (author text removed); `:188` has a stray ")" ("CC BY), Brunel BURA)"); `:233` ends "…paper 376; authors" (cut mid-bracket).
- Authors of the turn-of-month paper are printed as on our card ("Xu & McConnell"); the published order is McConnell & Xu. I tested the logic: the matcher needs the surname anywhere on the card plus the title, so either order matches.

**2. MINOR. Earlier finding 2 (genuine trades): fixed. The brief carries the user's reading; A28 keeps one older clause beside it.**
- User: "Count a new entry when the paper's own rule went flat between trades. Don't count a re-entry caused only by a stop, holding cap, or forced flat that we added."
- Brief (`BRIEF.md:71-74`, both folders; `lanes/CARD-WORKER.md:70-73`): the same two sentences, plus "a calendar window or an overnight hold that the rule closes and opens again counts each time" and "renewing an unchanged position at a rebalance" does not count. Template row (`TEMPLATE.md:29`): the same reading in short. A28 2.4 (`DESIGN.md:2669-2672`): the quote, verbatim, and the same example. All three agree.
- Leftover: A28 2.4 still holds the older sentence "re-entering the same position after a time exit with no change of signal, is not a new trade" (`DESIGN.md:2668`), directly before the user's reading. The brief no longer has it. For a paper whose own rule has a fixed hold and a signal that stays on (typical of the row-12 VIX rules, worker 2's first two pairs), the old sentence says "not new" and the user's sentence says "count it, if the paper's rule went flat". The worker will follow the brief. At import the gatekeeper should apply the user's sentence, and treat an exit and re-entry on the same bar with an unchanged signal as a renewal (not "flat between trades"). Say so in A28 when it is next touched. Not a launch blocker: the worker's text is unambiguous and is the user's.

**3. Earlier finding 3 (row 12, 26 pairs): fixed. Re-derived, no other row moves.**
- Rule as A28 3 states it, applied by my own pass over `RATINGS-EVIDENCE.md`: rows rated moderate or strong for a trading rule: 3, 5, 11, 12, 13 (indices only), 19, 20, 22, 26, 31, 56. Not computable: 3, 11, 56. Fully closed by the excluded list: 5 (all 3 FX groups), 26 (all 3 index groups). Left: 12 × EU indices, JP225 (2); 13 × JP225 (1); 19 × 6; 20 × 6; 22 × 6; 31 × US indices, EU indices, JP225, USD majors, JPY crosses (5). Total 26 on 6 rows. Matches `ROUTE-A-TARGETS.md`, the JSON and both `TARGETS.md` files.
- Split: worker 1 gets the 9 currency pairs and row 31's 5 = 14; worker 2 gets 12. Order is row number, then the excluded list's group order. Worker 2 starts 12 × EU indices, 12 × JP225. Correct.
- Script change, old functions against new on all 67 rows: the rating changes on row 12 only (weak → moderate). Row 1 now also takes the earlier-proposal text (its cell opens "unchanged") and still comes out weak, through the "weak per single market" qualifier. The market-group function changes on rows 16, 18, 31, 44, 74; only row 31 is rated moderate, and there only oil drops. No other pair moves in or out.
- 112 excluded pairs, unchanged. `DESIGN.md:2704` still prints the old "25 pairs" line, followed by the correction paragraph; that is the record, not an error. `OPERATIONS.md` and `lanes/LITERATURE.md` say 26.

**4. MINOR. The two new pairs are thin ground; the user should know before reading the result.**
- Row 12's own cell says "negative in Japan", and the note in worker 2's folder says the same (`evidence/12-ogawa-2020.md:9-10`). 12 × JP225 is in by the rule as written and by the user's word.
- The supported inputs hold US VIX series only (brief check 1). A paper using VSTOXX or the Nikkei volatility index stops on inputs. What remains is US VIX timing a European or Japanese index.
- The three row-12 notes are monthly predictive regressions with 3 to 6 month horizons. A monthly rule on JP225 gives at most about 98 entries in 2016-11 → 2024-12: under 200.
- Cost: up to 6 searches before worker 2 reaches its old first pair. No risk of a wrong card.
- My earlier minor findings 5 and 6 (pairs shadowed by neighbouring excluded rows; the order tilt) stand unchanged.

**5. MINOR. The gatekeeper's minor fixes in `67e648e`: all right, nothing broken.**
- Lane notes scrubbed from the repeat list: 17 "via …" tails gone, "not confirmed", "per EconPapers" gone. Three cosmetic artefacts (finding 1).
- NBER merge: 237 → 236 rows, 149 → 148 "seen", 88 "listed" unchanged. Header counts match the rows.
- Brief: generic query example (`BRIEF.md:38`); a failed methods-and-tables check stops the paper (`:58-59`); notes are background (`:19`); "cite only the papers the rule is taken from" (`:100-101`). All present in both folders.
- `CONVENTIONS.md` rankings row now carries the A28 8-currency exception; it no longer contradicts the brief.
- Import lane label reads "literature, Route A (A28; worker N)" (`pilot_import.py:363`).
- `INTAKE-W1/2.md` and `PRIOR-PAPER-EXCLUSIONS.md` are untouched since `5fcb91a`; only `REPEATS.md` and the two target files changed in `gatekeeper/literature-pilot/`.

**6. MINOR. Residual pointers and exposure, as before.**
- `BRIEF.md:16` names `~/Projects/Algo Trading`; `BRIEF.md:8` says the pilot's folders keep the old brief (no path). `TEMPLATE.md:3, 23, 31` and `STRATEGY-API.md` name project paths (`ideas/cards/`, `gatekeeper/literature-pilot/MINING-OVERLAP.json`, `engine/…`). `evidence/13-Cederburg-2020.md:46` names `RATINGS.md` and the row's "moderate" rating; `evidence/20-chen-2015.md` names `notes/20-etula-2020.md` (a held-back note). The brief forbids reading anything outside the folder and says such names "are not yours to find". That is the only guard, as in A27.
- Next to the worker folders sit `~/Projects/Card-Worker-1`, `-2` and now `~/Projects/Route-A-superseded-2026-12-01/` (the old build, with the other worker's old list). None holds a result. Nothing in the new folders names them.
- Each background note carries its own evidence rating line (11 in worker 1, 14 in worker 2 counting text mentions). `TARGETS.md` carries none.
- `EXCLUDED-PAIRS.md` still says "closed to the literature pilot"; the brief's reason word is "closed". Cosmetic.

## Checked and clean
- Folder contents exactly as `cmd_route_a_inputs` intends: worker 1 has 18 files, worker 2 has 20, plus `MANIFEST.md`; `out/` and `papers/` empty; no hidden files, no links.
- `BRIEF.md`, `TEMPLATE.md`, `STRATEGY-API.md`, `cost-in-R.md` equal the masked project sources; `REPEATS.md` and `EXCLUDED-PAIRS.md` are byte-identical to the committed files; every note is byte-identical to `concepts/evidence/`. The two briefs differ only in the first line; the two `CONVENTIONS.md` are identical.
- Manifest: 18 of 18 and 20 of 20 sha256 hashes match; no file missing from a manifest.
- Against the superseded build, only the expected files differ: `BRIEF.md`, `CONVENTIONS.md`, `REPEATS.md`, `TARGETS.md`, `TEMPLATE.md`, `MANIFEST.md`, plus worker 2's three new row-12 notes.
- Leak grep: 0 hard hits in each folder. 23 soft hits in each, all judged: template and interface vocabulary ("amber", "green", "IDEA-NNNN", "ledger row", "carded") and the brief's own words ("headline result", "carded"); no result behind any of them. My own grep: no card id of ours (only IDEA-2104 and IDEA-2204), no "M0", no verdict, no ledger content, no DESIGN text beyond section labels, no log, status, digest, taxonomy or memory, no ratings table, no `runs/` or sealed path.
- Background notes: worker 1 has 7 (rows 19, 20, 31), worker 2 has 9 (rows 12, 13, 19, 20). Held back because a card cites the paper: `13-Harvey-2018`, `19-Baltussen-2021`, `20-etula-2020`, `22-boyarchenko-2022`, `22-lou-2019`. Neither worker has a row-22 note. The three new row-12 notes (Bekaert & Hoerova 2014, Londono & Xu 2019, Ogawa, Ubukata & Watanabe 2020): no card of ours cites any of them (0 hits for the six surnames across `ideas/cards/`). Likewise Moreira & Muir and Chen, Shin & Sun (the "Moreira" and "Chen" in our cards are other papers).
- No note records a result after 2024: `20-chen-2015.md:8` says "locked period seen: yes" with no numbers and no direction, as the rule requires.
- `TARGETS.md`: 14 and 12 rows, right order, no rating word, no card id.
- All three `--check` modes pass; no session, test or schedule was started by either commit.
