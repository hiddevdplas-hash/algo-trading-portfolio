# Concept taxonomy: what the published evidence says (2026-11-20, gatekeeper chat; user: "Yes, run it tonight")

Four Fable 5.2 research agents, literature only, one per concept group. The full reports with sources are in `concepts/taxonomy/`:
- `1-trend-momentum.md`;
- `2-premia-volatility.md`;
- `3-calendar-flows.md`;
- `4-practitioner.md`.

**What the agents did not see:** no ledger, run, batch, digest or market data, so the ratings are blind to our results.
**Locked period:** no result after 2024-12-31 is recorded. Sources that showed 2025+ data are named as "locked period seen", with no
numbers.
**Caveats:**
- Many sources were read abstract-only or are marked `unverified (secondary)`. A card must check any number marked so at its source
  before quoting it.
- The "fit" arithmetic (Sharpe → R per trade) is the agents' own estimate from published numbers, not a result.

**Rating scale:**
- **strong:** ≥ 2 independent peer-reviewed studies, several markets or long samples, survives out-of-sample;
- **moderate:** peer-reviewed with some replication, but decay, cost-sensitivity or sample dependence;
- **weak:** one study, practitioner evidence only, or failed replications;
- **none:** no credible test.

## 1. Every concept, by evidence and fit

| concept | evidence | fit for our CFDs | carded |
|---|---|---|---|
| **Trend / time-series momentum** | moderate (strong only as a 50+ market portfolio) | one multi-symbol d1 / weekly card; expected Sharpe 0.3–0.6 on 11 symbols | 2009, 1014, 1040 |
| Trend: turning-point state (fast + slow blend), momentum crashes | moderate | a filter inside the trend card | none |
| Cross-sectional index momentum / relative strength | moderate | market-neutral index pairs (thin: about 7 indices) | none |
| Intraday momentum (rest of day → last 30 min) | moderate / strong gross; equity indices only | edge ≈ cost; 30-min hold under the hold floor | 2000, 2001, 1019, 1009 |
| FX trend rules; cross-sectional FX momentum (majors) | decayed since the 1990s; "basically non-existent after costs" in majors | **drop** as stand-alone | 1040 |
| Breakouts, compression (NR7, squeeze) | weak; direction untested | entry for the trend card at most | 1025, 3000, 3006, 3008, 3009 |
| Dow theory / market structure | weak (one old study) | slow filter; few trades | none |
| Chart patterns | weak | dominated by plain trend rules | 1042 |
| **Carry** | strong as total return; **none** on the price path | fails once swap is zero (A20.1) | none |
| Dollar carry (spot part) | moderate | one slow USD signal, effectively one bet | none |
| Currency value (PPP) | moderate | needs CPI and years-long holds | none |
| **VIX / volatility-risk-premium timing of indices** | moderate | usable; slow, long-biased, few independent bets | 1033, 1035, 3017 |
| Volatility-managed exposure | moderate (equity indices), weak elsewhere | a sizing rule, not an entry; the two-sided version contradicts its mechanism | 1002 |
| Volatility regimes; OVX, GVZ | strong for volatility itself; weak for direction | filter only | 1025, 3000, 3006, 3008, 3009 |
| COT hedging pressure | moderate (commodity cross-section), weak (FX, indices) | about 0.1% a week per leg ≈ our cost on gold; swap eats it | 1031, 1043 |
| Rate-differential changes → FX; real yields → gold | weak | thin; same-day link, no documented lead | 1032, 3018 |
| Safe-haven (JPY, CHF) and post-stress rebound | moderate (same-time), weak (lead) | JPY crosses with VIX context | 1039 |
| Skew, basis / roll, FX VRP, low-beta across indices, commodity currencies | weak to moderate | mostly not expressible on our data | 1030 |
| Return seasonality (same month / weekday / slot) | moderate (strong in stocks, thin in indices / FX) | too few symbols for the cross-section | 1019 |
| Turn-of-month | moderate | indices d1, about 12 events a year, long-only | 2005, 1011, 2012 |
| Pre-holiday, day-of-week, Halloween, triple witching | weak / unusable | too few trades or reversed | none |
| Overnight drift | strong as a fact; **negative after spread** in its own paper (Sharpe 1.1 → −0.5) | only the conditional version (after closing sell pressure) | 1041, 2007 |
| FX fixes | strong gross; negative at full spread | 2.5 bp per leg vs about 1 bp cost | 1000, 1001, 1022, 2002, 2004, 2006 |
| Month-end / pension rebalancing | moderate | indices, multi-day, conditional on the month's stock-vs-bond drift | 1011, 2002, 2012 |
| Option expiry, dealer gamma | moderate | mostly under the hold floor | 1006, 1007, 1021 |
| **Short-term reversal (index level)** | moderate; gross Sharpe about 0.6 pooled over 20 indices; RSI(2): none peer-reviewed | indices d1, **conditional on high VIX** (Nagel) | 2008, 2011, 2013, 1027 |
| Stop clustering at levels (Osler) | moderate for existence, weak tradable | real, 4–6-point lift in 15-min bounce rates, hours not days | 1010, 3011, 3014, 1004 |
| Cross-market lead-lag | moderate monthly, weak daily (oil → CAD "ephemeral") | thin | 1029, 1037, 1013 |
| FX home-hours drift | moderate | only EURUSD cleared costs in its source | 1018, 1015, 1008 |
| Opening-range / initial-balance breakout | weak to moderate | intraday; hold floor | 0002, 2015, 3001, 3003, 3013 |
| Pairs / cointegration (index, metal, FX pairs) | moderate in stocks, weak for our pairs | needs the hedge helper; dear second legs | 1017, 1028 |
| Band mean reversion (Bollinger, Keltner) | weak (decayed after 2001) | daily index version is crowded | 2008, 2011, 2013 |
| Oscillators (RSI, MACD, stochastic, ADX) | weak after data-snooping correction | no stand-alone edge expected | 2008, 3007 |
| **Market profile / auction theory** | **none**: no rigorous test exists | codable; only multi-day angles left, as fresh hypotheses | 1024, 1026, 1036, 1038, 3003, 3005, 3013 |
| **Wyckoff** | **none** (range-break pieces: weak) | springs codable; volume part parked | none (related 1010, 3011, 3014) |
| ICT / smart money concepts | none | codable, no tested edge | 3014, 1004 |
| Elliott, Fibonacci, Gann, harmonics, candlesticks, pivots, "confluence" | none (Fibonacci and candlesticks tested and rejected) | **do not card** | none |

## 2. What the four reports agree on
1. **Costs kill most documented short-horizon effects in their own papers.** Overnight drift, FX fixes, home-hours drift and intraday
   momentum are a few basis points gross against our 1–2 bp on the cheapest symbols. This is the same pattern as our ledger (median edge
   before costs +0.010 R against 0.065 R of costs), now confirmed from outside.
2. **What survives is conditional, multi-day and, for the premia, swap-bound:**
   - reversal when VIX is high;
   - overnight drift after closing sell pressure;
   - month-end flows conditional on the month's returns;
   - trend with a turning-point state;
   - index relative strength.

   Unconditional calendar clocks are the decayed part of the literature.
3. **The practitioner frameworks (market profile, Wyckoff, ICT, Elliott, Gann) have no rigorous costed test.** The 7 red profile cards
   are consistent with that. Multi-day versions are fresh hypotheses, not literature-backed. Any such card must state the placebo it has
   to beat (a size-matched random zone or level).
4. **Slow premia are paid in swap.** A 20-night hold on a d1 1-ATR stop costs about 0.3–0.6 R in swap on the paying side, and many
   trades across correlated symbols are one bet.

## 3. The finding that matters most: published Sharpes sit below our bar
- **G1 needs an unseen daily Sharpe of about 1.15** at today's test count (k = 91); it rises with every test.
- **What the literature reports:**
  - trend on 11 CFD symbols, expected 0.3–0.6;
  - real trend funds 0.4 (2000–2009) and 0.2 (2010–2019);
  - index reversal gross about 0.6, pooled over 20 indices;
  - our only green (2008) made 0.38 unseen.
- **Meaning:** a single literature-backed strategy on our symbols is unlikely to clear G1 on its own. The pipeline was built to reject
  anything that isn't exceptional, and the evidence says exceptional single strategies are rare here.
- **Three honest consequences:**
  1. More cards of ordinary quality will mostly fail at G1, whatever the volume.
  2. The realistic candidates are **conditional designs that roughly double a documented effect.** Conditioning is selection, so it
     belongs on the card before the run.
  3. Professional systematic traders reach Sharpe ≈ 1 by **combining many weak, uncorrelated strategies**. Our design judges each one
     alone. That is the A19 question (near-miss portfolio, parked to week 6 after two sceptic blocks). It is the user's decision whether
     to bring a portfolio route forward as a prospective design, set before any result it would use.

## 4. Consequences for `lanes/CONCEPTS.md` (the draft rotation; the user decides)
- **Corrections to the draft:**
  - "Trend as a portfolio" is justified as **one** card, not as the likely way through the bar.
  - Two-sided volatility-managed exposure and OVX / GVZ direction lack support; keep them as filters only.
  - The rate-differential trend rests on one working paper; dollar carry is the better-documented half.
  - Cross-sectional FX momentum on majors: drop.
- **Concepts with documented conditional leads** (first in any rotation): reversal × VIX; turn-of-month / rebalancing × the month's
  relative returns; trend × turning-point state × sibling-index confirmation; index relative strength; safe-haven rebound × VIX;
  overnight drift × closing sell pressure. The last is limited by the firms' overnight-gap clause and costs.
- **Fresh hypotheses, no literature** (only with a stated placebo, and with lower priority): multi-day market profile, Wyckoff
  springs of multi-week ranges, swing structure.
- **Do not card:**
  - Elliott, Fibonacci, Gann, harmonics, candlesticks, pivots, naked POC as a stand-alone signal;
  - carry via swap;
  - FX-only trend and cross-sectional FX momentum on majors;
  - pre-holiday, day-of-week, Halloween, triple witching (too few independent trades);
  - NR7 / squeeze direction.
