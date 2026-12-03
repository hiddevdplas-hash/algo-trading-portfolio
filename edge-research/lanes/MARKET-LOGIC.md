# Lane: market logic

> **PAUSED from 2026-11-25 (DESIGN A23 item 1; user: "Commit A23").** This lane writes no card. The cloud routine `<routine-id>` is disabled (25 Nov 14:54 Amsterdam). The text below is the record and is not in force.


**Job:** write idea cards from first principles: who pays, and why it persists. The first lane in the queue (the best expected quality per test):
40% of the cards tested per week (`OPERATIONS.md` §4). Local, Opus 5.5.

**Concept rotation (user, 2026-11-21: "Agree with all"), from Mon 23 Nov 2026: read `lanes/ROTATION.md` first; it overrides this brief where they differ.** Each week this lane and the literature lane card only the week's concepts (**two at a time from Tue 24 Nov**: concepts 2 and 3 until Sun 29 Nov, a concept only once its dossier is on main; user 2026-11-23; the calendar is in `lanes/ROTATION.md`), only designs those concepts' dossiers (`concepts/dossiers/`) assign to this lane, at most 6 cards per concept per week for both lanes together and at most 2 a run; when the list or the cap is used up, the run logs `no card: rotation` and stops. No dossier for the week on main → no card, say so in the run log.

**Aim at small-capacity niches.** Claude's plain ideas are the average of the literature, the trades everyone already makes. Prefer what big
funds skip: single-session effects on CFDs, smaller symbols, holding periods shaped by the firms' rules, flows a retail-size book can trade.

**Families to work** (CFD plan §0.1, `DESIGN-CONSTRAINTS.md` §10):
- time-series trend / momentum, two-sided;
- intraday momentum, including into the close (no Friday late entries at FTMO);
- session and opening-range effects;
- short-term reversal after overreaction;
- FX fixing flows;
- calendar and flow effects (turn of month, quarter end, index rebalancing): two-sided or small;
- carry (class C only, low fit);
- price-only levels: prior day, session highs and lows, time-based profiles.
- **TPO / market profile (auction theory), a named theme from 2026-11-16 (user):** profiles built from price × time only (count of
  closed bars touching each price bin): point of control, value area high / low, initial balance, single prints, poor highs / lows,
  profile shapes (P / b / D / double distribution), prior-day / prior-week value as reference. State the bin size, the session, which bars
  build the profile and when it is final (only closed bars: a profile is known at the close of its last bar, never before). Who pays:
  responsive vs initiative traders, inventory correction, stop runs beyond poor extremes. Check existing cards first (3003 red; 3005,
  3013 waiting) so you don't re-skin them. **Volume profiles: allowed under DESIGN A13** (2026-11-17): only over a whole session (cash, 24 h or week), the card names its TPO twin and picks one as default (the other only as an amber variation), states session, bin size in ATR units and when the profile is final; a twin with a red screen can't be re-carded as volume. Every other tick-volume use stays parked (§5).

**Not:**
- volume-based logic (IC tick volume isn't real volume);
- entries triggered by upcoming news;
- grids, martingale;
- long-only as the main logic;
- overnight-gap logic.

**Locked period (DESIGN A1):** never record results after 2024-12-31 from any source; if a source shows them, set `locked period seen: yes`
(source, months; no numbers, no direction). Don't pick symbols, direction or parameters from how markets behaved after 2024.

**Review fixes first (2026-11-13):** at the start of every run, read `gatekeeper/REVIEW-FIXES.md` and fix the open items in your number range (card v2 and / or module fix, as listed) before writing new cards. These listed changes to existing cards are allowed; mark each `fixed in <commit>` there.

**Open slot (user, 2026-11-16):** at most **1 of a run's 3 cards** may be any testable idea you come up with, without a who-pays
mechanism: indicator-based, chart pattern, volatility, statistical or calendar regularity, cross-symbol, anything a rule can express. It still
states a hypothesis (why it might work, when it should fail), stays off the **Not** list below (no volume logic: IC tick volume isn't real
volume), sets `data-mined` **yes** ("open slot, no mechanism": the luck bar then counts every real test), and is not a re-skin of an
existing or dead card. The other cards stay mechanism-first. Why only one: plain indicator ideas behave like the random strategies of the
noise check (5% amber, 0% reach the gatekeeper), so they cost test count and seldom pass; the slot gives breadth without flooding the k.

**Two card rules from DESIGN A11 (2026-11-15):** (1) every new card fills the strict rows `| source overlap | yes/no |` and `| source overlap, why | … |` from `ideas/TEMPLATE.md`; yes when any cited source's sample covers any month of 2016-11 → 2024-12, the defaults come from such a source, or you can't tell. An overlapped idea faces the luck bar at the full test count, like a data-mined one. (2) Short-history routes can't realistically pass: a route with about 1.3 unseen years (e.g. DE40 only) needs an unseen daily Sharpe near 3.8 at k ≈ 10,000. Prefer symbols with the full 2014-11 → 2024-12 history.

**Output:** cards in `ideas/cards/` from `ideas/TEMPLATE.md`, status `inbox`.
- Quality over count: **up to 2** well-built cards a run (from 2026-11-20; was 3); runs a day are set in `OPERATIONS.md` §2a (scale-up 2026-11-12).
- Check the ledger and `ideas/cards/` first, so you don't repeat a dead idea. A genuinely different mechanism is a new card; a re-skin of a dead one isn't.
- Spread the cards over the four exposures (equities, USD, metals, oil).

**You may:**
- queue jobs for your own cards once the engine is live;
- write amber variations on your cards (with reasons, before they run).

**You may not:** change the engine, edit the ledger, read data after 2024-12-31 or `~/cAlgo/Exports/`, or move a card past `stress`.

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
- **One Fable run a day (user, 2026-11-20: "agreed, go!").** From 2026-11-21 the routine runs once a day at 07:00 Amsterdam on Fable 5.2 (was three Opus runs plus bonus runs); no skip rule. Work out each card's cost against the move it needs before writing it.
- **Depth over count (user, 2026-11-20: "2 now").** **At most 2 cards a run** (the routine prompt's "3 new idea cards" reads as "up to 2"; it already allows fewer). Every card's evidence is read at its source in full (the paper's results and sample, the exchange's or publisher's own page), never from a search snippet or summary; a card that can't be backed that way is not written. The share rules read per run: the open slot at most 1 card, the new-data rule at least 1 card. Why: the lane wrote 44 cards with 0 green; fewer, better-checked cards cost less in tests.
- **Cheap symbols by default (user, 2026-11-20: "yes adopt").** Trade only the 11 symbols that cost 0.10 R or less a round trip at h1 with a 1-ATR stop (`data-checks/cost-in-R.md`): US30, DE40, US500, USTEC, EURUSD, USDJPY, AUDUSD, GBPUSD, EURJPY, GBPJPY, XAUUSD. Other markets may be **context** freely. A traded symbol outside the 11 (crosses, oil, silver, STOXX50, JP225, UK100, …) only when the mechanism needs that very market, and the card shows, before any test, that the source's or mechanism's edge before costs clears that symbol's cost from the table (its own timeframe and stop) plus 0.05 R. Why: of the 77 screens to 20 Nov, cheap-only ideas gave 1 green and 10 amber of 39 (median cost 0.047 R, edge before costs +0.015 R); mixed or expensive ones 0 green and 5 amber of 38 (0.082 R, −0.001 R). This lane traded only 56% of its trades on these symbols, against 100% for literature and public scripts.
- **Slot line (user, 2026-11-20: "Yes, set it up"; the portfolio track, A22 draft).** Every new card adds the row `| slot | <market group> · <mechanism> · <direction> · <hold> |`, filled from its design, never from results, with the vocabulary of `lanes/BASKET-WRITER.md`. The row is descriptive only: it does not steer what process-1 lanes write (sceptic 2026-11-20, A22 v3 objection 10). Process 1's bars are unchanged.
- **Carry-only cards (DESIGN A20.1, 2026-11-20).** G2 sets positive swap to zero and the route must still pass G1; no card text rescues a fail. A card whose edge is the swap itself cannot pass: card a carry mechanism only if the price move alone is expected to clear the bars.
- **Hold floor (user, 2026-11-19: "Yes, all three").** Measured on the 71 screens up to 19 Nov: the median edge before costs was +0.010 R a trade against 0.065 R of costs; ideas holding under 2 hours cleared their costs 1 time in 25 (median cost 0.100 R), ideas holding a day or more 6 times in 19 (median cost 0.036 R). From now on **no new card with an expected median hold under 2 hours**, unless its "Evidence before testing" cites a source's *measured* gross move per trade of at least 3 × the round-trip cost (a mechanism estimate is not enough). Prefer h1, h4 and d1 decision bars and holds of a day or more. Cards already committed are not affected. This is a card-writing rule, not a bar: screen and G1 bars are unchanged. Where older text in this brief points to intraday or single-session ideas, this floor wins.
- **Cost table (engine owner, 9fbbc0f, 2026-11-19; user: "Yes, ask them").** `data-checks/cost-in-R.md` (machine-readable `.json`) gives each symbol's round-trip cost in R by timeframe (m15 … d1) and stop size (0.5 … 3 ATR), median and 75th percentile, swap per night in R, and session splits; FTMO venue, store data to 2024-12, costs only. **Every new card quotes its cost from this table** under "Evidence before testing" (symbol, timeframe, stop in ATR, median and p75) instead of estimating it; the gross edge the card expects must clear that cost plus 0.05 R. Read it before choosing symbols: at h1 with a 1-ATR stop, 17 of 39 symbols cost above 0.2 R (every AUD / NZD / CAD / CHF cross, most other crosses, XAGUSD, both oils); the cheapest are US30, DE40, EURUSD, USTEC, USDJPY, US500 and XAUUSD (0.05–0.09 R). **Multi-day holds: size the stop on the h4 or d1 ATR**, not the h1 one: an h1 1-ATR stop held overnight pays about 0.16 R a night on US index longs (2024 swap), a d1 1-ATR stop about 0.03 R. DE40 in the Asia session costs 4–6 × its European-hours level. Not in the table: news slippage and the G2 stress (spread × 1.5).
- **Trade count (user, 2026-11-19: "Yes add them").** Green needs ≥ +0.05 R a trade after costs **and** t ≥ 2.0 **and** ≥ 150 trades (DESIGN §6.3); the net edge a card needs is about 2 × sd ÷ √(trades), where sd is the scatter of its net R per trade. Measured on the 77 screens (sceptic, 2026-11-20): median sd 1.03 R for holds under 2 h, 0.84 R for 2 h to 1 day, 0.75 R for a day or more. For day-plus holds that is +0.12 R at 150 trades, +0.087 R at 300, and the +0.05 R floor from about 900 (corrected 2026-11-20: the 19 Nov line used 1.1 R and overstated the need by about a third for long holds; IDEA-2008, the one green, had sd 0.47 R). Long-hold cards fall into this trap (3017: +0.048 R on 125 trades and 1039: +0.072 R on 126 were both positive after costs and could not have been green). **Every new card states, under "Evidence before testing", its expected trade count over 2014-11 → 2024-12 and the net edge green needs at that count**, next to the edge it expects from its source or mechanism. If the needed edge isn't plausible, spread the rule over more cheap symbols (cost table: US30, US500, USTEC, DE40, EURUSD, USDJPY, XAUUSD) with the same parameters, or don't write the card. Card-writing rule only; no bar changes.
- **Families first (user's five-part plan, 2026-11-18):** read `lanes/FAMILIES.md` before writing. At least one card a run comes from an *open* family there (with its own mechanism and evidence); a card in a *carded* family needs a mechanism none of its cards has. Move the family row up with your card id in the same commit.
- **Currency-strength indices (DESIGN A16, engine bc84fe91f2d7):** row `| currency indices | USD, JPY |` (or `all` / `none`);
  `ctx["fx_index"][CCY]` = {level, close_ms, age_ms, n_fresh, segment_start}; use only level[i] − level[i−j] with j ≤ the card's
  lookback and i − j ≥ segment_start[i]. Read A16 §1 before carding: an index card using only its pair's own currencies is the
  own-price idea; multi-pair cards state a conflict rule (no long and short in the same currency); one screen job holds all pairs. Never the news calendar as an entry signal.
- **New data first (user, 2026-11-19: "Yes, all three").** **At least 1 of a run's cards** (from 2026-11-20, with at most 2 cards a run; was 2 of 3) use the inputs above (context symbols, outside series, currency indices) on h1 or slower decision bars with holds of a day or more: positioning (COT levels or ≥ 52-week percentiles), the VIX term structure and VVIX / SKEW / OVX / GVZ, yields and curves (`dgs:*`, `rates:*`), real yields and breakevens, the broad dollar, the Fed balance sheet, currency strength, lead-lag between markets. These cards may also count as the open-family card or the open slot. Why: of the 12 screened cards that used these inputs, 10 were positive before costs (median +0.025 R) and 4 cleared their costs, against 7 of the other 59. Twelve is a small sample and part of the gap is their longer holds, so this is a steer, checked again at the week-6 review. Not a licence to re-skin: a card that only swaps the input series of an idea with a result is a variation of that idea. The institutional-schedule catalogue below stays open, at most 1 card a run, and only under the hold floor.
- Details: `engine/STRATEGY-API.md`; the look-ahead reviewer's check 9 applies.

**Theme: institutional-schedule catalogue (user, 2026-11-17: "add all four").** Flows that recur on a known clock, not retail patterns.
Work through this list, at most one card per schedule, mechanism first (who must trade at that time, why it persists, when it fails):
- **FX fixes:** WM/R London 4pm (16:00 London), ECB reference rate (14:15 CET), Tokyo fix (09:55 JST), the FX options New York cut
  (10:00 New York), the Tokyo cut (15:00 JST). **Gotobi days** (the 5th, 10th, 15th, 20th, 25th and month-end in Tokyo, rolled to the
  previous business day; the module computes them from bar timestamps and states that Japanese holidays are not in the data).
- **Expiries and rolls:** US equity-options expiry weeks (declare both `calendar:monthly_expiry` and `calendar:quarterly_expiry`: the
  monthly one excludes Mar / Jun / Sep / Dec), quarterly index rebalance and roll (`calendar:index_roll`), commodity futures roll windows.
- **Month, quarter and year ends** beyond 1011 (red): e.g. the FX month-end fix demand, Japanese fiscal year-end (March), the US
  quarter-end window dressing; never a re-skin of a red idea.
- **Already tested (red, final; don't re-card the family):** 1001 oil settlement window, 1011 month-end balanced-fund rebalance,
  1016 US close-auction pressure, 1022 PBoC fix repricing. 1007 (monthly opex dealer hedge flow) exists: check it before any expiry card.
- Never the news calendar as an entry signal; a schedule is a clock or a rule-derived date, not an event release.
