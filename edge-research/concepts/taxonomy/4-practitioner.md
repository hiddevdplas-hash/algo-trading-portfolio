# Group 4: practitioner structure concepts — evidence-rated (literature only, written 2026-11-20)

No ledger, run, digest or market data was opened. Ratings come from the literature only. Costs are quoted from
`data-checks/cost-in-R.md` (median, 1-ATR stop, FTMO venue). Card ids come from `lanes/FAMILIES.md` and card titles only.

**Source labels.** `read in full` = whole text read this session. `read in part` = abstract, results and conclusion read from the
full text this session. `abstract only` = abstract or publisher summary read this session. `unverified (secondary)` = from a
secondary summary or from memory of the paper; not re-read this session, check before a dossier leans on it.

**Locked period.** Four sources show or probably contain 2025+ data; none of their results is recorded here (see each entry).

## Summary table

| # | concept | rating | fit for our CFDs | already carded |
|---|---|---|---|---|
| 1 | Auction market theory / market profile | **none** (no rigorous test exists) | rule-definable; only multi-day angles left | 1024, 1026, 1036, 1038, 3003, 3005, 3013 |
| 2 | Wyckoff | **none** for the method; **weak** for range-break pieces | springs and ranges codable; volume part parked | none dedicated (related 1010, 3011, 3014) |
| 3a | Support / resistance, round numbers, stop clustering (Osler) | **moderate** (existence), **weak** (tradable after costs) | real but minutes-to-hours; too small intraday | 1010, 3011, 3014, 1004 |
| 3b | ICT / smart money concepts (order blocks, FVG, sweeps) | **none** | codable, but no tested edge | 3014, 1004 (sweep designs) |
| 4a | Bands / z-score mean reversion (Bollinger, Keltner) | **weak** (documented decay) | codable; daily index version already crowded | 2008, 2011, 2013, 1027 (A17 closes anchored fades) |
| 4b | Pairs / cointegration (index, metal, FX pairs) | **moderate** in stocks; **weak** for our pairs | needs hedge helper; dear second legs | 1017, 1028 (intraday fades) |
| 5 | Elliott, Fibonacci, Gann, harmonics | **none** (Fibonacci tested and rejected) | do not card | none |
| 6 | Oscillator / indicator families (RSI, MACD, stochastic, ADX) | **weak** after snooping correction and post-2000 | codable; no reason to expect an edge alone | 2008 (RSI-2), 3007 (CCI, held) |
| 7a | Opening-range / initial-balance breakout | **weak to moderate** (cost- and volatility-dependent) | intraday; hold floor bites | 0002, 2015, 3001, 3003, 3013, 1009 |
| 7b | Volatility targeting (sizing concept) | **moderate** as a risk tool, not as an edge | sizing and filter, not an entry | 1002 (related) |
| 7c | Candlesticks | **none** (tested, negative after costs) | do not card | 1027 (key reversal) |
| 7d | Classical chart patterns (head-and-shoulders, rectangles) | **weak** | codable with a fixed algorithm | 1042 |
| 7e | Nearness to 52-week / all-time highs (anchoring) | **weak to moderate** (index-level, one main study) | d1, multi-day, cheap indices | 3000 (possibly related) |
| 7f | Range contraction → expansion (NR7, squeeze) | **weak** (direction untested; volatility clustering itself is strong) | timing filter, not a direction | 1025 |
| 7g | Stop-loss / trailing-stop rules as a concept | **weak to moderate** | exit design input | none |
| 7h | Pivot points, naked POC, "confluence" | **none** | codable; untested folklore | none |

---

## 1. Auction market theory and market profile (Steidlmayer, Dalton)

**Definition.** A session's trading is laid out as a price × time (TPO) or price × volume histogram. The point of control (POC) is
the busiest price, the value area the central 70%, the initial balance the first hour's range. Day types, open types and value
migration describe whether the market is rotating (balance) or repricing (imbalance).

**Mechanism claimed.** Short-term ("responsive") traders fade moves away from accepted value; longer-term ("initiative") traders
move price to a new value area when information changes. The other side of a value-area fade is a trader who is right on a trend
day; the other side of a breakout trade is the responsive trader who is right on a balance day. It should fail whenever the day
type is mis-classified, which is the whole difficulty: day type is known only after the fact.

**Key sources.**
- Steidlmayer & Koy (1986), *Markets and Market Logic*; Dalton, Jones & Dalton (1990), *Mind over Markets*; Dalton (2007),
  *Markets in Profile*. Books. Descriptive, no samples, no costs. `unverified (secondary)`: summaries only.
- **No peer-reviewed test found.** Two web searches and one OpenAlex query (market profile / value area / point of control /
  volume profile, with "empirical", "backtest", "journal", "arXiv") returned only vendor pages, forum threads and TradingView
  scripts. Park & Irwin's review of 92 technical-analysis studies (2004, `read in part`) contains no market-profile study.
- Wikipedia's "Market profile" page says research found TPO counts locate the POC reliably against cleared volume
  (`unverified (secondary)`; no bibliographic detail given). That is a measurement result, not a predictive one, and it agrees
  with this project's own A13 check (TPO vs tick-count profiles).
- Forum backtests of the "80% rule" (NexusFi threads): completion rates of about 62% quoted by individual users, no stated
  sample, costs or baseline. `unverified (secondary)`. Not evidence: a re-entry into a range that contains 70% of the prior
  day's activity has a high base rate of crossing it by construction.
- Tradeify (prop firm) "Market Profile" page: tests of initial-balance breaks, POC revisits, value-area overlap and the 80% rule
  against base rates on ES and NQ. **locked period seen: tradeify.co/education/market-profile** (sample 2024-04 → 2026-09).
- "Harvesting the Value Area: Auction Geometry as a Durable Intraday Edge in Nasdaq-100 Futures" (2026 working paper,
  doi 10.2139/ssrn.7546200). Not opened (SSRN is barred); sample period unknown and probably includes 2025+. **Treat as locked
  period seen**; nothing recorded.

**Replication and decay.** Nothing to replicate. The only careful public material compares each rule to its base rate, and the
base-rate problem is the standing objection to every market-profile statistic ("price returned to the POC" is likely for any
central price).

**Evidence rating: none.** After 40 years the framework has no peer-reviewed or rigorously costed test; what exists is
descriptive books and vendor or forum statistics without baselines.

**Fit for our CFDs.**
- Rule-definable on closed bars with the TPO tools already used: POC, VAH / VAL, initial balance and its extensions, single
  prints, open location versus prior value, value-area overlap (migration), composite profiles of N whole sessions. Volume
  profiles only over whole sessions (A13), each with its TPO twin.
- Not rule-definable without discretion: day type before the close, "acceptance" (needs a fixed definition, e.g. two closed
  m30 bars), "poor" highs, the trader's read of who is in control.
- Costs: intraday profile trades on m15 cost 0.10–0.18 R on the cheap indices and 0.15–0.20 R on the FX majors (1-ATR stop),
  against an unproven gross effect. Multi-day designs on h4 / d1 cost 0.01–0.05 R on the cheap symbols.

**Already carded:** 1024, 1026, 1036, 1038, 3003, 3005, 3013 (all next-session or intraday).

**Untried angles (leads, with no supporting evidence beyond the general trend and reversal literature).**
- Multi-day balance → imbalance: a composite value area of N sessions broken and held outside for ≥ 2 sessions, traded on
  h4 / d1. This is a trading-range break under another name; its evidence is the range-break literature (section 2 and 6), not
  profile literature.
- Weekly value migration as a slow direction filter for another card, rather than as an entry.
- "Naked" (unrevisited) POCs as multi-day targets: see 7h. A card must state the base rate it expects to beat (any prior
  central price is revisited often).
- Honest expectation: with no outside evidence, every profile card is a fresh hypothesis and a seen family (7 cards).

---

## 2. Wyckoff method

**Definition.** Markets alternate between trading ranges (accumulation, distribution) and trends. A false break of a range edge
that is reclaimed (a "spring" below, an "upthrust" above) marks the end of the range; the width of the range on a
point-and-figure chart (the "cause") projects the size of the following move (the "effect"); volume confirms each phase.

**Mechanism claimed.** A large operator absorbs supply inside the range and runs the stops beyond its edge to fill the last
size. The other side is the breakout trader and the stopped-out holder. It should fail when the break is information-driven
(a real repricing), which looks identical in real time.

**Key sources.**
- Wyckoff's courses (1930s); Pruden (2007), *The Three Skills of Top Trading*; Wiley chapters (2012, doi
  10.1002/9781119196822.ch4 and .ch6). Descriptive. `unverified (secondary)`.
- Pruden & Belletante (2004), "Wyckoff Laws: A Market Test (Part A)", IFTA Journal, pp. 34–36: a single forward prediction for
  the US stock market from a point-and-figure count. One case, no sample, no costs. `unverified (secondary)`; Part B (the
  outcome) was not found. Pruden (2017), IFTA Journal, a 2015–16 chart study: again one case.
- A paper "Wyckoff Theory in the Mind of the Market" in JISEM (not a finance journal) is cited on a secondary site that now
  returns 404. `unverified (secondary)`; not located.
- OpenAlex ("Wyckoff method trading"): no empirical paper; only book chapters and 2026 video summaries.
- Nearest tested relative, the **trading-range break**: Brock, Lakonishok & LeBaron (1992), J. Finance 47(5), DJIA 1897–1986:
  buying new 50/150/200-day highs and selling new lows gave buy-minus-sell differences of roughly 0.09% a day over 10-day
  holds, before costs (`unverified (secondary)`: figures from memory). Sullivan, Timmermann & White (1999) and Bajgrowicz &
  Scaillet (2012) then showed the edge is gone out of sample and after costs (section 6). This tests the *break*, i.e. the
  opposite side of a spring.
- Stop clustering beyond obvious levels (Osler, section 3) supports the plumbing behind a spring (stops sit just beyond the
  edge and their execution extends the move) but not the claimed reversal afterwards.

**Replication and decay.** None. The method's definitions (range start, "climax", "test") leave many free choices; every
published "test" is a chart reading after the fact.

**Evidence rating: none** for the method as taught (no test with a stated sample and costs); **weak** for its rule-definable
pieces, which borrow from the range-break and stop-clustering literature.

**Fit for our CFDs.**
- Testable without bar-level volume: range detection (N bars, width ≤ k ATR, ≥ 2 touches of each edge), spring / upthrust
  (close beyond the edge, close back inside within n bars), sign of strength (close beyond the far edge), back-up to the edge,
  cause-sized target (range width × a fixed multiple, a point-and-figure count reduced to arithmetic), and the range's
  whole-session composite profile (A13, with TPO twin).
- Not testable (A13.4): selling / buying climax, effort versus result, no-demand bars, volume dry-up on the test.
- d1 / h4 on the 11 cheap symbols; multi-week ranges give few events per symbol (order of 5–15 a year across timeframes), so
  ≥ 150 trades needs all cheap symbols pooled. Cost at d1 0.01–0.09 R, at h4 0.02–0.05 R: not the binding constraint.
  The binding constraint is that nothing says the gross effect exists.

**Already carded:** none dedicated. Related sweep cards: 1010, 3011, 3014; 1004 (failed sweep of the Asian range).

**Untried angles (leads).**
- Springs / upthrusts of multi-week d1 ranges, held days, against the mirror card (trade the break): one card with direction
  fixed in advance by the stated mechanism, not both.
- Cause-sized versus fixed-R target as a declared grid parameter of one card.
- A design that needs the failed break to occur *without* a context-symbol confirmation (sibling index did not break): borrows
  the Dow non-confirmation idea and is at least a distinct mechanism from 3014.

---

## 3a. Support and resistance, swing levels, round numbers and stop clustering

**Definition.** Prices are said to stall at prior highs / lows and round numbers (reversal) and to accelerate once such a level
gives way (breakout).

**Mechanism (documented, not just claimed).** Customers place take-profit orders *at* round numbers and stop-loss orders *just
beyond* them. Take-profits lean against the move (reversal at the level); stops add to it (acceleration after the cross).
The other side is the dealer and the liquidity provider. It should weaken as execution gets algorithmic (orders are sliced and
levels randomised) and it is a minutes-to-hours effect.

**Key sources.**
- Osler (2000), "Support for Resistance: Technical Analysis and Intraday Exchange Rates", FRBNY Economic Policy Review 6(2).
  `read in part` (methods, results, conclusion). Levels published daily by 6 firms, Jan 1996 – Mar 1998, USD/DEM, USD/JPY,
  GBP/USD, about 64,000 levels, one-minute quotes, bootstrap against 10,000 sets of arbitrary levels. Rates "bounced" (were
  back on the near side 15 minutes after a hit) more often at published levels than at arbitrary ones: +4.2 percentage points
  (mark), +5.6 (yen), +4.0 (pound), on a base of roughly one half. Predictive power lasted at least 5 business days (1.7 points lower
  than on publication day). Significant in the low-volatility first half of the sample; in the second half, with normal volatility, no longer significant in half the cases. Levels on which firms agreed were not better. **No
  trading rule, no costs**: the paper says profitability is left for future research.
  https://www.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.pdf
- Osler (2001 working paper; published 2003, J. Finance 58(5)), "Currency Orders and Exchange-Rate Dynamics".
  `read in part`. 9,667 stop-loss and take-profit orders at a large dealing bank, Aug 1999 – Apr 2000, USD/JPY, EUR/USD,
  GBP/USD. 9.3% of take-profit orders executed exactly at "00" versus 4.4% of stop-loss orders; stops cluster just beyond
  round numbers. Two predictions confirmed on minute data: trends reverse at round numbers more often than at arbitrary
  levels, and the move in the 15 minutes after *crossing* a round number is larger than after crossing an arbitrary level.
  https://www.econstor.eu/bitstream/10419/60582/1/331762730.pdf
- Osler (2002 staff report 150; published 2005, J. Int. Money and Finance 24(2)), "Stop-Loss Orders and Price Cascades in
  Currency Markets". `read in part` (abstract, data, test design). 9,655 orders, over $55 bn. Trends are unusually rapid at
  levels where stops cluster; the response to stops is larger and longer than to take-profits; "statistically significant for
  hours, although not for days". https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf
- Kavajecz & Odders-White (2004), Rev. Financial Studies 17(4), "Technical Analysis and Liquidity Provision": on NYSE stocks,
  support and resistance levels coincide with peaks of depth in the limit order book; the rules locate depth already there.
  `abstract only`.
- Round numbers elsewhere: Donaldson & Kim (1993, DJIA 100-point barriers), Aggarwal & Lucey (2007, gold). `unverified
  (secondary)`: from memory; existence of barriers, no costed strategy.
- Brock, Lakonishok & LeBaron (1992): the trading-range-break rule (section 6) is the classic test of the breakout half.

**Replication and decay.** The existence of clustering and of a small bounce / acceleration effect is replicated across
Osler's three papers and order-book work, but every sample is 1996–2000 FX or older equities. No test after 2010 was found.
Nothing shows a profit after spreads.

**Evidence rating: moderate** that the effect exists (several peer-reviewed studies, one author's data dominating, 1990s
samples); **weak** that it is tradable (never costed; horizon minutes to hours).

**Fit for our CFDs.**
- Fully rule-definable: round numbers (00 / 50 in the quote convention), prior-day / prior-week high and low, N-bar swing
  extremes on closed bars, equal highs / lows within a tolerance in ATR.
- Size check. A 4–6 point lift in a 15-minute bounce rate of about one half is worth a few hundredths of an R before costs; a 15-minute trade
  costs 0.15–0.20 R on the FX majors at m15 (1-ATR stop) and 0.07–0.10 R at h1. **The documented effect cannot clear our costs
  at its documented horizon.** A card needs a reason the effect scales to a multi-hour or multi-day hold, and Osler says it
  does not last days.

**Already carded:** 1010 (round-level stop cascade, FX), 3011 (distant daily shelf rejection), 3014 (equal-level stop pool),
1004 (London failed sweep of the Asian range).

**Untried angles (leads).**
- Use levels for *execution* rather than signal: place another card's limit entries or targets just inside round numbers /
  prior extremes (take-profit clustering side). This is a design input, not a card.
- Multi-week extremes on d1 with the "acceleration after the cross" direction (the documented one), i.e. a breakout card with
  the stop-cluster level as trigger; overlaps trend cards, so it must name its difference.

## 3b. Smart money concepts / ICT (order blocks, fair-value gaps, liquidity grabs, breaker blocks)

**Definition.** A retail vocabulary (Huddleston's "Inner Circle Trader", from about 2010 on): an *order block* is the last
opposite candle before an impulsive move; a *fair-value gap* (FVG) is a three-bar pattern where bar 1 and bar 3 do not overlap;
a *liquidity grab* is a spike through equal highs / lows that reverses; a *breaker* is a failed order block.

**Mechanism claimed.** Institutions engineer stop runs to fill size, then reverse; they leave unfilled orders at order blocks
and "inefficiencies" at gaps that price returns to. There is no documented counterparty logic for order blocks or FVGs. For
sweeps, the documented part is Osler's: stops beyond levels are real and their execution *extends* the move for minutes to
hours. The claimed *reversal* after the sweep is not in that evidence.

**Key sources.**
- No peer-reviewed test with a pre-2025 sample was found (OpenAlex and web search).
- "Smart Money or Costly Folklore? A Systematic Evaluation of ICT/Smart-Money-Concepts Trading Rules in G10 FX" (2026 working
  paper, doi 10.2139/ssrn.7430998). Not opened (SSRN barred); sample unknown, probably includes 2025+. **Treat as locked period
  seen**; nothing recorded. It is the one systematic academic evaluation and belongs in a dossier once a free copy with a
  stated pre-2025 sample exists.
- Mannanov (2025), master's thesis, Ural Federal University, "Using the smart money concept when forming a trading strategy".
  Not read; sample may include 2025.
- TradingView script "Fair Value Gap (FVG) Statistics with Placebo Control": compares FVG zones with size-matched placebo
  zones. Self-published, sample dates unknown. `unverified (secondary)`; **possible locked period**, nothing recorded. Its
  method (placebo zones, no look-ahead in zone counting) is the right template for a card's baseline.
- Broker blogs with "1,000-trade" SMC backtests: no rules, data source or significance. Marketing; not evidence.

**Replication and decay.** None. Statistics quoted in education material ("FVGs fill x% of the time") lack a baseline: any
recent price zone near the market is revisited often.

**Evidence rating: none.** No credible tested evidence; the family rests on education and marketing material, and its one
plausible component (stop clusters) is evidence for a different, shorter-lived effect.

**Fit for our CFDs.** All four objects can be coded on closed bars (FVG: `low[i] > high[i-2]`; order block: last down-close bar
before a k-ATR up-move; sweep: high above the N-bar high with a close back below). Typical use is m5–m15, where costs are
0.15–0.45 R at a 1-ATR stop; on h4 / d1 they cost 0.01–0.09 R on the cheap symbols. Nothing indicates a gross effect.

**Already carded:** 3014, 1004 (sweep designs); 1010, 3011 nearby.

**Untried angles (leads).** If carded at all: one h4 / d1 FVG or order-block card with a **placebo-zone baseline stated on the
card** (the zone must beat a size-matched zone at a random recent bar). Low priority; expect nothing.

---

## 4a. Mean reversion to averages and bands (Bollinger, Keltner, z-score of distance to a moving average)

**Definition.** Fade price when it is k standard deviations (or k ATR) from an n-bar mean; exit at the mean.

**Mechanism claimed.** Short-term liquidity provision: the fader is paid for absorbing a temporary order imbalance. The other
side is the forced or impatient trader. It fails in trends (information-driven moves) and when many faders crowd the same
signal; at index level it has a long-only tilt (buying dips in a rising market).

**Key sources.**
- Fang, Jacobsen & Qin (2014 working paper; 2017, J. Portfolio Management), "Popularity versus Profitability: Evidence from
  Bollinger Bands". 14 international stock indices. Outperformance over the full sample; about half as large 1983–2001 (after
  the bands were introduced), none in the US; "largely lost" since 2002 (after Bollinger's book). `unverified (secondary)`:
  university summary and third-party digests; working paper is on SSRN, not opened.
- Lento, Gradojevic & Wright (2007), Applied Financial Economics Letters 3(4): after transaction costs Bollinger Bands
  "consistently unable" to beat buy-and-hold on the indices tested; a contrarian reading did better. `abstract only`.
- Coakley, Marzano & Nankervis (2016), Int. Rev. Financial Analysis 45, "How profitable are FX technical trading rules?":
  22 USD currencies, 1996-10 → 2015-06, 113,148 rules, Step-SPA correction. The number of rules surviving the correction falls
  sharply; the abstract-level summary says Bollinger and RSI rules stayed robust in the recent sub-sample, with best rules up
  to 30% a year. `unverified (secondary)`: full text blocked; the daily-FX result and its cost assumptions need a full read
  before use. Zarrabi, Snaith & Coakley (2017, same journal, "FX technical trading rules can be profitable sometimes!") is the
  companion: profitability is episodic. `unverified (secondary)`.
- Serban (2010), J. Banking & Finance 34(11): combined mean-reversion and momentum strategy on deviations from uncovered
  interest parity, 5 countries, monthly; beats carry and moving-average rules in the paper. A third-party replication got the
  coefficients but weaker returns. `abstract only`. This is slow (months), not band-fading.
- Index-level short-horizon reversal (RSI-2, IBS, close-location) is practitioner evidence (Connors & Alvarez and followers)
  and is already carded here (2008, 2011, 2013).

**Replication and decay.** The clearest result is decay with popularity (Fang et al.). The FX result (Coakley et al.) is one
study with a favourable sub-sample. Data-snooping risk is high: band width, window and exit are free parameters.

**Evidence rating: weak.** Peer-reviewed tests exist, but the best one documents the edge disappearing in major indices, and
the FX support is a single study not read in full.

**Fit for our CFDs.** Trivially rule-definable (closed-bar mean, standard deviation, ATR). d1 / h4, cheap symbols: cost
0.01–0.09 R at d1, 0.02–0.05 R at h4. A daily index dip-buy is long-only in effect (firm risk) and pays swap of 0.02–0.03 R a
night long on the US indices (2024). FX majors are two-sided and cost 0.05–0.09 R at d1. **A17.5 closes fades to anchored
averages; only rolling-mean bands shorter than the closed window are open.**

**Already carded:** 2008, 2011, 2013, 1027 (index short-term reversal); 3004, 3012 (FX fades, by title); 30 fade cards in all.

**Untried angles (leads).**
- Daily Bollinger / RSI contrarian on the six cheap FX majors, two-sided, as the Coakley et al. family defines it: only after
  the paper is read in full, with the paper's own parameters (source overlap = yes).
- Band-fade conditional on a *regime* stated in advance (low realised-volatility percentile), as one card, not a filter added
  after a result.

## 4b. Pairs and cointegration trading

**Definition.** Trade the spread between two related instruments when it is k standard deviations from its mean; close at
convergence. Selection by distance (Gatev et al.) or by a cointegration test with a hedge ratio.

**Mechanism claimed.** Relative-value arbitrage: the trader supplies liquidity to whoever pushes one leg. It persists where
arbitrage capital is limited and fails when the long-run relation breaks (structural change), which cointegration tests detect
late.

**Key sources.**
- Gatev, Goetzmann & Rouwenhorst (2006), Rev. Financial Studies 19(3): US stocks 1962–2002, about 11% a year excess for the
  top pairs before full costs. `unverified (secondary)`: from memory.
- Do & Faff (2010), Financial Analysts Journal 66(4), "Does Simple Pairs Trading Still Work?": US stocks 1962-07 → 2009-06;
  top-20 portfolio excess return 0.86% a month (1962–1988) → 0.37% (1989–2002) → 0.24% (2003–2009); stronger in crises.
  `abstract only`. Do & Faff (2012), J. Financial Research: after commissions, impact and short fees, profitable only "at much
  more modest levels". `abstract only`.
- Clegg & Krauss (2018), Quantitative Finance, "Pairs trading with partial cointegration": S&P 500, 1990–2015, over 12% a
  year after costs in the paper. `abstract only`.
- Gold / silver: Escribano & Granger (1998), monthly 1971–1990: cointegration only in some periods (the 1980 bubble),
  weaker out of sample. Baur & Tran (2014), Empirical Economics 47(4), 1970–2011: cointegration exists but is driven by bubble
  and crisis episodes; the working-paper version says not cointegrated in "normal" periods. Schweikert (2018), J. Banking &
  Finance 88: no constant cointegrating vector, a nonlinear relation. All `unverified (secondary)`: search summaries of
  abstracts.
- A 2025 journal paper on ETF pairs (J. Asset Management, sample 2000–2024, 30 pairs): cointegration holds only in short
  windows, which limits long-run profit. `abstract only`.
- Gold–silver pair trading papers of 2025 (Authorea / SSRN; a 2025 JSMS article): **locked period seen: doi
  10.22541/au.176523297.71168178** (sample 2015–2025); nothing recorded.
- **Index pairs (US500 / USTEC, DE40 / STOXX50) and AUD / NZD: no peer-reviewed costed test found.** Practitioner only.

**Replication and decay.** Strong replication in *stocks* with documented decay to small net returns. For macro pairs the
literature mostly says the relation is unstable, and the cointegration is weakest exactly for the pairs on our list
(gold / silver). Index pairs with overlapping constituents (DE40 / STOXX50, US500 / USTEC) are tight but their spread is
dominated by sector drift (technology weight), which trends rather than reverts.

**Evidence rating: moderate** for stock pairs (several peer-reviewed studies, clear decay); **weak** for index, metal and FX
pairs (unstable cointegration, no costed tests).

**Fit for our CFDs.** Needs two simultaneous positions and the hedge-conflict helper (an engine item not yet built). Rules are
exact: rolling log-ratio or rolling-regression residual, z-score on closed d1 / h4 bars, fixed entry / exit / stop in z.
Costs are paid on both legs and the second leg is dear: XAGUSD 0.094 R at d1 and 0.116 R at h4; STOXX50 0.037 R at d1,
0.089 R at h4, 0.176 R at h1; AUDNZD as a single cross 0.266 R at d1, 0.183 R at h4, 0.337 R at h1. US500 / USTEC is the
cheap pair (0.014 + 0.015 R at d1), but both long legs pay swap and one leg is always long an index. Spread volatility is far
smaller than leg volatility, so cost per R of *spread* risk is several times these numbers. Trades: about 5–20 a year per
pair, so ≥ 150 needs several pairs pooled.

**Already carded:** 1017 (AUD / NZD dislocation), 1028 (silver overshoot versus gold), both intraday fades. FAMILIES lists the
weekly gold / silver ratio as open.

**Untried angles (leads).**
- State cost in R of spread risk on the card before anything else; it is likely to rule out everything except
  US500 / USTEC / US30 on d1.
- A relative-strength *trend* between sibling indices (the spread trends; do not fade it) is as defensible as its
  mean-reversion and is a different card.

---

## 5. Elliott waves, Fibonacci retracements, Gann, harmonic patterns

**Definition.** Elliott: trends unfold in 5 waves and corrections in 3, at every scale. Fibonacci: retracements stop at 38.2%,
50%, 61.8% of the prior swing. Gann: geometric angles and time cycles. Harmonics (Gartley, bat, butterfly, crab): five-point
patterns whose legs stand in Fibonacci ratios.

**Mechanism claimed.** Crowd psychology with a fixed mathematical form; at best a self-fulfilling coordination device (many
traders watch the same level). No counterparty logic. If self-fulfilment were real it would show up as clustering of turning
points at the ratios, which is testable.

**Key sources.**
- Batchelor & Ramyar (2006), "Magic numbers in the Dow", Cass Business School working paper. DJIA daily, long sample
  (1915–2003 from memory); turning points found by business-cycle-style rules; ratios of the length and duration of
  successive trends tested for clustering at round fractions and Fibonacci ratios with a block bootstrap. "A few significant
  ratios appear, but no more than would be expected by chance given the large number of tests." `abstract only` (the open
  PDF is behind a bot check). Ramyar's PhD thesis (2006, City University) reaches the same rejection. `abstract only`.
- Tsinaslanidis, Guijarro & Voukelatos (2022), Expert Systems with Applications 187, "Automatic identification and evaluation
  of Fibonacci retracements: empirical evidence from three equity markets". Algorithmic identification; from memory the
  conclusion is that prices do not bounce at Fibonacci levels more than at other levels. `unverified (secondary)`: page
  blocked; **confirm the direction before quoting**.
- Gurrib, Nourani & Bhaskaran (2022), Financial Innovation 8: Fibonacci retracement system on US energy stocks and energy
  cryptocurrencies, 2017-11 → 2020-01; short sample, no data-snooping control. `abstract only`. Weak design, not evidence
  either way.
- Osler (2000): firms' published levels do have a small bounce effect, but the paper attributes part of it to round numbers
  and local highs / lows, not to ratio levels. `read in part`.
- Elliott, Gann: no peer-reviewed test with a stated algorithm and sample found (OpenAlex, web). Aronson (2007),
  *Evidence-Based Technical Analysis*, argues wave counting is unfalsifiable because counts are revised after the fact.
  `unverified (secondary)`.
- Harmonics: one university student project (HKUST) finds patterns rare with low profitability; a blog shows the Gartley "70%"
  claim depends on undeclared definitional choices. Not peer-reviewed. `unverified (secondary)`.

**Replication and decay.** Two independent academic tests of Fibonacci ratios (one working paper plus thesis, one journal
paper) point the same way: no clustering beyond chance. Nothing positive has survived a multiple-testing control.

**Evidence rating: none.** "No credible evidence" is confirmed: Fibonacci ratios were tested and rejected; Elliott, Gann and
harmonics have not been tested in a falsifiable form and have no mechanism.

**Fit for our CFDs.** Fibonacci levels and harmonic patterns can be coded from a fixed swing algorithm (ATR zig-zag on closed
bars); Elliott counts and Gann cannot without discretion. No gross effect is expected, so cost is moot.

**Already carded:** none.

**Untried angles.** None recommended. The only defensible use is as an arbitrary-level *placebo* for a support / resistance
card (a 61.8% level should do no better than a 55% level).

---

## 6. Oscillator and indicator families (RSI, MACD, stochastic, ADX) and the large tests of technical trading rules

**Definition.** Rules that turn a price transform into a signal: moving-average crossovers and MACD (trend), channel /
trading-range breaks, filters, RSI and stochastic (overbought / oversold, usually contrarian), ADX (trend-strength filter).

**Mechanism claimed.** Trend rules: under-reaction and slow information diffusion, central-bank intervention in FX, risk
premia. Oscillators: short-term over-reaction. The other side is whoever trades on fundamentals at a different horizon. Rules
fail when enough capital follows them and when costs exceed the small per-trade edge.

**Key sources.**
- Brock, Lakonishok & LeBaron (1992), J. Finance 47(5): DJIA 1897–1986, 26 moving-average and trading-range-break rules; buy
  signals followed by higher returns than sell signals, bootstrap-significant; before costs. `unverified (secondary)`:
  well known; not re-read.
- Sullivan, Timmermann & White (1999), J. Finance 54(5): about 100 years of DJIA, the 26 rules widened to a universe of 7,846
  with White's Reality Check. The Brock et al. result survives the correction in-sample; in the following out-of-sample
  decade (1987–1996) the best rule does not beat the benchmark. `abstract only` for the design; the two findings are
  `unverified (secondary)` (from memory; the abstract does not state them).
- Bajgrowicz & Scaillet (2012), J. Financial Economics 106(3): DJIA 1897–2011, false-discovery-rate control. An investor could
  not have picked the future best rules in advance, and in-sample gains vanish once *low* transaction costs are included,
  even in the early periods. `abstract only`.
- Park & Irwin (2004 report; 2007, J. Economic Surveys 21(4)). `read in part` (2004 report: abstract and study
  classification); `abstract only` (2007). Of 92 modern studies, 58 positive, 24 negative, 10 mixed (2007 version: 95
  studies, 56 / 20 / 19). Profits "at least until the early 1990s"; most studies suffer from data snooping, ex post rule
  selection and weak cost and risk treatment. Chart-pattern studies: results vary, almost none use out-of-sample tests.
  https://farmdoc.illinois.edu/assets/marketing/agmas/AgMAS04_04.pdf
- Qi & Wu (2006), J. Money, Credit and Banking 38(8): 2,127 rules in FX; significant after the Reality Check in the full
  sample, but "profitability becomes much weaker in the more recent period". `abstract only`.
- Hsu, Taylor & Wang (2016), J. Int. Economics 102: over 21,000 rules, 30 currencies, 45 years of daily data, stepwise
  data-snooping test; substantial predictability and excess profitability in developed and emerging currencies, confirmed out
  of sample, but varying over time; from memory of the text, weaker in developed currencies after the 1990s–2000s.
  `abstract only` (the decline detail is `unverified (secondary)`).
- Neely, Weller & Ulrich (2009), J. Financial and Quantitative Analysis 44(2): moving-average and filter rule profits in FX
  fell from the early 1990s; less-studied rules held up longer. `unverified (secondary)`: from memory.
- Oscillators specifically: Chong, Ng & Liew (2014), J. Risk and Financial Management 7(1): MACD(12,26,0) and RSI(21,50)
  "significant abnormal returns" on the Milan and Toronto indices, RSI(14,30/70) on the DJIA; a handful of rules on five
  indices, no data-snooping control (`abstract only`). A 2006 SFU thesis finds no MACD outperformance of buy-and-hold on ten
  indices once costs are included (`abstract only`). Marshall, Cahan & Cahan (2008, intraday US equities and commodity
  futures; no value after snooping correction): `unverified (secondary)`, from memory. Coakley et al. (2016), see 4a.
- ADX as a regime filter, stochastic: **no dedicated rigorous test found**; they appear only inside large rule universes.

**Replication and decay.** The most replicated finding in the field is the decay: trend rules worked in equities until about
the late 1980s and in major FX until about the early 1990s, and corrected tests on later data mostly fail after costs. What
survives is slower and broader (time-series momentum across many assets, another group's topic), not single-indicator rules.

**Evidence rating: weak** for indicator rules as stand-alone edges today (large peer-reviewed literature, but
snooping-corrected and post-2000 results in developed markets are mostly negative after costs). The literature *about* them is
strong; the conclusion it supports is negative.

**Fit for our CFDs.** Every indicator is exact on closed bars. Costs on d1 / h4 are low for the cheap 11 (0.01–0.09 R), so
cost is not what kills these; the missing gross edge is. Reported break-even costs in the FX literature are small per trade,
so high-turnover variants (h1 and below, 0.07–0.10 R a trade on the cheap symbols) are the least plausible.

**Already carded:** 2008 (RSI-2 pullback), 3007 (CCI pullback, held under A13), 2009 (monthly time-series momentum).

**Untried angles (leads).**
- Indicators as *declared context* for a mechanism card (e.g. ADX percentile as the pre-stated regime of a breakout card), not
  as the signal. One declared setting; a filter added after a result is forbidden anyway.
- A multi-symbol trend portfolio (another group's concept) is where the surviving evidence points.

---

## 7. Missed concepts

### 7a. Opening-range / initial-balance breakout (the academic ORB)

**Definition and mechanism.** Enter in the direction of the first break of the opening n-minute range (or beyond a
volatility-scaled distance from the open), exit at the close. Mechanism: overnight information is impounded through the cash
open; days that leave the opening range tend to be trend days (heavy institutional participation). Other side: intraday
faders and market makers. Fails in low-volatility, range-bound regimes.

**Key sources.**
- Holmberg, Lönnbark & Lundström (2013), Finance Research Letters 10(1), "Assessing the profitability of intraday opening
  range breakout strategies": crude oil futures; ORB returns significantly above zero in the paper. `abstract only`.
- Lundström (2013 working paper; in his 2017 Umeå thesis), "Day trading returns across volatility states": crude oil and
  S&P 500 futures, long series; ORB daily return about 200 bp (crude) and 150 bp (S&P) higher in the highest than in the
  lowest volatility state. `abstract only`. The edge is concentrated in high-volatility days.
- Tsai et al. (2019), IEEE Access, "Assessing the Profitability of Timely Opening Range Breakout on Index Futures Markets":
  DJIA, S&P 500, NASDAQ, HSI, TAIEX futures, one-minute data 2003–2013; over 8% a year with p < 3% in all five. `abstract
  only`; cost treatment not stated in the abstract.
- Zarattini & Aziz (2023), "Can Day Trading Really Be Profitable?" (SSRN 4416622): 5-minute ORB on QQQ, 2016–2023, large
  outperformance in the paper. `unverified (secondary)`: SSRN not opened. Zarattini, Barbon & Aziz (2024), "A Profitable Day
  Trading Strategy for the U.S. Equity Market" (ORB on stocks "in play"). `unverified (secondary)`.
- An independent replication on five index CFDs/indices (mql5 blog). **locked period seen: mql5.com/en/blogs/post/776235**
  (sample to 2026); nothing recorded.
- Crabel (1990), *Day Trading with Short Term Price Patterns and Opening Range Breakout*: practitioner statistics on
  1980s futures. `unverified (secondary)`.

**Replication and decay.** Several independent positive studies on futures, one family of authors (Umeå) and one family
(Zarattini) dominating; results are sensitive to costs, to the volatility state and to the choice of range length and stop.
No snooping-corrected test.

**Evidence rating: weak to moderate.** Peer-reviewed support on several markets, but short letters and one-family
replications, with strong volatility dependence and thin cost treatment.

**Fit.** Fully codable with `engine/sessions.py`. Intraday by nature (median hold a few hours): the hold floor applies. Cost
at m15 with a 1-ATR stop: US30 0.099 R, DE40 0.083 R, USTEC 0.171 R, US500 0.182 R; oil 0.43–0.46 R. Only the cheapest indices
are plausible.

**Already carded:** 0002, 2015, 3001, 3003, 3013, 1009 (and 2001, the noise-area variant).

**Untried angle (lead).** The volatility-state result (Lundström) as a *pre-declared* condition (trade only when prior-day
realised volatility is in its top tercile). Only if no existing ORB card already declared it; otherwise it is a re-skin.

### 7b. Volatility targeting (position sizing as a concept)

**Definition and mechanism.** Scale exposure inversely to recent realised volatility. Mechanism: volatility is persistent and
forecastable while expected return rises less than one-for-one with it; for equities the leverage effect makes the scaling
act like trend following.

**Key sources.** Moreira & Muir (2017), J. Finance 72(4): volatility-managed factor portfolios raise Sharpe ratios
(`unverified (secondary)`). Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert (2018), J. Portfolio Management:
60 assets, daily from 1926 to 2017; US equity Sharpe 0.40 → 0.48–0.51 with scaling; "negligible" Sharpe effect for bonds,
currencies and commodities; fewer extreme returns and smaller drawdowns across all assets (`unverified (secondary)`: digest
of the published paper; a free copy is on the first author's Duke page). Cederburg, O'Doherty, Wang & Yan (2020), J. Financial
Economics: out of sample, volatility-managed portfolios do not systematically beat unmanaged ones (`unverified (secondary)`:
from memory).

**Rating: moderate** as a risk-shaping tool (tails and drawdown, replicated across assets); as a source of return it is
equity-only and contested out of sample.

**Fit.** Not an entry. In this engine R-sizing by an ATR stop already is volatility scaling per trade. The usable part is a
portfolio rule for the prop accounts (drawdown limits reward smaller tails), which is the capital plan's subject, and the
two-sided "volatility-managed exposure" lead already in FAMILIES. **Already carded:** 1002 (vol-control rebalance, related).

### 7c. Candlestick patterns

**Definition and mechanism.** One- to three-bar shapes (doji, engulfing, hammer, harami) said to signal reversal or
continuation; no counterparty logic beyond "sentiment".

**Key sources.** Marshall, Young & Rose (2006), J. Banking & Finance 30(8): DJIA component stocks (1992–2002 from memory),
bootstrap; candlestick rules have no value (`unverified (secondary)`: journal record found; conclusion from Marshall's thesis
abstract, "no evidence that a trader adhering to candlestick technical analysis would out-perform the market"). Marshall,
Young & Cahan (2008), Japanese equities: same (`unverified (secondary)`). Duvinage, Mazza & Petitjean (2013), 83 candlestick
rules on 5-minute data, 30 DJIA stocks: profits eroded by costs, no outperformance (`abstract only`). Positive results exist
only for Taiwanese stocks (Goo, Chen & Chang 2007; Lu & Shiu 2011, harami) with weaker controls (`abstract only`).

**Rating: none.** Tested repeatedly on liquid markets and rejected after costs and bootstrap. **Fit:** codable; do not card.
**Already carded:** 1027 (key reversal day), the nearest relative.

### 7d. Classical chart patterns (head-and-shoulders, double tops, rectangles, triangles)

**Key sources.** Chang & Osler (1999), Economic Journal: head-and-shoulders on daily rates of 6 currencies, 1973–1994;
profitable for the mark and the yen, not for the other four, and simpler trend rules did better (`unverified (secondary)`:
as described in Osler 2000 and in Park & Irwin, both read). Lo, Mamaysky & Wang (2000), J. Finance 55(4): kernel-regression
recognition of 10 patterns on US stocks 1962–1996; several patterns change the conditional return distribution; no trading
profit or cost test (`unverified (secondary)`: as described in Park & Irwin). Park & Irwin: chart-pattern studies "varied
depending on patterns, markets, and sample periods", almost none with out-of-sample tests. A UCLouvain working paper on 12
patterns in EUR/USD high-frequency data finds some patterns exist beyond chance; profitability not established
(`unverified (secondary)`).

**Rating: weak.** A few peer-reviewed positives on old samples, no out-of-sample or post-2000 confirmation.
**Fit:** codable only with a fixed recognition algorithm (zig-zag pivots plus geometric tolerances), d1 / h4, few events per
symbol. **Already carded:** 1042 (head-and-shoulders, FX majors). **Lead:** rectangles are the Wyckoff range by another name;
do not double-card.

### 7e. Nearness to the 52-week or all-time high (anchoring)

**Definition and mechanism.** Investors anchor on salient past highs: they under-react to news near the 52-week high (so the
market continues) and over-react near the all-time high.

**Key sources.** George & Hwang (2004), J. Finance 59(5): nearness to the 52-week high explains much of stock momentum.
Li & Yu (2012), J. Financial Economics 104(2): at the *index* level, nearness of the Dow to its 52-week high predicts market
returns positively and nearness to its historical high negatively. Both `unverified (secondary)`: from memory; monthly
horizons, US data; long-only in spirit.

**Rating: weak to moderate** (peer-reviewed, replicated in stocks; the index-level result rests mainly on one study).
**Fit:** exact on d1 (ratio of close to the rolling 252-day high and to the expanding maximum); multi-week holds; US30,
US500, USTEC, DE40 at 0.010–0.026 R at d1 plus long swap. A two-sided version (short near the all-time high) would be needed
for the firms. **Already carded:** 3000 (price-level novelty breakout) looks related by title; check before any card.

### 7f. Range contraction → expansion (NR4 / NR7, inside days, Bollinger "squeeze")

**Mechanism.** Volatility clusters and mean-reverts (among the best-documented facts in finance, ARCH / GARCH literature), so a
narrow range predicts a wider one. That says nothing about direction. **Sources:** Crabel (1990), practitioner statistics
only (`unverified (secondary)`); no peer-reviewed directional test found. **Rating: weak** for a tradable direction; the
volatility forecast itself is strong. **Fit:** a timing condition for a breakout card, codable on d1 / h4. **Already
carded:** 1025 (narrow-range-day breakout); 3008, 3009 nearby.

### 7g. Stop-loss and trailing-stop rules as a concept

**Mechanism.** A stop adds value only if returns are positively autocorrelated (momentum) or regime-switching; under a random
walk it only lowers expected return and variance. **Sources:** Kaminski & Lo (2014), J. Financial Markets 18, "When do
stop-loss rules stop losses?"; Lo & Remorov (2017), J. Financial Markets 34, on stops with serial correlation and costs. Both
`unverified (secondary)`: from memory. **Rating: weak to moderate.** **Fit:** design input for every card: tight stops on
mean-reversion cards cut the very trades the mechanism needs, and wide or time-based exits fit them better; trailing stops
fit trend cards. Not a card.

### 7h. Floor-trader pivot points, "naked" POCs, multi-timeframe "confluence"

**Sources.** No peer-reviewed or costed test found for any of the three. Naked-POC statistics exist only on vendor pages
(one, Tradeify, is in the locked period: see section 1). The base-rate problem applies in full: an unrevisited central price
a few ATR away is revisited often by a random walk. **Rating: none.** **Fit:** all codable (pivot = (H + L + C) / 3 of the
prior session; naked POC = a prior session's POC not traded through since). A card must state a random-walk or placebo
base rate first. **Already carded:** none.

---

## Cross-cutting findings

1. **The practitioner structure frameworks (market profile, Wyckoff, ICT / SMC, Elliott, Gann, harmonics) have no rigorous
   tested evidence.** The 7 red profile cards are in line with that, not a surprise. Multi-day versions are new hypotheses
   whose only outside support is the generic range-break literature, itself dead out of sample and after costs.
2. **The one well-documented structural effect, order clustering at levels (Osler), is real, small and short:** a 4–6 point
   lift in a 15-minute bounce rate and faster moves after a cross, significant for hours, not days, never costed. At our
   m15–h1 costs (0.07–0.20 R on the cheap symbols) it cannot pay as an entry signal; it is an execution detail.
3. **Where indicator rules have peer-reviewed support, the same literature documents the decay** (equity trend rules after
   the late 1980s, FX after the early 1990s, Bollinger Bands after 2001, stock pairs after 2002). Anything carded from this
   group should be treated as source overlap = yes, seen family, and expected to fail unless it names a mechanism the decay
   story does not cover.
4. **Baselines.** Most "statistics" in this field (POC revisits, FVG fills, the 80% rule, naked POCs) lack a base rate. Any
   card from this group should state the placebo it must beat (size-matched random zone, arbitrary level) before it runs.

## Sources

Read this session (full text extracted, parts read):
- Osler, C. (2000). Support for Resistance: Technical Analysis and Intraday Exchange Rates. FRBNY Economic Policy Review 6(2),
  53–68. https://www.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.pdf
- Osler, C. (2001). Currency Orders and Exchange-Rate Dynamics: Explaining the Success of Technical Analysis. FRBNY Staff
  Report 125 (J. Finance 2003, 58(5)). https://www.econstor.eu/bitstream/10419/60582/1/331762730.pdf
- Osler, C. (2002). Stop-Loss Orders and Price Cascades in Currency Markets. FRBNY Staff Report 150 (J. Int. Money and Finance
  2005, 24(2)). https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf
- Park, C.-H. & Irwin, S. (2004). The Profitability of Technical Analysis: A Review. AgMAS Research Report 2004-04.
  https://farmdoc.illinois.edu/assets/marketing/agmas/AgMAS04_04.pdf

Abstract only (OpenAlex, RePEc / IDEAS, publisher or university summary):
- Park & Irwin (2007), J. Economic Surveys 21(4), doi 10.1111/j.1467-6419.2007.00519.x
- Sullivan, Timmermann & White (1999), J. Finance 54(5). https://ideas.repec.org/a/bla/jfinan/v54y1999i5p1647-1691.html
- Bajgrowicz & Scaillet (2012), J. Financial Economics 106(3). https://ideas.repec.org/a/eee/jfinec/v106y2012i3p473-491.html
- Hsu, Taylor & Wang (2016), J. Int. Economics 102. https://ideas.repec.org/a/eee/inecon/v102y2016icp188-208.html
- Qi & Wu (2006), J. Money, Credit and Banking 38(8), doi 10.1353/mcb.2007.0006
- Kavajecz & Odders-White (2004), Rev. Financial Studies 17(4). https://ideas.repec.org/a/oup/rfinst/v17y2004i4p1043-1071.html
- Batchelor & Ramyar (2006), Magic numbers in the Dow. https://openaccess.city.ac.uk/id/eprint/16276/ ; Ramyar (2006), PhD
  thesis, https://openaccess.city.ac.uk/id/eprint/18945/
- Gurrib, Nourani & Bhaskaran (2022), Financial Innovation 8, doi 10.1186/s40854-021-00311-8
- Chong, Ng & Liew (2014), J. Risk and Financial Management 7(1), doi 10.3390/jrfm7010001
- Lento, Gradojevic & Wright (2007), Applied Financial Economics Letters 3(4).
  https://ideas.repec.org/a/taf/raflxx/v3y2007i4p263-267.html
- Serban (2010), J. Banking & Finance 34(11). https://ideas.repec.org/a/eee/jbfina/v34y2010i11p2720-2727.html
- Do & Faff (2010), Financial Analysts Journal 66(4). https://ideas.repec.org/a/taf/ufajxx/v66y2010i4p83-95.html ;
  Do & Faff (2012), J. Financial Research. https://strathprints.strath.ac.uk/id/eprint/41722
- Clegg & Krauss (2018), Quantitative Finance, doi 10.1080/14697688.2017.1370122
- ETF pairs, J. Asset Management (2025; sample 2000–2024), doi 10.1057/s41260-025-00416-0
- Holmberg, Lönnbark & Lundström (2013), Finance Research Letters 10(1).
  https://ideas.repec.org/a/eee/finlet/v10y2013i1p27-33.html
- Lundström (2013), Day trading returns across volatility states. http://urn.kb.se/resolve?urn=urn:nbn:se:umu:diva-90941
- Tsai et al. (2019), IEEE Access, doi 10.1109/access.2019.2899177
- Duvinage, Mazza & Petitjean (2013), intraday candlesticks on the DJIA (UCLouvain working paper; Quantitative Finance).
- Lu & Shiu (2011), doi 10.5539/ijef.v3n1p234 ; SFU thesis "A test of MACD trading strategy" (2006).

Unverified (secondary summaries or memory; check before use):
- Brock, Lakonishok & LeBaron (1992), J. Finance 47(5). https://ideas.repec.org/a/bla/jfinan/v47y1992i5p1731-64.html
- Neely, Weller & Ulrich (2009), JFQA 44(2); Marshall, Cahan & Cahan (2008, two papers); Chang & Osler (1999), Economic
  Journal 109; Lo, Mamaysky & Wang (2000), J. Finance 55(4)
- Fang, Jacobsen & Qin (2017), J. Portfolio Management (doi 10.3905/pa.5.4.261 for the digest);
  https://www.tias.edu/en/item/popularity-versus-profitability
- Coakley, Marzano & Nankervis (2016), Int. Rev. Financial Analysis 45. https://repository.essex.ac.uk/16362/ ; Zarrabi,
  Snaith & Coakley (2017), doi 10.1016/j.irfa.2016.12.010
- Tsinaslanidis, Guijarro & Voukelatos (2022), Expert Systems with Applications 187, doi 10.1016/j.eswa.2021.115893
- Gatev, Goetzmann & Rouwenhorst (2006), RFS 19(3); Escribano & Granger (1998), J. Forecasting; Baur & Tran (2014), Empirical
  Economics 47(4); Schweikert (2018), J. Banking & Finance 88
- Marshall, Young & Rose (2006), J. Banking & Finance 30(8). https://ideas.repec.org/a/eee/jbfina/v30y2006i8p2303-2323.html
- Zarattini & Aziz (2023), SSRN 4416622; Zarattini, Barbon & Aziz (2024), doi 10.2139/ssrn.4729284 (SSRN not opened)
- Moreira & Muir (2017), J. Finance 72(4); Harvey et al. (2018), J. Portfolio Management
  (https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf); Cederburg et al. (2020), JFE
- George & Hwang (2004), J. Finance 59(5); Li & Yu (2012), JFE 104(2); Kaminski & Lo (2014) and Lo & Remorov (2017),
  J. Financial Markets; Donaldson & Kim (1993), JFQA; Aggarwal & Lucey (2007)
- Pruden & Belletante (2004) and Pruden (2017), IFTA Journal; Steidlmayer & Koy (1986); Dalton et al. (1990); Crabel (1990);
  Aronson (2007); NexusFi forum threads on the 80% rule; HKUST student project on harmonic patterns

Locked period seen or probable (no result recorded):
- tradeify.co/education/market-profile (sample 2024-04 → 2026-09): seen
- mql5.com/en/blogs/post/776235 (ORB replication, sample to 2026): seen
- doi 10.22541/au.176523297.71168178 (gold–silver pair trading, sample 2015–2025): seen
- doi 10.2139/ssrn.7546200 (value area, NQ futures, 2026) and doi 10.2139/ssrn.7430998 (ICT / SMC in G10 FX, 2026): not
  opened, sample unknown, probable
- TradingView "FVG Statistics with Placebo Control" script: sample dates unknown, possible

Search budget: 13 of 15 OpenAlex queries used. papers.ssrn.com was not opened. ScienceDirect, MDPI, CORE, the HKU hub and the
City University repository refused automated reads (403 or bot check); no attempt was made to pass them.
