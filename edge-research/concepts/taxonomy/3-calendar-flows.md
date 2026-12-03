# 3. Calendar, flows, reversal and microstructure: evidence-rated concepts

Literature only (2026-11-20). No ledger, run, batch, digest or market data was opened; nothing after 2024-12-31 is recorded.

**Source labels.** `read in full` = the free full text was obtained this session and its abstract, introduction, main results and
(where present) cost section were read; it does not mean every appendix. `abstract only` = only the abstract (or abstract plus
introduction) was read this session. `unverified (secondary)` = cited from a search-result summary or from the reviewer's prior knowledge
of the paper, not re-read this session: check before a card quotes a number from it.

**Cost yardsticks used below** (from `data-checks/cost-in-R.md`, median round trip, 1-ATR stop). h1: US30 0.046 R, DE40 0.047, EURUSD
0.073, USTEC 0.077, USDJPY 0.081, US500 0.083, XAUUSD 0.085, AUDUSD 0.087, EURJPY 0.092, GBPUSD 0.093, GBPJPY 0.099; USDCAD 0.119,
JP225 0.147, STOXX50 0.176, XTIUSD 0.213. d1: US30 0.010, US500 0.014, USTEC 0.015, XAUUSD 0.025, DE40 0.026, XTIUSD 0.037, JP225 0.040,
EURUSD 0.047, USDJPY 0.057. In price terms the h1 figures are roughly: EURUSD ≈ 1 pip (≈ 0.9 bp), USDJPY ≈ 1.1 bp, US500 ≈ 0.6 index
points (≈ 1.5–2 bp), US30 ≈ 1 bp, XAUUSD ≈ 0.30 USD (≈ 2 bp), USDCAD ≈ 1.4 bp, XTIUSD ≈ 0.075 USD (≈ 12 bp). (bp conversions are the
reviewer's arithmetic from the table's ATR column and a typical price level; approximate.) DE40 history starts 2021-09 and oil 2017-07,
which cuts their trade counts.

## Summary table

| # | concept | rating | fit for our CFDs | already carded |
|---|---|---|---|---|
| 1 | Return seasonality (same month / weekday / slot) | **moderate** (strong in single stocks; thin for indices, commodities, FX) | Too few symbols for cross-sectional version | 1019 |
| 2a | Turn-of-month | **moderate** | Indices, d1, 12 events a year each; multi-index | 2005, 1011, 2012 |
| 2b | Pre-holiday | **weak** (documented decay and reversal) | Few events, long-only: poor | none (open family) |
| 2c | Day-of-week | **weak** | No | none direct (weekend: 1005, 1020, 2014) |
| 2d | Halloween / sell-in-May | **moderate** as a fact; unusable | 1 trade a year, long-only | none |
| 2e | Overnight vs intraday, overnight drift | **strong** as a fact; negative after spread | 1.5 bp/day gross < US500 cost | 1041, 2007 |
| 3a | FX fixes (pre-fix dollar bid, post-fix reversal) | **strong** gross; negative at full spread | 2.5 bp per leg vs ≈ 1 bp cost | 1000, 1001, 1022, 2002, 2004, 2006 |
| 3b | Month-end / pension rebalancing | **moderate** | Indices, multi-day holds; conditional on month's relative return | 1011, 2002, 2012 |
| 3c | Option expiry, dealer gamma, leveraged ETFs | **moderate** | Index last-30-min is under hold floor | 1006, 1007, 1021, 1002 |
| 3d | Index / commodity roll | **moderate**, decayed | Calendar spread not tradable on CFDs | none |
| 4 | Short-term reversal, index and FX level | **moderate** (index, gross Sharpe ≈ 0.6); **weak** (FX); RSI(2) **none** peer-reviewed | Indices d1, multi-index, VIX-conditional | 2008, 2011, 2013, 1027, 2010, 3004, 1012 |
| 5 | Stop / take-profit clustering, round numbers | **weak** as a tradable edge | Effects last minutes to hours; cost-bound | 1010, 3011, 3014, 1004 |
| 6 | Cross-market lead-lag | **moderate** monthly (US → others); **weak** daily (oil → CAD) | Daily lag is "ephemeral"; USDCAD 0.12 R | 1029, 1037, 1013 (related) |
| 7a | Market intraday momentum (rest of day → last 30 min) | **strong** gross; no after-cost test | Indices only; 30-min hold; not in FX | 2000, 2001, 1009, 1002 |
| 7b | FX time-of-day (home-hours depreciation) | **moderate** | EURUSD only cleared costs in source | 1018, 1015, 1008 |
| 7c | Intraday volatility periodicity | **strong**, non-directional | Filter / stop sizing, not an entry | none (as a filter) |
| 7d | Large open move → intraday reversal (index futures) | **weak** after costs | US indices, intraday | 3016 |
| 7e | Option-expiration week return | **weak** | Monthly, long-only tilt | 1007 (monthly); quarterly open |
| 7f | Weekend / Monday effects (FX, gold, oil) | **weak** | Gap risk clause | 1005, 1020, 2014 |
| 7g | FX bank-holiday effect | **weak** (single author) | A few events a year per pair | none |
| 7h | Oil inventory-day patterns (not on the release) | **weak** | Oil costs 0.21 R at h1 | 1023, 1016 |

---

## 1. Return seasonality (same calendar month, weekday, intraday slot)

**Definition.** An asset that did relatively well in a given calendar month (or weekday, or half-hour slot) in past years tends to do
relatively well in that same month (weekday, slot) again. It is a **cross-sectional** effect: long the historical same-period winners,
short the losers.

**Mechanism.** Recurring flows and recurring risk exposures: tax dates, dividend and bonus cycles, fund inflows on fixed days,
institutions that split orders over the same time of day on consecutive days (Heston, Korajczyk & Sadka). The other side is whoever
supplies liquidity to those repeating orders. It should fail when the flow calendar changes, and it needs a wide cross-section so that
asset-specific noise averages out.

**Key sources.**
- Keloharju, Linnainmaa & Nyberg, "Return Seasonalities", *Journal of Finance* 71(4), 2016; NBER WP 20815 "Common Factors in Return
  Seasonalities" (https://www.nber.org/papers/w20815). US stocks 1963–2011: same-calendar-month strategy earns 13% a year gross.
  **Commodities** (24 futures, 1970–2011, 2–3 per leg): 0.93% a month, t = 1.93. **Country indices** (15 MSCI countries, 1970–2011,
  3 per leg): 0.48% a month, t = 2.20; same-minus-other-month difference t = 2.76. All before costs. `read in full` (abstract, §5.4.3).
- Heston & Sadka, "Seasonality in the cross-section of stock returns", *JFE* 87, 2008: US stocks, same-month effect at annual lags for
  up to 20 years. `unverified (secondary)`.
- Heston, Korajczyk & Sadka, "Intraday patterns in the cross-section of stock returns", *Journal of Finance* 65, 2010: half-hour returns
  of NYSE stocks continue at exact daily multiples for up to 40 trading days; the effect is of the order of the spread, so it matters
  for execution timing more than for a stand-alone strategy. `unverified (secondary)`.
- FX and index-futures versions: no peer-reviewed study of cross-sectional same-slot seasonality in FX or index futures was found.
  Time-of-day effects in FX exist but are a different thing (unconditional drift by session: see 7b).

**Replication and decay.** The stock result is replicated internationally (Heston & Sadka 2010, *JFQA*, `unverified`) and by Keloharju
et al. (2021, *JFE* 139, seasonal reversals offset the seasonalities; `unverified`). McLean & Pontiff (2016, *JF*; `unverified`) report
that published cross-sectional predictors lose roughly half their return after publication. For commodities and country indices there
is the one test above, with t-values of about 2 before costs and before any multiple-testing adjustment.

**Evidence rating: moderate.** Strong and replicated for single stocks; for our asset classes it rests on one study with t ≈ 2 and a
sample ending 2011.

**Fit for our CFDs.** Poor in the published form. The country-index test used 15 markets with 3 per leg; we have about 7 indices (US500,
USTEC, US30, DE40, STOXX50, UK100, JP225), three of them near-duplicates. A monthly long-short of 1–2 indices per leg gives ≈ 24–48
trades a year, monthly holds, cost per trade negligible at d1 (US500 0.014 R, JP225 0.040 R), but the effect per position is tiny
relative to a month's index volatility (0.48% a month long-short spread against ≈ 4–5% monthly index volatility: a gross Sharpe of
roughly 0.3–0.4 in the source). Commodities: we have gold, silver, WTI and Brent only. The intraday same-slot version is a
spread-sized effect in stocks and has no index or FX evidence. No firm-rule issue.

**Already carded.** 1019 (same-slot intraday persistence, index).
**Untried angles (leads).**
- Same-calendar-month relative strength across the 7 indices and across the 8 currency-strength indices as **one filter** on another
  card (e.g. side selection inside a trend card), not as a stand-alone edge.
- Same-weekday seasonality (Keloharju et al. document a daily-frequency version in stocks): untested for indices or FX in the
  literature; with ≈ 2,500 days it at least has the sample size, but it is pure pattern-mining without a named flow.

---

## 2. Calendar effects

### 2a. Turn-of-month (TOM)

**Definition.** Index returns concentrate in the last trading day of the month and the first three of the next.
**Mechanism.** Month-end pay, pension contributions and fund inflows are invested at the start of the month; institutions that must
raise cash for month-end payments sell a few days earlier (settlement lag), which depresses prices before the turn and releases them
after (Etula et al.). The other side: anyone selling into the early-month inflow. It should weaken as settlement cycles shorten
(T+3 → T+2 → T+1) and as the pattern is front-run.

**Key sources.**
- McConnell & Xu, "Equity Returns at the Turn of the Month", *Financial Analysts Journal* 64(2), 2008
  (https://ideas.repec.org/a/taf/ufajxx/v64y2008i2p49-64.html). CRSP daily, 1926–2005: investors earned no reward for market risk
  outside the turn-of-month days; present in 31 of 35 countries; not confined to small caps or to quarter-ends. Before costs.
  `abstract only`.
- Etula, Rinne, Suominen & Vaittinen, "Dash for Cash: Monthly Market Impact of Institutional Liquidity Needs", *Review of Financial
  Studies* 33(1), 2020 (https://doi.org/10.1093/rfs/hhz054). Returns are weak from T−8 to T−4, reverse around T−3 (the last settlement
  day that guarantees cash at month-end), and are high from T+1; evidence across liquid markets worldwide; institutions' cash needs are
  the stated driver. `abstract only` (plus the authors' slides summary; magnitudes not seen).
- Lakonishok & Smidt, "Are seasonal anomalies real? A ninety-year perspective", *RFS* 1(4), 1988: DJIA 1897–1986, TOM and pre-holiday
  returns anomalous. Ariel (1987, *JFE*). `unverified (secondary)`.
- Sullivan, Timmermann & White, "Dangers of data mining: the case of calendar effects in stock returns", *Journal of Econometrics* 105,
  2001: once the full universe of calendar rules is accounted for, no calendar rule is significant. `unverified (secondary)`.

**Replication and decay.** The most replicated calendar effect (many countries, a century of US data), and Etula et al. give it a
mechanism with out-of-sample-style cross-country support. But Sullivan et al. is a direct warning that the family as a whole is
data-mined, and Plastun et al. (below) find calendar anomalies in the US fading after the 1980s. No peer-reviewed after-cost test on
index futures or CFDs for 2014–2024 was found.

**Evidence rating: moderate.** Long samples, many countries and a named flow, but long-only, with documented fading and a credible
data-mining critique.

**Fit.** US500, US30, USTEC, DE40, UK100, JP225, STOXX50 on d1; 4-day hold, 12 events a year per index (≈ 120 per index over the
store, so it needs ≥ 2 indices in one card to reach 150 trades, and the indices' events are the same days: effective sample ≈ 120).
Cost is not the problem (US500 d1 0.014 R; swap ≈ 4 nights long at about −0.03 R a night at h1 scale, less at d1). The problems:
**long-only main logic**, and index returns on the same four days are highly correlated, so many symbols add little.
**Already carded.** 2005 (turn-of-month index), 1011 (month-end balanced-fund rebalance), 2012 (dash-for-cash pre-month-end reversal).
**Untried angles.** The two-sided version implied by Etula et al.: short T−8 → T−4, long T−3 → T+3, as one card (check 2012 does not
already do this); TOM conditional on the month's equity-vs-bond relative return (links to 3b).

### 2b. Pre-holiday drift

**Definition and mechanism.** Abnormally high index returns on the trading day before an exchange holiday; explanations are short
covering and reduced selling before a closed day. Other side: nobody identifiable, which is a weakness.
**Key sources.** Ariel, "High stock returns before holidays", *Journal of Finance* 45, 1990 (US 1963–1982: pre-holiday days earn
many times the average day); Kim & Park, *JFQA* 29, 1994 (US, UK, Japan). Both `unverified (secondary)`. Chong, Hudson, Keasey &
Littler, "Pre-holiday effects: international evidence on the decline and reversal of a stock market anomaly", *Journal of
International Money and Finance* 24(8), 2005 (https://ideas.repec.org/a/eee/jimfin/v24y2005i8p1226-1236.html): the US effect
**reversed in 1991–1997 and was gone in 1997–2003**. `abstract only`.
**Replication and decay.** Replicated before 1990; the best-known post-publication study finds decline and reversal. No evidence of a
return in 2004–2024 was found.
**Evidence rating: weak.** Failed post-publication.
**Fit.** ≈ 8–9 US holidays a year → ≈ 90 trades per index over the store; long-only; one-day hold. Below the trade floor on one index,
and the indices share the days. **Already carded:** none (listed as an open family in `FAMILIES.md`). **Lead:** the literature says
this slot is weak; if it is carded, the card should state the Chong et al. decay as the base rate.

### 2c. Day-of-week

**Sources.** French (1980), Gibbons & Hess (1981) on the negative Monday; Schwert, "Anomalies and market efficiency" (2003, Handbook)
finds the weekend effect gone after its publication. Plastun, Sibande, Gupta & Wohar, "Rise and fall of calendar anomalies over a
century", *North American Journal of Economics and Finance* 49, 2019 (https://doi.org/10.1016/j.najef.2019.04.011): US calendar
anomalies had a "golden age" in the mid-20th century and have mostly disappeared since the 1980s. All `unverified (secondary)`.
**Evidence rating: weak.** Disappeared after publication. **Fit:** none. **Carded:** weekend variants 1005, 1020, 2014.

### 2d. Halloween / sell-in-May

**Sources.** Bouman & Jacobsen, *American Economic Review* 92, 2002 (36 of 37 countries). Zhang & Jacobsen, "The Halloween indicator,
'Sell in May and Go Away': Everywhere and all the time", *JIMF* 110, 2021 (https://doi.org/10.1016/j.jimonfin.2020.102268): all
available index history worldwide (62,962 monthly observations); winter returns exceed summer returns in most markets and the effect
persists after the 2002 publication. `abstract only` (market count and effect size not seen: an earlier version reports about 4
percentage points a half-year, `unverified`).
**Evidence rating: moderate** (peer-reviewed, out-of-sample support, but contested by data-mining critiques such as Maberly & Pierce
2004). **Fit: none as a strategy.** One round trip a year per index, long-only (or long/flat), ≈ 10 trades per index over the store.
At most a slow regime filter. **Carded:** none.

### 2e. Overnight vs intraday returns; the overnight drift

**Definition.** US equity index returns accrue mostly outside the cash session, and inside the night mostly around the European open.
**Mechanism.** Dealers who absorbed end-of-day selling carry inventory overnight and are paid for it when European traders arrive
(Boyarchenko et al., a Grossman–Miller inventory story; stronger after sell-offs and when VIX is high). Lou et al.: different
clienteles trade at the open and at the close. The other side is the customer who demanded immediacy at the US close.

**Key sources.**
- Boyarchenko, Larsen & Whelan, "The Overnight Drift", FRBNY Staff Report 917 (2020, rev. 2022; later *Review of Financial Studies*)
  (https://www.newyorkfed.org/research/staff_reports/sr917). E-mini S&P 500, 1998–2020. The 02:00–03:00 ET hour averages
  **1.48 bp a day (3.7% a year)**, positive in 20 of 23 years, the only hour that survives multiple-testing corrections. Strategy
  2004–2020: long 02:00–03:00 has a **Sharpe of 1.1 before costs and −0.5 after the bid-ask spread**; long 01:30–03:30 1.3 before and
  0.3 after; the conditional version (only after negative closing order flow, about half the days) 1.8 before and 1.1 after. The
  authors: "With transaction costs, the OD is not profitable in practice." The conditioning variable is signed futures volume in the
  last hour, **which we do not have**. `read in full`.
- Lou, Polk & Skouras, "A tug of war: overnight versus intraday expected returns", *JFE* 134, 2019
  (https://personal.lse.ac.uk/polk/research/TugOfWar.pdf). US single stocks: overnight and intraday return components each persist
  and offset each other for years; a cross-sectional single-stock result, not an index-timing rule. `abstract only`.
- Cliff, Cooper & Gulen (2008, WP); Kelly & Clark (2011, *J. Financial Econometrics*): the US equity premium is earned overnight.
  Bondarenko & Muravyev, "Market return around the clock: a puzzle" (*JFQA* 2023) replicate the European-open concentration.
  Hendershott, Livdan & Rösch (2020, *JFE*). All `unverified (secondary)`.

**Replication and decay.** The fact is replicated by several teams and persists through 2020. The after-cost result is negative in
the primary source at futures spreads, which are tighter than ours. NightShares launched overnight-return ETFs in June 2022
(mentioned in SR 917); their later fate was not checked.

**Evidence rating: strong** as a documented regularity; as a tradable edge at our costs the source itself says no.

**Fit.** US500 h1 round trip is 0.083 R ≈ 1.5–2 bp, against a gross 1.48 bp a day in the best hour and about 2–3 bp for the wider
01:30–03:30 window. US30 is cheaper (0.046 R ≈ 1 bp) but still leaves almost nothing. Daily trades (≈ 250 a year) so sample size is
ample; it is the per-trade margin that fails. Long-only. The whole close → open hold (≈ 4.6% a year in the source ≈ 1.8 bp a day
gross) also carries a swap night (US500 long −0.16 R at h1 scale in 2024) and the firms' gap clauses.
**Already carded.** 1041 (overnight inventory drift, US index), 2007 (EU-open window US500).
**Untried angles.** The source's profitable variant conditions on closing order imbalance; a **price-only proxy** (close in the lower
part of the day's range, last-hour return negative, VIX high) is the natural lead, held from the US close or Asian evening to
03:30 ET (hold > 2 h). The asymmetry (reversal after sell-offs, little after rallies) is the documented part; it overlaps the
RSI(2)/IBS family (2008, 2011), so a card must say what the overnight window adds.

---

## 3. Forced and scheduled flows

### 3a. FX fixes (Tokyo 9:55, ECB 14:15 CET, London 4 pm WM/R)

**Definition.** The dollar appreciates into each major fix and depreciates after it (a "W" over the day for foreign currencies
against USD).
**Mechanism.** Customers (index trackers, corporates, funds) hand dealers fix orders with a net demand for dollars; dealers hedge
before the fix, pushing the dollar up, and the pressure unwinds after. Other side: the fix customers, who accept the fix price for
benchmarking reasons. Should fail as fix windows lengthen (WM/R went from 1 to 5 minutes in February 2015) and as algorithms spread
the flow.

**Key sources.**
- Krohn, Mueller & Whelan, "Foreign Exchange Fixings and Returns around the Clock", *Journal of Finance* 79(1), 2024
  (https://doi.org/10.1111/jofi.13306; Bank of Canada SWP 2021-48 read). G9 currencies vs USD, spot, forwards and futures, 1999–2019.
  Dollar portfolio: −5.0% a year into the Tokyo fix, +5.3% after; −4.2% into the ECB fix, +4.6% after London; t-statistics 4.5–11.7;
  **about 2.5 bp per leg per day**; present throughout the sample. Costs: with the full quoted spread average returns turn
  **negative for most windows**; with half the spread they are positive (Sharpe 0.12–1.03); the Tokyo reversal at half-spread has been
  negative for EUR and GBP and flat for JPY since about 2013. `read in full`.
- Evans, "Forex trading and the WMR fix", *Journal of Banking & Finance* 87, 2018: unusual price dynamics in the minutes around the
  4 pm fix, with partial reversal afterwards; strongest at month-ends. `unverified (secondary)`.
- Melvin & Prins, "Equity hedging and exchange rates at the London 4 p.m. fix", *Journal of Financial Markets* 22, 2015
  (https://ideas.repec.org/a/eee/finmar/v22y2015icp50-72.html): a month's equity-market outperformance predicts that currency's
  depreciation into the **month-end** fix (foreign investors re-hedge), with part of the move reverting the next day. `abstract only`.
- Ito & Yamada (2017) on the Tokyo fix and gotobi days; Caminschi & Heaney, "Fixing a leaky fixing" (*Journal of Futures Markets*
  2014) on the London PM gold fix. `unverified (secondary)`.

**Replication and decay.** Several independent teams and data sets agree on the pattern. After the 2013 scandal and the 2015 window
change the month-end fix effects are reported as smaller (a 2024 pre-registered reassessment in *Pacific-Basin Finance Journal*,
doi 10.1016/j.pacfin.2024.102652, title seen only: worth reading before any new fix card).

**Evidence rating: strong** for the gross pattern; **after costs it is negative at full quoted spreads in the primary source.**

**Fit.** EURUSD, USDJPY, GBPUSD, AUDUSD. Gross ≈ 2.5 bp per leg against ≈ 0.9–1.1 bp round-trip cost on EURUSD and USDJPY at h1
(0.073 and 0.081 R) leaves ≈ 1.5 bp before slippage, on holds of a few hours: with a 1-ATR h1 stop (≈ 12 bp) that is roughly +0.1 R
gross, +0.03 to +0.05 R net at best, and the source says the post-2013 years are worse. Daily trades, so t can be reached; the margin
is the issue. The pre-fix leg is a scheduled-flow entry, not a news entry (the fix is not a release), but the 4 pm fix sits close to
some US data times.
**Already carded.** 1000 (LBMA auction), 1001 (oil settlement), 1022 (PBoC fix), 2002 (month-end fix equity hedge), 2004 (Tokyo fix
gotobi), 2006 (Europe fix USD reversal). The family is well covered.
**Untried angles.** The whole-session form (hold USD from the NY close to the Tokyo fix, or from the London fix to the NY close:
≥ 2 h holds, one cost for ≈ 2–2.5 bp) as a **multi-pair dollar basket**; Melvin–Prins conditioning (month's relative equity return
sets the side at month-end) if 2002 did not already use it.

### 3b. Month-end, quarter-end and threshold rebalancing (pensions, balanced funds)

**Definition.** Funds with fixed stock/bond weights sell the asset that outperformed; the trades are predictable from relative
returns and cluster at month-end and when drift thresholds are hit.
**Mechanism.** Mandated rebalancing is price-insensitive; front-runners and liquidity providers are on the other side. Fails if funds
randomise timing.
**Key sources.**
- Harvey, Mazzoleni & Melone, "The Unintended Consequences of Rebalancing", NBER WP 33554, 2025 (https://www.nber.org/papers/w33554).
  When equities are overweight relative to a 60/40 target, equity returns are **17 bp lower the next day**; two signals (threshold =
  intra-month, calendar = month-end); pressure reverts almost fully within two weeks; robust to momentum and reversal controls.
  Working paper, not yet peer-reviewed. `abstract only`; sample end not confirmed (a March 2025 paper: no post-2024 number recorded).
- Etula et al. 2020 (see 2a) for the cash-raising leg; Melvin & Prins 2015 (3a) for the FX leg.
**Replication and decay.** Practitioner notes (bank month-end models) have long described this; the academic evidence is recent and
essentially one working paper for the equity-timing claim.
**Evidence rating: moderate.** A named, mandated flow with consistent evidence from three angles, but the direct equity result is a
single unrefereed paper.
**Fit.** US500, USTEC, US30, DE40 on d1 with **US bond prices or yields as context** (`dgs:` series are available; a bond-return
proxy from yield changes is needed). Two-sided (short equities when they outran bonds, long when they lagged), holds of 1–10 days,
12 calendar events a year plus threshold events. d1 cost is trivial (US500 0.014 R); 17 bp against a US500 d1 ATR of ≈ 1.2% is
≈ 0.14 R gross for a one-day hold at a 1-ATR stop: plausible on paper. Trade count is the constraint (≈ 12–30 a year).
**Already carded.** 1011, 2002, 2012.
**Untried angles.** The **threshold** signal (intra-month drift of a 60/40 mix past a band) rather than the calendar one: more
events, and it is two-sided. Check 1011's rule first; if 1011 was calendar-only, the threshold version is a different trigger on the
same family and needs that argued.

### 3c. Option expiry, dealer gamma, leveraged-ETF rebalancing

**Definition.** Hedgers who are short gamma must buy rises and sell falls, most visibly into the close; when dealers are long gamma
the opposite damps moves and pins prices near strikes at expiry.
**Mechanism.** Mechanical delta hedging; other side is option buyers/sellers and leveraged-ETF holders. Fails when dealer
positioning flips sign (which is unobservable to us).
**Key sources.**
- Baltussen, Da, Lammers & Martens, "Hedging demand and market intraday momentum", *JFE* 142, 2021
  (https://doi.org/10.1016/j.jfineco.2021.04.029). See 7a for numbers; links last-30-minute momentum to gamma and leveraged-ETF
  hedging. `read in full`.
- Ni, Pearson & Poteshman, "Stock price clustering on option expiration dates", *JFE* 78, 2005 (single stocks pin to strikes);
  Golez & Jackwerth, "Pinning in the S&P 500 futures", *JFE* 106, 2012; Stoll & Whaley (1987, 1991) on expiration-day volume and
  small price reversals; Barbon & Buraschi, "Gamma fragility" (WP 2021); Cheng & Madhavan (2009) and Bogousslavsky & Muravyev
  (2023, *JFE*, "Who trades at the close?") on closing flows. All `unverified (secondary)`.
**Replication and decay.** Pinning and hedging-flow momentum are found by several teams. Dealer gamma sign needs option open-interest
data that the engine does not have; the expiry calendar alone is a weak proxy.
**Evidence rating: moderate.** Peer-reviewed and replicated, but the conditioning variable is unavailable to us and the price effects
are small and short.
**Fit.** Indices only, intraday, mostly the last 30–60 minutes of the cash session: under the 2 h hold floor. Expiry-day pinning is a
few index points. **Already carded.** 1006, 1007, 1021, 1002 (and 2000, 2001 for the momentum form).
**Untried angles.** Quarterly triple-witching week (open in `FAMILIES.md`); a realised-volatility proxy for gamma regime (very low
realised vs implied vol ≈ long-gamma dealers → fade intraday extremes; high and rising ≈ short gamma → follow) on h1 with holds to
the close: this is a regime switch for existing intraday families, not a new edge, and inherits the cost problem.

### 3d. Index and commodity-index roll

**Sources.** Mou, "Limits to arbitrage and commodity index investment: front-running the Goldman roll" (WP 2010/2011): front-running
the GSCI roll earned large returns in 2000–2010, declining as capital arrived. Bessembinder et al. (2016, *JF*) find the USO roll
costs smaller than claimed. `unverified (secondary)`. Equity index additions/deletions: single-stock effects, not index-level.
**Evidence rating: moderate**, with documented decay. **Fit: none.** The trade is a calendar spread between futures months; a spot
or front-month CFD cannot express it (the engine's `index_roll` calendar gives dates only). **Carded:** none. No lead.

---

## 4. Short-term reversal and liquidity provision (index and FX level)

**Definition.** After a down day or run of down days, buy; after up days, sell: holding one to five days.
**Mechanism.** The reversal trader stands in for a market maker: non-informational selling pushes price below value and the provider
of immediacy is paid as it recovers (Grossman–Miller; Nagel). The payment rises when intermediaries are constrained (high VIX). It
fails when the move was information, in trends, and when many traders supply the same liquidity.

**Key sources.**
- Nagel, "Evaporating Liquidity", *Review of Financial Studies* 25(7), 2012 (NBER WP 17653 read:
  https://www.nber.org/papers/w17653). US **single stocks** 1998–2010, cross-sectional 1–5-day reversal, market-hedged. Returns
  fell "steadily to less than 0.2% per day" by 2007, then jumped in the 2008 crisis; expected return and conditional Sharpe rise
  strongly with VIX; about half the transaction-price return is bid-ask bounce (midquote returns are half as big). **Industry-level
  reversal earns nothing unconditionally** and pays only when VIX is high. All before trading costs. `read in full`.
- Baltussen, van Bekkum & Da, "Indexing and stock market serial dependence around the world", *JFE* 132, 2019
  (https://doi.org/10.1016/j.jfineco.2018.07.016). 20 indices, 15 countries. Daily index autocorrelation was positive (≈ +0.05) until
  the 1990s and **negative since the 2000s**, in indices, futures and ETFs, attributed to index products. Trading against MAC(5)
  (lags 1–4 days) on all indices after March 1999: **annualised Sharpe 0.63 (S&P 500 alone 0.67), before costs**; the authors add
  that it "perhaps is not exploitable to many investors after accounting for transaction costs". `read in full`.
- Lehmann (1990, *QJE*), Jegadeesh (1990, *JF*), Avramov, Chordia & Goyal (2006, *JF*: stock reversal profits are concentrated in
  illiquid stocks and do not survive costs), de Groot, Huij & Zhou (2012, *JBF*: survive in large caps with careful execution).
  `unverified (secondary)`.
- **RSI(2), IBS and similar (Connors & Alvarez, practitioner books and blogs):** no peer-reviewed test was found. The academic
  support is indirect: it is the index-level negative autocorrelation above, measured with a different statistic.
- **FX:** no peer-reviewed evidence of a robust daily or multi-day reversal in major currency pairs was found. The FX momentum
  literature (Menkhoff, Sarno, Schmeling & Schrimpf 2012, *JFE*, `unverified`) finds continuation at one month, not reversal.

**Replication and decay.** Stock-level reversal is one of the oldest results but shrank after decimalisation and is spread-sized in
liquid names. Index-level negative autocorrelation is a post-2000 phenomenon documented through about 2016 across 20 indices; no
independent replication through 2024 was found. A gross Sharpe of 0.63 **pooled over 20 indices** is the published ceiling: below this
project's walk-forward bar of about 1.15 before any cost, unless conditioning (VIX, down-moves only) adds a lot.

**Evidence rating: moderate** for indices (two peer-reviewed studies, mechanism, but modest gross size and a cost caveat from the
authors); **weak** for FX; **none** (peer-reviewed) for RSI(2) as such.

**Fit.** Indices on d1: US500, USTEC, US30, DE40, JP225, UK100, STOXX50; holds of 1–5 days; d1 costs are negligible (0.010–0.040 R),
so here costs are **not** the binding constraint for a CFD trader the way they were for the paper's daily-rebalanced futures book;
the binding constraints are the small gross edge and the firms' view of long-only dip-buying. A two-sided version (short after up
runs) is what the paper tests, and the short side is historically the weaker half in a rising market. ≈ 30–60 signals a year per
index. FX: no basis.
**Already carded.** 2008 (RSI(2) pullback, US indices), 2011 (IBS), 2013 (MAC(5), non-US indices), 1027 (key reversal day), 2010
(low-volume daily reversal FX), 3004 (isolated shock fade FX), 1012 (metals liquidation-day reversal), 1033 (VIX same-sign day fade).
The family is heavily carded.
**Untried angles.** Nagel's result is the one un-carded piece: reversal as a **VIX-conditional** trade (only when VIX is in its upper
range, both sides, all indices in one card); and the overnight form of 2e (reversal paid between the US close and the European open,
only after sell-offs). Both are conditioning on a seen family, so k is all real rows.

---

## 5. Stop-loss and take-profit clustering at round numbers and prior levels

**Definition.** Customer take-profit orders cluster **at** round numbers; stop-loss buys cluster just **above** and stop-loss sells
just **below** them. So price tends to stall at a round level and to accelerate once it is crossed.
**Mechanism.** Order placement habits of bank customers; the dealer executing them is the flow. It persists because it is a
convention, and it should fail where orders are hidden, spread by algorithms, or where the round level is in a different unit from
the one traders watch.

**Key sources.**
- Osler, "Support for Resistance: Technical Analysis and Intraday Exchange Rates", *FRBNY Economic Policy Review* 6(2), 2000
  (https://www.newyorkfed.org/research/epr/00v06n2/0007osle.html). Support/resistance levels published by six firms, Jan 1996–Mar
  1998, USD/DEM, USD/JPY, GBP/USD, one-minute quotes 9 am–4 pm New York. Price "bounced" at published levels **60.8%** of the time vs
  **56.2%** at arbitrary levels (a 4–6 point edge in hit rate; the bounce is measured over minutes); the power lasts at least five
  business days after publication; over 70% of the levels end in 0 and 96% in 0 or 5; firms agree with each other on only ≈ 30% of
  levels. No profitability or cost test. `read in full`.
- Osler, "Currency Orders and Exchange Rate Dynamics: An Explanation for the Predictive Success of Technical Analysis", *Journal of
  Finance* 58(5), 2003 (FRBNY Staff Report 125 read: https://www.newyorkfed.org/research/staff_reports/sr125.html). Order book of one
  large dealing bank: the clustering asymmetry above explains both "trends reverse at support/resistance" and "trends accelerate
  once it breaks". `abstract only` (plus introduction).
- Osler, "Stop-loss orders and price cascades in currency markets", *JIMF* 24(2), 2005 (FRBNY Staff Report 150 read). Same three
  pairs, minute data, Jan 1996–Apr 1998, New York hours: exchange rates move unusually fast after reaching stop-loss cluster levels;
  the response is larger and longer than at take-profit levels; **"statistically significant for hours, although not for days"**.
  `read in full` (abstract, introduction).
- Round numbers outside FX: Aggarwal & Lucey, "Psychological barriers in gold prices?", *Review of Financial Economics* 16, 2007
  (IIIS DP 53: https://www.tcd.ie/triss/assets/PDFs/iiis/iiisdp53.pdf): barrier effects at round gold prices on the conditional mean
  and variance, daily and intraday series. `abstract only`. Donaldson & Kim (1993, *JFQA*: DJIA 100-levels); Dorfleitner & Klein
  (2009, *European Journal of Finance*: barriers in European indices are not systematic); Dowling, Cummins & Lucey (2014/2016,
  *Energy Economics*: oil futures). `unverified (secondary)`.
- Critique: Curcio, Goodhart, Guillaume & Payne (1997): filter and S/R rules on intraday FX not profitable after costs.
  `unverified (secondary)`.

**Replication and decay.** The FX order-book evidence is one researcher, one bank, 1996–1998: before electronic aggregation and
algorithmic execution. Round-number barrier studies in indices and commodities give mixed results that weaken in later samples. No
after-cost trading test in any of them, and no study of 2014–2024 FX was found.

**Evidence rating: weak** (as a tradable edge). The description of order clustering is credible; the evidence that it pays is a single
research programme on a 1990s sample, with effects measured over minutes to hours and no cost test.

**Fit.** EURUSD, USDJPY, GBPUSD (the studied pairs), XAUUSD. The documented effects are a ≈ 5-point edge in a 15-minute bounce rate
and a few hours of faster trend after a break: holding periods of minutes to hours, where m15 costs are 0.15–0.19 R at a 1-ATR stop
(EURUSD 0.152, USDJPY 0.167, XAUUSD 0.180). That is the wrong side of this project's hold floor. Many trades are available (several
round levels a week per pair), which helps t but not the margin.
**Already carded.** 1010 (round-level stop cascade FX), 3011 (distant daily shelf rejection), 3014 (equal-level stop pool magnet),
1004 (London-open failed sweep of the Asian range).
**Untried angles.** Only the slower form is worth a look: **big figures** (00 levels on majors, 50/100-dollar levels on gold) on h4/d1
as context for a multi-day card: first daily close beyond a big figure after N days of failing there (Osler's "accelerate once
crossed"), held days, on all cheap FX pairs plus gold in one card. The literature gives no multi-day evidence for it, so the card
would rest on mechanism alone and should say so.

---

## 6. Cross-market lead-lag and slow information diffusion

**Definition.** Returns of one market predict later returns of a related market because investors in the second are slow to process
news from the first.
**Mechanism.** Limited attention and market segmentation (Hong & Stein). Other side: the slow specialists. It fails when the two
markets are watched by the same algorithms, which is the case for liquid futures and FX at daily and intraday horizons.

**Key sources.**
- Hong, Torous & Valkanov, "Do industries lead stock markets?", *JFE* 83, 2007 (https://doi.org/10.1016/j.jfineco.2005.09.010): US
  1946–2002, 14 of 34 industries (incl. petroleum, metals, retail, financials) predict the market by one to two **months**; similar
  in eight other countries. `unverified (secondary)`.
- Tse, "Do industries lead stock markets? A reexamination", *Journal of Empirical Finance* 34, 2015
  (https://ideas.repec.org/a/eee/empfin/v34y2015icp195-203.html): with 48 industries and 1946–2013 **only one to seven industries**
  predict the market, depending on specification; some evidence the market leads industries instead. `abstract only`. A failed-ish
  replication.
- Rapach, Strauss & Zhou, "International stock return predictability: what is the role of the United States?", *Journal of Finance*
  68(4), 2013 (https://doi.org/10.1111/jofi.12041): lagged **monthly** US returns significantly predict returns in many non-US
  industrialised countries (1980–2010); the reverse is weak. `abstract only`.
- Ferraro, Rogoff & Rossi, "Can oil prices forecast exchange rates?", *JIMF* 54, 2015 (NBER WP 17998 read:
  https://www.nber.org/papers/w17998). CAD/USD and oil (also NOK–oil, ZAR–gold, AUD–oil, CLP–copper), daily, monthly, quarterly. The
  robust result is **contemporaneous**: same-day oil changes explain same-day CAD. With **lagged** oil "the predictive ability is
  ephemeral, mostly appearing after instabilities have been appropriately taken into account"; nothing at monthly or quarterly
  frequency. For AUD–oil only the contemporaneous relation is significant. No trading or cost test. `read in full` (abstract,
  introduction).
- Chen, Rogoff & Rossi, "Can exchange rates forecast commodity prices?", *QJE* 125, 2010: the lead runs **from** commodity currencies
  **to** commodity prices at quarterly frequency, weakly the other way. Driesprong, Jacobsen & Maat, "Striking oil", *JFE* 89, 2008:
  monthly oil changes predict next month's stock returns in many countries (later samples weaker). `unverified (secondary)`.
- USDJPY → Nikkei, gold → AUD, US close → Europe/Asia open: no peer-reviewed evidence of an exploitable **lag** was found. The
  relations are contemporaneous; the US → Asia/Europe "lead" shows up in the opening gap, which cannot be entered (Becker, Finnerty &
  Gupta 1990, `unverified`).

**Replication and decay.** The monthly US → rest-of-world result is the sturdiest. The industry result weakened on reexamination.
The commodity → FX result is, in its authors' words, ephemeral once it is lagged.

**Evidence rating: moderate** for monthly US → non-US index predictability; **weak** for daily oil → CAD/NOK and the other pairs as
a tradable lag.

**Fit.** Monthly US → non-US: JP225, DE40, UK100, STOXX50 with US500 as context; one decision a month per index → ≈ 12 trades a year
each, ≈ 120 per index over the store (DE40 far fewer: data from 2021-09); two-sided; d1 costs fine (JP225 0.040 R, UK100 0.058 R).
It overlaps heavily with monthly time-series momentum (2009), since US and local returns are correlated. Daily oil → USDCAD: USDCAD
costs 0.119 R at h1 and 0.081 R at d1, oil history starts 2017-07, and the source offers only an unstable lagged effect: a poor
prospect. No firm-rule issue beyond gap logic at opens.
**Already carded.** 1029 (UK100–GBP translation lag), 1037 (intermarket non-confirmation fade), 1013 (EU index US-open repricing into
the close); intermarket relatives 1017, 1028, 1039.
**Untried angles.** Lagged US500 monthly return as the signal for a **basket** of non-US indices (Rapach et al.), as one card,
stating its overlap with 2009. Oil → CAD is listed as open in `FAMILIES.md`: the primary source does not support a tradable lag, so
it should rank low.

---

## 7. Other documented effects (missed concepts)

### 7a. Market intraday momentum (rest of day → last 30 minutes)

**Definition.** The return from the previous close until 30 minutes before the close predicts the sign of the last 30 minutes.
**Mechanism.** Short-gamma hedgers (option market makers, leveraged ETFs) and late-informed or rebalancing institutions trade with
the day's move into the close; it partly reverts over the next days.
**Key sources.** Gao, Han, Li & Zhou, "Market intraday momentum", *JFE* 129(2), 2018
(https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414): SPY 1993–2013, first half-hour (from prior close)
predicts last half-hour, R² ≈ 1.6%; `abstract only`. Baltussen, Da, Lammers & Martens, *JFE* 142, 2021 (read): **60+ futures,
1974–2020**; annualised gross Sharpe 0.87–1.73 at asset-class level; significant in equity indices, bonds and commodities, but
**not in currencies** (≈ 0.38% a year, t ≈ 1.3); "we do not consider transaction costs… the strategy as presented might not be
exploitable to many investors"; positive net Sharpe in S&P 500 futures only at a one-tick cost. `read in full`.
**Replication and decay.** Two teams, long samples, many markets, strong in early 2020. **Rating: strong** (gross); no after-cost
evidence beyond the one-tick S&P remark.
**Fit.** Index CFDs only; a 30-minute hold on m15 bars where US500 costs 0.182 R (US30 0.099 R, DE40 0.083 R): the textbook case of
the under-2 h cost problem. ≈ 250 trades a year per index. **Already carded:** 2000, 2001, 1009, 1002.
**Untried angle.** The documented **reversion over the next days** after a strong last-30-minute push: a multi-day fade whose entry
is the close, which moves the idea above the hold floor. The reversion size was not read.

### 7b. FX time-of-day drift (home-hours depreciation)

**Definition.** A currency tends to depreciate during its own business hours and appreciate outside them.
**Mechanism.** Domestic firms and investors are net buyers of foreign currency during their working day; dealers are paid to absorb
it (same inventory logic as 3a, of which this is the session-long form).
**Key sources.** Breedon & Ranaldo, "Intraday patterns in FX returns and order flow", *Journal of Money, Credit and Banking* 45(5),
2013 (QMUL WP 694 read: https://www.qmul.ac.uk/sef/media/econ/research/workingpapers/archive/wp694.pdf). EBS firm quotes, 1997–2007,
six pairs. EUR/USD: −8.4% a year in the European session, +10.0% in the US session (≈ 3–4 bp a session), stable year by year;
smaller for other pairs (EUR/JPY −5.7% / +2.9%; AUD/USD −2.8% / +1.6%; USD/JPY ≈ 0). After bid-ask costs **only EUR/USD is
profitable** (Sharpe 1.3 and 0.9 for the two legs); all other pairs negative. `read in full`. Earlier: Cornett, Schwarz & Szakmary
(1995, futures 1977–1991), Ranaldo (2009, *JBF*, 1993–2005), `unverified (secondary)`; consistent with Krohn et al. (3a) to 2019.
**Replication and decay.** Three studies over 1977–2007 agree, and Krohn et al. restate the pattern as fix-centred for 1999–2019
with weaker after-cost results after about 2013. **Rating: moderate.**
**Fit.** EURUSD (0.073 R at h1 ≈ 0.9 bp vs ≈ 3 bp gross per session), holds of 6–8 h, two trades a day: about +0.15 R gross at a
1-ATR h1 stop in the 1997–2007 sample, if it still exists. Other pairs' effects are at or below cost.
**Already carded.** 1018 (home-hours currency weakness), 1015 (antipodean home-hours reversal), 1008 (gold Asia long / NY short).
**Untried angle.** None clearly new; 1018 covers it. If 1018 was multi-pair, the literature says the effect is EUR/USD-specific
after costs, but red is final.

### 7c. Intraday volatility and range periodicity (non-directional)

**Definition.** Volatility follows a stable daily shape: FX is quiet in Asian hours and peaks at the London open and the
London–New York overlap; indices are U-shaped over the cash session.
**Sources.** Andersen & Bollerslev (1997, *Journal of Empirical Finance*; 1998, *Journal of Finance*); Ito & Hashimoto (2006). All
`unverified (secondary)`, but this is among the most replicated facts in microstructure. **Rating: strong**, and it says nothing
about direction.
**Fit.** Not an entry. It matters for (i) scaling stops and targets by time of day instead of by a 14-bar ATR that mixes sessions,
(ii) knowing that an "Asian range" is narrow by construction, so its break at London is expected volatility, not information.
The idea that Asian-session FX mean-reverts more than other sessions has **no peer-reviewed support found**. **Carded:** not as
itself (1004, 1003 use the Asian range). **Lead:** a time-of-day volatility normaliser as a shared tool for intraday cards.

### 7d. Large opening move → intraday reversal (index futures)

**Source.** Grant, Wolf & Yu, "Intraday price reversals in the US stock index futures market: a 15-year study", *Journal of Banking
& Finance* 29(5), 2005 (https://ideas.repec.org/a/eee/jbfina/v29y2005i5p1311-1327.html): Nov 1987–Sep 2002; significant reversals
after large moves at the open, stronger after large up-opens; once a bid-ask proxy is applied the significance "drops sharply" and
profitability is left unresolved. `abstract only`. **Rating: weak** after costs. **Fit:** US indices, intraday, gap-clause risk.
**Carded:** 3016. No new lead.

### 7e. Option-expiration week

**Source.** Stivers & Sun, "Returns and option activity over the option-expiration week for S&P 100 stocks", *Journal of Banking &
Finance* 37(11), 2013 (https://ideas.repec.org/a/eee/jbfina/v37y2013i11p4226-4240.html): third-Friday-week returns of large
option-active stocks are high relative to other weeks; the following week underperforms modestly. `abstract only`. Single study,
long-only tilt, 12 events a year. **Rating: weak.** **Fit:** US500/US30 d1, one-week holds, ≈ 120 trades over the store, long-only.
**Carded:** 1007 (monthly); the quarterly triple-witching week is still open, and with 4 events a year (≈ 40 trades per index) it
cannot reach the trade floor on its own.

### 7f. Weekend and Monday effects in FX, gold and oil

No robust peer-reviewed evidence for a tradable weekend effect in major FX pairs, gold or oil was found; the equity weekend effect
itself vanished after publication (2c). **Rating: weak.** Holding over the weekend also meets the firms' gap clauses.
**Carded:** 1005, 1020, 2014. No lead.

### 7g. FX bank-holiday effect

**Source.** Breedon & Ranaldo (footnote 7): the dollar appreciated against the euro/DM over the 4 July holiday on 15 of the last
20 occasions, "presumably due to the absence of US-based order flow"; they cite Ranaldo (2010) for a fuller analysis (`unverified`).
It is the mirror image of 7b: no home flow, no home-hours depreciation. **Rating: weak** (one author, small counts).
**Fit.** A handful of one-sided-holiday days a year per pair (US, UK, euro area, Japan, Australia) → perhaps 15–25 trades a year
across EURUSD, GBPUSD, USDJPY, AUDUSD; day-long holds; two-sided across pairs. It needs a published holiday list on the card (the
engine has none) and is far below 150 trades unless pooled. **Carded:** none. A cheap lead, low prior.

### 7h. Oil inventory-day patterns (without entering on the release)

Evidence that the weekly EIA report moves prices is about the release itself (e.g. Halova, Kurov & Kucher 2014, *Journal of Futures
Markets*, `unverified (secondary)`), which firm rules exclude. For drift before or after the release window no peer-reviewed,
after-cost result was found. **Rating: weak.** **Fit:** XTIUSD costs 0.213 R at h1 (0.037 R at d1), history from 2017-07.
**Carded:** 1023, 1016. No lead.

### Not for this project (noted so they are not rediscovered)

Pre-FOMC drift and the FOMC-cycle week pattern (Lucca & Moench 2015; Cieslak, Morse & Vissing-Jorgensen 2019): well documented, but
they use central-bank dates as the entry clock (dropped 2026-11-20; card 2003 exists). Treasury-auction and quarter-end funding
effects: not in our instruments. Baltussen, Da & Soebhag, "End-of-day reversal" (working paper, version dated 2026, abstract only):
a single-stock cross-sectional effect, not expressible on index CFDs; the paper's sample end was not checked, so nothing beyond the
abstract's qualitative claim is recorded here.

---

## Cross-cutting findings

1. **Every flow effect that was tested after costs in its own primary source fails or nearly fails at institutional spreads.**
   Overnight drift: Sharpe 1.1 → −0.5. FX fixes: negative at full spread. Home-hours: only EUR/USD survives. Index reversal and
   intraday momentum: authors warn about costs without testing. Our spreads are wider than theirs. The gross sizes are 1.5–4 bp per
   trade against our 1–2 bp cost on the cheapest symbols.
2. **The patterns that survive are the conditional ones.** Overnight drift conditional on closing sell pressure (Sharpe 1.1 after
   costs); reversal conditional on high VIX (Nagel); month-end FX conditional on the month's equity return (Melvin & Prins);
   rebalancing conditional on stock-vs-bond drift (Harvey et al.). Unconditional calendar clocks are the decayed part of this
   literature.
3. **Trade-count arithmetic rules out most calendar ideas before any test.** A monthly event gives ≈ 120 trades per symbol over
   2014–2024, and indices share the same event days, so pooling indices does not create independent trades. Halloween (≈ 10 trades),
   pre-holiday (≈ 90), triple witching (≈ 40) cannot reach 150 on independent observations.
4. **Index-level daily reversal has a published gross ceiling of about Sharpe 0.6** pooled over 20 indices (Baltussen et al. 2019),
   below the project's walk-forward bar before costs. A reversal card needs conditioning that roughly doubles it.

## Sources

Read this session (full text obtained):
- Boyarchenko, Larsen & Whelan (2020, rev. 2022), "The Overnight Drift", FRBNY Staff Report 917. https://www.newyorkfed.org/research/staff_reports/sr917
- Nagel (2012), "Evaporating Liquidity", RFS 25(7); NBER WP 17653. https://www.nber.org/papers/w17653
- Osler (2000), "Support for Resistance", FRBNY Economic Policy Review 6(2). https://www.newyorkfed.org/research/epr/00v06n2/0007osle.html
- Osler (2001/2003), "Currency Orders and Exchange-Rate Dynamics", FRBNY Staff Report 125; Journal of Finance 58(5). https://www.newyorkfed.org/research/staff_reports/sr125.html
- Osler (2002/2005), "Stop-Loss Orders and Price Cascades in Currency Markets", FRBNY Staff Report 150; JIMF 24(2). https://www.newyorkfed.org/research/staff_reports/sr150.html
- Krohn, Mueller & Whelan (2021/2024), "Foreign Exchange Fixings and Returns around the Clock", Bank of Canada SWP 2021-48; Journal of Finance 79(1). https://www.econstor.eu/bitstream/10419/248309/1/swp2021-48.pdf · https://doi.org/10.1111/jofi.13306
- Ferraro, Rogoff & Rossi (2012/2015), "Can Oil Prices Forecast Exchange Rates?", NBER WP 17998; JIMF 54. https://www.nber.org/papers/w17998
- Lou, Polk & Skouras (2019), "A tug of war: overnight versus intraday expected returns", JFE 134. https://personal.lse.ac.uk/polk/research/TugOfWar.pdf
- Keloharju, Linnainmaa & Nyberg (2014/2016), "Common Factors in Return Seasonalities" / "Return Seasonalities", NBER WP 20815; Journal of Finance 71(4). https://www.nber.org/papers/w20815
- Baltussen, Da, Lammers & Martens (2021), "Hedging demand and market intraday momentum", JFE 142. https://doi.org/10.1016/j.jfineco.2021.04.029 (copy: author page, University of Notre Dame)
- Baltussen, van Bekkum & Da (2019), "Indexing and stock market serial dependence around the world", JFE 132. https://doi.org/10.1016/j.jfineco.2018.07.016 (accepted manuscript: personal.eur.nl/vanbekkum)
- Breedon & Ranaldo (2012/2013), "Intraday Patterns in FX Returns and Order Flow", QMUL WP 694; JMCB 45(5). https://www.qmul.ac.uk/sef/media/econ/research/workingpapers/archive/wp694.pdf · https://doi.org/10.1111/jmcb.12032
- Aggarwal & Lucey (2005/2007), "Psychological Barriers in Gold Prices?", IIIS DP 53; Review of Financial Economics 16. https://www.tcd.ie/triss/assets/PDFs/iiis/iiisdp53.pdf
- Baltussen, Da & Soebhag, "End-of-Day Reversal", working paper (abstract only; author page, University of Notre Dame).

Abstract or listing only:
- McConnell & Xu (2008), FAJ 64(2). https://ideas.repec.org/a/taf/ufajxx/v64y2008i2p49-64.html
- Etula, Rinne, Suominen & Vaittinen (2020), RFS 33(1). https://doi.org/10.1093/rfs/hhz054
- Chong, Hudson, Keasey & Littler (2005), JIMF 24(8). https://ideas.repec.org/a/eee/jimfin/v24y2005i8p1226-1236.html
- Zhang & Jacobsen (2021), JIMF 110. https://doi.org/10.1016/j.jimonfin.2020.102268
- Melvin & Prins (2015), Journal of Financial Markets 22. https://ideas.repec.org/a/eee/finmar/v22y2015icp50-72.html
- Harvey, Mazzoleni & Melone (2025), NBER WP 33554. https://www.nber.org/papers/w33554
- Gao, Han, Li & Zhou (2018), JFE 129(2). https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414
- Grant, Wolf & Yu (2005), JBF 29(5). https://ideas.repec.org/a/eee/jbfina/v29y2005i5p1311-1327.html
- Stivers & Sun (2013), JBF 37(11). https://ideas.repec.org/a/eee/jbfina/v37y2013i11p4226-4240.html
- Tse (2015), Journal of Empirical Finance 34. https://ideas.repec.org/a/eee/empfin/v34y2015icp195-203.html
- Rapach, Strauss & Zhou (2013), Journal of Finance 68(4). https://doi.org/10.1111/jofi.12041

Unverified this session (cited from prior knowledge or search summaries; check before quoting numbers): Heston & Sadka 2008, 2010;
Heston, Korajczyk & Sadka 2010; Keloharju et al. 2021; McLean & Pontiff 2016; Lakonishok & Smidt 1988; Ariel 1987, 1990; Kim & Park
1994; Sullivan, Timmermann & White 2001; Schwert 2003; Plastun et al. 2019 (https://doi.org/10.1016/j.najef.2019.04.011); Bouman &
Jacobsen 2002; Cliff, Cooper & Gulen 2008; Kelly & Clark 2011; Bondarenko & Muravyev 2023; Hendershott, Livdan & Rösch 2020; Evans
2018; Ito & Yamada 2017; Caminschi & Heaney 2014; Ni, Pearson & Poteshman 2005; Golez & Jackwerth 2012; Stoll & Whaley 1987, 1991;
Barbon & Buraschi 2021; Cheng & Madhavan 2009; Bogousslavsky & Muravyev 2023; Mou 2011; Bessembinder et al. 2016; Lehmann 1990;
Jegadeesh 1990; Avramov, Chordia & Goyal 2006; de Groot, Huij & Zhou 2012; Menkhoff et al. 2012; Donaldson & Kim 1993; Dorfleitner
& Klein 2009; Dowling, Cummins & Lucey (https://doi.org/10.1016/j.eneco.2014.03.022); Curcio et al. 1997; Hong, Torous & Valkanov
2007; Chen, Rogoff & Rossi 2010; Driesprong, Jacobsen & Maat 2008; Becker, Finnerty & Gupta 1990; Andersen & Bollerslev 1997, 1998;
Ito & Hashimoto 2006; Cornett, Schwarz & Szakmary 1995; Ranaldo 2009, 2010; Halova, Kurov & Kucher 2014; Lucca & Moench 2015;
Cieslak, Morse & Vissing-Jorgensen 2019; the 2024 pre-registered 4 pm fix study (https://doi.org/10.1016/j.pacfin.2024.102652).

Not reachable (403 / certificate errors, not retried): pure.eur.nl and research.aalto.fi PDFs, orbilu.uni.lu. OpenAlex queries used:
13 of 15. No SSRN page was opened.
