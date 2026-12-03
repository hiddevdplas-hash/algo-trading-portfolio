<!-- oos-sceptic, 2026-11-25, A23 item 10: check of the evidence lane's folder ~/Projects/Evidence-Lane before its first session. Committed unedited. -->
**Verdict: CLEAN WITH FIXES.** No card id, no verdict, no measured result of ours, no member count and no dossier content is in the folder. Five sentences do tell the lane what the project has or has not carded, built or closed; remove or change them before the first session.

**Checks run**
- `basket_prep.py grep --verbose`: 0 hard hits, 1 soft hit (`cost-in-R.md:15`).
- Own greps: no `IDEA-`, no "carded", no W01–W06, no red / amber, no "we tested", no t or R attributed to our tests. Four-digit hits are years, page numbers and hashes only.
- MANIFEST: all 11 sha256 values match the files.
- Read BRIEF, RATINGS, SCALE and NOTE-TEMPLATE in full; sampled 60+ lines from each report and every non-table line of `cost-in-R.md`.

**Lines to remove or change (project state, not literature)**
1. `reports/4-practitioner.md:149`, last sentence: "A17.5 closes fades to anchored averages; only rolling-mean bands … are open." This tells the lane a family was closed; A17.5 is the closure tied to IDEA-0001 (`DESIGN.md:1006`). Remove.
2. `reports/2-premia-volatility.md:258`: the clause "and no card title matches it" says what is not carded. Remove the clause.
3. `reports/2-premia-volatility.md:260-262`: three bullets "Concept 4 / 5 / 6 there … lists … as leads" quote a project concept list whose referent was stripped. Remove.
4. `reports/2-premia-volatility.md:96`: "filter on **existing** long-side index logic" implies existing index dip-buy ideas. Drop "existing".
5. `reports/4-practitioner.md:50`: "with the TPO tools already used" implies profile work already done. Drop "already used".

**Lower-grade, your call**
- `RATINGS.md:42`: "Fibonacci and candlesticks tested and rejected" reads as if it could be our test. Add "in the literature" (it is: `4-practitioner.md:189-198`).
- `RATINGS.md:40` and `4-practitioner.md:15`: "volume part parked" is a project decision (A13.4), not a result. Acceptable.
- `reports/1-trend-momentum.md:188`: "If the family is revisited" is ambiguous. Change to "If tested".
- Line 1 of all four reports: the header says "copy for the basket writer … (A22 item 4)" and that sentences about the project's results were removed. No count, but it is the wrong label and reveals that baskets exist. Reword for this lane.
- `1-trend-momentum.md:47, 285` and `3-calendar-flows.md:232` quote the walk-forward bar (1.15) and "our luck bar". This is rule text, not a result, but it is DESIGN content and invites rating against the bar instead of the scale. Keep only if intended.
- Addendum pointers (A13, A14, A14.1, A16, A20.1) carry no result. Fine.

**`cost-in-R.md`: clean.** Line 15 is rule text; the tables hold costs, ATR and swap only, with no returns or direction. Line 3 ("no ledger row") is harmless.

**BRIEF against A23 items 9–12: no conflict.** Present: every note field including evidence against, locked period seen with no numbers or direction, rating can go down, the "moderate only with post-2024 data" rule, no member count, separate session, no card / module / test, reading order by rule, the blind checker.

Gaps in the brief:
- **User-chosen PDFs (item 12):** nothing asks the lane to mark a `papers/` PDF, and it cannot see `PAPERS-WANTED.md`. The gatekeeper must log these at import.
- **Row-to-section mapping:** RATINGS has 37 rows and the reports use their own numbering, so "rows with no full-text source first" needs judgement. `RUN-LOG.md` should record the mapping.
- **The public showcase repo:** "Search actively" does not bar it. Add: "never open the user's own repositories or pages".
- **Unmarked row:** `RATINGS.md:29` (month-end rebalancing) rests on a 2025 working paper with unconfirmed sample end (`3-calendar-flows.md:124`), and the table does not mark it as A23 item 7 [S 2] requires.

**What would change my mind:** after the edits, a re-run of the grep and a fresh MANIFEST showing only those lines changed gives CLEAN.

Folder checked: `~/Projects/Evidence-Lane`. Nothing was modified.

---
<!-- Re-check by the same sceptic after the rebuild by script (`evidence-inputs --refresh`), 2026-11-25. Unedited. -->
**Verdict: two lines remain. Both are damage from the bar-sentence removal, not result leaks. The folder is result-blind as it stands.**

**Re-check**
- `basket_prep.py grep --verbose`: 0 hard hits, 1 soft hit (`cost-in-R.md:15`, rule text, acceptable as before).
- MANIFEST: all 11 hashes match.
- Fixes 1–5, "in the literature", "If tested", the reworded headers, the month-end row mark (`RATINGS.md:29`) and the BRIEF additions (lines 28, 37–39) are all in place.
- I could not diff against the old copy. I confirmed scope from the patch log (11 entries), line counts (only report 2 changed, 297 → 294, and BRIEF 66 → 68) and a re-read of each patched line.

**Remaining lines**
1. `reports/1-trend-momentum.md:47`: "A plain TSMOM card on 11 CFDs should not be expected to clear 1.15; …" still quotes the bar. Its referent sentence is gone, so 1.15 now dangles. Remove the sentence. "Against our bars" in the bullet title and at line 8 can stay or become "against costs".
2. `reports/3-calendar-flows.md:232`: item 4 now reads only "A reversal card needs conditioning that roughly doubles it." It is meaningless without the removed sentence. Either drop item 4, or restore the literature half ("published gross ceiling of about Sharpe 0.6 pooled over 20 indices, Baltussen et al. 2019") without the bar clause.

After those two edits and a fresh MANIFEST: CLEAN. No further sceptic pass is needed if the patch log shows only those two entries added.
