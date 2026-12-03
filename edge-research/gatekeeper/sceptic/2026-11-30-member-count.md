# Sceptic review: how many ratings rows can carry a first-basket member (2026-11-30)

*(oos-sceptic; narrow review, not one of the three standard gates. I wrote no file in the project, read no data after 2024-12-31 and did not read `runs/sealed/`. I did my own count before reading the gatekeeper's.)*

**Verdict: AGREE WITH CORRECTIONS.** The gatekeeper's main conclusion stands: the table is far short of ten. But its count is too lenient in three places. Row 3 is not clean, row 13 cannot carry a member, and row 1 is only arguable because of a script artefact. I found nowhere that it was too strict.

## 1. What I checked

- Rules: `lanes/BASKET-WRITER.md` "Choosing members"; `DESIGN.md` A22 items 2, 3 and 7; A23 items 5–7; A24 part A; A25 items 1–3; A14 §2.5.
- Table: `concepts/RATINGS-EVIDENCE.md`, 67 rows. By first rating word I get 1 strong, 14 moderate, 37 weak, 4 none, 11 no rating. This matches the gatekeeper.
- The 15 rows at moderate or better: 1, 3, 5, 9, 11, 12, 13, 19, 20, 22, 23, 26, 29, 31, 56.
- Notes: the field "What CFD price data can and cannot express" in every note of those 15 rows.
- Bars: the 48 keys of `gatekeeper/basket-prep/barred-reasons.json`, less the data-only group.
- The mechanical check `gatekeeper/basket_card.py`. It now hard-fails a `long_share` of 0 or 1 (lines 221–223) and the locked-mark case (lines 264–267).

## 2. Per-row verdicts

| row | concept | my verdict | deciding rule | gatekeeper | same? |
|---|---|---|---|---|---|
| 3 | Cross-sectional index momentum | **arguable, leaning cannot** | A22 item 2 excludes "market-neutral index pairs (one direction per bloc)"; see 3.1 | clean | **no** |
| 1 | Trend / time-series momentum | **arguable on the table as printed; cannot on the lane's own latest words** | "read the rating's own qualifiers"; see 3.2 | arguable outside indices | partly |
| 13 | Volatility-managed exposure | **cannot** | long-only as the main logic; under 10 trades a year; barred on US and EU indices; see 3.3 | arguable on JP225 | **no** |
| 9 | Carry | cannot | carry via swap excluded (A20.1); price-path part rated weak | cannot | yes |
| 56 | Pre-FOMC drift | cannot | news calendar as entry signal (A14 §2.5); also long-only | cannot | yes, different reason (3.4) |
| 20 | Turn-of-month | cannot | A23 item 7: the only lifting note (`20-chen-2015`) is locked-marked; also long-only | cannot | yes |
| 22 | Overnight drift | cannot | A23 item 7: both notes marked; barred on US indices and gold; long-only; hold under the floor | cannot | yes |
| 12 | VIX / VRP timing of indices | cannot | barred on all three index groups; the concept is index-only | cannot | yes |
| 26 | Short-term reversal (index) | cannot | barred on all three index groups; index-only | cannot | yes |
| 23 | FX fixes | cannot | "weak strategy" in the lane's words; barred on USD majors; the reversal lasts one minute (hold floor) | cannot | yes |
| 11 | Currency value | cannot | A25 item 3: the nominal signal is a 5-year spot change, 60 months against 24 | cannot | yes |
| 19 | Return seasonality | cannot | A25 item 3: 20-year look-back, the paper's floor is 5 years; the weekday form is US stocks only and "infeasible" | cannot | yes |
| 5 | FX trend (majors) | cannot | lane: "nothing tradable for majors after spreads"; the brief names this exact case | cannot | yes |
| 29 | FX home-hours drift | cannot | lane: "moderate pattern / weak strategy"; a member trades the strategy | cannot | yes |
| 31 | Pairs / cointegration | cannot | lane's reason: no read paper tests index or FX pairs; plus the bloc rule (3.5) | cannot | yes |

**Weak and unrated rows:** none can carry a member through the table.
- The 4 "none" rows are a hard fail in the check.
- The 37 weak rows can only come in through "a source the card cites and reads in full" (A22 item 2). That route skips the evidence lane and the blind checker, and the check only prints a note.
- If it is used, A25 item 2's "lowest rating among the ten" becomes "weak" and the rule is empty.
- The 11 "no rating" rows are not in the slot vocabulary (`basket_prep.py concepts()` has 37 rows). The brief says "a row of `RATINGS.md`", which now has 67. It is moot today, but it is a script fact and not a written rule.

## 3. Where I disagree, with the reasons

### 3.1 Row 3 is not clean (gatekeeper too lenient)
- The rating was earned on a long-winners / short-losers spread: P3–P1 8.7% a year, Sharpe 0.73, "market-neutral within the class by construction" (`3-Asness-2013.md`).
- The note's own "Can" line is "a long-top / short-bottom pair rebalanced monthly". That is a market-neutral index pair, excluded by name in A22 item 2.
- The engine enforces it. Every index is one bloc (A22 item 7; `BLOCS` in `basket_prep.py`). First-in-wins skips the opposing leg, so the member runs as one leg chosen by fill order.
- No single leg carries the rating:
  - Long winners only (11.0% a year) is long-only as the main logic. The check refuses `long_share` 1.
  - Short losers only has a negative raw expectation: losers earned +2.3% a year.
  - A rule that picks the leg from the market's own trend or from VIX is an added condition on a barred pair (trend × indices, VIX timing × indices).
- The cross-section is thin: about four independent regions, so one or two names per leg against the paper's six.
- The 10-trade floor is marginal. A 12-month rank with one name per leg changes a few times a year. It reaches 10 only if positions are closed and re-opened monthly, and half of those legs are then skipped by the bloc rule. This is my estimate, not a measurement.
- The check does not catch any of this: a two-leg member reports `long_share` near 0.5 and passes.
- **What would change my mind:** a written reading from the user that "market-neutral index pairs" means cointegration pairs only, plus an engine answer on what a two-leg index member does under the bloc rule. Without both, the row is "cannot".

### 3.2 Row 1 is arguable only because the table hides the lane's qualifier
- The table prints the 20 Nov rating: "moderate (strong only as a 50+ market portfolio)", source "proposal not used: not imported: 1-Hurst-2017".
- The lane's latest line for row 1 (`Evidence-Lane/RATINGS-PROPOSED.md:97`) is "moderate as portfolio / weak per market". It cites only Goulding, Moskowitz and Huang, all imported and checked, and says "1-Hurst-2017 withdrawn".
- The script still rejects it. The "unchanged" carry-forward unions the cited notes of every earlier line (`evidence_ratings.py`, `cited = sorted(set(cited) | set(out[row][1]))`), so the withdrawn Hurst note stays in the list.
- With the lane's own words, a one-market-group member (gold and silver, or the two oils) is "weak per market" and cannot carry. `1-Huang-2020` says gold, silver and crude all have insignificant 12-month slopes. `1-Goulding-2023` puts the static Sharpe at 0.06 for 2009–2022.
- The "above its notes" flag on row 1 is a second artefact. It fires on the word "strong" inside the qualifier, not on the first rating word.
- FX is not an escape. FX trend is row 5, which the lane qualifies away for majors.
- Trades: a 12-1 sign rule flips about 1.6 times a year per symbol. For a 12-month return sampled monthly, ρ = 11/12 and the crossing rate is arccos(ρ)/π ≈ 0.13 a month. That gives about 3 a year on two symbols. The floor is met only by monthly re-entry, which also changes the member's weight.
- **What would change my mind:** nothing on the evidence side. This is the same class of fault as section 1 of my 29 Nov report, and it should be fixed in the script before any writer folder is built.

### 3.3 Row 13 cannot carry a member (gatekeeper too lenient)
- Volatility-managed exposure is a long index position re-sized by inverse variance. That is long-only as the main logic (A22 item 2), and the check refuses `long_share` 1.
- `13-Harvey-2018` gives 1–5 round trips a year, below the floor of 10.
- `13-Cederburg-2020`: every trade here already risks a fixed 1 R on an ATR stop, so the paper's unmanaged benchmark "does not exist here".
- The moderate notes rest on the US market factor and on equity indices generally. JP225 is simply the one index group that is not barred, which is a choice made by our own results.
- It can serve as an added condition on another member, but not on US or EU indices, where the pair is barred.

### 3.4 Row 56: right verdict, weak reason
- "Eight events a year" does not decide it. Trades count over all symbols, so 8 events × 2 or 3 indices is 16–24.
- What decides it is A14 §2.5 (the news calendar as an entry signal) and long-only.

### 3.5 Row 31: a stronger reason than the one given
- Gold–silver, WTI–Brent and any two USD pairs are each inside one bloc. A long/short pair there loses one leg to the bloc rule. Index pairs are excluded by name.
- So no pair on our instruments can run as a pair, whatever a paper finds.

### 3.6 Was the gatekeeper too strict anywhere? No.
- **Row 5 on crosses:** a cross of two majors is still major currencies. No note tests crosses. `5-Menkhoff-2012` says the net effect for majors is nil after spreads and nil after 1992.
- **Row 29:** both notes say only EUR/USD clears costs. The lane's rating does not carve out EUR/USD; it says "weak as a strategy". This is the closest call in the table, and it is still "cannot" as written.
- **Row 20:** the strict locked-mark reading is the written rule. It is also long-only, and its window overlaps month-end (row 24), which is barred on every index group by an idea that was positive after costs.
- **Row 11, nominal part:** 60 months. A 24-month variant is not what any note tested.

## 4. Process point (a): commit a371153, `gatekeeper/evidence_ratings.py`

- **Still copies only the lanes' words: yes.** A rating is one of three things: the lane's proposal text, the 20 Nov table's text, or the constant "no rating (new row: not in the 2026-11-20 table)".
- **Can a new row get a rating word the lane did not write: no.** The constant holds no scale word. A new row gets a scale word only from a lane proposal whose cited notes are all imported. Odd new rows read lane A only and even rows lane B only. The lanes' files follow that split (A: 39–75 odd; B: 38–74 even), so no proposal is dropped or crossed.
- **Rows 1–37: only row 18 changed,** from "weak to moderate" to the lane's "weak", because `18-fernandez-perez-2018` was imported. The lane B "no." header change altered no old row (checked with `git show a371153 -- concepts/RATINGS-EVIDENCE.md`).
- **Reproducible:** `--check` on both lane folders prints the committed summary line (123 notes, 67 rows, 52 from notes, 15 old, 1 above its notes, 10 locked marks, 30 new).
- **Not from today, but still open:** the row 1 carry-forward fault in 3.2. Also, the check reads rows 5, 9, 23, 29 and 31 as "moderate" or "strong" by first word and only prints a note. For those rows the writer's reading and my card review are the only guard.

## 5. Process point (b): could the wanted papers add a row?

| row | papers | could a good read lead to a member? | what still stops it |
|---|---|---|---|
| 28 | Rapach-Strauss-Zhou 2013; Driesprong 2008 | **Possibly; the only real candidate.** Monthly, price-only, short look-back, 12 or more trades a year, not barred, one direction in the bloc. | These are two different effects with one study each; "moderate" needs replication. No allowed copy of either is found. "Lagged US return → other indices" has P&L close to one-month trend on indices, which is barred because a trend idea was positive after costs. It would be a cross-concept sibling of a known positive. |
| 15 | Kang-Rouwenhorst-Tang 2020; Basu-Miffre 2013; Tornell-Yuan 2012 | **Unlikely.** | Kang and Basu are cross-sections of 26–27 commodities; we have three, and Gorton's paper excludes two of them. The row has a failed replication for commodities and a direct null test for FX (Klitgaard). One more FX paper does not make "moderate". |
| 20 | McConnell-Xu 2008; Lakonishok-Smidt 1988 | **No.** | An unmarked moderate note would lift the A23 item 7 bar. The member is still long-only (hard fail) and a near-sibling of barred month-end. Reading unmarked papers to wash out a locked mark defeats the rule's purpose. |
| 1 | Hurst 2017 | **No.** | The lane's proposal with Hurst is already "moderate diversified / weak per single market". Reading it fixes that wording in the table. |
| 3 | Richards 1997; Chan 2000; Bhojraj 2006 | **Adds no row.** | More support does not remove the market-neutral exclusion. Richards is a 3-year reversal: a different concept and above 24 months. |
| 31 | HMM 2023; Krauss 2015; Baur-Tran 2014 | **No.** | Every pair on our instruments is inside one bloc (3.5). The HMM paper is unrefereed with unconfirmed authors. |

So I rank row 28 first, as the gatekeeper does. I rate row 15 well below its second place, and rows 20, 1, 3 and 31 at zero.

**Selection risk of ranking papers by which rows are unbarred:**
- The bars come from our own results. An unbarred, carded row is known to be red; a barred one is known to be positive.
- Reading only for unbarred rows makes the evidence lane's reading order a function of our results. The lane is meant to be result-blind.
- The direct effect is mild: red siblings bias a basket against passing (A22 item 3).
- Two effects are not mild:
  - Papers are picked because they are expected to lift a rating, while contrary papers on the same rows stay unread (row 56's decay paper, row 50's Ernst et al.).
  - The search drifts to concepts next to barred ones: row 28 beside trend × indices, row 20 beside month-end. A22 costs a cross-group sibling at about 1.5 points of false pass each: 6.5% instead of 5% with one, about 10% with three.
- The clean way is for the user to download the list in its own order, or all of it, and for the lane to rate what arrives on the same scale with its evidence-against search. If the ranking is used, it should be logged as result-informed, and any member from it listed on the basket card as a sibling.

## 6. The maths of the gap

- A25 item 2 needs ten members from the best-supported concepts, each with its own slot.
- Honest carriers today: none clean; at most two rows under generous readings (3 and 1).
- Even at the gatekeeper's count (1 clean, 2 arguable), with one row possibly on two market groups, the ceiling is 4 or 5 members against 10.
- A22 item 2 then gives two outcomes: the basket waits, or most members rest on a source the writer reads alone. The second outcome is what I will attack at the card review.

**COUNT: 0 clean, 2 arguable** (row 3 only under a narrow reading of "market-neutral index pairs"; row 1 only on the table as printed, not on the lane's own latest words).

**Verdict: AGREE WITH CORRECTIONS**
