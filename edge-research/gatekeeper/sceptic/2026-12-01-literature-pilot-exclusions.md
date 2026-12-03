# Sceptic on the literature pilot exclusion list (A27 gate), 2026-12-01

<!-- Saved unedited by the gatekeeper from the oos-sceptic run (Fable 5.2, read-only). Everything below this comment is the report as written. -->

**Verdict: PASS WITH CONDITIONS.** The list is complete at card level and leaks nothing, but four things must change before A27 is committed: 12 pairs are missing, one sentence in A27 is wrong, the workers' copy needs three lines of instructions, and A27 must say what the list does not cover.

## Findings

**1. MATERIAL. IDEA-2002 also sits on row 57 × USD majors, and the pair is missing.**
- Row 57 is "Equity-return differential / portfolio rebalancing (home equity outperformance → home currency weakens)".
- IDEA-2002's signal is exactly that: `R = return of US500 − return of the pair's home index`, traded on EURUSD and GBPUSD (`ideas/cards/IDEA-2002-month-end-fix-equity-hedge-flow.md:97-100`).
- The row's own note says the rule can be built as "past-month relative index return → next-month currency move" on USD pairs (`concepts/evidence/57-Hau-2002.md:36`).
- This is the same kind of fit as the gatekeeper's own addition of IDEA-1023 to row 74.
- **Add to `EXCLUSION-SUPPLEMENT.json`:** IDEA-2002, row 57, USD majors.
- I checked all 85 cards against rows 38–75. This is the only further match.

**2. MATERIAL. Eleven pairs are missing because the slot classifier could name at most two rows per card.**
- The limit is in `gatekeeper/basket-prep/CLASSIFIER-BRIEF.md` ("1 name, or 2").
- Two blind sources in the project already name the second row: the classifier's own `note` field in `slots.json`, and the "carded" column of the 20 Nov taxonomy (`concepts/TAXONOMY.md:27-63`). The script reads neither.
- A27 says "where a rule fits two concept rows, either listed pair excludes it". That only works if both rows are on the list.

| pair to add | card | basis |
|---|---|---|
| 32 × US indices | IDEA-2008, IDEA-2011 | `TAXONOMY.md:58` |
| 32 × JP225 | IDEA-2013 | `TAXONOMY.md:58` |
| 32 × USD majors | IDEA-3012 | classifier note: "band mean reversion would also fit" |
| 26 × other FX crosses | IDEA-1017 | classifier note: "pairs vs short-term reversal both plausible" |
| 37 × USD majors, gold / silver, oil | IDEA-1027 | classifier note: "the candlesticks row would also fit" |
| 37 × US indices (and gold / silver again) | IDEA-3011 | classifier note: "pivots/confluence rows would also fit" |
| 28 × US indices, 28 × gold / silver | IDEA-1037 | `TAXONOMY.md:54`, and the classifier note |

- Row 37 is the clearest case. The same paper (Lo, Mamaysky & Wang 2000, head-and-shoulders) is filed on row 8 and on row 37 (`concepts/evidence/8-lo-2000.md`, `37-Lo-2000.md`). Row 8 × USD majors is closed by IDEA-1042, a head-and-shoulders card. Row 37 is fully open.
- Row 32 today is closed only by IDEA-0001, on the four groups the VWAP project never tested. The groups left open are the ones the project tested most.
- With findings 1 and 2 the list goes from 95 pairs on 32 rows to 107 pairs on 34 rows. About 3 to 5 notes move to "closed" (the three row-32 notes for certain).
- Doubtful fits I do not require, but the supplement's own standard ("a doubtful fit is listed") would list them:
  - 14 × US indices, USD majors, gold / silver (`TAXONOMY.md:40`: IDEA-1025, 3000, 3006, 3008, 3009);
  - 29 × gold / silver (`TAXONOMY.md:55`: IDEA-1008);
  - 35 × US indices, USD majors, gold / silver (`TAXONOMY.md:61`, "related": IDEA-1010, 3011, 3014).

**3. MATERIAL (text). A27 1.1 item 3 says "Three pairs were added by hand". That is wrong.**
- Three cards were added. They give six pair entries, of which five are new: 50 and 56 × US indices and EU indices, and 74 × oil.
- 24 × US indices (IDEA-2018) was already closed by IDEA-1011, 1044 and 2012.
- The slot list alone gives 90 pairs; the total is 95.
- Re-state the numbers after findings 1 and 2, and re-run the note count.

**4. MATERIAL (text in `EXCLUDED-PAIRS.md`). A worker cannot apply the list reliably as it stands.**
The worker has row names only, and several names do not say what they cover:
- "Short-term reversal (index level)" is closed for USD majors, gold / silver and oil. A worker can fairly read "(index level)" as "not FX".
- "FX fixes" × gold / silver and oil means the LBMA auctions and the oil settlement window (IDEA-1000, 1001).
- "Overnight drift" × gold / silver means a session drift (IDEA-1008).
- "Volatility-managed exposure" means a rebalancing-flow trade (IDEA-1002).
- The list does not say which symbols are in each market group.

Smallest fix, three additions to the header, none of which carries a card id or a result:
- the symbols of each group, from `MARKET_GROUPS`;
- one line: "Row names are labels. A row covers any rule of that kind on the listed market, whatever the name says (reversal rows cover FX, metals and oil; the fix row covers benchmark auctions and settlement windows). If you are unsure whether a rule fits a listed row, stop the paper";
- one rule for a paper that spans several market groups of which some are closed. A27 does not say whether the paper is stopped or carded on the leftover groups. Row 1 is closed on six groups and open on JPY crosses and other FX crosses, so a trend paper would be carded on crosses only. Pick one and write it down. I would stop the paper when its main market is closed.

"In doubt, stop" matters because the alternative is the gatekeeper deciding. The gatekeeper has seen results.

**5. MATERIAL (text, the user's decision). The list covers process-1 cards only. A27 should say what it leaves out.**
- **The mining sweep:** 50,000 tested rules in `ledger-mining/`, in 8 entry families, on all 8 market groups (COT on 4). By the user's words ("card") and by A22 item 3 they close nothing: only a mined rule that reached G1 bars a pair, and `gatekeeper/basket-prep/mined-judged.json` is empty. That reading is defensible.
- If the user wants mined rules covered, they add 29 pairs:
  - 1 × JPY crosses, other FX crosses;
  - 6 × EU indices, JP225, JPY crosses, other FX crosses;
  - 15 × US indices, oil;
  - 19 × JP225 and all three FX groups, gold / silver, oil;
  - 28 × US indices, JP225, JPY crosses, other FX crosses, gold / silver, oil;
  - 32 × US indices, JP225, USD majors, gold / silver;
  - 33 × EU indices, JP225, JPY crosses, other FX crosses, oil.
- **The VWAP project** (`DESIGN.md:163-169`, "strong" contamination on its 26 symbols) and the RoboQuant templates are not on the list either. After finding 2, row 32 × gold / silver is the one VWAP-tested band pair still open. I would close it.
- Outside my scope, for the gatekeeper: A15 §6.4 (`DESIGN.md:902-904`) makes a card that shares symbol, timeframe and entry family with a judged mined rule count as data-mined. A27 section 0 item 7 names only A11.3.

**6. MINOR. Three hand additions: correct, one broader than the card.**
- **IDEA-2018 → 24 × US indices:** correct (US500, US30), and redundant.
- **IDEA-1023 → 74 × oil:** correct (WTI and Brent, a fade the day after the inventory report).
- **IDEA-2003 → 56 × US indices and EU indices:** correct (US500, USTEC, DE40; the card leaves JP225 out on purpose).
- **IDEA-2003 → 50 × US indices and EU indices:** broader than the card. It exits at 13:45 New York, before the statement, and never trades CPI or payroll days. It closes the row's only note (`50-wachter-2018`). Acceptable as conservative; the user may open it.
- **Result-driven? I found no sign of it.** Two of the three cards were never screened. The third lost 0.11 R a trade, and adding it only closes a pair. The omission in finding 1 is on a card at −0.015 R net.
- One caution: the gaps in finding 2 include siblings of two cards that were positive at their screen (IDEA-2008 on 32 × US indices, IDEA-1042 on 37 × USD majors). They come from the classifier's two-row limit, not from a choice, but they are where a duplicate would matter most.

**7. MINOR. Three closed pairs rest only on a forced mapping of IDEA-2003.**
- 21 × US indices and 12 × EU indices are closed only because the classifier had no pre-FOMC row and used the nearest names (`EXCLUDED-PAIRS-REASONS.json`).
- No card has tested a holiday, weekday or Halloween rule on US indices.
- Now that row 56 exists, these two could be opened. It costs nothing in validity either way.

**8. MINOR. The note count is reproduced, and it is a loose upper bound.**
- I get the same numbers: 43 on an untouched row, 65 with a market open, 15 closed; 69 notes per worker.
- A stricter match (the "Can" part only, word boundaries) moves one note (`25-Barbon-2021`): 43 / 64 / 16. The word match itself is not the problem.
- The real bias: 24 of the 65 are open only on JP225, JPY crosses or other FX crosses. The words "indices" and "FX" open all three groups of their kind, and 17 notes match all 8 groups. Example: the three FX-fix notes count as open because of JPY crosses.
- Fair wording: "108 at most; about 84 with an open market other than a leftover group".
- Several of the 43 untouched-row notes say the signal is not in price data (rows 38, 40, 44, 52, 60, 64, 71).
- "37 of the 108 on rows rated moderate or better": I get 34 reading the first rating word. The difference is rows with a two-part rating. Not material.

**9. MINOR. Wording and script.**
- The workers' header says "already carded or tested". "carded" is a soft hit in the project's own leak grep (`basket_prep.py:66`, `cmd_grep`). Use "closed to the pilot".
- `main()` guards against `IDEA-\d` and zone words only; the unit test also checks bare four-digit numbers and "Sharpe". Use the test's pattern in `main()`.
- `pairs()` drops an unknown symbol or a data-only group silently (`pilot_exclusions.py:46-49`). None occurs today. It should fail loudly.

## Checked and found clean
- **Cards:** 85 files = 80 screened + 5 closed unscreened (IDEA-2003, 2010, 2018, 3007, 3010). Every one has at least one pair.
- **Ledger:** 21,986 rows. The 94 real rows (80 screen, 9 tune, 5 amber) are all on those 80 ideas. No real row lacks a card.
- **Other records:** the 21,892 null rows are random entries, not rules. There are no referee rows. `ledger-portfolio/` and `baskets/` do not exist, so no basket has run.
- **Market groups:** every symbol in every ledger row, at every stage, maps to a group on the list. No card traded a data-only symbol. Every card's Symbols line agrees with its groups. One group goes beyond the ledger (IDEA-3011, gold: on the card, not in the screen row), which is conservative.
- **Rows 1–37:** I read the mechanism and rules of all 85 cards against their slot rows. No row is wrong; the gaps are second rows (finding 2).
- **Leakage:** `EXCLUDED-PAIRS.md` has no card id, no result, no zone word and no count per pair. A pair is listed whatever its card's result, so nothing can be read from the pattern. It holds row names but no ratings and no taxonomy text.
- **Script:** `--check` passes, the 3 tests pass, and 95 pairs on 32 rows is reproduced.
- **Limits kept:** I did not read `runs/sealed/`, `~/cAlgo/Exports/` or any price data. I read screen metrics of 20 cards from the ledger, for the result-driven question only.
- **Not checked:** git history of the files.
