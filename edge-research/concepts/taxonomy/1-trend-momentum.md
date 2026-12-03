# Group 1 — Trend and momentum: evidence-rated concept catalogue

Literature research only (2026-11-20). No ledger, run, digest or market data was opened; ratings come from the papers. No source showed
results after 2024-12-31 (nothing to flag under the locked-period rule). Costs are quoted from `data-checks/cost-in-R.md`.

**How sources are marked.** `read in full` is used only where the whole text was read. Most free PDFs could be opened only as extracted
text, and I read the abstract, introduction and the passages on costs, sub-samples and conclusions: those are marked
`full text opened, key sections read` (stronger than abstract only, weaker than read in full). `abstract only` = abstract or landing page.
`unverified (secondary)` = from a later paper's summary of it, a search-result snippet, or my memory of the paper; numbers there need a
check before they go on a card.

**The arithmetic in "Fit" sections is mine, not a result**: rough translations of published Sharpe ratios into R per trade, to judge
whether an effect can clear our bars. They are estimates from the literature's numbers, never from our data.

| # | concept | rating | fit for our CFDs | already carded |
|---|---|---|---|---|
| 1 | Time-series momentum / trend following | **moderate** (strong as a 50+ market portfolio; weak per market) | d1/weekly, all 11 cheap symbols, one card | 2009, 1014 (oil), 1040 (FX indices) |
| 2 | Breakouts and volatility compression | **weak** (channel rules = trend, decayed; NR7/squeeze: none) | only as multi-day entry for concept 1 | 1025, 3000, 3006, 3008, 0002, 1004, 2015, 3001, 3013, 1014 |
| 3 | Dow theory and market structure | **weak** (one old study; structure rules: none) | slow index trend filter; few trades | none dedicated (1037 is the fade side) |
| 4 | Cross-sectional currency momentum | **weak for majors** (moderate for 48 currencies) | not feasible with 8 majors after costs | 1040 |
| 5 | Intraday momentum (rest-of-day → last half-hour) | **moderate** (equity indices only) | US500/USTEC/US30/DE40 close; edge ≈ cost | 2000, 2001, 1019, 1009 |
| 6 | Chart patterns | **weak** | FX H&S dominated by plain trend rules | 1042 |
| 7a | FX technical trend rules (time-series momentum in FX) | **moderate, decayed** in majors since the 1990s | weak alone; use FX as part of a multi-asset trend card | 2009 (partly), 1040 |
| 7b | Momentum crashes, turning points, fast + slow blending | **moderate** | a state filter inside a trend card, not a card | none |
| 7c | Volatility scaling of trend positions | **moderate** | already built in via ATR-based R sizing | 1002, 3008 (different mechanisms) |
| 7d | 52-week-high anchoring at index level | **weak** | long-biased, few signals; a filter at most | 3000 (related: price-level novelty) |
| 7e | Cross-sectional momentum across country indices / asset classes | **moderate** | 7 indices is a thin cross-section; relative-strength pairs | none |
| 7f | Daily index serial dependence turned negative (anti-momentum) | **moderate** | a warning for short-horizon index trend | 2008, 2011, 2013, 1027 (the fade side) |

---

## 1. Time-series momentum / trend following

**Definition.** Go long a market whose own past return (typically 1–12 months) is positive and short one whose past return is negative,
sized inversely to volatility; "trend following" with moving averages or channels is the same bet with other filters.

**Mechanism.** Slow diffusion of information and under-reaction (anchoring, slow-moving capital, central banks leaning against moves),
then herding and over-reaction; partial reversal after about a year. Other side: hedgers and price-insensitive flows (MOP show speculators
earn it from hedgers in CFTC data). It should fail when trends break often (range-bound, policy-pinned, V-shaped markets) and when the
strategy is crowded at turning points.

**Key sources.**
- Moskowitz, Ooi & Pedersen 2012, *J. Financial Economics* 104, "Time series momentum" (https://doi.org/10.1016/j.jfineco.2011.11.003;
  free copy on Pedersen's NYU page). 58 futures and forwards (equity indices, currencies, commodities, bonds), Jan 1985 – Dec 2009.
  12-month signal, 1-month hold, each position scaled to 40% volatility. Positive for all 58 instruments; diversified portfolio gross
  Sharpe "greater than one"; alpha about 1.58% a month against standard factors; partial reversal beyond 12 months. **Gross of
  transaction costs**; per-instrument Sharpe ratios are far lower than the portfolio's (their Fig. 2: most between about 0.1 and 0.6
  gross — read from a figure description, treat as approximate). `full text opened, key sections read`.
- Hurst, Ooi & Pedersen 2017, *J. Portfolio Management* 44(1), "A century of evidence on trend-following investing"
  (free copy: https://fairmodel.econ.yale.edu/ec439/hurst.pdf). 67 markets (29 commodities, 11 equity indices, 15 bonds, 12 currency
  pairs), 1880–2016, average of 1-, 3- and 12-month signals, 10% volatility target. Positive in every decade, gross and net of simulated
  costs and 2-and-20 fees; 1880–1984 is out of sample relative to MOP. The exhibits (numbers by decade) were images I could not read;
  no figures quoted. Practitioner authors (AQR). `full text opened, key sections read`.
- Huang, Li, Wang & Zhou 2020, *J. Financial Economics* 135, "Time series momentum: Is it there?"
  (https://doi.org/10.1016/j.jfineco.2019.08.004; free copy https://down.aefweb.net/WorkingPapers/w717.pdf). **Same data as MOP.**
  Asset by asset, 47 of 55 have t < 1.65 for the 12-month predictor; only 3 have a significant out-of-sample R². MOP's pooled t = 4.34
  is below bootstrap 5% critical values (12.53 and 4.83). The strategy is profitable, but no more than a rule that buys assets with a
  positive *historical mean* and sells the rest; **profits come mainly from the long legs, the short legs are insignificant.**
  `full text opened, key sections read`.
- Kim, Tse & Wald 2016, *J. Financial Markets* 30 (https://doi.org/10.1016/j.finmar.2016.05.003): without volatility scaling TSMOM is
  no better than buy-and-hold; Goyal & Jegadeesh 2018, *Rev. Financial Studies*: TSMOM's advantage over cross-sectional momentum is its
  time-varying net-long position. Both `unverified (secondary)` (as summarised in Huang et al.).

**Replication and decay.**
- Goulding, Harvey & Mazzoleni 2023, *Financial Analysts Journal*, "Breaking bad trends"
  (https://people.duke.edu/~charvey/Research/Published_Papers/P167_Breaking_bad_trends.pdf), 1990–2022, multi-asset. The SG Trend Index
  (real funds, net of fees) had a Sharpe of about **0.41 in 2000–2009 and 0.21 in 2010–2019**, with a 20%+ drawdown from April 2015 to
  January 2019. Static 12-month trend "decreased substantially" in 2009–2019 because trends broke more often; for an asset-year with
  six or more turning-point months the median trend return is negative. `full text opened, key sections read`.
- Babu, Hoffman, Levine, Ooi, Schroeder & Stamelos 2020, *J. Portfolio Management*, "You can't always trend when you want" (AQR page):
  attributes the weak decade to smaller market moves, not to a broken signal. `abstract only`.
- Post-publication record: positive but roughly halved through 2019; 2020–2022 better per Goulding et al. I did not find a
  peer-reviewed number for 2023–2024.

**Evidence rating: moderate.** Many studies, 140 years and 60+ markets support a *diversified* trend portfolio, but the per-market
effect is statistically weak (Huang et al.), mostly a long-side risk-premium effect, gross of costs in the core paper, and its Sharpe
about halved after 2009.

**Fit for our CFDs.**
- Symbols and timeframe: d1 decisions (weekly or monthly rebalance) on the 11 cheap symbols; FX, gold and indices. Holds of weeks.
  Costs are negligible at this horizon: d1 with a 3-ATR stop costs 0.003 R (US30) to 0.031 R (EURJPY) a round trip.
- **Swap is the real cost.** One night long at d1 / 1-ATR in 2024: US500 −0.028 R, US30 −0.027 R, XAUUSD −0.014 R, EURUSD −0.016 R.
  A 21-night index long with a 3-ATR stop pays about 0.19 R. That is not a broker quirk: the papers measure *excess* returns, so the
  financing charge is already in their numbers; but it means the long index legs (where Huang et al. find the profit) are also the
  one-sided, long-biased legs the firms dislike, and the short legs (where our swap is near zero) carry little documented edge.
- **Size of the effect against our bars (my arithmetic).** A per-market gross Sharpe of 0.3 (pre-2009 level) is about 0.09 monthly
  standard deviations per monthly trade, roughly +0.10 R with a 3-ATR daily stop; at the post-2009 level (about half) roughly +0.05 R,
  before swap. Eleven symbols with modest correlation between their trend returns give a portfolio Sharpe of perhaps 2 × the
  single-market figure: **0.3–0.6**, against a walk-forward bar of about 1.15. The real-money index of specialist funds trading 100+
  markets made 0.21–0.41. A plain TSMOM card on 11 CFDs should not be expected to clear 1.15; it would need a real improvement in the
  signal, not more symbols.
- Trade count: monthly rebalancing on 11 symbols gives about 130 position-months a year, so ≥ 150 trades is easy; t ≥ 2 is not.
- Firm rules: fine on holding period; watch the long-only drift (indices and gold were in up-trends most of 2014–2024, so a trend rule
  is long most of the time).

**Already carded:** 2009 (monthly TSMOM on FX, gold, indices), 1014 (oil CTA breakout flow), 1040 (weekly currency-strength momentum).
**Untried angles (leads):**
- Blended 1-, 3- and 12-month signals (Hurst et al.) instead of one lookback, as one card with the blend fixed in advance.
- A turning-point state (slow and fast signals disagree → flat or reduced) from Goulding et al.; see 7b.
- Trend measured on the *excess-of-financing* path, so the long index legs are judged after swap by construction.
- Short-side-only or symmetric designs need their own evidence: the literature says the short leg is the weak one.
- All 11 cheap symbols plus the few mid-cost ones that are cheap at d1 (USDCAD 0.027 R, NZDUSD 0.042 R, XTIUSD 0.012 R at 3 ATR) to
  widen the cross-section: at d1, oil and silver are no longer expensive.

---

## 2. Breakouts and volatility compression

**Definition.** Enter in the direction of a close beyond the highest high / lowest low of the last n bars (Donchian, "trading-range
break"), optionally only after a narrow-range period (NR7, inside days, Bollinger-band "squeeze").

**Mechanism.** A channel break is a trend signal with a different filter (a break of an n-day high implies a positive n-day return), plus
the claim that stops and breakout orders cluster beyond obvious extremes and accelerate the move (Osler 2003). Compression → expansion
is volatility clustering in reverse: low volatility mean-reverts upward. That predicts *range*, not *direction*; the directional part
rests on the trend claim alone. Other side: range traders and liquidity providers fading extremes. Fails in ranges (false breaks), which
are the majority of days at intraday horizons.

**Key sources.**
- Brock, Lakonishok & LeBaron 1992, *J. Finance* 47: moving-average and trading-range-break rules on the DJIA 1897–1986; returns after
  buy signals exceed those after sell signals; **before costs**. `unverified (secondary)`.
- Sullivan, Timmermann & White 1999, *J. Finance* 54: 7,846 rules including channel breakouts and support/resistance; the Brock et al.
  result survives the data-snooping correction in sample, but the best rule **does not work in the 1987–1996 out-of-sample decade**.
  `unverified (secondary)` (rule definitions confirmed in Neely & Weller 2011).
- Bajgrowicz & Scaillet 2012, *J. Financial Economics* 106, "Technical trading revisited": DJIA 1897–2011 with false-discovery control;
  no rule would have been picked ex ante and stayed profitable after transaction costs. `unverified (secondary)`.
- Szakmary, Shen & Sharma 2010, *J. Banking & Finance* 34 (https://doi.org/10.1016/j.jbankfin.2009.08.004): channel, dual-MA and
  momentum rules on 28 commodity futures 1959–2007, profitable net of costs in most markets, weaker in the later years.
  `unverified (secondary)`: no free copy found.
- Neely & Weller 2011, St. Louis Fed WP 2011-001 (https://doi.org/10.20955/wp.2011.001): FX filter, MA and channel rules were
  profitable for about 15 years in the 1970s–80s and "had become unprofitable by the early 1990s" in major currencies; half-hourly
  rules show no excess return once costs and normal trading hours are imposed. `full text opened, key sections read`.
- Volatility compression: Crabel 1990 (*Day Trading with Short-Term Price Patterns and Opening Range Breakout*, practitioner book) is
  the origin of NR7. **I found no peer-reviewed test showing that narrow-range or squeeze conditions predict the *direction* of the
  following move after costs.** Opening-range breakouts have a small academic literature (e.g. Holmberg, Lönnbark & Lundström 2013,
  *Finance Research Letters*, crude-oil futures; `unverified (secondary)`).

**Replication and decay.** Channel rules replicate where trend replicates (commodity and diversified futures, long horizons) and decay
where trend decayed (US equity index after 1987, major FX after about 1990). Intraday breakouts have no robust post-cost support.

**Evidence rating: weak.** As a separate family from concept 1 there is little: multi-day channel rules are trend following under
another name with the same decay, and compression filters have practitioner evidence only.

**Fit for our CFDs.**
- Multi-day (d1, 20–100-day channels) on the cheap 11: same economics as concept 1; cost 0.003–0.03 R at 3 ATR.
- Intraday (m15/h1) breakouts: the cost is 0.05–0.09 R at h1 / 1 ATR on the cheap symbols and 0.08–0.20 R at m15, against no documented
  post-cost edge. The standing hold floor (no median hold under 2 h without a measured move ≥ 3 × cost) applies.
- 10+ cards already sit here; "red is final" makes most intraday variants re-skins.

**Already carded:** 1025 (narrow-range-day breakout), 3000, 3006, 3008, 3009 (volatility breakouts and regime switches), 0002, 1004,
2015, 3001, 3003, 3013 (opening ranges and cash-open breaks), 1014 (oil CTA breakout flow).
**Untried angles (leads):**
- Channel breakout only as the *entry clock* of the one multi-symbol trend card (concept 1), not as its own family.
- Compression as a *sizing or stop* input (tighter ATR → more units for the same R), which is where volatility clustering has evidence,
  instead of as a directional trigger.
- Weekly-bar channels (4–26 weeks) with no intraday component: the only breakout horizon with peer-reviewed support.

---

## 3. Dow theory and market structure

**Definition.** Primary trends are defined by successively higher (lower) swing highs and lows; a trend signal counts only when a
related average confirms it (Industrials with Transports); trends end on a failed swing. "Market structure" (break of structure, change
of character) is the modern retail restatement on any timeframe.

**Mechanism.** The same under-reaction story as trend following, plus confirmation as a noise filter: a move seen in two related indices
is more likely to be common information than index-specific noise. Other side: mean-reversion traders and rebalancers. Fails when the
two averages are driven by different sectors (confirmation arrives late or never) and in sharp V-reversals, since swing rules lag.

**Key sources.**
- Brown, Goetzmann & Kumar 1998, *J. Finance* 53, "The Dow Theory: William Peter Hamilton's track record reconsidered"
  (https://doi.org/10.1111/0022-1082.00054; free copy https://repec.som.yale.edu/icfpub/publications/2439.pdf). 255 Wall Street Journal
  editorials, 1902–1929. Hamilton's timing portfolio earned 10.73% a year against 10.75% for buy-and-hold, with lower risk: Sharpe
  **0.559 vs 0.456**, bootstrap-significant; Cowles's own figures imply about 2.9% a year risk-adjusted. A neural net trained on the
  calls, applied 1930–1997: returns close to buy-and-hold with lower risk when trading at the editorial-day close; with a one-day delay
  the return roughly equals buy-and-hold "and would be less than that after transaction costs"; the authors conclude that normal
  frictions would preclude large excess returns, particularly in the most recent period. They characterise the theory as "a modified
  momentum strategy". **Before costs; a long/flat market-timing result on one index.** `full text opened, key sections read`.
- Cowles 1933, *Econometrica* 1, "Can stock market forecasters forecast?": the original negative verdict (Hamilton lagged a fully
  invested portfolio), overturned on a risk-adjusted basis by Brown et al. `unverified (secondary)`.
- Swing-structure rules (break of structure, change of character, higher-high / higher-low counts): **no peer-reviewed test found.**
  Nearest tested relatives: Osler 2000, *FRBNY Economic Policy Review* (published support/resistance levels do predict intraday trend
  interruptions in FX) and Osler 2003, *J. Finance* (stop-loss clusters beyond round numbers accelerate moves). Both
  `unverified (secondary)` and both belong to the liquidity / levels group.
- Cross-index confirmation as a filter: no independent test found beyond its role inside Hamilton's calls.

**Replication and decay.** One study, one forecaster, a sample ending in 1929, with a modelled (not rule-based) out-of-sample extension
that the authors themselves say does not survive frictions. No modern replication on other indices was found.

**Evidence rating: weak.** A single peer-reviewed study shows risk reduction rather than excess return, on a long/flat basis, and the
structure rules as retail traders use them are untested.

**Fit for our CFDs.**
- Indices on d1 / weekly swings: US30 with US500 or USTEC, DE40 with STOXX50 as the confirming context symbol (A14.1 allows 3).
  Costs are trivial at d1 (US30 0.010 R, US500 0.014 R, DE40 0.026 R at 1 ATR; DE40 only from 2021-09).
- Primary-trend signals come a few times a year per index: about 4 indices × 2–4 signals × 10 years = 80–160 trades, under or at the
  150-trade floor, and t ≥ 2 is unlikely on a Sharpe gain of 0.1.
- The documented benefit is *staying out* of bear markets (lower risk, same return). A long/flat design is long-only in our terms;
  the short side has no evidence.
- So: a filter for another card, not a strategy.

**Already carded:** none dedicated. Related: 1037 (intermarket non-confirmation, traded as a fade), 2009, and the 25 trend / breakout
cards listed in CONCEPTS.
**Untried angles (leads):**
- Sibling-index confirmation as a *filter on the multi-symbol trend card* (concept 1): take index trend signals only when the sibling
  agrees. One declared parameter, no new card.
- Non-confirmation as a state for standing aside, tested as a reduction in losing trades rather than as an entry.
- Swing-defined (ATR-zigzag) stops for trend positions, replacing fixed ATR multiples; this changes exits, not the signal.

---

## 4. Cross-sectional currency momentum

**Definition.** Each month rank currencies by their past 1–12-month excess return against the dollar; hold the winners, short the losers.

**Mechanism.** Under-reaction followed by over-reaction, kept alive by limits to arbitrage: the profitable currencies are the ones that
are expensive and risky to trade. Other side: slow-moving real-money and official flows. Fails where arbitrage is cheap: the liquid
majors.

**Key sources.**
- Menkhoff, Sarno, Schmeling & Schrimpf 2012, *J. Financial Economics* 106, "Currency momentum strategies"
  (https://doi.org/10.1016/j.jfineco.2012.06.009; free copy BIS Working Paper 366,
  https://www.bis.org/publications/working-paper-366-currency-momentum-strategies.pdf). Up to 48 currencies, Jan 1976 – Jan 2010.
  Winner-minus-loser spread of 6–10% a year for one-month holds, fading with longer holds; MOM(1,1) Sharpe 0.95 **before costs**.
  Returns are "fairly sensitive to transaction costs" because the portfolios tilt to high-spread currencies; about 8% a year among
  high-idiosyncratic-volatility currencies against about 4% among low; significant only in high-country-risk currencies. **For the 15
  developed currencies, momentum returns are "much smaller and basically non-existent after transaction costs".** Profitability is very
  unstable over time (strong 2000–2005). `full text opened, key sections read`.
- Burnside, Eichenbaum & Rebelo 2011, *Annual Review of Financial Economics* 3 / NBER WP 16942
  (https://www.nber.org/papers/w16942), "Carry trade and momentum in currency markets". 20 major currencies, Mar 1976 – Dec 2010.
  A sign-of-last-month rule per currency (so time-series, not ranked), equally weighted: 4.5% a year, standard deviation 7.3%,
  **Sharpe 0.62** for the 20-currency portfolio; individual currencies far lower (diversification halves volatility). The sign of last
  month's payoff predicts the next with probability 0.569. `full text opened, key sections read`.
- Asness, Moskowitz & Pedersen 2013, *J. Finance* 68, "Value and momentum everywhere": positive but modest cross-sectional momentum
  among 10 developed currencies, 1979 onward, best combined with value. `unverified (secondary)`.

**Replication and decay.** The broad-sample result has been replicated (and found in 1920s–30s data: Accominotti & Chambers,
`unverified (secondary)`), always with the same caveat: it lives in minor and emerging currencies. For developed currencies the
original authors already report nothing after costs through 2010. I found no peer-reviewed study showing a recovery among G10
currencies in 2010–2024.

**Evidence rating: weak for our universe** (moderate for a 48-currency universe). The founding paper itself says the effect is absent
after costs in developed currencies, which is all we can trade.

**Fit for our CFDs.**
- We have 8 currencies (28 pairs). A top-2 / bottom-2 sort on 8 names is exactly the "15 developed countries" case, thinner.
- Implementing a ranked portfolio means trading crosses, which cost 0.15–0.34 R at h1 and remain the dear ones at d1; using only USD
  pairs gives 7 instruments, of which 4 are cheap (EURUSD, USDJPY, AUDUSD, GBPUSD).
- The strongest version (1-month formation, 1-month hold) turns over fully each month.
- The 8 currency-strength indices (A16) make the ranking easy to compute; they do not create an edge that the papers say is missing.

**Already carded:** 1040 (weekly currency-strength momentum).
**Untried angles (leads):**
- Momentum *combined with value* (deviation from a long-run real-rate or PPP-type anchor), the only form with support among developed
  currencies (Asness et al.); needs an anchor we can compute from price alone.
- Currency ranks as a *pair selector* for the trend card (trade the trend only in the strongest-vs-weakest cheap pair), which uses the
  cross-section without paying for crosses.
- Do not re-card a plain rank-and-hold: the source rules it out for majors.

---

## 5. Intraday momentum (rest of day → last half-hour)

**Definition.** The return from the previous close to 30 minutes before today's close (originally: the first half-hour) predicts the sign
of the last half-hour's return.

**Mechanism.** Two candidates. (i) Late-informed or slow traders finish in the liquid closing window (Gao et al.). (ii) Hedging demand:
dealers short gamma and leveraged-ETF managers must trade in the direction of the day's move near the close (Baltussen et al.), which
is price pressure and reverses over the next days. Other side: closing-auction liquidity providers. Fails when dealers are long gamma
(the hedging flow then dampens moves), and in markets without a concentrated close.

**Key sources.**
- Gao, Han, Li & Zhou 2018, *J. Financial Economics* 129, "Market intraday momentum" (https://doi.org/10.1016/j.jfineco.2018.05.009).
  SPY, 1993–2013: first half-hour return (from the prior close) predicts the last half-hour, R² about 1.6% (about 1.2% out of sample);
  a timing rule earns roughly 6–7% a year; stronger on high-volatility, high-volume and news days. **Before costs** in the headline.
  `unverified (secondary)`: no free copy; numbers from search snippets and summaries.
- Baltussen, Da, Lammers & Martens 2021, *J. Financial Economics* 142, "Hedging demand and market intraday momentum"
  (https://doi.org/10.1016/j.jfineco.2021.04.029; free copy on Da's Notre Dame page). 60+ futures, Dec 1974 – May 2020. Pooled
  regressions of the last half-hour on the rest-of-day return: equity index futures R² about 2.5–2.9% (out-of-sample about 2.2–2.9%;
  the first half-hour alone has a *negative* out-of-sample R², −1.7%); bonds about 0.6%; **commodities about 0.15%; currencies about
  0.2%**. The effect reverses over the next three days in all four classes (significantly in equities, bonds, commodities), tied to
  option gamma and leveraged ETFs, and described as increasingly prominent. `full text opened, key sections read` (strategy Sharpe
  tables not read).
- Elaut, Frömmel & Lampaert 2018, *J. Financial Markets* 37 (https://doi.org/10.1016/j.finmar.2016.09.002): the FX "replication" is
  **RUB/USD on the Moscow exchange, 2005–2014**, a market with fixed hours; driven by dealers avoiding overnight inventory.
  `abstract only`. It says nothing about 24-hour major pairs.
- Li, Sakkas & Urquhart 2022, *J. Financial Markets* 57 (https://doi.org/10.1016/j.finmar.2021.100619): intraday time-series momentum
  in 16 developed equity markets, stronger where liquidity is lower and volatility higher. `abstract only` (free copy blocked).
- Zarattini, Aziz & Barbon 2024 (working paper, not peer-reviewed): the "noise area" intraday trend rule on SPY, sample ending early
  2024. `unverified (secondary)`; it is the source of card 2001.

**Replication and decay.** Well replicated for equity indices across countries and five decades, and the hedging channel grew with
leveraged ETFs and short-dated options, so no decay is documented through 2020. Outside equity indices the predictive R² is roughly a
tenth as large. No peer-reviewed post-2020 update found.

**Evidence rating: moderate.** Two JFE papers and several replications for equity indices with a clear mechanism, but the effect is a
few basis points per day, before costs, and weak in FX, metals and oil.

**Fit for our CFDs.**
- Symbols: US500, USTEC, US30 (and DE40, STOXX50 at their own cash close). m15 bars are enough: decision at 15:30 New York, exit 16:00.
- **Edge against cost (my arithmetic).** 6–7% a year over about 250 trades is roughly 2.5–3 basis points per trade gross. US500 costs
  0.083 R at h1 with ATR 6.8 points, about 0.56 index points, which is about 1.7 basis points at the 2014–2024 average level; at m15 in
  New York hours 0.126 R of a smaller ATR. So an every-day version keeps about a third of its gross edge; only a conditional version
  (large rest-of-day move, high VIX, negative-gamma proxy) has room.
- Hold is 30 minutes: far under the 2-hour floor, so the card must show a measured move ≥ 3 × cost.
- About 250 trades a year per index; three US indices are one bet (correlation near 1), not three.
- FX, gold, oil: not supported (R² about 0.2%, and no fixed close on CFDs).

**Already carded:** 2000 (last half-hour index momentum), 2001 (noise-area intraday momentum), 1019 (same-slot persistence), 1009 (oil
first-hour continuation).
**Untried angles (leads):**
- The **reversal over the following days** documented by Baltussen et al.: fade a strong last-half-hour continuation at the next open
  or over 1–3 days. This is a multi-hour to multi-day hold, clears the hold floor, and is the mirror of an already documented effect.
- Conditioning on a gamma-regime proxy from the inputs we have (VIX level and VIX9D/VIX term structure, option-expiry calendar): the
  mechanism predicts the effect only when dealers are short gamma.
- Rest-of-day (not first half-hour) as the predictor: the first half-hour alone fails out of sample in the larger study.

---

## 6. Chart patterns

**Definition.** Visually defined price shapes (head-and-shoulders, double tops and bottoms, triangles, rectangles) taken to forecast
continuation or reversal once a boundary such as the neckline breaks.

**Mechanism.** Proposed: patterns mark clusters of stop and limit orders, and self-fulfilling order flow from chartists. Other side:
fundamental and liquidity traders. Should fail once widely automated; the patterns carry no information that a plain trend rule
lacks if they are only noisy trend-reversal detectors.

**Key sources.**
- Lo, Mamaysky & Wang 2000, *J. Finance* 55, "Foundations of technical analysis" (https://doi.org/10.1111/0022-1082.00265; NBER WP
  7613, https://www.nber.org/papers/w7613). US stocks 1962–1996, kernel-regression pattern recognition, ten patterns. Finds that
  post-pattern return *distributions* differ from unconditional ones, especially for Nasdaq stocks; several patterns "may have some
  practical value". **It tests information content, not trading profit, and applies no costs.** `abstract only` (NBER page; the full
  text was opened but only the front matter was read).
- Osler & Chang 1995, FRBNY Staff Report 4, "Head and shoulders: not just a flaky pattern"
  (https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr4.pdf); published as Chang & Osler 1999, *Economic Journal*
  109, "Methodical madness". Six dollar pairs, 1973–1994, algorithmic H&S. Profitable for the **mark and yen only**, not the other
  four; and simple moving-average and momentum rules earned more, so the pattern adds nothing to them. `unverified (secondary)`: the
  free copy is a scan without a text layer; summary from memory and from Neely & Weller 2011 ("some value ... for some currencies").
- Savin, Weller & Zvingelis 2007, *J. Financial Econometrics* 5: H&S in US stocks has predictive power for risk-adjusted returns over
  1–3 months, but is not a stand-alone trading rule. `unverified (secondary)` (via Neely & Weller).
- Neely & Weller 2011 (St. Louis Fed WP 2011-001): "the kernel mean regression methodology has yet to be applied to the foreign
  exchange market"; pattern evidence in FX is thin. `full text opened, key sections read`.
- Park & Irwin 2007, *J. Economic Surveys* 21, "What do we know about the profitability of technical analysis?": of 95 modern studies
  56 positive, 20 negative, 19 mixed, with heavy caveats on data snooping and ex-post rule selection; chart-pattern studies are the
  least favourable group. `unverified (secondary)`.

**Replication and decay.** No independent post-cost replication of pattern profits in FX, indices, gold or oil was found. The one FX
result is from a sample ending in 1994, in two of six currencies, in the period when *every* FX trend rule made money (see 7a).

**Evidence rating: weak.** The best-known paper does not test profits, and the only FX study finds the pattern dominated by simpler
rules in a pre-1995 sample.

**Fit for our CFDs.**
- Daily-bar patterns on FX majors form a handful of times a year per pair: 150 trades needs many symbols and still yields a low t.
- Costs are not the obstacle at d1 (EURUSD 0.047 R, USDJPY 0.057 R at 1 ATR); the missing gross edge is.
- Pattern definitions carry many free parameters (shoulder symmetry, neckline slope, smoothing), which is where data mining enters;
  FAMILIES already labels the slot "data-mined".

**Already carded:** 1042 (head-and-shoulders neckline break, FX majors).
**Untried angles (leads):** none recommended as cards. If the family is revisited, the only defensible framing is Osler's: test whether
the pattern adds anything *over a trend rule on the same bars*, which is a filter question for the concept-1 card.

---

## 7. Missed concepts

### 7a. Time-series momentum in FX: technical trend rules on currencies

**Definition and mechanism.** Moving-average, filter and channel rules on a single exchange rate. Other side historically: central banks
leaning against the wind and slow real-money hedgers; an adaptive-markets story says profits last until enough capital learns the rule.

**Key sources.**
- Neely & Weller 2011, St. Louis Fed WP 2011-001 / *Handbook of Exchange Rates* (https://doi.org/10.20955/wp.2011.001). Survey. Simple
  rules on dollar rates gave about 15 years of risk-adjusted excess returns in the 1970s–80s and had "become unprofitable by the early
  1990s"; more complex rules lasted somewhat longer with smaller returns; emerging currencies still showed profits; intraday rules fail
  after costs. Cites Olson 2004 (returns "declined to about zero by the 1990s"), LeBaron 2002, Levich & Thomas 1993, Pukthuanthong-Le,
  Levich & Thomas 2007, Neely, Weller & Ulrich 2009 (*JFQA*, adaptive markets). `full text opened, key sections read`.
- Hsu, Taylor & Wang 2016, *J. International Economics* 102, "Technical trading: is it still beating the foreign exchange market?"
  (https://doi.org/10.1016/j.jinteco.2016.03.012). 30 currencies, up to 45 years of daily data, 21,000+ rules, stepwise data-snooping
  test: significant predictability in both developed and emerging currencies over the full sample, varying strongly by sub-period;
  secondary summaries say developed-currency predictability largely ends in the 1990s–2000s while emerging persists.
  `abstract only`; the sub-period statement is `unverified (secondary)`.
- Burnside, Eichenbaum & Rebelo 2011 (see concept 4): sign-of-last-month rule, 20 currencies, 1976–2010, portfolio Sharpe 0.62.
- Menkhoff & Taylor 2007, *J. Economic Literature* 45, "The obstinate passion of foreign exchange professionals": survey reaching the
  same conclusion on time variation. `unverified (secondary)`.

**Replication and decay.** The best-documented case of post-discovery decay in this whole group: several independent studies, same
finding. Full-sample results still look significant because the 1970s–80s carry them.

**Evidence rating: moderate, decayed.** Real and well replicated historically; mostly gone in major pairs since the early 1990s.

**Fit.** Our six cheap FX pairs are exactly the majors where the decay is documented. FX legs can sit inside a multi-asset trend card
for diversification, but an FX-only trend card has the weakest prior of any trend design here. At d1 / 3 ATR costs are 0.016–0.031 R.

**Already carded:** 2009 (partly), 1040. **Untried angles:** trend on the 2-year rate differential rather than on price (belongs to the
FX-flows concept; A20.1 carry-only line applies); trend only during policy-divergence regimes, declared in advance.

### 7b. Momentum crashes, turning points and fast + slow blending

**Definition and mechanism.** Momentum and trend strategies lose most when a long decline reverses sharply: the strategy is short the
assets that rebound hardest. Turning points can be flagged in real time when a slow (12-month) and a fast (1–2-month) signal disagree.

**Key sources.**
- Daniel & Moskowitz 2016, *J. Financial Economics* 122, "Momentum crashes" (NBER WP 20439, https://www.nber.org/papers/w20439).
  US stocks 1927–2013 plus country index futures (18 markets, from 1978), 10 developed currencies (from 1979), bonds and 27 commodities
  to May 2013. Crashes come in "panic" states (after market declines, high volatility) during rebounds, in every asset class; a dynamic
  strategy scaling by forecast mean and variance about doubles Sharpe, and reaches 1.18 across all markets and asset classes combined.
  Cross-sectional momentum, **gross of costs**. `full text opened, key sections read`.
- Goulding, Harvey & Mazzoleni 2023, *J. Financial Economics* 149, "Momentum turning points"
  (https://doi.org/10.1016/j.jfineco.2023.05.007): slow/fast agreement defines Bull, Correction, Bear, Rebound; blending by state earns
  positive alpha on equity indices. `abstract only`. Their 2023 *FAJ* paper extends it to multi-asset trend 1990–2022 (see concept 1).
- Barroso & Santa-Clara 2015, *J. Financial Economics* 116, "Momentum has its moments": scaling momentum by its own realised
  volatility nearly doubles Sharpe and removes most crash risk (US stocks). `unverified (secondary)`.

**Evidence rating: moderate.** Several JFE papers agree on when trend and momentum fail; the improvements are in-sample designs by the
same small set of authors, and none is net of costs.

**Fit.** A state rule inside the concept-1 card ("flat or half size when the 12-month and 1–2-month signs disagree"; "no new shorts in
indices within N days of a volatility spike and rebound"). Two fixed lookbacks, no new symbols, no extra trades. As a stand-alone card
it would be a rebound-buying rule: long-biased and few trades.

**Already carded:** none. **Untried angles:** the slow/fast disagreement state as a declared parameter of the trend card; VIX-based panic
state for index shorts only.

### 7c. Volatility scaling of trend positions

**Definition and mechanism.** Size each position inversely to recent volatility (and optionally the whole book to a volatility target).
Volatility is persistent while expected return does not rise in step, so risk-adjusted exposure improves.

**Key sources.**
- Kim, Tse & Wald 2016, *J. Financial Markets* 30: the alpha of MOP's TSMOM is largely due to volatility scaling; unscaled TSMOM is
  about as good as buy-and-hold. `unverified (secondary)` (via Huang et al., who use it as their starting point).
- Moreira & Muir 2017, *J. Finance* 72, "Volatility-managed portfolios": scaling factor exposure by inverse realised variance raises
  Sharpe for equity and currency-carry factors; long-only construction. `unverified (secondary)`.
- Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert 2018, *J. Portfolio Management*, "The impact of volatility targeting":
  Sharpe improves for equities and credit (leverage effect), is roughly unchanged for bonds, currencies and commodities; tail risk
  falls everywhere. `unverified (secondary)`.
- Cederburg, O'Doherty, Wang & Yan 2020, *J. Financial Economics* 138: out of sample, volatility-managed versions do not reliably beat
  the unmanaged ones. `unverified (secondary)`.

**Evidence rating: moderate.** It reliably cuts tails; the Sharpe gain is confined to equity-type assets and disputed out of sample.

**Fit.** Our engine already sizes in R with ATR stops, which *is* inverse-volatility sizing per trade. The remaining lever is a
portfolio-level volatility target, a risk-overlay decision rather than a tested edge. Not a card.

**Already carded:** 1002 and 3008 use volatility differently (rebalancing flow; regime switch). FAMILIES lists two-sided
volatility-managed exposure as open: the evidence above says expect lower drawdown on indices, not a higher mean.

### 7d. 52-week-high anchoring at index level

**Definition and mechanism.** Investors anchor on the 52-week high and under-react to news as price approaches it, so nearness to the
52-week high predicts *higher* subsequent market returns; nearness to the all-time high predicts *lower* returns (over-reaction).

**Key sources.**
- Li & Yu 2012, *J. Financial Economics* 104, "Investor attention, psychological anchors, and stock return predictability"
  (https://doi.org/10.1016/j.jfineco.2011.04.003). Dow-based nearness measures predicting NYSE/Amex market returns at monthly-to-annual
  horizons; signs as above; robust across G7 markets and to macro predictors. A predictive regression, not a traded strategy; no costs.
  `abstract only`.
- George & Hwang 2004, *J. Finance* 59: the stock-level 52-week-high effect that it builds on. Bianchi, Drew & Fan 2016,
  *J. Banking & Finance*: a 52-week-high momentum effect across commodity futures. Both `unverified (secondary)`.

**Replication and decay.** One aggregate-level paper plus G7 robustness inside it. Huang et al. list this predictor among persistent
regressors prone to over-rejection. No post-2012 out-of-sample test at index level found.

**Evidence rating: weak.** Single study at the index level, monthly predictive regressions, no trading test.

**Fit.** Indices on d1; signal changes slowly (a few state changes a year), is long-biased in rising markets, and the "near all-time
high → lower returns" leg would have been short through most of 2014–2024 index history. Trade count and the long-only rule both bind.

**Already carded:** 3000 (price-level novelty breakout) is the nearest. **Untried angles:** nearness to the 52-week high as a filter that
*keeps* trend longs on (do not fade new highs); for gold and FX there is no index-level evidence.

### 7e. Cross-sectional momentum across country indices and asset classes

**Definition and mechanism.** Rank country equity indices (or assets across classes) on 6–12-month returns; long winners, short losers.
Same under-reaction story; market-neutral by construction, so it is not a one-sided bet.

**Key sources.**
- Asness, Moskowitz & Pedersen 2013, *J. Finance* 68, "Value and momentum everywhere" (https://doi.org/10.1111/jofi.12021). 18 country
  index futures, 10 currencies, bonds, 27 commodities, 1972–2011: momentum premia in every class, strongest when combined with value
  (the two are negatively correlated); gross of costs. `unverified (secondary)`: sample details confirmed from Daniel & Moskowitz.
- Asness, Liew & Stevens 1997, *J. Portfolio Management*; Bhojraj & Swaminathan 2006, *J. Business* 79: momentum across country
  indices for up to a year, then reversal. `unverified (secondary)`.
- Goyal & Jegadeesh 2018, *Rev. Financial Studies* 31: cross-sectional and time-series momentum earn the same once TSMOM's net-long
  exposure is removed. `unverified (secondary)`.
- Daniel & Moskowitz 2016 (see 7b): index-futures and currency momentum crash in the same panic-rebound states.

**Evidence rating: moderate.** Several independent peer-reviewed studies over long samples; magnitudes per asset class are modest, gross
of costs, and I found no post-2013 out-of-sample verdict.

**Fit.** Seven indices (US500, USTEC, US30, DE40, STOXX50, UK100, JP225), of which three are nearly one market and DE40 starts in 2021:
effectively US vs Europe vs UK vs Japan, four independent names. A long-short pair portfolio rebalanced monthly gives few independent
bets. Attractive feature: market-neutral, so it answers the one-sided-bet concern and long/short swaps largely offset (US500 long
−0.028 R, short +0.004 R a night at d1 / 1 ATR in 2024). UK100 and JP225 are dear intraday (0.124 and 0.147 R at h1) but this is a
monthly hold.

**Already carded:** none. **Untried angles:** relative-strength pairs among the four index regions on monthly holds, one card; the same
ranking used only to pick *which* index carries the trend card's equity exposure.

### 7f. Daily index serial dependence turned negative

**Definition and mechanism.** Until the 1990s daily and weekly index returns were positively autocorrelated; since about 2000 the serial
dependence of major indices is negative, attributed to index products (futures, ETFs) whose arbitrage transmits price pressure that
then reverts.

**Key source.** Baltussen, van Bekkum & Da 2019, *J. Financial Economics* 132, "Indexing and stock market serial dependence around the
world" (https://doi.org/10.1016/j.jfineco.2018.07.016): 20 major indices; serial dependence switches from positive to significantly
negative as indexing grows. `unverified (secondary)` (from memory; cited inside Baltussen et al. 2021 as the source of "short-term
negative market reversals").

**Evidence rating: moderate** (one large multi-country JFE study, consistent with the short-term index reversal literature).

**Fit.** Not a trend idea but a boundary for the group: on indices, trend signals with lookbacks of days are on the wrong side of the
documented sign since 2000; the reversal side is already carded (2008, 2011, 2013, 1027). Trend designs on indices should keep
lookbacks at a month or more.

**Not added as entries** (checked, no fit): cross-sectional commodity momentum (Erb & Harvey 2006; Miffre & Rallis 2007) needs 20+
commodities and we have four; moving-average market timing (Faber 2007) is long/flat, i.e. long-only; post-announcement drift is a
news entry.

---

## What this means for the concept list (three points)

1. **Trend is real only as a broad portfolio, and even there it sits below our luck bar.** Pre-2009 gross Sharpe above 1 came from 58
   markets; funds running 100+ markets realised about 0.4 (2000–2009) and 0.2 (2010–2019). Eleven CFD symbols should be expected to
   give 0.3–0.6, with profits concentrated in the long, swap-paying, one-sided legs. One multi-symbol trend card is justified; a
   series of them is not, and "trend as a portfolio" should not be sold as the likely way through the 1.15 bar.
2. **Everything intraday or pattern-shaped in this group is thin after costs.** Breakouts, compression, chart patterns and market
   structure have either decayed (FX rules since the early 1990s, DJIA rules after 1987) or were never tested for profit. The one
   exception with a mechanism, the last-half-hour effect on equity indices, is worth a few basis points against a cost of about two.
3. **The usable leads are filters and mirrors, not new entries:** the slow/fast turning-point state and sibling-index confirmation as
   declared parameters of the single trend card; the multi-day *reversal* after gamma-driven close momentum; market-neutral index
   relative strength. Cross-sectional currency momentum on majors and FX-only trend should be dropped on the sources' own words.

## Sources

Opened as full text (key sections read):
- Moskowitz, Ooi & Pedersen (2012), "Time series momentum", *JFE* 104: 228–250. https://doi.org/10.1016/j.jfineco.2011.11.003
- Hurst, Ooi & Pedersen (2017), "A century of evidence on trend-following investing", *JPM* 44(1). https://fairmodel.econ.yale.edu/ec439/hurst.pdf
- Huang, Li, Wang & Zhou (2020), "Time series momentum: Is it there?", *JFE* 135: 774–794. https://doi.org/10.1016/j.jfineco.2019.08.004 ; https://down.aefweb.net/WorkingPapers/w717.pdf
- Goulding, Harvey & Mazzoleni (2023), "Breaking bad trends", *FAJ*. https://doi.org/10.1080/0015198X.2023.2270084
- Menkhoff, Sarno, Schmeling & Schrimpf (2012), "Currency momentum strategies", *JFE* 106: 660–684; BIS WP 366. https://www.bis.org/publ/work366.htm
- Burnside, Eichenbaum & Rebelo (2011), "Carry trade and momentum in currency markets", NBER WP 16942. https://www.nber.org/papers/w16942
- Baltussen, Da, Lammers & Martens (2021), "Hedging demand and market intraday momentum", *JFE* 142: 377–403. https://doi.org/10.1016/j.jfineco.2021.04.029
- Brown, Goetzmann & Kumar (1998), "The Dow Theory: William Peter Hamilton's track record reconsidered", *JF* 53: 1311–1333. https://doi.org/10.1111/0022-1082.00054 ; https://repec.som.yale.edu/icfpub/publications/2439.pdf
- Neely & Weller (2011), "Technical analysis in the foreign exchange market", FRB St. Louis WP 2011-001. https://doi.org/10.20955/wp.2011.001
- Daniel & Moskowitz (2016), "Momentum crashes", *JFE* 122; NBER WP 20439. https://www.nber.org/papers/w20439

Abstract only:
- Lo, Mamaysky & Wang (2000), "Foundations of technical analysis", *JF* 55: 1705–1765. https://www.nber.org/papers/w7613
- Elaut, Frömmel & Lampaert (2018), "Intraday momentum in FX markets", *J. Financial Markets* 37. https://doi.org/10.1016/j.finmar.2016.09.002
- Li, Sakkas & Urquhart (2022), "Intraday time series momentum: global evidence", *J. Financial Markets* 57. https://doi.org/10.1016/j.finmar.2021.100619
- Hsu, Taylor & Wang (2016), "Technical trading: is it still beating the foreign exchange market?", *JIE* 102: 188–208. https://doi.org/10.1016/j.jinteco.2016.03.012
- Li & Yu (2012), "Investor attention, psychological anchors, and stock return predictability", *JFE* 104: 401–419. https://doi.org/10.1016/j.jfineco.2011.04.003
- Goulding, Harvey & Mazzoleni (2023), "Momentum turning points", *JFE* 149: 378–406. https://doi.org/10.1016/j.jfineco.2023.05.007
- Babu, Hoffman, Levine, Ooi, Schroeder & Stamelos (2020), "You can't always trend when you want", *JPM*. https://www.aqr.com/Insights/Research/Journal-Article/You-Cant-Always-Trend-When-You-Want

Unverified (secondary or from memory; check before citing on a card):
- Gao, Han, Li & Zhou (2018), "Market intraday momentum", *JFE* 129: 394–414. https://doi.org/10.1016/j.jfineco.2018.05.009
- Kim, Tse & Wald (2016), *J. Financial Markets* 30. https://doi.org/10.1016/j.finmar.2016.05.003
- Goyal & Jegadeesh (2018), *Rev. Financial Studies* 31.
- Brock, Lakonishok & LeBaron (1992), *JF* 47; Sullivan, Timmermann & White (1999), *JF* 54; Bajgrowicz & Scaillet (2012), *JFE* 106.
- Szakmary, Shen & Sharma (2010), *J. Banking & Finance* 34. https://doi.org/10.1016/j.jbankfin.2009.08.004
- Osler & Chang (1995), FRBNY Staff Report 4 (scan, not machine-readable); Chang & Osler (1999), *Economic Journal* 109; Osler (2000), *FRBNY EPR*; Osler (2003), *JF* 58.
- Savin, Weller & Zvingelis (2007), *J. Financial Econometrics* 5; Park & Irwin (2007), *J. Economic Surveys* 21; Menkhoff & Taylor (2007), *JEL* 45.
- Cowles (1933), *Econometrica* 1.
- Asness, Moskowitz & Pedersen (2013), *JF* 68; Asness, Liew & Stevens (1997), *JPM*; Bhojraj & Swaminathan (2006), *J. Business* 79.
- Barroso & Santa-Clara (2015), *JFE* 116; Moreira & Muir (2017), *JF* 72; Harvey et al. (2018), *JPM*; Cederburg et al. (2020), *JFE* 138.
- George & Hwang (2004), *JF* 59; Bianchi, Drew & Fan (2016), *J. Banking & Finance*.
- Baltussen, van Bekkum & Da (2019), *JFE* 132. https://doi.org/10.1016/j.jfineco.2018.07.016
- Zarattini, Aziz & Barbon (2024), working paper (not peer-reviewed); Crabel (1990), practitioner book; Holmberg, Lönnbark & Lundström (2013), *Finance Research Letters*.

Search budget used: 13 of 15 OpenAlex queries. Not opened: ssrn.com, any ledger, run, digest or data path.
