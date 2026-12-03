# Sceptic re-check: IDEA-0003, IDEA-0004 (revised drafts) and A30 draft v1, 2026-12-03

Read: both revised cards, `gatekeeper/A30-DRAFT.md`, `gatekeeper/pilot-2026-12/h2_count.py`, `gatekeeper/pilot_import.py` (`judged_mined_rules`, code only). Both strategy modules are unchanged since my first read (file times 14:38 / 14:39, before the review). Not read: any price data, the stores, `runs/`, `ledger-mining/`. Nothing edited. No result exists; all four files are still untracked.

## Verdicts

| item | verdict |
|---|---|
| **IDEA-0004** | **PROCEED WITH FLAGS.** F1–F5 are applied correctly. No new error. |
| **IDEA-0003** | **PROCEED WITH FLAGS** (was BLOCK). G1–G6 are applied correctly. One sentence must be filled in before commit (C1). |
| **A30 draft v1** | **BLOCK as drafted**, on one sentence that widens A23 item 1 (A1 below) and one missing item (A2). Both are text. With A1–A4: PROCEED. |

## (a) The fixes

**IDEA-0003: correct and complete.**
- **Count (915 trades, 376 signal Mondays, first entry 2016-02-01, first h1 bar 2014-01-07):** I can't re-run it (it loads the store), but it agrees with my synthetic bracket from the first review: bars from 2013-12 gave a first entry of 2015-12-21, bars from 2014-08 gave 2016-08-22; and 2014-01-07 + 108 weeks = 2016-02-02. The script (`h2_count.py:14–19`) takes only `open_ms` / `close_ms` and deletes the price arrays before the module runs; the ATR the module needs comes from the synthetic walk. No price reaches the count.
- **Arithmetic re-done:**
  - green bar 2 × 0.79 ÷ √915 = 0.0522 → +0.052 R ✓;
  - gross 0.052 + cost 0.025…0.055 = 0.08–0.10 R ✓; 12–15 bp on EURUSD at a 155 bp stop ✓;
  - cost share ⅓ to ½ ✓;
  - 915 ÷ 8.9 years = 103 a year ✓;
  - G1 need: I get about +0.09 R net (t 3.3 × 0.79 ÷ √845); the card says +0.10. The card's figure is the stricter one. Fine.
- Revision bound, Klitgaard & Weir, the removed CONCEPTS quote, the dropped Menkhoff citation, the 2023-03-06 stale week, the exit change, the stop-list line, the derived cost: all as asked, worded accurately.
- **C1, required before commit (card l. 58–61):** "The user decides (2026-12-03 bundled decision) whether…" is a pending sentence. The card is frozen at its first run, so the outcome of that decision must be written there before the commit.
- **Flag, disclosed:** the count read the research store's bar times outside a runner job. It is not a test and the card says so (l. 13). Acceptable; it should not become a habit for counts that could be done on a clock grid.
- **Backstop row:** "no" rests on `judged_mined_rules()`, which reads `runs/mining/g1.jsonl` and `ledger-mining/` for rule id, family, symbols and timeframe (`pilot_import.py:167–179`). I may not open those files, so the "no" is the gatekeeper's statement, not something I verified. It has no effect on k either way (both cards face k = all real rows).
- Minor, no fix needed: "Prop fit" still says "four nights of swap (Wednesday triple)" where the cost line says 6 charge nights. Same thing in two wordings.

**IDEA-0004: correct and complete.**
- Contrary evidence, the size check, the 1039 sibling line, the plan differences (stop, exit, session start), Japanese holidays, the stop-list line and the backstop row are all in and accurate.
- The W05 condition is stated twice, once under Evidence and once as a standing line above the amber table. Good.
- The "5–6 bp same-day response" in the size check is my own rough figure from the 1993–2006 coefficient, not a measured number for 2014–2024. The card attributes it to "that sample", which is right.
- No new error found.

## (b) A30 draft v1

What it does well: scoped to two named cards; H3 and H5 excluded by name; grading routed to the separate reviewer and to `screen_result` / `route_g1`; "nothing else changes"; k stated as all real rows.

**A1 (blocks; one sentence loosens A23 item 1).** Item 1, last bullet: "A later gatekeeper proposal needs the user's word, card by card". That creates a standing route for gatekeeper ideas into process 1 on a chat approval alone. A23 item 1 has no such route, and A27, A28 and this draft itself all went by addendum. It should read: a later gatekeeper proposal needs **a new dated addendum**; A30 covers no other card.
- *What would change my mind:* nothing short of the user saying he wants that standing route, with this objection in view.

**A2 (blocks; missing).** The Q6.3 recommendation moves A14 §2.3(a) ("before any COT card runs, the engine owner bounds the revision size") to after the screen for the TFF columns. That is a change to when a DESIGN condition is met, so it belongs in the addendum, not only in a chat decision. See (c) for the wording.

**A3 (required, small).**
- Item 2 lists the reviewer, the screen and G1 as mechanical, but not G2 (`engine.ideas g2`) or the stress jobs. Add them.
- Say that A23 item 1's second sentence (never a W02–W06 design, a revival, or a basket-member design) and item 4 (h1 or slower) still bind both cards, and that IDEA-0004's W05 condition on amber variations is part of the addendum.
- "agreed their final rules" (item 1) and the user's quote in the heading ("…") must be true and filled in at commit. Today neither is.

**A4 (on record in the addendum, no decision).** Each card closes its concept × symbol × timeframe for baskets; an amber or green IDEA-0003 bars row 15 × USD majors (A22 item 3).

It loosens nothing else: no bar, count, k rule or zone is touched.

## (c) The two recommendations

**Q6.3 (screen 0003 first, measure the TFF revision bound before any G1): acceptable only with three things written down before the screen.** As recommended it hides a problem.
- **The problem:** the measurement would happen after a result is seen, and only if the result is good. A red needs no measurement (red is final, and that costs nothing). A green or amber would then meet a bound whose method and consequence are still open, which is discretion after a result.
- **"Before any G1" is too late.** Amber variations and tune rows run before G1. It must read: before **any further job** on 0003 after its screen row.
- **Write now, in A30:**
  1. the method, fixed: the Legacy check's own (`data-checks/cot/README.md`): about 45 point-in-time market-weeks, 2018-06 → 2023-10, over the five markets' three columns, read one page at a time;
  2. the consequence, raise-only: any revision found sets the G2 COT stress to the larger of ±1% and the largest relative revision seen, and the screen row is marked "vintage not point-in-time for TFF"; none found, ±1% stands;
  3. that the screen row itself is never re-judged because of the bound.
- **The cleaner route** is to measure first: about an hour of page reads, no engine change, and the screen is not urgent. With the three lines above I don't object to the recommended order.

**Q6.4 (no automatic stop at n = 2; the decision stays open): acceptable, with one line added.**
- Dropping the stop before any result is allowed, and it is the honest reading: each card's before-cost mean has a standard error of about 0.026–0.033 R, so two reds can't separate a true +0.05 R from zero.
- **What it hides:** with the stop gone and "the decision stays open", two reds are followed by an unconstrained choice to screen more (H3, H5, new proposals), each a fresh 2% draw at a rising k. A green would be acted on; a red would not. That asymmetry is how a pilot turns into a search.
- **The line to add** (plan §5 or LOG, before the screens): after this batch, whatever the result, no further single-idea card is written without a new addendum (A1 gives this), and the batch report states each card's before-cost R with its standard error and says in words that n = 2 does not test the shape-first method.

## Order before commit
1. A30: A1–A4, then the user's word and its commit to `DESIGN.md`.
2. The bundled decision (final rules; the TFF bound with (c)'s three lines; the n = 2 reading with its added line).
3. IDEA-0003 l. 58–61 filled with the outcome (C1); then commit both cards and modules.
4. Look-ahead review by the separate agent; then one fixed screen each.

## Clean
- Both modules: unchanged, no leak (first report, Q3).
- W05 ruling stands: DISTINCT, with the amber condition now on the card.
- Flags on both cards (data-mined, seen family, source overlap, grid size, locked period seen): exact values, honestly reasoned.
- Nothing on either card was written after a result.
