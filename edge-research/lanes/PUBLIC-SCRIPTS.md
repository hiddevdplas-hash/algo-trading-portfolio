# Lane: public scripts

> **PAUSED from 2026-11-25 (DESIGN A23 item 1; user: "Commit A23").** This lane writes no card. The task `edge-public-scripts-daily` is off. The Strategy inbox in Notion stays open for the user; its items go to the "your ideas" session when the user brings them there. The text below is the record and is not in force.


**Job:** use open-source TradingView scripts and public strategies as **idea sources** for strategies we rebuild and make our own.

**Sources (decided 2026-11-11, `OPERATIONS.md` §3):** TradingView open-source scripts; **GitHub** repositories with an open licence (search via
the official API); the user's **Strategy inbox** in Notion. For an inbox item, read what it points to (paper, blog, script) at its source.
Share: 15% of the cards tested per week. Trading blogs and whitepapers belong to the literature lane.
**Not used:** RoboQuant (terms forbid automated access), Instagram, TikTok, YouTube. **X:** deferred to the week-6 review; Claude doesn't browse X.

**Where on TradingView (user, 2026-11-16):** Community → Indicators and strategies, in this order: (a) **Popular**, type **Strategies**,
**Open-source only**; (b) the same view, newest first; (c) Editors' picks; (d) indicators and topic lists only when (a)–(c) give nothing.
A published backtest is never the reason to pick a script: our engine does the testing. Pick on a stated market reason and a rule we can
rebuild. Skip URLs already on a card or in the run log; log each script opened and rejected (URL + reason) so later runs skip it.

**Strategy inbox:** Notion data source `<notion-id>`. Read rows with Status "New"; set "Read", then
"Card written" (with the card id) or "Skipped" (with a one-line lane note).

**Why this lane faces the highest bar:**
- many public scripts repaint, are tuned showcases, or use future data;
- RoboQuant: 0 of 10 passed;
- many traders run the same scripts, so their trades can match other traders' trades, which the firms flag.

**Rules:**
1. **Read pages one at a time, like a person.** No bulk scraping and no scripts against the site.
   - Check the script's licence (often MPL 2.0) and TradingView's terms.
   - Put the URL, author and licence on the card. **Never copy code** into the repo.
2. **Extract the core concept, then change it substantively:**
   - our own entry and exit logic, stop, timeframe and filters, with reasons;
   - the card says what is new versus the source.
   - Prop firms require your own strategy (`rulebook/DESIGN-CONSTRAINTS.md` §10; FundingPips accepts git history as proof).
3. **Flag repaint risk** on the card: higher-timeframe calls, `security()` look-ahead, pivots confirmed later, `barstate` tricks.
4. **Decayed public strategies** can be revived only through the amber budget: at most 3 variations, each with a stated reason, written before they run.

**Locked period (DESIGN A1):** never open a TradingView strategy tester or performance tab; a performance snapshot on the page counts
as seen: set `locked period seen: yes` (source, date shown; no numbers, no direction). Never record results after 2024-12-31.

**Review fixes first (2026-11-13):** at the start of every run, read `gatekeeper/REVIEW-FIXES.md` and fix the open items in your number range (card v2 and / or module fix, as listed) before writing new cards. These listed changes to existing cards are allowed; mark each `fixed in <commit>` there.

**Two card rules from DESIGN A11 (2026-11-15):** (1) every new card fills the strict rows `| source overlap | yes/no |` and `| source overlap, why | … |` from `ideas/TEMPLATE.md`; yes when any cited source's sample covers any month of 2016-11 → 2024-12, the defaults come from such a source, or you can't tell. An overlapped idea faces the luck bar at the full test count, like a data-mined one. (2) Short-history routes can't realistically pass: a route with about 1.3 unseen years (e.g. DE40 only) needs an unseen daily Sharpe near 3.8 at k ≈ 10,000. Prefer symbols with the full 2014-11 → 2024-12 history.

**Output:** cards in `ideas/cards/`, status `inbox`, data-mined = **yes** unless a real mechanism is stated (who pays, why it persists). 2 cards a run; runs a day are set in `OPERATIONS.md` §2a (scale-up 2026-11-12).

**You may / may not:** as the market-logic lane. Runs **locally** (TradingView pages need a real browser; changed from the cloud 2026-11-10).
Model: Sonnet 5.5 to scan, Opus 5.5 for cards and modules.

**Other markets and outside series are in the engine (DESIGN A14, engine c4bbd3a56c61, 2026-11-17).** A card may now use:
- **Context symbols:** up to 3 other store symbols as inputs, never traded, in the row `| context symbols | US500, STOXX50 |` (or
  `none`). Only symbols tradable at the firms (not AUS200, F40, HK50, US2000). The module reads `ctx["context"][SYM]` (aligned closed
  bars with `close_ms` and `age_ms`; NaN before history, in data holes and for FX context in May–Jul 2015) and the card says how stale
  values are treated. Families retail tools miss: lead-lag (USDJPY → JP225, oil → CAD pairs, gold → AUD), one index against another,
  risk-on / risk-off across markets, spreads as the signal. A card that only swaps context symbols of an idea with a result is a
  variation of that idea, not a new card.
- **Outside series:** row `| outside series | name; name |` (or `none`); `ctx["series"][name]` gives the latest value released before
  the bar's close. Names: `cot:<legacy|disagg|tff>:<CFTC market code>:<column>` (CFTC positioning; say "current vintage"; prefer levels
  or ≥ 52-week percentiles over week-on-week changes near a threshold; fix report, trader category and contract mapping on the card),
  `vix:<VIX|VIX3M|VIX9D>:<open|high|low|close>`, `vix:<OVX|GVZ|VVIX|SKEW>:close` (oil and gold volatility, VIX of VIX, tail risk;
  16:15 New York), `dgs:<DGS3MO|DGS2|DGS10>` (US Treasury yields, day d visible the next US business day 16:30 New York; levels or
  differences across days, never an entry on the day a value changes, DESIGN A16 §2), `calendar:<monthly_expiry|quarterly_expiry|index_roll>`
  (`monthly_expiry` excludes Mar / Jun / Sep / Dec: declare both expiry calendars for every monthly expiry). Government yields of other countries:
  `rates:<JP|UK|CA|DE|CH|AU>:<2y|10y>` (levels only, visible the source's next business day; UK is current vintage, say so).
  US macro (FRED, 16:30 New York): `fred:DFII10` (10y real yield) and `fred:T10YIE` (10y breakeven), next US business day;
  `fred:DTWEXBGS` (broad dollar index, released the Monday after its week; current vintage); `fred:WALCL` (Fed total assets,
  Wednesday level released Thursday; current vintage). Levels or differences across days only.
- **Index cash sessions (engine 49dd45dc5640, 2026-11-17):** never hard-code an index's cash open or close. Take them from `engine.sessions` (`SS.local(symbol, close_ms)` → day, minute, weekday, `open_min`, `close_min` in exchange time; `SS.in_cash`, `SS.session`; STRATEGY-API "Cash sessions"): US500, USTEC, US30, DE40, STOXX50, UK100, JP225 (JP225 closes 15:00 before 2024-11-05, 15:30 from then). No holidays or lunch breaks in the table: a card that needs them says so.
- **VWAP and anchored averages (DESIGN A17, 2026-11-18):** a tick-volume VWAP is parked. VWAP ideas run as a price-only **TWAP** (anchored to a whole cash session, a 24 h day or a week) and only when **independently sourced**: a paper or script whose own rule and sample the card takes over in full (CFD on the same underlying allowed). Own reasoning never qualifies. Fades toward any anchored average, and anything derived from the old VWAP project, are closed for good. Every anchored-average card is held until the gatekeeper chat records it as independent.
- **Cost first (user, 2026-11-18, five-part plan):** the spread is what kills our ambers (1002: +0.049 R before costs against 0.115 R of costs; 2004, 2006, 2007, 2012 alike). Every new card estimates, before any test, the round-trip cost (FTMO spread + commission, `data-checks/cost-table.md`) as a share of the expected gross move per trade (the source's or the mechanism's typical move over the holding period), and writes it under "Evidence before testing". Aim for ≤ ⅓; above ½ the card says why it can still pay. Prefer holds of hours to days and fewer, larger trades. A wider stop alone changes nothing: edge and cost shrink together in R. Exits, stops and targets are designed for this on the card before the first run; after a result they change only through an amber variation.
- **Depth (user, 2026-11-20: "2 now").** Read **at least 3 scripts in full** a run (code, description, the author's stated test and its period, licence) before deciding "no card"; list views and titles are triage only. The run log records `full reads: N`.
- **Slot line (user, 2026-11-20: "Yes, set it up"; the portfolio track, A22 draft).** Every new card adds the row `| slot | <market group> · <mechanism> · <direction> · <hold> |`, filled from its design, never from results, with the vocabulary of `lanes/BASKET-WRITER.md`. The row is descriptive only: it does not steer what process-1 lanes write (sceptic 2026-11-20, A22 v3 objection 10). Process 1's bars are unchanged.
- **Carry-only cards (DESIGN A20.1, 2026-11-20).** G2 sets positive swap to zero and the route must still pass G1; no card text rescues a fail. A card whose edge is the swap itself cannot pass: card a carry mechanism only if the price move alone is expected to clear the bars.
- **Hold floor (user, 2026-11-19: "Yes, all three").** Measured on the 71 screens up to 19 Nov: the median edge before costs was +0.010 R a trade against 0.065 R of costs; ideas holding under 2 hours cleared their costs 1 time in 25 (median cost 0.100 R), ideas holding a day or more 6 times in 19 (median cost 0.036 R). From now on **no new card with an expected median hold under 2 hours**, unless its "Evidence before testing" cites a source's *measured* gross move per trade of at least 3 × the round-trip cost (a mechanism estimate is not enough). Prefer h1, h4 and d1 decision bars and holds of a day or more. Cards already committed are not affected. This is a card-writing rule, not a bar: screen and G1 bars are unchanged. Where older text in this brief points to intraday or single-session ideas, this floor wins.
- **Cost table (engine owner, 9fbbc0f, 2026-11-19; user: "Yes, ask them").** `data-checks/cost-in-R.md` (machine-readable `.json`) gives each symbol's round-trip cost in R by timeframe (m15 … d1) and stop size (0.5 … 3 ATR), median and 75th percentile, swap per night in R, and session splits; FTMO venue, store data to 2024-12, costs only. **Every new card quotes its cost from this table** under "Evidence before testing" (symbol, timeframe, stop in ATR, median and p75) instead of estimating it; the gross edge the card expects must clear that cost plus 0.05 R. Read it before choosing symbols: at h1 with a 1-ATR stop, 17 of 39 symbols cost above 0.2 R (every AUD / NZD / CAD / CHF cross, most other crosses, XAGUSD, both oils); the cheapest are US30, DE40, EURUSD, USTEC, USDJPY, US500 and XAUUSD (0.05–0.09 R). **Multi-day holds: size the stop on the h4 or d1 ATR**, not the h1 one: an h1 1-ATR stop held overnight pays about 0.16 R a night on US index longs (2024 swap), a d1 1-ATR stop about 0.03 R. DE40 in the Asia session costs 4–6 × its European-hours level. Not in the table: news slippage and the G2 stress (spread × 1.5).
- **Trade count (user, 2026-11-19: "Yes add them").** Green needs ≥ +0.05 R a trade after costs **and** t ≥ 2.0 **and** ≥ 150 trades (DESIGN §6.3); the net edge a card needs is about 2 × sd ÷ √(trades), where sd is the scatter of its net R per trade. Measured on the 77 screens (sceptic, 2026-11-20): median sd 1.03 R for holds under 2 h, 0.84 R for 2 h to 1 day, 0.75 R for a day or more. For day-plus holds that is +0.12 R at 150 trades, +0.087 R at 300, and the +0.05 R floor from about 900 (corrected 2026-11-20: the 19 Nov line used 1.1 R and overstated the need by about a third for long holds; IDEA-2008, the one green, had sd 0.47 R). Long-hold cards fall into this trap (3017: +0.048 R on 125 trades and 1039: +0.072 R on 126 were both positive after costs and could not have been green). **Every new card states, under "Evidence before testing", its expected trade count over 2014-11 → 2024-12 and the net edge green needs at that count**, next to the edge it expects from its source or mechanism. If the needed edge isn't plausible, spread the rule over more cheap symbols (cost table: US30, US500, USTEC, DE40, EURUSD, USDJPY, XAUUSD) with the same parameters, or don't write the card. Card-writing rule only; no bar changes.
  Public scripts in particular: the rebuild may set its own stop, target, trailing or time exit for costs before the first run (the card says what changed from the script and why). A red script card is final; its exits are never re-tuned.
- **Families:** check `lanes/FAMILIES.md` before carding a script; most public scripts fall in a *carded* family and are re-skins.
- **Currency-strength indices (DESIGN A16, engine bc84fe91f2d7):** row `| currency indices | USD, JPY |` (or `all` / `none`);
  `ctx["fx_index"][CCY]` = {level, close_ms, age_ms, n_fresh, segment_start}; use only level[i] − level[i−j] with j ≤ the card's
  lookback and i − j ≥ segment_start[i]. Read A16 §1 before carding: an index card using only its pair's own currencies is the
  own-price idea; multi-pair cards state a conflict rule (no long and short in the same currency); one screen job holds all pairs. Never the news calendar as an entry signal.
- Details: `engine/STRATEGY-API.md`; the look-ahead reviewer's check 9 applies.
