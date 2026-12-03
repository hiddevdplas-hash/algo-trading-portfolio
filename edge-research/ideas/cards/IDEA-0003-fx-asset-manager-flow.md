# IDEA-0003: follow real-money currency flows (CFTC TFF asset managers' 4-week position change) on five USD majors

| field | value |
|---|---|
| status | dead (red at the screen, T20261203-024908; DESIGN A30 item 2: zone from engine.ideas.screen_result) |
| lane | your ideas |
| source (OPERATIONS §4) | the user's pilot (2026-12-03, `gatekeeper/PILOT-PLAN-2026-12-03.md` H2, approved by the user the same day "Use H2 and H4 as the first pilot"; DESIGN A30); drafted by the gatekeeper from its own reasoning and CFTC's TFF explanatory notes |
| family | positioning (CFTC COT): real-money flow, followed |
| seen family (DESIGN §3.7) | no |
| seen family, why | none: not VWAP-derived; not a repair of a RoboQuant template |
| locked period seen (DESIGN A1) | no: no source with results after 2024. Hindsight mark: written by Opus 5.5 (knowledge into 2025–26) and by a gatekeeper that has seen all 94 results, including the two red COT cards 1031 and 1043; no symbol, direction or parameter was picked from 2025–26 markets |
| data-mined | no |
| data-mined, why | rule, symbols, threshold and window were set in the pilot plan of 2026-12-03 before any run. **One change from the plan, also before any run:** the exit moved from Friday 16:00 to **11:00 New York** (more liquid, clear of the class-B pre-weekend block); the user froze these rules on 2026-12-03 (DESIGN A30 item 1). Data read before this card: the TFF series itself (coverage, release times, signal counts: `gatekeeper/pilot-2026-12/h2_series_check.py`, `h2_count.py`) and the h1 bar **times** (h2_count runs the module on the real bar times with synthetic prices); never a price or a return. A15 §6.4 backstop: no (below) |
| A15 §6.4 backstop | no: no mined rule that reached judging shares a traded symbol and h1 with this card (`gatekeeper/pilot_import.py` `judged_mined_rules`, 10 rules, 2026-12-03; no metric read) |
| source overlap (DESIGN A11.3) | yes |
| source overlap, why | conservative: the card's reasoning sits on concept row 15, whose notes the card can't map month by month onto 2016-11 → 2024-12 (Klitgaard & Weir's sample is 1993–2003, outside it), so yes (k = all real rows at G1, A11.3). CFTC's explanatory notes are definitions, not a tested sample. Defaults from a source: no |
| context symbols | none |
| outside series | cot:tff:099741:Asset_Mgr_Positions_Long_All; cot:tff:099741:Asset_Mgr_Positions_Short_All; cot:tff:099741:Open_Interest_All; cot:tff:096742:Asset_Mgr_Positions_Long_All; cot:tff:096742:Asset_Mgr_Positions_Short_All; cot:tff:096742:Open_Interest_All; cot:tff:232741:Asset_Mgr_Positions_Long_All; cot:tff:232741:Asset_Mgr_Positions_Short_All; cot:tff:232741:Open_Interest_All; cot:tff:097741:Asset_Mgr_Positions_Long_All; cot:tff:097741:Asset_Mgr_Positions_Short_All; cot:tff:097741:Open_Interest_All; cot:tff:090741:Asset_Mgr_Positions_Long_All; cot:tff:090741:Asset_Mgr_Positions_Short_All; cot:tff:090741:Open_Interest_All |
| grid size | 3 |
| class (DESIGN-CONSTRAINTS §0) | B (Monday to Friday, flat for the weekend) |
| two-sided | yes: the side follows the sign of the asset managers' change; no direction is preferred |
| slot | USD majors · positioning · two-sided · 1–5 days |
| card version | v1 |

## Why should this exist
1. **Who is on the other side, who pays:**
   - **The flow we follow:** CFTC's "Asset Manager/Institutional" category is pension funds, endowments, insurance companies,
     mutual funds and managers whose clients are mostly institutional (CFTC, *Traders in Financial Futures: Explanatory Notes*).
     Their currency positions follow mandates, committee decisions and hedge-ratio changes. Those are worked over weeks, not done
     in one trade.
   - **Who is paid:** dealers and leveraged funds take the other side of each tranche and lean against it. While the program keeps
     coming, its price pressure keeps coming too. We follow the flow; the counterparty is whoever fades a persistent buyer or seller
     too early.
2. **Why it persists:** real money is slow by design: governance, benchmarks, quarterly reviews. A change seen over 4 weeks of
   reports is likely mid-program. The report is public, but it is coarse, three days late and futures-only. A fast trader who could
   see the program would see it in their own OTC flow, not here.
3. **When it should fail:**
   - **Futures are a small slice.** CME currency futures are a small share of FX turnover; asset managers' OTC forwards dominate, so
     the futures change may not mirror the real program.
   - **The program may be done by the time we can trade.** Positions are as of Tuesday, published Friday 15:30 New York, and traded
     Monday 08:00 London: six days after the measurement.
   - **Classification changes.** CFTC staff may reclassify a trader ("a trader's classification may change over a period of time",
     explanatory notes). A move between categories shows up as a 4-week change that is no flow at all.
   - **Mixed motives.** Positions held as hedges of foreign assets move with asset prices, not with views.
   - **Shock weeks.** Weeks dominated by a central-bank surprise: the price moves on news, not flow.
4. **Evidence before testing:**
   - **Regulator material** (read 2026-12-03, CFTC's TFF explanatory notes PDF, cftc.gov):
     - the four TFF categories and their definitions;
     - classification by predominant activity, judged by staff and changeable over time;
     - positions are each Tuesday's open interest;
     - the report comes in futures-only and futures-and-options formats; this card uses **futures only**, as stored.
   - **Our engine's release rule** (`engine/series.py`, A14 §2): the actual release date at 15:30 New York, holiday shifts and
     shutdown catch-ups included, later candidate when unsure.
   - **Series check** (`gatekeeper/pilot-2026-12/h2_series_check.py`, series only), all five codes:
     - 754 reports each, as-of 2010-07-20 → 2024-12-24;
     - released at 15:30 New York in 100% of reports: on a Friday 90.1%, a Monday 6.6%, another day 3.3%;
     - median lag from as-of to release 3.8 days, longest 39.9 days (the 2018–19 shutdown);
     - **current vintage** (A14 §2.3). The engine owner's 91 point-in-time checks of 2026-11-17 covered Legacy fields only. **The
       TFF bound was measured before this card's screen** (DESIGN A30 item 4, the user's timing; `data-checks/cot/README.md`, "TFF
       revision bound", `revision-bound-tff.json`).
       - 9 point-in-time TFF futures-only pages (`financial_lf`, 2018-06 → 2023-10), giving 45 market-week comparisons across all 5
         markets.
       - **0 differences** in the three columns used: largest relative revision 0.
       - **Usable by A30's fixed rule** (≥ 30 comparisons, ≥ 4 markets). Bound = 0, so the G2 COT stress stays at ±1%, and the
         "vintage not point-in-time for TFF" note is not triggered.
       - **Limits:** the 95% upper bound on revised market-weeks is about 6.4% (about 28% if revisions come as whole reports, 0 of 9
         pages); weeks before 2018-06 and in 2024 are not covered.
   - **Evidence against, read (`concepts/evidence/15-Klitgaard-2004.md`):** Klitgaard & Weir (FRBNY *Economic Policy Review* 2004),
     CME currency futures 1993–2003. Weekly changes in speculators' net positions move with the same week's exchange rate, but **do
     not predict the next week** (Granger p > 0.05 for all seven currencies). That is a different trader group (non-commercial),
     with a one-week change and no release lag. It is still the only read test of "position change → next week" in FX, and it is
     negative. Concept row 15 (COT) is **weak** for FX.
   - **Our own results (seen, as a challenge):** both COT cards are red, at about +0.03 R before costs:
     - 1031, crowded speculator level, faded: −0.008 R net, +0.030 R before costs;
     - 1043, hedgers' one-week change, metals: −0.002 R net, +0.026 R before costs.
     
     This is the third card in a family with two reds, on 4 of 1031's 5 symbols at the same timeframe. It differs from both in trader
     group (asset managers, TFF), signal (a 4-week change, z-scored) and direction (follow). The mining sweep's COT family was Legacy
     non-commercial level percentiles only (`mining/SPEC.md`, read by the gatekeeper).
   - **On the project's own stop list:** row 15 × USD majors is closed to paper-backed literature-pilot cards
     (`gatekeeper/literature-pilot/EXCLUDED-PAIRS.md`). That list binds the pilot only; this own-reasoning card is not bound by it.
     The user sees it anyway.
   - **A14 §2.3(b)** prefers levels or percentiles over week-on-week changes near a threshold. This card uses a **4-week** change,
     because the mechanism is a flow, not a stock. The z-score over 104 reports keeps the threshold in units of the series' own scatter.
     The G2 ±1% COT stress applies later.
   - **Cost first** (`data-checks/cost-in-R.md`, FTMO venue):

     | pair | round trip at a 2-ATR d1 stop, median (p75) | swap a night, d1 1-ATR, L / S (2024) |
     |---|---|---|
     | EURUSD | 0.024 (0.038) | −0.016 / +0.001 |
     | GBPUSD | 0.036 (0.051) | −0.008 / −0.005 |
     | AUDUSD | 0.037 (0.056) | −0.010 / −0.005 |
     | USDJPY | 0.029 (0.044) | +0.010 / −0.018 |
     | USDCAD | 0.041 (0.061) | −0.004 / −0.012 |

     - **Round trip:** the table's d1 column decides at the 17:00 New York rollover, the dearest hour. Entering at 08:00 London
       instead, the h4 1-ATR medians scaled to a 2 × d1-ATR stop give **0.007–0.011 R**. That figure is **derived, not a table row**;
       the table's d1 rows are the upper case.
     - **Swap** over Monday → Friday is 6 charge nights (Wednesday's triple), at half the 1-ATR figure: about −0.05 R to +0.03 R a
       trade at 2024 rates, about −0.015 R averaged over 2014–24.
     - **All-in about 0.025 R a trade** with the derived round trip; **0.04–0.055 R** with the table's d1 rows. The engine charges the
       real cost either way.
   - **Trade count and the edge it needs** (`gatekeeper/pilot-2026-12/h2_count.py`: the module on the real h1 bar times, synthetic
     prices, real TFF series):
     - **915 expected trades on 376 distinct signal Mondays.** The **first possible entry is 2016-02-01**: the module records a
       report only through a bar, the h1 history starts 2014-01-07, and 109 reports are needed. About 103 a year from then.
     - Green needs net ≥ max(+0.05, 2 × 0.79 ÷ √915 = 0.052) = **+0.052 R**, so about **+0.08–0.10 R gross**: about 12–15 bp on
       EURUSD a week-trade, roughly a tenth of a weekly standard deviation.
     - G1's luck bar (about 1.12) needs roughly **+0.10 R net**.
     - **The screen's t overstates.** About 2.4 trades per signal Monday share the USD; with a design effect of about 1.5, a zero-edge
       rule clears t ≥ 2.0 about 5% of the time, not 2.3% (sceptic, 2026-12-03). G1's daily Sharpe corrects this; the screen does not.
     - The walk-forward's first training windows (from 2014-11) hold few or no trades.
     - The mechanism gives no size. The bar is plausible only if real-money pressure is still a material share of a week's move.
       Against it are this family's two results (+0.026 and +0.030 R before costs) and the 80 screens' median (+0.010 R).
     - **Cost share** at that gross: about ⅓ to ½.

## Rules (defaults)
- **Symbols:**
  - EURUSD (TFF 099741, Euro FX);
  - GBPUSD (096742, British pound);
  - AUDUSD (232741, Australian dollar);
  - USDJPY (097741, Japanese yen; the sign is inverted: long yen futures = short USDJPY);
  - USDCAD (090741, Canadian dollar; inverted).
  
  These are the cheap USD majors with a TFF market. USDCHF is left out: 0.074 R round trip at this stop, about twice the others.
- **Decision timeframe:** h1 (one job, five symbols); days for the ATR from `engine.dailybars` (New York days).
- **Reports:** a report is recorded when the three series of its market change release time together. A = (asset-manager long −
  short) ÷ open interest. D4 = A now − A four reports earlier. z = D4 ÷ the population SD of the previous 104 D4 values.
- **Entry:** at the close of the h1 bar that closes **08:00 London on Monday** (London clock, daylight saving followed; = 09:00
  Amsterdam; a market order, live from that close). Conditions:
  - the report in force was released at most 4 days earlier: a report delayed to Monday 15:30 New York is not public yet, so that
    week is skipped;
  - it was released 4–10 days after the one before it, which skips most shutdown catch-up weeks;
  - 104 earlier D4 values exist (109 reports recorded through bars: first possible entry 2016-02-01);
  - abs(z) ≥ k.
  
  **Age and gap are measured from release times, not as-of dates** (the module sees no as-of). So one stale week passes:
  **Monday 2023-03-06 trades on the report as of 2023-02-07** (released 2023-03-03 after the ION outage), positions 27 days old.
  That is up to 5 trades and not look-ahead. An as-of rule would need the engine owner; it is not added.
  
  **Side** = sign(D4) for EURUSD, GBPUSD and AUDUSD, and the opposite sign for USDJPY and USDCAD.
- **Stop:** 2.0 × ATR(14) of completed New York days (Wilder), broker-side, set at the fill. No target.
- **Exit:** at the close of the h1 bar that closes **11:00 New York on Friday** (around the London 4 pm fix; liquid; New York clock).
  The class-B weekend flat covers any missing bar.
- **Expected trades per year:** about 103 over five pairs from 2016-02 (915 in the screen period, on 376 signal Mondays).
- **Walk-forward:** 24 / 3.

## Parameters (at most 3 tuned)
| parameter | default | reason | allowed values (grid, declared now) |
|---|---|---|---|
| k | 0.75 | about 45% of weeks signal (series count), so frequency stays near 100 a year, which the G1 bar needs | 0.5, 0.75, 1.0 |

Fixed (not tuned):
- **4-report change:** about one month, the time a real-money program runs.
- **104-report window:** two years.
- **Stop 2 × d1 ATR:** a week's noise with room.
- **Entry:** Monday 08:00 London, the first liquid hour after the release and the weekend block.
- **Exit:** Friday 11:00 New York, the last liquid hours before the weekend flat.

## Prop fit
- **Weekend:** none; class B, flat before the weekend.
- **Overnight:** four nights of swap (Wednesday triple), counted at FTMO's rates.
- **News:** high-impact releases fall inside the week. M0 is judged; news modes M1–M3 are reported by the engine.
- **Activity:** at most one trade per pair a week, no scalping, no hedging inside the account. Opposite USD positions across pairs
  in one week are possible (for example long EURUSD and long USDJPY); DESIGN's one-direction-per-bloc rule applies at the portfolio
  stage, not at the screen.

## Amber budget (only if the quick screen says amber; each line written and committed before it runs)
| # | change | reason (what information it adds) | written (date) |
|---|---|---|---|
| V1 | | | |
| V2 | | | |
| V3 | | | |

## Results (ledger test ids only; numbers live in the ledger and the digest)
- quick screen: T20261203-024908 (red)
- amber variations:
- tuning / walk-forward:
- stress:
- gatekeeper:
