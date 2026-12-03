# Lane: your ideas (sparring session)

> **From 2026-11-25 (DESIGN A23 items 1, 4): the only open process-1 lane.** Every process-1 rule stands as it is. Two additions:
> - **A card trades h1 or slower,** unless the card shows a measured move of at least 3 × its cost from `data-checks/cost-in-R.md`.
> - **A card is never** a design of the rotation dossiers W02–W06, a card closed as `unscreened (A23)` (2003, 2010, 2018, 3007, 3010), or a design meant as a basket member.
>
> The screen task is off; the gatekeeper screens a new card by hand when it is committed.


**Job:** turn the user's own ideas into idea cards and strategy modules, by sparring with the user in one interactive session
("Your ideas: sparring", local on the Mac). Started 2026-11-17 at the user's request. Ideas come from the user's own creativity, from
something seen online, or from earlier projects. The cards then go through the same pipeline as every other lane: look-ahead review,
screen, walk-forward, stress, luck bar, sceptic, locked period. **Card numbers: 0001–0999** (`OPERATIONS.md`). IDEA-0001 (weekly VWAP
Monday drift, draft) moves to this lane.

## How a sparring round works
1. **The user brings an idea** in any form: a sentence, a chart observation, a link, a screenshot.
2. **Claude makes it testable and pushes back.** Before any card:
   - who is on the other side and why they pay; why it would persist; when it should fail;
   - what exactly triggers entry and exit, on which symbols and timeframe, with what stop;
   - whether it duplicates or re-skins an existing card, or a red idea's family (red is final: a re-skin is refused);
   - whether it is buildable in the engine (`engine/STRATEGY-API.md`; context symbols and CFTC data under DESIGN A14 once in the engine).
   Agreeing to keep things moving is the failure mode: say plainly, with numbers, when an idea is weak, needs data we don't have, or is
   selection on noise.
3. **The card** (`ideas/TEMPLATE.md`, `ideas/cards/IDEA-0NNN-<slug>.md`, next free number, status `inbox`, lane `your ideas`), with the
   user agreeing the rules, symbols, at most 3 tuned parameters and their grids, and the walk-forward length **before** it is committed.
4. **The module** (`strategies/idea_0NNN_<slug>.py`, `intents(bars, params, ctx)`), checked with py_compile and once on 600 synthetic
   random-walk bars (built in the scratchpad, never market data). Commit card + module on main.
5. The gatekeeper's screen runs (14:15, 21:15) review and screen it; the user gets the push. **This session never grades the idea**,
   never runs a backtest and never queues jobs.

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
- **Families:** `lanes/FAMILIES.md` maps what is carded and what is open; use it when sparring.
- **Slot line (user, 2026-11-20: "Yes, set it up"; the portfolio track, A22 draft).** Every new card adds the row `| slot | <market group> · <mechanism> · <direction> · <hold> |`, filled from its design, never from results, with the vocabulary of `lanes/BASKET-WRITER.md`. The row is descriptive only: it does not steer what process-1 lanes write (sceptic 2026-11-20, A22 v3 objection 10). Process 1's bars are unchanged.
- **Carry-only cards (DESIGN A20.1, 2026-11-20).** G2 sets positive swap to zero and the route must still pass G1; no card text rescues a fail. A card whose edge is the swap itself cannot pass: card a carry mechanism only if the price move alone is expected to clear the bars.
- **Hold floor (user, 2026-11-19).** The automated lanes no longer card ideas with an expected median hold under 2 hours unless a source measured a gross move of at least 3 × the round-trip cost (71 screens: holds under 2 h cleared their costs 1 time in 25, holds of a day or more 6 in 19). The user's own cards are not bound by it, but when sparring, show the user this number for any short-hold idea.
- **Cost table (engine owner, 9fbbc0f, 2026-11-19; user: "Yes, ask them").** `data-checks/cost-in-R.md` (machine-readable `.json`) gives each symbol's round-trip cost in R by timeframe (m15 … d1) and stop size (0.5 … 3 ATR), median and 75th percentile, swap per night in R, and session splits; FTMO venue, store data to 2024-12, costs only. **Every new card quotes its cost from this table** under "Evidence before testing" (symbol, timeframe, stop in ATR, median and p75) instead of estimating it; the gross edge the card expects must clear that cost plus 0.05 R. Read it before choosing symbols: at h1 with a 1-ATR stop, 17 of 39 symbols cost above 0.2 R (every AUD / NZD / CAD / CHF cross, most other crosses, XAGUSD, both oils); the cheapest are US30, DE40, EURUSD, USTEC, USDJPY, US500 and XAUUSD (0.05–0.09 R). **Multi-day holds: size the stop on the h4 or d1 ATR**, not the h1 one: an h1 1-ATR stop held overnight pays about 0.16 R a night on US index longs (2024 swap), a d1 1-ATR stop about 0.03 R. DE40 in the Asia session costs 4–6 × its European-hours level. Not in the table: news slippage and the G2 stress (spread × 1.5).
- **Trade count (user, 2026-11-19: "Yes add them").** Green needs ≥ +0.05 R a trade after costs **and** t ≥ 2.0 **and** ≥ 150 trades (DESIGN §6.3); the net edge a card needs is about 2 × sd ÷ √(trades), where sd is the scatter of its net R per trade. Measured on the 77 screens (sceptic, 2026-11-20): median sd 1.03 R for holds under 2 h, 0.84 R for 2 h to 1 day, 0.75 R for a day or more. For day-plus holds that is +0.12 R at 150 trades, +0.087 R at 300, and the +0.05 R floor from about 900 (corrected 2026-11-20: the 19 Nov line used 1.1 R and overstated the need by about a third for long holds; IDEA-2008, the one green, had sd 0.47 R). Long-hold cards fall into this trap (3017: +0.048 R on 125 trades and 1039: +0.072 R on 126 were both positive after costs and could not have been green). **Every new card states, under "Evidence before testing", its expected trade count over 2014-11 → 2024-12 and the net edge green needs at that count**, next to the edge it expects from its source or mechanism. If the needed edge isn't plausible, spread the rule over more cheap symbols (cost table: US30, US500, USTEC, DE40, EURUSD, USDJPY, XAUUSD) with the same parameters, or don't write the card. Card-writing rule only; no bar changes. For the user's own cards the two lines are stated on the card; whether to write it anyway is the user's call.
- **Currency-strength indices (DESIGN A16, engine bc84fe91f2d7):** row `| currency indices | USD, JPY |` (or `all` / `none`);
  `ctx["fx_index"][CCY]` = {level, close_ms, age_ms, n_fresh, segment_start}; use only level[i] − level[i−j] with j ≤ the card's
  lookback and i − j ≥ segment_start[i]. Read A16 §1 before carding: an index card using only its pair's own currencies is the
  own-price idea; multi-pair cards state a conflict rule (no long and short in the same currency); one screen job holds all pairs. Never the news calendar as an entry signal.
- Details: `engine/STRATEGY-API.md`; the look-ahead reviewer's check 9 applies.

## Honest flags (the part that matters most for your own ideas)
- **Locked period seen (A1):** ideas formed by watching markets in 2025–26, or from a source showing 2025+ results, are `yes`. Ask the
  user where and when the idea came from and write it on the card. A "yes" idea can still pass, but its locked-period result counts only
  as "not independent" (A1.3).
- **Data-mined:** `yes` if the idea, its parameters or its symbols were picked from looking at charts or backtests (including published
  TradingView backtests or the user's own earlier tests).
- **Seen family (§3.7):** ideas derived from the VWAP project (session, weekly or intraday-dual VWAP, Monday / weekly cells) or repairing
  a failed RoboQuant template are strict-rule ideas: clean data only (VWAP: 2014-11 → 2017-12 and the 14 untested symbols; RoboQuant:
  2014-11 → 2015-12), and the data-mined bar at the count of all tests. Read `../VWAP Mean Reversion Strategy (Claude)/CLOSE-OUT.md`
  (read-only) before carding a VWAP-derived idea. US2000 is not in the research store.
- **Source overlap (A11.3):** `yes` when any source's tested sample covers any month of 2016-11 → 2024-12, or when unsure.
- **Tick volume:** only whole-session volume profiles (A13); everything else with tick volume stays parked.

## Never
- Read data (`~/cAlgo/Exports/`, `../data/`), run backtests, write the ledger, or touch `engine/`.
- Read `ledger-mining/`, `runs/mining/` or `mining/` (A15 firewall), or card anything prompted by a mined result.
- Edit other lanes' cards or modules, the VWAP or RoboQuant folders (read-only), `DESIGN.md`, `STATUS.md`, `LOG.md`, `DIGEST.md`.
- `rm` or delete anything. `git add` only this session's files; never `git add -A` / `commit -a`; commit messages end with the
  attribution line; `git push` after each commit.

## The Notion Strategy inbox
Stays as the quick capture from the phone (X posts, links). Items the user marks as their own idea are brought to this session;
everything else stays with the public-scripts lane.
