# Group 2 — Risk premia, volatility and positioning: evidence-rated concept catalogue

Written 2026-11-20 by a literature-only research agent. No ledger, run, digest or market data was opened; no backtest or data analysis was
run. Ratings come from the published literature only. No result after 2024-12-31 is recorded (one 2025 web page appeared in a search
result and was not opened: `locked period seen: EconoFact, 2025 gold article`, no numbers, no direction).

**Source labels.** `read in full` = the full text was obtained (free copy) and the abstract, data section, main results and the tables
quoted here were read; robustness appendices were not read line by line. `abstract only` = only the abstract or an official summary was
read. `unverified (secondary)` = known from a search summary, another paper's citation, or memory; numbers so marked must be checked before
a card quotes them. Several repositories (City University, ZORA, CEPR, Wiley) refused automated access and were left alone.

**Cost references** (`data-checks/cost-in-R.md`, median, 1-ATR stop): h1 round trip 0.046 (US30) to 0.099 (GBPJPY) on the 11 cheap symbols;
d1 round trip 0.010 (US30), 0.014 (US500), 0.015 (USTEC), 0.025 (XAUUSD), 0.026 (DE40), 0.037 (XTIUSD), 0.047 (EURUSD), 0.057 (USDJPY),
0.072–0.094 (GBPUSD, AUDUSD, GBPJPY, EURJPY). Swap per night at a d1 1-ATR stop (2024): US500 long −0.028, USTEC long −0.019, DE40 long
−0.019, XAUUSD long −0.014, EURUSD long −0.016, USDJPY short −0.018, GBPJPY short −0.023, XTIUSD short −0.022. A 20-night hold on a d1
1-ATR stop therefore costs about 0.3–0.6 R in swap on the paying side: for slow premia, **swap, not spread, is the main cost.**

## Summary table

| # | concept | evidence rating | fit for our CFDs (5–8 words) | already carded |
|---|---|---|---|---|
| 1 | Carry (FX and cross-asset) | **strong** as a total-return premium; price-path part **none** | fails by construction once swap is zero | none (open family in FAMILIES) |
| 2 | Currency value (real exchange rate) | **moderate** (fails 1800– out-of-sample) | poor: needs CPI, years-long holds | none |
| 3 | Variance risk premium / VIX timing of indices | **moderate** | usable; slow, long-biased, few independent bets | 1033, 1035, 3017 |
| 4 | Volatility-managed exposure | **moderate** for equity index, **weak** elsewhere | a sizing rule, not an entry signal | 1002 (related flow only) |
| 5 | Volatility clustering / regimes as filter; OVX, GVZ | **strong** for volatility itself, **weak** for direction | filter only; OVX/GVZ direction evidence thin | 1025, 3000, 3006, 3008, 3009 |
| 6 | Hedging pressure and positioning (COT) | **moderate** in the commodity cross-section, **weak** for FX and indices | only 4 commodity symbols; swap eats weekly edge | 1031, 1043 |
| 7a | Dollar carry (average rate gap times the dollar) | **moderate** | one slow signal on USD pairs; has price part | none |
| 7b | Rate-differential changes → FX | **weak** | cheap majors, weekly; thin evidence | 1032 |
| 7c | Real yields → gold | **weak** as a predictor (strong only same-day) | no documented lead; contemporaneous link | 3018 |
| 8a | Safe-haven / risk-off FX and the post-stress rebound | **moderate** (same-time), **weak** (tradable lead) | JPY, CHF pairs with VIX context | 1039 |
| 8b | Skewness premium | **weak** for our markets | cross-section too small (4 commodities) | 1030 |
| 8c | Term-structure / basis (commodity roll, index dividend carry) | **strong** in futures; **none** on our CFDs | sits in swap; curve data absent | none |
| 8d | FX volatility risk premium | **moderate** (one strong study) | not testable: no FX implied vols | none |
| 8e | Betting against beta / low-risk across indices | **moderate** | needs levered index pairs, monthly | none |
| 8f | Commodity currencies lead commodity prices | **weak–moderate** | quarterly horizon, too few trades | none (oil→CAD open) |
| 8g | Cross-asset return seasonality (same-calendar-month) | **moderate** (strong pre-sample) | belongs to calendar group; multi-symbol | none seen |

---

## 1. Carry (FX carry; carry across asset classes)

**Definition.** Carry = the return an asset earns if its price does not move (FX: the interest differential; futures: the roll yield;
equity index: expected dividend yield minus the risk-free rate). The carry trade is long high-carry, short low-carry assets.
**Mechanism.** The other side is hedgers and investors who shun crash-prone, illiquid, high-yield exposures; carry traders are paid for
bearing sudden unwinds when funding liquidity dries up (Brunnermeier, Nagel & Pedersen) and for exposure to global FX volatility shocks
(Menkhoff et al.). It should fail in risk-off episodes and whenever rate differentials are compressed (2009–2021 in G10).

**Key sources.**
- Koijen, Moskowitz, Pedersen & Vrugt, "Carry", NBER WP 19325 (2013; JFE 2018), https://www.nber.org/papers/w19325 — `read in full`.
  FX: 20 currencies, Nov 1983 – Sep 2012; other classes from 1972. Gross of costs. FX carry: mean 5.29% a year, vol 7.80%, Sharpe 0.68,
  skew −0.68 (Table II). Equities 0.88, commodities 0.60, all-asset carry factor 1.10. **Table VI, the regression of returns on carry:
  FX coefficient c = 1.09 with both fixed effects (range 0.82–1.60).** The authors' reading: c near 1 "means that high-interest currencies
  neither depreciate, nor appreciate, on average"; the investor earns the interest differential. For commodities c ≈ 0.01–0.07 (carry
  barely predicts returns in the panel; the sorted portfolio still earns). For equity indices c = 1.08–1.27 (price appreciation adds to
  the dividend carry, not statistically different from 1).
- Lustig, Roussanov & Verdelhan, "Countercyclical currency risk premia", NBER WP 16427 (JFE 2014) — `read in full`. Net of bid-ask
  spreads, 1983–2010: high-minus-low carry about 3% a year on developed currencies (Sharpe about 0.3) and 4.4% on all (0.5); a
  country-by-country carry strategy about 0.5% a year, Sharpe near zero net (about 0.3 gross).
- Daniel, Hodrick & Lu, "The carry trade: risks and drawdowns", NBER WP 20433 (Critical Finance Review 2017) — `read in full`. G10,
  1976–2013: equal-weight carry 3.96% a year, Sharpe 0.78. Split: the **dollar-neutral** part earns 1.61% (Sharpe 0.49) with insignificant
  abnormal returns; the **dollar-exposure** part earns 5.54% (Sharpe 0.68) with little skew.
- Menkhoff, Sarno, Schmeling & Schrimpf, "Carry trades and global FX volatility" (JF 2012; 2009 MPRA version `read in full`),
  https://mpra.ub.uni-muenchen.de/14728/ — 48 currencies, Nov 1983 – Nov 2008; carry above 5% a year after bid-ask costs; high-rate
  currencies lose when global FX volatility jumps; the volatility factor explains over 90% of the return spread across five carry portfolios.
- Brunnermeier, Nagel & Pedersen, "Carry trades and currency crashes", NBER WP 14473 (NBER Macro Annual 2008) — `read in full`.
  Rate differentials predict negative skew; weeks of rising VIX coincide with carry losses and position unwinds; **a high VIX level
  predicts higher subsequent returns to investment currencies and lower returns to funding currencies.**

**Replication and decay.**
- Baltussen, Swinkels & van Vliet, "Global factor premiums" (JFE 2021) — `read in full`: FX carry Sharpe 0.58 in the replication sample
  and 0.49 (t = 6.6) in the pre-sample back to 1800. Total return, not spot.
- Bussière, Chinn, Ferrara & Heipertz, "The new Fama puzzle", NBER WP 24342 (IMF Economic Review 2022) — `abstract only`: for eight
  advanced currencies against the dollar the Fama coefficient turned **large and positive** during and in the decade after the 2008
  crisis, i.e. high-rate currencies then depreciated by more than UIP implies; the spot leg worked against carry.
- Post-2008 G10 carry weak: Baillie & Cho (2014) and Fan et al. (2022) — `unverified (secondary)`.

**Evidence rating: strong** as a total-return premium (many independent peer-reviewed studies, 200 years, several asset classes).
**For the price-path part alone: none.** The published decomposition says the FX carry return *is* the interest differential, with spot
contributing about zero before 2008 and a negative amount after.

**Fit for our CFDs.** Poor, by construction. A20.1 sets positive swap to zero while negative swap is still charged, so a carry book keeps
its costs and loses its income. What remains is spot drift of high-rate against low-rate currencies, which the literature puts at zero or
negative. Commodity carry lives in the futures curve; on XTIUSD / XBRUSD it appears, if at all, as swap (XBRUSD short −0.522 R a night at
h1), not as price. Equity-index carry needs dividend yields or futures basis, which are not in the inputs. Cost is not the obstacle
(monthly rebalancing at d1 costs 0.05–0.09 R on majors); the missing return is.

**Already carded:** none (FAMILIES lists "carry with the rate series" as open).
**Untried angles (leads).**
- Do not card plain carry. FAMILIES' open row should carry the warning that the literature itself assigns the whole return to the swap leg.
- The only price-path pieces with published support: (a) the **post-stress rebound** (BNP: high VIX → higher later returns to high-rate
  currencies), which is a risk-reversal trade on AUDJPY / GBPJPY / EURJPY / USDJPY with VIX context, see 8a; (b) the **dollar component**
  (Daniel et al., Lustig et al.), see 7a.
- Carry as a *filter* (never trade against a large rate gap) has no direct published test; it would be a new hypothesis, not a replication.

## 2. Currency value (PPP / real exchange rate reversion)

**Definition.** Buy currencies that are cheap in real terms (real exchange rate below its long-run level, or weakened over five years),
sell the expensive ones. **Mechanism.** Real exchange rates mean-revert slowly (half-lives of years); the other side is trend and carry
money that has pushed a currency away from PPP. Fails when the equilibrium real rate itself shifts (productivity, terms of trade).

**Key sources.**
- Menkhoff, Sarno, Schmeling & Schrimpf, "Currency value" (RFS 2017), Cambridge repository copy — `read in full`. 23 advanced
  economies against USD, quarterly, 1976Q1–2014Q1. Sorting on the 5-year change in the real exchange rate: Sharpe 0.44–0.51. After
  purging the real rate of macro fundamentals (productivity, export quality, net foreign assets, output gap): 0.8–0.9, mostly through
  lower volatility. Without the adjustment predictability lasts about one year. Quarterly turnover about 18%. Decomposition: currencies
  that **appreciated most in nominal terms over five years earn low returns afterwards**, and high-inflation currencies earn more.
- Asness, Moskowitz & Pedersen, "Value and momentum everywhere" (JF 2013) — `unverified (secondary)`; cited by Menkhoff et al. as the
  benchmark with similar Sharpe for the 5-year real-rate signal.

**Replication and decay.** Baltussen et al. (2021, `read in full`): FX value (5-year relative PPP) Sharpe 0.34 (t = 1.95) in the
replication sample 1979–2011, and **0.00 in the pre-sample back to 1800**. Of their 24 factor–asset-class pairs, FX value is one of the
clear out-of-sample failures.

**Evidence rating: moderate.** Several peer-reviewed in-sample confirmations, but zero in 180 years of pre-sample data, and the strong
version depends on fundamentals estimated with full-sample information.

**Fit for our CFDs.** Poor.
- Inputs: CPI series are not in the engine, so a real exchange rate cannot be built; only the nominal 5-year change is computable, and the
  store starts 2014-11, so the first signal is 2019-11 (five usable years).
- Holding period is quarters to years. A 60-night hold at a d1 1-ATR stop pays roughly 0.3–1.0 R of swap on the paying side.
- Trade count: 8 currencies, quarterly re-ranking, ~18% turnover → a few dozen position changes in the usable window; far from 150 trades.
- Gross size: Sharpe 0.3–0.5 on a diversified 20+ currency book; with 8 currencies, less.

**Already carded:** none. **Untried angles.** None worth a card on its own. If used at all: as a slow veto on FX trend cards (do not chase
a currency at a multi-year extreme), which is a new hypothesis without direct published support.

## 3. Volatility risk premium and VIX-based timing of equity indices

**Definition.** The variance risk premium (VRP) = option-implied variance (VIX²) minus realised variance. A high VRP, or an inverted VIX
term structure, is read as high compensation for equity risk and so higher index returns ahead. **Mechanism.** Investors overpay for
crash insurance when frightened; whoever holds equity risk then is paid. It persists because the holders are capital-constrained exactly
when the premium is high. It fails when high implied volatility is the start of a long decline rather than a spike.

**Key sources.**
- Bollerslev, Tauchen & Zhou, "Expected stock returns and variance risk premia" (RFS 2009; FEDS 2007-11 `read in full` for abstract,
  data and headline results). 1990–2005, S&P 500: VRP explains more than 15% of quarterly excess-return variation; high premium → high
  return. The result needs model-free implied variance (the VIX) and realised variance from intraday data.
- Bollerslev, Marrone, Xu & Zhou (JFQA 2014; FEDS 2011-52) — `abstract only`: the same pattern in France, Germany, Japan, Switzerland
  and the UK, strongest at 2–4 months; a "global" VRP predicts better than local ones; simulations say small-sample bias does not explain it.
- Johnson, "Risk premia and the VIX term structure" (JFQA 2017; 2011 working version `abstract only`): the VIX level alone has little
  power for S&P 500 returns; the term structure predicts next-quarter returns with 5.2% adjusted R² (working version). The published
  version's claim is narrower: the slope predicts returns of *variance assets* (variance swaps, VIX futures, straddles) —
  `unverified (secondary)`.
- VVIX: Park (Fed FEDS 2013-54) — `unverified (secondary)`: VVIX forecasts returns of tail hedges (puts, VIX calls), not the index.
  SKEW: no peer-reviewed evidence found that it predicts index returns; practitioner tests are mixed.

**Replication and decay.** International replication exists (above). The original sample is 15 years; whether the quarterly R² survived
2010–2024 I could not verify from a free primary source — treat as unknown, not as confirmed.

**Evidence rating: moderate.** Two peer-reviewed studies and an international replication, but short samples, horizons of months, and no
verified post-publication test; VVIX and SKEW as index predictors are **weak to none**.

**Fit for our CFDs.**
- Computable without options: VIX² (and VIX9D, VIX3M) minus realised variance from m15 / h1 bars of US500. DE40, STOXX50, UK100, JP225
  have no own implied series in the inputs; the "global VRP" result supports using the US one for them.
- Horizon 1–4 months; realistic design is a weekly or monthly decision → at most 12–50 trades a year per index, and US500 / USTEC / US30
  are one bet. 150 trades in ten years needs 4–5 indices, which are highly correlated: the effective sample is far smaller than the count.
- Cost: spread is irrelevant at d1 (0.010–0.026 R). Swap is not: a long index held 20 nights at a d1 1-ATR stop pays 0.4–0.6 R.
- Firm rules: the documented signal is long-only (high VRP → buy). The low-VRP state predicts *lower* returns, not negative ones, so the
  short side has no published support.

**Already carded:** 1033 (VIX same-sign day fade), 1035 (variance-premium week), 3017 (VIX curve inversion → rebound).
**Untried angles.** (a) VRP as a **filter on existing long-side index logic** (dip-buying only when VRP is high) rather than a stand-alone
timing card; (b) the US VRP applied to non-US indices (the "global VRP" result) in one multi-symbol card; (c) skip VVIX and SKEW as
directional index inputs unless a primary source is found.

## 4. Volatility-managed exposure

**Definition.** Scale exposure by the inverse of recent realised variance: less when volatility is high, more when low.
**Mechanism.** Volatility is persistent but expected returns do not rise proportionally with it, so the risk–return trade-off is worse
in high-volatility periods. In equities, falling prices raise volatility (leverage effect), so scaling down acts like trend following.
The other side is investors who hold constant notional exposure. It fails where volatility and returns are unrelated or volatility
spikes mark bottoms.

**Key sources.**
- Moreira & Muir, "Volatility-managed portfolios" (JF 2017; NBER WP 22208 `read in full`). US market 1926–2015: alpha 4.9% a year,
  appraisal ratio 0.33; FX carry factor (1983–2015) appraisal 0.44, but its alpha disappears when timed with common rather than own
  volatility; holds in 20 OECD indices (appendix); monthly rebalancing; survives the authors' cost assumptions. The paper's own statement
  of the cause: volatility changes are **not** offset by expected-return changes, i.e. volatility does not predict returns.
- Cederburg, O'Doherty, Wang & Yan, "On the performance of volatility-managed portfolios" (JFE 2020) — `read in full`. 103 equity
  strategies: only 53 of 103 managed versions have a higher Sharpe than the unmanaged one (66 expected under the null of persistent
  volatility with no risk–return relation); real-time versions "generally earn lower certainty equivalent returns and Sharpe ratios"
  because the spanning regressions are unstable.
- Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert, "The impact of volatility targeting" (JPM 2018) — `read in full`. 60+
  assets, from 1926: US equities Sharpe 0.40 → 0.48–0.51 with scaling; improvement for equities and credit; **negligible for bonds,
  currencies and commodities**; left tails shrink everywhere. Authors are from Man AHL.
- Liu, Tang & Zhou (JPM 2019) — `unverified (secondary)`: the scaling constant in the original uses full-sample information; real-time
  versions have drawdowns of 68–93% and beat the market mainly in the 2008 crisis.
- Barroso & Detzel (JFE 2021) — `unverified (secondary)`: after costs only the market factor's managed version survives.

**Evidence rating: moderate** for an equity index (long sample, practitioner confirmation, but real-time and look-ahead critiques);
**weak** for FX, gold and oil (Harvey et al. find nothing).

**Fit for our CFDs.**
- It is a **sizing rule on a long exposure**, not an entry signal. In our engine every trade already risks 1 R with an ATR-based stop, so
  volatility scaling is largely built in; the published gain does not translate into extra R per trade.
- A **two-sided version has no published support**: the mechanism is precisely that volatility does not forecast the sign of returns, and
  concept 3 says high implied volatility forecasts *higher* returns. "Flip short when variance is high" contradicts both.
- What is expressible: long-side index logic that stands aside in the top volatility quantile (the Harvey momentum-like channel). Monthly
  or weekly decisions; swap on the long index as in concept 3.

**Already carded:** none directly (1002 trades the vol-control funds' rebalancing flow, a different mechanism).
**Untried angles.** Treat as a filter parameter inside an index trend or pullback card, not as its own card. The FAMILIES open row
"volatility-managed exposure, two-sided" should be narrowed: the literature supports scale-down on equity indices only.

## 5. Volatility clustering and regimes as a filter; OVX and GVZ

**Definition.** Volatility is persistent and mean-reverting (GARCH, HAR), so recent volatility forecasts next-period volatility well;
"regime" filters switch a strategy on or off by volatility state. OVX and GVZ are the option-implied volatilities of oil and gold.
**Mechanism.** Information arrives in clusters and risk limits propagate shocks. A volatility forecast changes the *distribution* a
strategy faces (stop distances, breakout odds, reversal odds); it is not itself a directional edge. Liquidity-provision strategies are
paid more when volatility is high because dealers withdraw.

**Key sources.**
- Volatility persistence: Engle (1982), Bollerslev (1986), Andersen, Bollerslev, Diebold & Labys (2003), Corsi (2009) — textbook
  results, `unverified (secondary)` here; not in dispute.
- Conditioning returns on volatility state:
  - Menkhoff et al. (2012) and Brunnermeier et al. (2008), both `read in full`: FX carry loses when FX volatility / VIX jumps.
  - Harvey et al. (2018), `read in full`: scaling helps equities only.
  - Nagel, "Evaporating liquidity" (RFS 2012) — `unverified (secondary)`: short-term reversal returns in US stocks rise with the VIX.
- OVX and oil: `unverified (secondary)`, from search summaries of several small studies: OVX changes have a weak negative relation to
  next-period oil returns, significant only in high-volatility periods; OVX helps forecast oil *volatility* at 1–20 days, though one
  2020 Journal of Futures Markets study found it the least accurate of several option-implied measures.
- Gold and commodity VRP: Ornelas & Mauad, "Volatility risk premia and future commodity returns", BIS WP 619 (2017),
  https://www.bis.org/publ/work619.htm — `abstract only`: commodity-currency VRP predicts commodity returns positively **only after
  2008**; gold VRP predicts, but with controls only precious metals.

**Replication and decay.** Persistence of volatility is among the most replicated facts in finance. Directional use of OVX / GVZ has no
replicated result; the one BIS study is sample-dependent by its own account.

**Evidence rating: strong** that volatility is forecastable; **weak** that a volatility state predicts direction in oil or gold;
filters on other strategies are **moderate** only where the base effect is a liquidity-provision one (reversal, carry).

**Fit for our CFDs.**
- A filter adds no trades; it removes them. It helps only if the base card already clears costs in one regime. It also adds a parameter
  (the threshold), which is selection on noise unless fixed from the literature beforehand (e.g. terciles).
- OVX exists from 2007 and GVZ from 2008, so both cover 2014–2024. Oil is expensive (XTIUSD h1 0.213 R, d1 0.037 R; data from 2017-07);
  gold is cheap (h1 0.085 R, d1 0.025 R).
- Gold VRP (GVZ² minus realised variance of XAUUSD) on monthly holds: about 12 decisions a year on gold and silver → roughly 240 trades
  in ten years at best, long gold paying −0.014 R a night at d1.

**Already carded:** 1025, 3000, 3006, 3008, 3009 (breakouts and regime switches; none uses OVX / GVZ).
**Untried angles.** (a) Gold VRP → precious-metals returns as a weekly / monthly card (one BIS paper: treat as weak); (b) VIX / OVX /
GVZ tercile as a pre-declared filter on a reversal-type card, citing the liquidity-provision mechanism; (c) do not expect OVX to give
oil direction: the evidence is that it does not.

## 6. Hedging pressure and positioning (CFTC COT)

**Definition.** Hedging pressure = commercials' net short position as a share of their total positions. Theory of normal backwardation:
speculators taking the other side of hedgers earn a premium. Positioning signals use levels (crowding) or changes (flow).
**Mechanism.** Two opposite premia (Kang et al.): hedgers pay for price insurance over months; **impatient speculators pay hedgers for
liquidity over days to weeks**. Fails when the classification is wrong (swap dealers booked as commercials) and when positions merely
follow prices.

**Key sources.**
- Kang, Rouwenhorst & Tang, "A tale of two premiums" (JF 2020; 2017 working version `read in full`). 26 commodities, weekly COT,
  1994–2014, gross of costs.
  - Level of hedging pressure: positive long-run cross-sectional premium (t = 2.53) but **no short-term predictability** (weekly
    Fama–MacBeth t = −0.43).
  - Changes: commodities most bought by hedgers (sold by speculators) beat those most sold by 0.21% in the next week (t = 3.04), a
    further 0.30% over days 5–10 (t = 3.62), 0.15% over days 11–20 (not significant); 67 bp over four weeks, about 9% a year.
  - Speculators turn over 9.4% of positions a week against 5.4% for hedgers, and trade as short-term momentum traders.
- Basu & Miffre (JBF 2013) — `abstract only`: long-short hedging-pressure portfolios across commodities are priced and have higher
  Sharpe than long-only benchmarks. Exact Sharpe and sample `unverified`.
- de Roon, Nijman & Veld (JF 2000) — `abstract only`: hedging pressure, own-market and cross-market, significantly explains futures
  returns in financial, agricultural, mineral and currency futures. Market count `unverified`.
- Sceptical: Sanders, Irwin & Merrin, "Smart money?" (JARE 2009) — `abstract only`: in 10 agricultural markets positions do not lead
  returns; traders respond to price changes instead.
- FX: Klitgaard & Weir (FRBNY Economic Policy Review 2004) — official summary `abstract only`: 1993–2003, weekly changes in speculators'
  net positions track 30–45% of same-week moves in major currencies, and **do not predict the following week**. Tornell & Yuan (JFM
  2012) — `unverified (secondary)`: only peaks and troughs of net positions have some predictive use. Brunnermeier et al. (2008,
  `read in full`): speculator FX futures positions follow rate differentials and have a contemporaneous, not predictive, relation with returns.
- Equity-index TFF (asset managers vs leveraged funds): no robust peer-reviewed result found. Chen & Maher (2013), Lai, Lin & Tang
  (2017), Wang (2003) exist with mixed findings — `unverified (secondary)`. TFF history starts 2006.

**Replication and decay.** "A tale of two premiums revisited" (JFM 2023) exists; the copy was not accessible, so its verdict is
unknown here. Hedging-pressure premia are a cross-sectional result over 20–27 commodities; single-market timing is consistently weaker.

**Evidence rating: moderate** for the commodity cross-section (three peer-reviewed studies, but sign depends on level vs change and on
horizon); **weak** for currencies and equity indices (the best FX study finds no lead).

**Fit for our CFDs.**
- We hold 4 commodity symbols (XAUUSD, XAGUSD, XTIUSD, XBRUSD), two of them the same oil. A 26-market quintile sort cannot be rebuilt;
  what remains is time-series timing per market, the weak form.
- Size check for the liquidity premium: about 0.1% a week per leg. One d1 ATR of gold is about 1.4% of price, so the edge is roughly
  0.07 R per week-long trade at a 1-ATR stop, before 0.025 R spread and, on the long side, 5 × 0.014 = 0.07 R of swap. **It does not
  clear on gold; on oil the short side pays 0.022 R a night.** Silver costs 0.094 R at d1.
- Timing: positions are as of Tuesday, published Friday; the 0.21% is measured from the report, so the lag is already in the number.
- A14's COT ±1% perturbation test applies.

**Already carded:** 1031 (crowded-level unwind), 1043 (hedgers' liquidity premium, metals).
**Untried angles.** (a) COT as a **filter**, not a trigger: no primary source tests this, so it is a hypothesis; (b) TFF asset-manager vs
leveraged-fund divergence on index CFDs has no academic backing: expect noise; (c) FX COT: the published record says positions track
price, so a card needs a reason why extremes differ (Tornell & Yuan is the only lead, unverified). Honest summary: the family's
documented edge is about the size of our costs.

## 7a. Dollar carry (the dollar factor)

**Definition.** Go long a basket of foreign currencies against USD when the average foreign short rate exceeds the US rate, short the
basket otherwise. **Mechanism.** US investors demand a premium for being short the dollar in bad US times; the average rate gap tracks
the US business cycle. Unlike cross-sectional carry, **part of the return is spot movement.** Fails when the Fed is at the zero bound
with everyone else (signal near zero) and in dollar-funding squeezes.

**Key sources.**
- Lustig, Roussanov & Verdelhan (JFE 2014; NBER WP 16427 `read in full`). 1983–2010, monthly, net of bid-ask: 5.60% a year on the
  developed basket, Sharpe 0.66 (4.28% and 0.56 on all currencies), skew −0.27. **Exchange-rate component alone: 3.77% a year
  (bootstrap s.e. 1.67%)**, i.e. about two-thirds of the return and significant on its own. The average forward discount and US
  industrial-production growth forecast up to 25% of one-year dollar returns. Uncorrelated with high-minus-low carry.
- Daniel, Hodrick & Lu (2017, `read in full`): independent confirmation that the dollar-exposure part of G10 carry (5.54%, Sharpe 0.68,
  skew near zero, 1976–2013) carries the abnormal return and the dollar-neutral part does not.
- Verdelhan, "The share of systematic variation in bilateral exchange rates" (JF 2018) — `unverified (secondary)`: the dollar factor
  explains a large share of bilateral FX moves.

**Replication and decay.** Two studies with overlapping samples ending 2010–2013; no post-publication test found. The signal is one
slow time series: over 27 years it changes sign perhaps a dozen times, so the effective number of independent bets is small and the
t-statistic of the spot part is about 2.3.

**Evidence rating: moderate.** Peer-reviewed, independently echoed, has a price-path component, but effectively one macro bet with no
verified out-of-sample decade.

**Fit for our CFDs.**
- Inputs: 2-year yields for US, JP, UK, CA, DE, CH, AU (`rates:`, `dgs:`) proxy the short-rate gap; `fred:DTWEXBGS` gives the broad
  dollar. Symbols: EURUSD, GBPUSD, AUDUSD, USDJPY (cheap), NZDUSD, USDCAD, USDCHF (0.12–0.14 R at h1; 0.08–0.15 at d1).
- Monthly or weekly re-entry on 7 USD pairs gives 84–360 trades a year on paper, but they are **one bet repeated**: the t-test on
  trades overstates the evidence; correlation across pairs is high.
- Size: 3.77% a year spot on a basket with about 8% volatility ≈ 0.3% a month ≈ 0.1 R per monthly trade at a d1 1-ATR-type risk unit,
  before 0.05–0.09 R spread and up to 20 × 0.016 R swap on the paying side (EURUSD long). **Marginal after swap**; the positive-swap
  side is zeroed by A20.1, the negative side is not.
- Two-sided by design, which suits the firms.

**Already carded:** none (1032 uses changes in the US 2-year yield, a different signal).
**Untried angles.** The dollar-carry direction as a **bias filter for USD-pair trend or breakout cards** (take only trades aligned with
the sign of the average rate gap) rather than a stand-alone premium harvest; the Fed balance sheet (`fred:WALCL`) has no comparable
published support and should not be mixed in.

## 7b. Interest-rate differential changes and FX

**Definition.** Currencies whose short rates or yield-curve slopes have recently risen relative to others appreciate afterwards.
**Mechanism.** Slow incorporation of monetary-policy paths; the other side is hedgers and benchmarked investors who adjust late. Fails
when rate moves are already the news (priced within the day) or reflect credit stress.

**Key sources.**
- Ang & Chen, "Yield curve predictors of foreign exchange returns" (working paper 2010, never journal-published as far as found) —
  `abstract only`: changes in interest rates and term spreads predict FX excess returns for up to 12 months, with low skew and low
  correlation with carry. Sharpe not verified.
- Chen & Tsang (REStat 2013) — `unverified (secondary)`: Nelson–Siegel yield-curve factors predict exchange rates 1–24 months ahead.
- Bussière et al. (2022, `abstract only`): the sign of the rate-level/spot relation itself flipped after 2008, a warning about stability.

**Evidence rating: weak.** One unpublished working paper and one related published study; no replication or post-sample evidence found.

**Fit for our CFDs.** Cheap majors, 2-year yields available for 7 countries, weekly to monthly holds, 6 cheap pairs. If the effect is
in excess returns, part of it is again the swap leg; only the spot part counts. Trade count is adequate on weekly decisions (6 pairs ×
52). Cost at d1 0.05–0.09 R plus swap.

**Already carded:** 1032 (US 2-year drift, pinned-rate pairs).
**Untried angles.** A cross-sectional version: rank the 7 currencies by the 1–3-month change in their 2-year yield, trade the extremes
through the cheap pairs, weekly. This is the Ang–Chen design; state on the card that the evidence is a single working paper.

## 7c. Real yields and gold

**Definition.** Gold falls when long-term real yields rise and rises when they fall. **Mechanism.** Gold pays no income, so the real
yield is its opportunity cost; also a shared response to growth pessimism. The other side: none in particular; it is a pricing relation,
not a premium. Fails when official-sector or safe-haven demand dominates.

**Key sources.**
- Erb & Harvey, "The golden dilemma", NBER WP 18706 (FAJ 2013) — `read in full` (relevant section). Correlation of the real gold price
  with the 10-year TIPS yield, 1997–2012 levels: −0.82; with UK data from the 1980s: −0.31. The authors warn that both series trend
  (each correlates about ±0.9 with a time trend) and that the fit is fragile.
- Barsky, Epstein, Lafont-Mueller & Yoo, "What drives gold prices?", Chicago Fed Letter 464 (2021) — `read in full`. Annual 1971–2019:
  a 1-point rise in the real rate → −13.1% real gold price. Daily 2003–2021: coefficient on the same-day TIPS yield change −0.011,
  R² = 0.012. The negative link "does not show up … before 2001".

**Replication and decay.** Both are contemporaneous. Neither tests whether yield changes *lead* gold. Whether the relation held after
2021 was not verified from a primary source.

**Evidence rating: weak** as a trading signal (strong same-period association in one regime, no documented lead, absent before 2001).

**Fit for our CFDs.** XAUUSD is cheap (d1 0.025 R); `fred:DFII10` and `T10YIE` are in the inputs. A daily R² of 1.2% on *same-day*
changes leaves nothing for a next-day trade unless there is under-reaction, which nobody has shown.

**Already carded:** 3018 (weekly change in DFII10 and DTWEXBGS → gold, Tuesday → Friday).
**Untried angles.** Divergence (gold up while real yields up) as a statement about other demand, not a fade signal: no published basis
either way. Not a priority.

## 8a. (missed) Safe-haven behaviour and the post-stress rebound

**Definition.** In risk-off episodes JPY and CHF appreciate, high-rate currencies and equities fall; afterwards risky currencies earn
elevated returns. **Mechanism.** Carry and leveraged positions are cut when funding tightens; those who provide liquidity after the cut
are paid. Fails when the stress is the start of a regime change (2008 took months).

**Key sources.**
- Ranaldo & Söderlind, "Safe haven currencies" (Review of Finance 2010) — `abstract only`: 1993–2008, high-frequency data; CHF and JPY
  appreciate against USD when US equities fall and bond prices and FX volatility rise, over horizons from hours to days, non-linearly.
- Brunnermeier, Nagel & Pedersen (2008, `read in full`): high VIX and TED levels predict higher future returns to high-rate currencies
  and lower returns to funding currencies; carry losses lower subsequent crash risk.
- Menkhoff et al. (2012, `read in full`): the volatility exposure is the priced risk.

**Evidence rating: moderate** for the same-time behaviour; **weak** for a tradable lead (one study's predictive regressions, weekly–quarterly).

**Fit for our CFDs.** USDJPY, EURJPY, GBPJPY are cheap (0.08–0.10 R at h1); AUDJPY 0.178; CHF pairs 0.135–0.30. VIX, VIX9D, VIX3M
available. The rebound trade is long JPY crosses after a VIX spike: the long side earns positive swap, which is zeroed, so only the spot
rebound counts, which is what the BNP result is about. Events are few: perhaps 5–15 VIX spikes a year, 4 pairs, all one bet.

**Already carded:** 1039 (safe-haven bid fade), 3017 (index version of the VIX-inversion rebound).
**Untried angles.** A multi-day (not intraday) JPY-cross rebound after a VIX term-structure normalisation, held 1–4 weeks, as the FX
twin of 3017; the card must say how it differs from 1039.

## 8b. (missed) Skewness premium

**Definition.** Assets with lottery-like (positively skewed) recent returns are overpriced and earn less; negatively skewed ones earn
more. **Mechanism.** Preference for lotteries; the other side sells them. **Sources.** Fernandez-Perez, Frijns, Fuertes & Miffre,
"The skewness of commodity futures returns" (JBF 2018) — `unverified (secondary)`: long low-skew, short high-skew commodity futures
earns a significant premium, cross-section of about 27 commodities. Brunnermeier et al. (2008): FX skew is predicted by the rate
differential, i.e. it is the carry crash risk again. Amaya et al. (JFE 2015), equities — `unverified (secondary)`.
**Evidence rating: weak** for our markets (documented in broad cross-sections we do not have).
**Fit.** 4 commodity symbols and 8 currencies are too few for a skew sort; in FX it reduces to carry. **Already carded:** 1030
(realised-skew reversal, USD). **Untried angles:** none recommended.

## 8c. (missed) Term structure and basis (commodity roll yield, index dividend carry)

**Definition.** Backwardated commodities out-earn contangoed ones; index futures trade at a basis reflecting dividends minus financing.
**Sources.** Koijen et al. (2018, `read in full`): commodity carry Sharpe 0.60, equity-index carry 0.88, 1972/1988–2012, gross.
Gorton, Hayashi & Rouwenhorst (RoF 2013) and Szymanowska et al. (JF 2014) — `unverified (secondary)`. Baltussen et al. (2021):
commodity carry Sharpe 0.49 replication, 0.18 pre-sample; equity carry 1.02 and 0.54.
**Evidence rating: strong** in futures. **For our CFDs: none.** Spot-style CFDs pass the curve through swap or roll adjustments (the
cost table shows XBRUSD short at −0.522 R a night), which A20.1 excludes on the positive side; the engine has no futures curve, no
dividend series. Not expressible. **Already carded:** none. **Untried angles:** none; record as closed for data reasons.

## 8d. (missed) FX volatility risk premium

**Definition.** Currencies whose implied volatility is cheap relative to realised subsequently appreciate against those where it is
expensive. **Source.** Della Corte, Ramadorai & Sarno (JFE 2016) — `unverified (secondary)`; the return is reported to come mostly from
**spot** moves, which would suit us. **Evidence rating: moderate** (one strong study). **Fit: none today**: no FX implied volatilities
in the inputs (only equity, oil and gold indices). If the input list is ever reopened (source expansion is closed until the week-6
review), this is the one currency premium in this group whose published return is price path rather than swap. **Carded:** none.

## 8e. (missed) Betting against beta / low-risk across indices

**Definition.** Lever up low-beta indices, short high-beta ones. **Sources.** Frazzini & Pedersen (JFE 2014) — `unverified
(secondary)`; Baltussen et al. (2021, `read in full`): country-index BAB Sharpe 0.34 in the replication sample and 0.42 pre-sample
(t = 5.6); FX BAB 0.13 and 0.09 (nothing). **Evidence rating: moderate** for equity indices. **Fit: poor.** Needs a beta-neutral
levered pair book across 8 indices with monthly rebalancing; the engine works per symbol in R with stops, and the hedge-conflict
helper for multi-index cards is not built. Long legs pay index swap (−0.019 to −0.028 R a night at d1). **Carded:** none.
**Untried angles:** only if the pairs helper gets built for concept 11 of CONCEPTS.md anyway.

## 8f. (missed) Commodity currencies lead commodity prices

**Definition.** AUD, CAD, NZD (and others) exchange rates forecast world commodity prices; the reverse link is weaker.
**Source.** Chen, Rogoff & Rossi, "Can exchange rates forecast commodity prices?" (QJE 2010; NBER WP 13901) — `unverified
(secondary)`, quarterly data, in- and out-of-sample. Ornelas & Mauad (BIS WP 619, `abstract only`) find the commodity-currency VRP
predicts commodity returns only post-2008. **Evidence rating: weak–moderate.** **Fit: poor** as published (quarterly horizon, a
commodity index we do not trade). The daily oil → CAD direction (Ferraro, Rogoff & Rossi 2015, open in FAMILIES) is mostly
same-day. **Carded:** none.

## 8g. (missed, cross-group pointer) Return seasonality across assets

Baltussen et al. (2021, `read in full`) report that same-calendar-month return seasonality (Keloharju, Linnainmaa & Nyberg 2016) has a
**pre-sample** Sharpe of 0.62 in equity indices, 0.54 in commodities, 0.35 in FX and 1.15 for the multi-asset combination since 1800,
against 0.32 / 0.30 / 0.01 in the replication sample. It is a cross-sectional long-short across many markets with monthly holds, so it
belongs to the calendar group; flagged here because it is the strongest out-of-sample number in the paper and no card title matches it.
Monthly holds mean swap of 0.3–0.6 R on paying legs.

---

## What this means for the rotation in CONCEPTS.md (literature view only)
- Concept 4 there ("Volatility") lists "two-sided volatility-managed exposure" and "GVZ / OVX as the gold and oil equivalents of the
  VIX signals" as leads. The literature supports neither strongly: scaling works on equity indices only, and OVX / GVZ have no
  replicated directional result.
- Concept 5 there ("2-year rate-differential trend … priced on the price path") rests on one unpublished working paper plus the
  dollar-carry study. The dollar-carry version is the better-documented half.
- Concept 6 there (positioning): the documented effect is cross-sectional over 26 commodities and about 0.1% a week per leg, the size
  of our costs on gold.
- Every premium in this group is slow. The binding cost is swap on multi-week holds, and the binding statistical problem is that many
  trades across correlated symbols are one bet.

## Sources
Read in full (free copy; sections as described at the top):
1. Koijen, Moskowitz, Pedersen & Vrugt (2013/2018), Carry. NBER WP 19325. https://www.nber.org/papers/w19325
2. Lustig, Roussanov & Verdelhan (2010/2014), Countercyclical currency risk premia. NBER WP 16427. https://www.nber.org/papers/w16427
3. Daniel, Hodrick & Lu (2014/2017), The carry trade: risks and drawdowns. NBER WP 20433. https://www.nber.org/papers/w20433
4. Brunnermeier, Nagel & Pedersen (2008), Carry trades and currency crashes. NBER WP 14473. https://www.nber.org/papers/w14473
5. Menkhoff, Sarno, Schmeling & Schrimpf (2009/2012), Carry trades and global FX volatility. MPRA 14728. https://mpra.ub.uni-muenchen.de/14728/
6. Menkhoff, Sarno, Schmeling & Schrimpf (2017), Currency value. RFS; Cambridge repository. https://doi.org/10.17863/cam.47467
7. Baltussen, Swinkels & van Vliet (2021), Global factor premiums. JFE. https://doi.org/10.1016/j.jfineco.2021.06.030 (Erasmus repository copy)
8. Bollerslev, Tauchen & Zhou (2007/2009), Expected stock returns and variance risk premia. FEDS 2007-11. https://www.federalreserve.gov/pubs/feds/2007/200711/200711pap.pdf
9. Moreira & Muir (2016/2017), Volatility-managed portfolios. NBER WP 22208. https://www.nber.org/papers/w22208
10. Cederburg, O'Doherty, Wang & Yan (2020), On the performance of volatility-managed portfolios. JFE 138. https://www.lehigh.edu/~xuy219/research/COWY.pdf
11. Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert (2018), The impact of volatility targeting. JPM. https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf
12. Kang, Rouwenhorst & Tang (2017/2020), A tale of two premiums. JF 75; conference copy. https://doi.org/10.1111/jofi.12845
13. Erb & Harvey (2013), The golden dilemma. NBER WP 18706. https://www.nber.org/papers/w18706
14. Barsky, Epstein, Lafont-Mueller & Yoo (2021), What drives gold prices? Chicago Fed Letter 464. https://www.chicagofed.org/publications/chicago-fed-letter/2021/464

Abstract or official summary only:
15. Bussière, Chinn, Ferrara & Heipertz (2018/2022), The new Fama puzzle. NBER WP 24342. https://www.nber.org/papers/w24342
16. Bollerslev, Marrone, Xu & Zhou (2011/2014), Stock return predictability and variance risk premia. FEDS 2011-52. https://doi.org/10.17016/feds.2011.52
17. Johnson (2011 working version; JFQA 2017), Risk premia and the VIX term structure. https://doi.org/10.1017/s0022109017000825
18. Ornelas & Mauad (2017), Volatility risk premia and future commodity returns. BIS WP 619. https://www.bis.org/publ/work619.htm
19. Klitgaard & Weir (2004), Exchange rate changes and net positions of speculators in the futures market. FRBNY EPR 10(1). https://www.newyorkfed.org/research/epr/04v10n1/0405klit/0405klit.html
20. Basu & Miffre (2013), Capturing the risk premium of commodity futures. JBF 37. https://doi.org/10.1016/j.jbankfin.2013.02.031
21. de Roon, Nijman & Veld (2000), Hedging pressure effects in futures markets. JF 55.
22. Sanders, Irwin & Merrin (2009), Smart money? JARE 34(2). https://ideas.repec.org/a/ags/jlaare/54547.html
23. Ranaldo & Söderlind (2010), Safe haven currencies. Review of Finance 14. https://doi.org/10.1093/rof/rfq007
24. Ang & Chen (2010), Yield curve predictors of foreign exchange returns. Working paper.

Unverified (secondary; check before quoting): Liu, Tang & Zhou (JPM 2019); Barroso & Detzel (JFE 2021); Park (FEDS 2013-54); Tornell
& Yuan (JFM 2012); Chen & Maher (2013); Lai, Lin & Tang (2017); Wang (2003); Baillie & Cho (2014); Fan et al. (2022); Asness,
Moskowitz & Pedersen (JF 2013); Verdelhan (JF 2018); Chen & Tsang (REStat 2013); Nagel (RFS 2012); Fernandez-Perez et al. (JBF 2018);
Amaya et al. (JFE 2015); Della Corte, Ramadorai & Sarno (JFE 2016); Frazzini & Pedersen (JFE 2014); Chen, Rogoff & Rossi (QJE 2010);
Gorton, Hayashi & Rouwenhorst (RoF 2013); Szymanowska et al. (JF 2014); "A tale of two premiums revisited" (JFM 2023); the OVX
studies; Engle (1982), Bollerslev (1986), Andersen et al. (2003), Corsi (2009).

Search tooling: 15 OpenAlex title queries (the cap), no key, no account. No SSRN page opened.
