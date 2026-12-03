# Sceptic check of the basket writer's folder (2026-11-29)

*(oos-sceptic; stored unedited by the gatekeeper, copied by script from the agent's own final report)*

**Verdict: PASS WITH CONDITIONS. The writer session should not start in this folder as it is.** No rule needs loosening and nothing is leaked that names a winning idea, but the ratings table the writer will choose from is wrong in five rows, and one rule is ambiguous. Because there is one writer session per basket and a discarded draft counts in k_b, fix the inputs first and rebuild the folder. I wrote no file and read no data after 2024.

Folder checked: `~/Projects/Basket-Writer/BASKET-01`. Its `BRIEF.md` and `RATINGS.md` are identical to `lanes/BASKET-WRITER.md` and `concepts/RATINGS-EVIDENCE.md` in the repo. There are 94 notes in the folder and 94 in the repo.

## 1. The ratings table overstates five rows (most serious)

The script copies verbatim, and the gatekeeper sets no rating, so the reading of A23 item 11 is fair in principle. Five of my spot-checked rows match the lanes' last lines word for word: rows 9, 13 and 15 (lane A) and rows 12 and 26 (lane B). The problems are in what the script drops.

- **Row 23 (FX fixes) reads "strong gross; negative at full spread" because of a bug.**
  - The lane's latest proposal is "moderate pattern / weak strategy" (`~/Projects/Evidence-Lane/RATINGS-PROPOSED.md:83`).
  - The `NOTE` pattern in `gatekeeper/evidence_ratings.py` cuts `23-Evans-2018b-FCA` to `23-Evans-2018b`, calls it "not imported", and falls back to the 20 Nov rating.
  - The row's four imported notes are weak, weak, weak and moderate.
  - `basket_card.py` then reads the row as "strong", with no qualifier note.
- **Rows 5, 20 and 22 lost the lane's qualifiers.** The carry-forward only fires when the text starts with "unchanged". These three start with the rating word, so the table shows a bare "moderate". The lane's own wording was:
  - row 5: "moderate as evidence, decayed — nothing tradable in majors since the early 1990s" (lane A, line 49);
  - row 22: "moderate (gross, one market …); negative at full spread" (lane B, line 80);
  - row 20: "sample-dependent (absent in 1996–2002 ETFs, Japan); no costs in any note; nothing after 2013 read" (lane B, line 113).
  - Row 5 matters most: FX trend on majors is not barred, is copy-blocked only at h1, and the check prints no qualifier note for it.
- **Row 31 (pairs: index, metal, FX) reads a bare "moderate".**
  - This is verbatim, but the lane's same line says the moderate is for US stock pairs and that "no read paper tests index or FX pairs".
  - The lane put that in a "fit" column the table does not carry.
  - The notes on the row's own instruments are weak (Gatev) and weak (Escribano).
- **Row 18 keeps "weak to moderate" over four weak notes.** The "above its notes" flag only tests lane proposals, never a 20 Nov rating that stands. Rows 18 and 23 are both above their notes and both show "—".

**Changes:**
- (a) Let the note pattern accept a suffix such as `-FCA`.
- (b) Carry the earlier wording along whenever the latest line says "unchanged" anywhere, still verbatim.
- (c) Apply the "above its notes" flag to old ratings that stand.
- (d) Send row 31 back to the evidence lane for one line that rates the row's own instruments, or carry the lane's remark column verbatim.
- Then regenerate the table and rebuild the folder.

## 2. The locked-period rule (A23 item 7) is ambiguous for rows 20 and 22

- The brief says a rating that reaches moderate only through a `locked period seen` source cannot carry a member, and that `RATINGS.md` marks such rows.
- Row 20's only moderate note (`20-chen-2015`) and both of row 22's notes are marked "yes".
- In each case the mark is there because a web search returned a post-2024 item that was not opened, not because the paper shows post-2024 data.
- By the letter, rows 20 and 22 cannot carry a member. The writer cannot tell which reading applies, and the check only prints a note.

**Change:** the user picks the reading before the session. I recommend the strict one: it only narrows and needs no judgment. Write it in the brief and make it a hard fail in `basket_card.py`, computed per note.

## 3. Blindness

Leak grep: 0 hard hits and 52 soft. I judged every soft hit: all are rule text (zone words in DESIGN, the template, the API) or paper figures (Russell 1000, page numbers). The 94 notes and four reports hold no result of ours. I grepped all 94 notes and read passages from about 40.

- **`DESIGN-EXCERPTS.md` carries aggregate results of ours.**
  - Lines 17 and 307: "k = 91".
  - Line 69: "an idea whose known Sharpe is 0.38".
  - Line 348: "12 of 77 process-1 ideas are positive after costs".
  - Line 754: "today's k = 91 (bar 1.153)".
  - None names a concept, so the harm is low, but the writer is meant to be blind to every result. **Change:** mask these five lines by script.
  - The null and power figures (0.331, the power table, 4.8%) contain no real idea; I would leave them. Nothing about the firm or ladder simulation is in the folder.
- **`WRITER-INPUTS.md` gives away zones by joining sections 2 and 3.** A22's "Known limits" accepts this; here is its size.
  - 14 carded concepts are never barred, so the writer can read them as red.
  - Seven concepts are barred on index groups none of their cards trade, so they can be read as green or positive after costs on indices: breakouts, intraday momentum, month-end, oscillators, short-term reversal, trend and VIX timing.
  - The "other indices (data-only: no member slot)" rows make that readable at a glance and serve no purpose for the writer. **Change:** drop those 7 rows from the writer's copy. The inference remains, only less obvious.
  - The exposed case is cross-group siblings, such as trend or reversal on FX, metals or oil. A22 costs these at about 1.5 points of false pass each. I will count them at the card review.
- **Reports** `1-trend-momentum.md:285` ("below our luck bar") and `3-calendar-flows.md:232` ("below the project's walk-forward bar") name a bar, not a result. Acceptable.

## 4. Post-2024 material in the notes

No number or return after 2024-12-31 is in any note. Soft hits:

- `16-barsky-2021.md:8` and `:32`: the title "Gold's regime change?" for pages covering 2024 into 2026. This is a faint direction hint. Row 16 is weak, so it cannot carry a member. Acceptable; could be masked.
- `2-goulding-2023.md:53`: two 2026 article titles, unopened, while line 8 says "locked period seen: no". The field is inconsistent. Row 2 is weak.
- `24-harvey-2025.md:8` and `:40`: the sample was extended "through 2025", with no figure recorded.
- `22-boyarchenko-2022.md:8`, `22-lou-2019.md:8` and `:56`, `4-baltussen-2021.md:8`, `:96` and `:108`, `28-ferraro-2015.md:40`, `25-Golez-2012.md:31`, `20-chen-2015.md:8`, `20-etula-2020.md:8`, `24-graziani-2024.md:8`, `16-erb-2013.md:8`: items seen and not opened, no direction.
- "Disappeared" or "weakened" elsewhere refers to dates inside or before 2024 (for example, 2022–2023 in `16-barsky-2021.md:38`).

## 5. The brief

- A25's rules are all stated: no menus and one rule; ten before twelve with "not below the lowest of the ten"; look-back at most 24 months.
- A24's four steps are there, in order, with the "What differs" row.
- The member table's 23 columns match `COLUMNS` in `basket_card.py` name by name and in order. The hold, market-group and mechanism words match the script's vocabulary.
- There are no menu leftovers.

**Changes:**
- (a) `RATINGS-2026-11-20.md` is in the folder but not in the brief, and its header says a member is rated moderate or better "here". It rates rows 2, 10, 15, 17, 24 and 25 moderate where `RATINGS.md` says weak. Remove it, or head it "superseded; `RATINGS.md` decides".
- (b) Add one line: where the brief and the A22 excerpt differ (2 against 4 parameters, "TAXONOMY §1", the locked bar), the brief decides.
- (c) The file list says "A20.1" and omits §6.1 and `MANIFEST.md`; the folder has all of A20.
- (d) Say that the ten best-supported members are rows 1–10 of the member table, or make the check independent of order (see section 6).

## 6. The mechanical check (`basket_card.py check`)

It enforces: member count, 200 trades, at least 10 trades per member, h1/h4, parameter count, look-back, slot words, own slot, trend once per group, barred pairs for members and added conditions, copies, and the "What differs" row. Concept names in the table, the card list and the barred list match exactly.

**Should be hard fails:**
- **The locked-period mark** (section 2).
- **Ten before twelve.** It tests rows 11–12 against rows 1–10 by position, so a weak member placed in row 3 passes. Fail if any member is below the tenth-highest level.
- **Excluded concept rows.** A member on rows 34–37 (practitioner frameworks, rated "none") gets only a note; A22 item 2 excludes them outright.
- **Direction against `long_share`.** These are never compared. Fail "two-sided" outside 0.35–0.65, and fail a share of 1.0 (long-only).
- **Hold.** `hold_bucket` is never compared with `hold_h`, and a hold under 2 h is not refused.
- **Step shape.** `param_steps` is checked for keys only, not for `[down, up]` around the value.
- **Card text.** No check that each card says "locked period seen: no" or states its cost and entry type (A22 items 3 and 5.1).
- **Context symbols.** No check for at most 3.

**Fine as notes, but incomplete:**
- The qualifier note triggers on "/", " for " and "only", and misses rows 5, 9, 12, 20, 22 and 23. Print the full rating text for every member instead.
- A25 item 3 says the check "lists each member's longest look-back"; it prints only on a fail.
- Nothing stops `register` before the check passes or before the classifier has read the added conditions. That stays a process step.

## 7. What the user should know before starting

- After the evidence lane's downgrades, 12 rows read moderate or better by first word: 1, 3, 5, 9, 11, 12, 13, 19, 20, 22, 26 and 31. Row 29 is moderate as a pattern only, and row 23 is the bug.
- Of those, most are barred, excluded or do not fit the limits:
  - rows 12 and 26 are barred on all indices; row 13 on US and EU indices; row 1 on indices, and it is "weak per market";
  - row 9 is carry (excluded); row 11 needs CPI; row 19's rule uses a 20-year look-back against the 24-month limit;
  - rows 5, 20, 22, 29 and 31 are qualified away (sections 1 and 2).
- I count roughly 3 to 5 rows that can honestly carry a member, against the ten needed.
- So expect one of two outcomes: "the basket waits", or most members resting on "a source the card cites and reads in full".
- That second route bypasses the evidence lane and the blind checker. The check only notes it, and it makes the ten-before-twelve rule empty, since the lowest of the ten becomes "weak".
- A22 allows it, so this is not a block. It is the main thing I will attack at the card review.

## Conditions, in short

1. Fix `evidence_ratings.py` (note suffix; carry-forward on any "unchanged"; flag old ratings above their notes), resolve row 31 through the evidence lane, and regenerate.
2. Rule on A23 item 7 for rows 20 and 22; write it in the brief and the check.
3. Mask `DESIGN-EXCERPTS.md` lines 17, 69, 307, 348 and 754; drop the 7 "other indices (data-only)" rows from the writer's barred list.
4. Apply the brief edits in section 5(a)–(d).
5. Add the hard fails in section 6 to `basket_card.py`, with tests, before the card's check. These do not hold up the writer's start, except the ten-before-twelve reading, which the brief must state.
6. Rebuild the folder, rerun the leak grep, and start the writer in the new folder.
