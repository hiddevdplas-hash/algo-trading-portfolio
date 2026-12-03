# Concept catalogue for Claude's ideas (DRAFT 2026-11-20, gatekeeper chat; user: "yes draft it")

**Superseded in part by `concepts/TAXONOMY.md` (2026-11-20, evidence-rated by four Fable research agents):** several leads below lack literature support (see TAXONOMY §4); the rotation is to be revised with the user before adoption.

Status: **reference only, not in force.** The rotation in force from Mon 23 Nov 2026 is `lanes/ROTATION.md` (strongest concepts first, from TAXONOMY §4); this file holds notes on our results, so dossier writers do not read it. Its order below is replaced. It changes no bar, k rule or DESIGN
text. It steers what the one daily Fable run of Claude's ideas works on: **one concept at a time, in depth**, instead of a broad sweep.
Inputs used to write it: the cards in `ideas/cards/`, `lanes/FAMILIES.md`, `engine/STRATEGY-API.md`, `data-checks/cost-in-R.md`. Screen
results enter only as "red is final" (a red design is never re-carded); concept order uses card counts, not results.

## Why
- 82 cards cluster in a few families:

  | family | cards |
  |---|---|
  | mean reversion / fades | 30 |
  | trend / breakout | 25 |
  | calendar / session | 23 |
  | FX flows | 16 |
  | volatility | 5 |
  | positioning | 3 |
  | rates | 2 |

  A broad lane keeps returning to the same few ideas.
- A concept (auction theory, Wyckoff, Dow) describes real market behaviour. The edge, if any, lies in the specific conditions and rules,
  and in designs that clear costs: holds of a day or more, the cheap symbols, and enough trades.
- **What depth must not become:** trying variant after variant of one concept until one passes. Every card counts in k (all real rows for
  87% of ideas). The dossier step below fixes the designs **before** any result in the concept.

## How a concept is worked
1. **Dossier first, no card.** One Fable run writes `concepts/<concept>.md` and commits it before any card of that concept. It contains:
   - definitions, and every tool as a formula computable on closed bars, with the engine hook it uses;
   - the mechanism: who is on the other side, why it should persist, when it should fail;
   - the evidence read in full (OpenAlex, practitioner sites, books' published summaries; never copied code), with samples and effect
     sizes;
   - what our data can and cannot express;
   - the family's existing cards, and how each new design differs from them (red is final);
   - the cost of each candidate symbol and timeframe, from `data-checks/cost-in-R.md`;
   - **3–6 candidate rule designs, ranked, with the reason for the rank.** No data is looked at.
2. **Cards come only from the dossier's list, in its order.** A design not on the list before the concept's first screen result can't
   become a card in that cycle. At most **6 cards per concept per cycle**, and at most 2 a run.
3. **Variants go into one card's grid,** not separate cards. The user's example (bias from the daily TPO, intraday bias from a 4 h, 6 h or
   session profile) is one card with "profile window" as a declared parameter. A separate card costs 1 real row each time it is screened.
   Grid points add no row at the screen; they become tune rows only if the card goes to G1. (For the few clean ideas, the declared grid
   size does enter k through k_eff.) Amber variations (at most 3) follow §6.4 as usual.
4. **Flags:** popular concepts are widely published, so `source overlap` is usually **yes** when a tested sample is cited, and a family that
   is already carded is a **seen family** (k = all real rows). The card says so; the dossier doesn't argue it away.
5. **All standing card rules apply:**
   - hold floor: no median hold under 2 h without a measured move ≥ 3 × cost;
   - cheap symbols by default, and the cost quoted from the table;
   - the carry-only line (A20.1);
   - no news-calendar entries;
   - no long-only main logic;
   - VWAP fades closed (A17).
6. **Rotation:** one concept a week. Day 1 is the dossier, the following days up to 2 cards each, until the concept's 6 cards or its
   list runs out. Order: least-covered concepts first (table below).

## Tools every concept may use (engine, `engine/STRATEGY-API.md`)
- **Bars:** m15, h1, h4 and d1 of the 42 store symbols, 2014-11 → 2024-12. Decisions use closed bars only.
- **TPO (price × time) profiles,** computed in the module from closed m15 or m30 bars over any window: daily, cash session, h4, h6,
  composites of N days.
  - Building blocks: POC, value area (70%), VAH and VAL, initial balance (first hour), single prints, poor highs and lows, excess tails,
    shape (P, b, D, double distribution), open type and open location versus prior value.
  - TPO is price-only, so A13's whole-session condition does not apply to it.
- **Volume profiles (A13):** tick count per price bin over at least one whole session (cash, 24 h, week, or composites). The card names
  its TPO twin, the bin size in ATR, and states that a profile is final only at the session's close.
- **Context symbols (A14.1):** up to 3 other store symbols as inputs.
- **Outside series (A14 §2, A16):**
  - COT, as `cot:<legacy|disagg|tff>:<market>:<column>`;
  - volatility indices: `vix:VIX|VIX3M|VIX9D|OVX|GVZ|VVIX|SKEW`;
  - yields and rates: `dgs:`, `rates:`;
  - FRED series: `fred:DFII10|T10YIE|DTWEXBGS|WALCL`;
  - calendars: `calendar:monthly_expiry|quarterly_expiry|index_roll`.
- **Currency-strength indices (A16):** `ctx["fx_index"]` for 8 currencies.
- **Cash sessions:** `engine/sessions.py`, dated opens and closes per index.
- **Not available:**
  - order flow (delta, footprint, depth of market);
  - bar-level tick volume (A13.4: climaxes, surges, volume filters, volume-weighted indicators);
  - news as an entry;
  - single stocks, bonds and crypto.

## The concepts
Coverage counts cards in the family (`lanes/FAMILIES.md`); "red" means every screened card of that family so far, and red designs are
final.

### 1. Auction market theory and market profile (TPO)
- **Mechanism:** markets rotate inside accepted value until new information pushes them out. Then they either return (responsive traders
  win) or migrate (initiative traders win). Day types and open types tell which side is in control.
- **Tools:**
  - daily, session, h4 / h6 and composite TPO profiles;
  - value-area relations: open in, above or below value; overlapping, higher or lower value;
  - the 80% rule;
  - initial-balance range and extensions;
  - single prints, poor highs and lows, excess tails;
  - naked POCs;
  - balance-to-imbalance (bracket break with acceptance);
  - profile shapes and day types.
- **Already carded, all red:** 1024 (excess-tail defence), 1026 (open-in-value rotation), 1036 (single-print traverse), 1038 (value
  migration, metals), 3003 (initial-balance failed auction), 3005 (re-entry into prior value after a balanced day), 3013 (opening-range
  acceptance retest). **All seven are next-session or intraday designs.**
- **Untried angles (leads):**
  - **multi-day balance → imbalance:** a composite value bracket of N days broken with acceptance (≥ 2 sessions outside value), held
    days, not hours;
  - **higher-timeframe bias as a filter:** weekly or daily value migration sets the side; a lower-timeframe profile (h4, h6, session)
    sets the entry; holds of a day or more (the user's idea, as one card with the profile window as a grid parameter);
  - **naked-POC magnet** on a multi-day horizon;
  - **day-type persistence:** after a trend day closes on its extreme, the next session's behaviour.
- **Watch:** the hold floor. Most profile trades are intraday, and intraday designs cleared costs 1 time in 25.

### 2. Wyckoff (price structure plus horizontal volume)
- **Mechanism:** large operators accumulate or distribute inside trading ranges; a test beyond the range (spring, upthrust) that fails
  marks the end of the range. Cause (range width and duration) sizes the effect (the move after the break).
- **Tools:**
  - range detection (duration, width in ATR, touches of both edges);
  - springs and upthrusts: a break beyond a range edge and a reclaim within n bars;
  - sign of strength and back-up to the edge;
  - point-and-figure cause count as a target;
  - the composite volume profile of the range (A13), with its TPO twin;
  - higher-timeframe context (Dow trend, item 3).
- **Not testable:** bar-by-bar volume (selling climax, effort vs result per bar, no-demand bars), parked under A13.4.
- **Related cards:** stop runs and false breaks 1010, 3011, 3014.
- **Untried angles:**
  - springs and upthrusts of **multi-week ranges** on d1 / h4, held days;
  - cause-sized targets (P&F count) against fixed-R targets;
  - range composite profile: break of the range's value area versus its edge.

### 3. Dow theory and market structure
- **Mechanism:** trends persist through higher highs and higher lows; confirmation across related averages filters false moves; trends
  end on a failed swing.
- **Tools:**
  - swing detection on d1 / h4 (fractals or ATR-zigzag, closed bars only);
  - break of structure and change of character;
  - primary vs secondary trend (weekly vs daily swings);
  - **cross-index confirmation** with context symbols (US30 with US500 / USTEC, DE40 with STOXX50);
  - swing-based stops.
- **Related cards:** 25 trend and breakout cards, mostly intraday breakouts; 2009 (monthly time-series momentum).
- **Untried angles:**
  - swing-structure trend on the cheap symbols with a confirmation filter from a sibling index, held days to weeks;
  - failed-swing (secondary-trend) reversal against the primary trend.

### 4. Volatility: regimes, clustering, risk premium
- **Mechanism:** volatility clusters and mean-reverts. Implied usually sits above realised (insurance sellers are paid). Compression
  precedes expansion. Vol-of-vol and skew price tail fear.
- **Tools:**
  - ATR and realised volatility over several windows;
  - VIX, VIX3M and VIX9D (term structure), VVIX, SKEW;
  - **OVX for oil, GVZ for gold**;
  - realised-minus-implied spread per asset;
  - compression measures (ATR percentile, NR7, Bollinger width).
- **Related cards:** 1002, 1033, 1035 (vol control, VRP, VIX day signals); 1025, 3000, 3006, 3008, 3009 (breakouts and regime switches);
  3017 (VIX term structure).
- **Untried angles:**
  - **GVZ / OVX** as the gold and oil equivalents of the VIX signals (no card yet);
  - asset-specific realised-minus-implied spread;
  - two-sided volatility-managed exposure (open family, Moreira & Muir version made two-sided).

### 5. FX drifts and flows
- **Mechanism:** flows that must happen at known times or for non-profit reasons (hedging, rebalancing, fixes) and the rate differentials
  behind currencies.
- **Tools:**
  - currency-strength indices;
  - 2-year yields of US, JP, UK, CA, DE, CH and AU (`dgs:`, `rates:`);
  - the broad dollar (`fred:DTWEXBGS`), the Fed balance sheet (`fred:WALCL`);
  - session clocks;
  - VIX as a risk-off context for JPY and CHF.
- **Related cards:** fixes (1000, 1001, 1022, 2002, 2004, 2006), session drifts, month-end flows, 1032 (rates → FX), 1034 and 1040
  (currency strength).
- **Untried angles:**
  - **2-year rate-differential trend** on weekly holds, priced on the price path (A20.1: positive swap can't carry it);
  - risk-off FX (JPY, CHF) on a VIX term-structure turn;
  - broad-dollar trend and the Fed balance sheet as a slow filter on EURUSD, USDJPY, XAUUSD.
- **Cost:** only EURUSD, USDJPY, AUDUSD, EURJPY, GBPUSD and GBPJPY are cheap. Crosses cost 0.15–0.34 R at h1.

### 6. Positioning (CFTC COT)
- **Mechanism:** crowded speculative positions unwind; hedgers pay a premium to speculators who take the other side.
- **Tools:**
  - Legacy, Disaggregated and TFF reports;
  - managed money, leveraged funds, asset managers, dealers;
  - levels and ≥ 52-week percentiles (A14: preferred over week-on-week changes).
- **Related cards:** 1031 (crowded-level unwind), 1043 (hedgers' premium).
- **Untried angles:**
  - TFF asset managers against leveraged funds (divergence) on index CFDs;
  - managed money in gold and oil (Disaggregated) combined with a price-trend failure;
  - COT as a filter on a trend card, not as the trigger.

### 7. Intermarket and lead-lag
- **Mechanism:** markets price shared news at different speeds and through different holders.
- **Tools:** context symbols; spreads and ratios; rolling relative strength.
- **Related cards:** 1017, 1028, 1029, 1037, 1039; 3018 (real yield on gold).
- **Untried angles:**
  - oil → CAD lead-lag (open family);
  - USDJPY → JP225;
  - US 10-year yield → USTEC on daily holds;
  - US500 → DE40 at the European open, held to the US close (needs the hold floor).

### 8. Trend following as a portfolio (time-series momentum, Carver-style)
- **Mechanism:** slow-moving risk premia and under-reaction. Diversification across many symbols raises the trade count, which lowers
  the edge needed per trade (about +0.05 R from 900 trades).
- **Tools:**
  - breakout (Donchian) and moving-average crossovers on d1 / h4;
  - volatility-scaled exposure;
  - all 11 cheap symbols in one card.
- **Related cards:** 2009 (monthly).
- **Untried angles:** a multi-symbol trend card on the cheap 11 with weekly decisions; one card, one screen, many trades.

### 9. Liquidity, stop runs and levels
- **Mechanism:** stops cluster beyond obvious highs, lows and round numbers. Their execution pushes price through, and the move often
  reverses once they are filled.
- **Tools:**
  - prior-day and prior-week highs and lows, swing extremes, round numbers;
  - sweep-and-reclaim patterns (closely related to Wyckoff springs).
- **Related cards:** 1010, 3011, 3014.
- **Untried angles:** sweeps of **multi-week** extremes, held days (the existing cards are intraday).

### 10. Calendar and institutional schedules
- Continues the existing theme in `lanes/MARKET-LOGIC.md` (institutional-schedule catalogue).
- **Open families:** pre-holiday drift (exchange holidays are not in the engine's session table, so the card must state its holiday list
  as a published rule), quarterly triple-witching week (`calendar:quarterly_expiry`).
- **Not:** central-bank meeting dates as an entry clock (dropped 2026-11-20: firm news rules).

### 11. Mean reversion and statistical relationships
- **Mechanism:** liquidity provision is paid; related prices can't drift apart forever.
- **Tools:**
  - cointegrated index pairs (US500 / USTEC, DE40 / STOXX50) traded as one card;
  - z-scores of ratios;
  - multi-day oversold or overbought on the cheap symbols.
- **Related cards:** 30 fade and pullback cards (2008 is the one green; it failed G1).
- **Untried angles:** pairs or relative value with a declared hedge ratio (needs the hedge-conflict helper for multi-pair index cards,
  an engine item built when first needed).

### Out
- **Order flow:** no data, and the user agrees it isn't worth the build.
- **Bar-level tick volume** (A13.4).
- **News-driven entries.**
- **Sentiment from forums or social media** (parked for good).

## Order of the rotation (least-covered first; one concept a week)
1. Volatility, including OVX and GVZ (5 cards).
2. Positioning (2).
3. FX rate differentials and dollar (concept 5: rates 2, flows already 16, so the rates part).
4. Wyckoff (0 dedicated cards).
5. Trend as a portfolio (1).
6. Dow structure.
7. Auction theory, multi-day angles only (7 cards, all next-session or intraday).
8. Intermarket.
9. Liquidity and stop runs.
10. Mean reversion and relative value.
11. Calendar.

The user may reorder before adoption. After adoption, the order changes only between cycles, never because of a result inside a cycle.

## Open for the user
- **Adopt** (the brief points to this file; the routine works the rotation), or change concepts or order first.
- **Dossiers in advance:** dossiers are not tests (no ledger rows, no k). They could be written up front by Fable subagents in the
  gatekeeper chat, one per concept, so the daily run starts from a finished dossier. This week's Fable allowance (31% used) resets
  Sat 21 Nov 09:00, so tonight's spare allowance would otherwise go unused.
- **Cards per cycle:** 6 per concept (proposed). With 11 concepts that is at most 66 cards over about 11 weeks.
