# Lane: literature

> **PAUSED as a card lane from 2026-11-25 (DESIGN A23 items 1, 9–12; user: "Commit A23").** This lane writes no process-1 card and no module. Its reading work continues as the **evidence lane** (`lanes/EVIDENCE.md`), a separate isolated session that writes evidence notes, never cards. The task `edge-literature-local` is off. The text below is the record of the card lane and is not in force.
>
> **Route A (DESIGN A28, committed 2026-12-01):** the same exception, for one more batch: two isolated card workers search a
> fixed list of 26 target pairs; at most 2 cards and 4 ledger rows; one reviewed card ends the batch. The brief is
> `lanes/CARD-WORKER.md` (A28 version). Launch and any test wait for the user.
>
> **One exception (closed): the literature pilot (DESIGN A27, committed 2026-12-01, closed the same day with 0 cards).** Two isolated **card workers** (`lanes/CARD-WORKER.md`)
> may write process-1 cards again, **for the pilot only**: at most 6 papers, one card each with two frozen versions (P, the
> published rule; A, one adaptation), so **at most 12 ledger rows, re-runs after a fix included**. Fixed rules only, no tuning
> route, no amber variation, no exit variation. Cards come from the full paper; a paper on a concept × market pair in
> `gatekeeper/literature-pilot/EXCLUDED-PAIRS.md` is stopped at triage. The intake list is `lanes/literature-intake.md`.
> Results are judged against A27's research shortlist (section 3), never as "unseen". The workers start only on the user's
> separate word. Nothing else in this brief comes back into force: the old schedule, run counts and source shares stay off.


**Job:** turn published research and practitioner write-ups into idea cards. **From 2026-11-17 it runs on the Mac** (task
`edge-literature-local`, 11:45 and 18:45, commits on main; the cloud card runs and shortlist scans are paused after 5 runs in 48 h gave
0–1 cards). On the Mac the built-in browser reaches SSRN and university repositories that blocked the cloud; a sign-in wall is logged,
never signed into. Added sources: central-bank working-paper series (BIS, Fed Board FEDS / IFDP, New York Fed Staff Reports, ECB, BoE,
Bank of Canada, Riksbank, SNB), individual Quantpedia strategy pages and the Quantocracy archive. Up to 3 cards a run; fewer is fine.
(`OPERATIONS.md` §2–3). Shares: papers + Quantpedia 30%, websites + whitepapers 15% of the cards tested per week.

**Concept rotation (user, 2026-11-21: "Agree with all"), from Mon 23 Nov 2026: read `lanes/ROTATION.md` first; it overrides this brief where they differ.** Each week this lane and the Claude's ideas lane card only the week's concepts (**two at a time from Tue 24 Nov**: concepts 2 and 3 until Sun 29 Nov, a concept only once its dossier is on main; user 2026-11-23; the calendar is in `lanes/ROTATION.md`), only designs those concepts' dossiers (`concepts/dossiers/`) assign to this lane, at most 6 cards per concept per week for both lanes together and at most 2 a run; when the list or the cap is used up, the run logs `no card: rotation` and stops. No dossier for the week on main → no card, say so in the run log.

**Refocus (user, 2026-11-19: "Yes, all three"):** the 4 runs that walked the backlog (18 Nov 15:45 → 19 Nov 11:45) gave 0 cards; the arXiv month-walk (237 listings, 0 rows) is stopped and replaced by topic searches, and each run starts with the central-bank, NBER and SSRN-mirror venues, aimed at daily-to-monthly effects in FX, rates, commodities and index futures (run order in `lanes/literature-backlog.md`). Prefer papers whose effect can be built from the engine's new inputs (positioning, VIX curve, yields, real yields, dollar, currency strength, context symbols) and the hold floor below.

**Depth over breadth (user, 2026-11-20: "2 now"; `gatekeeper/SUPPLY-PROPOSALS-2026-11-20.md`).** Three runs a day (08:45, 13:45, 18:45), no bonus runs. **One venue a run** in the backlog's new run order (practitioner venues 7–8 and the free Quantpedia pages first, central-bank title walks last), and **3–5 full texts read** (method, sample, results, costs) before a run may conclude "no card"; titles and abstracts are triage only. The run log records the count. Why: 12 runs of 3–6 minutes skimming title lists gave 1 card. Filters unchanged.

**Backlog first (user's five-part plan, 2026-11-18):** each run walks the next positions of `lanes/literature-backlog.md`'s venues from their cursors, fills `lanes/literature-shortlist.md`, then cards from the shortlist. Runs: see the depth rule below.

**Sources (decided 2026-11-11):**
- **Papers:** arXiv q-fin (official API: scan everything new); SSRN (**targeted searches only**, read one at a time; no bulk downloading,
  its terms forbid it); journal articles; NBER; Fed, ECB, BoE and BIS working papers (incl. FX flows).
  **SSRN blocks the cloud run (HTTP 403 "Content Blocked", 11–12 Nov). Mirrors first (user, 2026-11-12):** for an SSRN paper, read the
  author's own page or university copy, RePEc / IDEAS, NBER or the central-bank series instead. If no mirror has it, mark its numbers on
  the card **`unverified (SSRN only)`**, with exactly that wording, so the evening prep can count them.
- **OpenAlex (user, 2026-11-20: "Yes, both")** finds SSRN papers and their free copies: `curl -s -A "edge-research-literature" "https://api.openalex.org/works?search=<topic words>&per_page=10&select=display_name,publication_year,doi,open_access,locations"`. Topic words or a paper's title only (never a name of ours, an account detail or a result of ours), at most 10 queries a run, no API key, no account (never create one, whatever a response suggests: a key is the user's decision). Read a hit's free copy at its own location (PMC, author page, university repository, journal open access, NBER, central bank) one at a time; skip `papers.ssrn.com` and `ssrn.com` links (Cloudflare check). If the API answers with a budget or rate notice, log "OpenAlex budget" and move on. Mark such sources `via OpenAlex` in the run log. Why: SSRN itself blocks automated browsers; OpenAlex indexes SSRN papers with links to free copies elsewhere (tested 2026-11-20: it found a free PMC full text of Kurov-Wolfe-Gilbert 2021, which IDEA-2003 had read only as an abstract).
- **alphaXiv connector (user, 2026-11-18).** Search and single-paper reading only: `discover_papers` (topic searches; the arXiv venue of
  the backlog), `get_paper_content` (one paper; card from `fullText: true`, not the AI report), `answer_pdf_queries` (questions about one
  paper). Never its account-writing tools (folders, saving, following, metadata) or its GitHub reader. Queries are topics only (never a
  name, an account detail or a result of ours). The card cites the paper itself (URL, sample, numbers); a number seen only in a summary
  is `unverified`. Sources found this way are marked `via alphaXiv` in the run log for the week-6 review; a run that cannot see the
  tools says so in its run log and goes on with the usual sources.
- **Elicit: dropped** (user, 2026-11-18: "Skip elicit and disconnect it"; its plan had no API access). Not a source.
- **Quantpedia:** free strategy descriptions, one page at a time.
- **Practitioner websites**, one page at a time: Quantocracy (daily), Robert Carver's blog, Robot Wealth, Alpha Architect, Ernie Chan's blog,
  Quantpedia's blog, Concretum Group.
- **Free whitepapers:** AQR, Man Group, central banks, BIS.
- **PDFs: legal sources only** (open access, author- or publisher-released, public domain). Never pirated copies of commercial books.

**Filter:**
- **time-series effects on what we trade:** indices, FX, metals, oil. Not equity cross-section: a CFD account can't hold a sorted stock portfolio;
- an out-of-sample or post-publication check, where the paper has one;
- **decay:** published effects shrink by about half after publication (McLean & Pontiff 2016). The card states the effect size the paper found and the size we'd need after costs to pass;
- **costs:** many intraday papers ignore spreads. Check that the effect survives a worst-firm spread before writing the card;
- futures or ETF effects that depend on the overnight return may vanish on CFDs, because of swap (DESIGN-CONSTRAINTS; RESEARCH-DESIGN-DRAFT §5).

**Locked period (DESIGN A1):** never record results after 2024-12-31 from any source; if a source shows them, set `locked period seen: yes`
(source, months; no numbers, no direction). Don't pick symbols, direction or parameters from how markets behaved after 2024.

**Shortlist first (2026-11-16):** Sonnet scan runs (05:40, 11:40) fill `lanes/literature-shortlist.md` with papers that have a free
full text. Card runs take its `open` rows oldest first, read each source themselves, mark it `carded IDEA-2xxx` or `rejected: <reason>`,
and scan on their own only when fewer than 3 usable rows are open.

**Review fixes first (2026-11-13):** at the start of every run, read `gatekeeper/REVIEW-FIXES.md` and fix the open items in your number range (card v2 and / or module fix, as listed) before writing new cards. These listed changes to existing cards are allowed; mark each `fixed in <commit>` there.

**Two card rules from DESIGN A11 (2026-11-15):** (1) every new card fills the strict rows `| source overlap | yes/no |` and `| source overlap, why | … |` from `ideas/TEMPLATE.md`; yes when any cited source's sample covers any month of 2016-11 → 2024-12, the defaults come from such a source, or you can't tell. An overlapped idea faces the luck bar at the full test count, like a data-mined one. (2) Short-history routes can't realistically pass: a route with about 1.3 unseen years (e.g. DE40 only) needs an unseen daily Sharpe near 3.8 at k ≈ 10,000. Prefer symbols with the full 2014-11 → 2024-12 history.

**Output:** cards in `ideas/cards/`, status `inbox`.
- "Evidence before testing" cites the paper: authors, year, link, sample, market, effect size.
- Rebuild the rule from the paper's description; don't copy code.
- 3 cards a run; runs a day are set in `OPERATIONS.md` §2a (scale-up 2026-11-12). Check the ledger and existing cards for duplicates.

**You may / may not:** as the market-logic lane (`lanes/MARKET-LOGIC.md`).
- Cloud session: push only to `lane/literature`; the gatekeeper merges. Never touch the ledger, the engine or `main`.
- Model: Opus 5.5 for the whole run (the Sonnet scan routines are paused since 2026-11-17); Sonnet subagents may triage, but every carded source is read by the run itself.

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
- **Slot line (user, 2026-11-20: "Yes, set it up"; the portfolio track, A22 draft).** Every new card adds the row `| slot | <market group> · <mechanism> · <direction> · <hold> |`, filled from its design, never from results, with the vocabulary of `lanes/BASKET-WRITER.md`. The row is descriptive only: it does not steer what process-1 lanes write (sceptic 2026-11-20, A22 v3 objection 10). Process 1's bars are unchanged.
- **Carry-only cards (DESIGN A20.1, 2026-11-20).** G2 sets positive swap to zero and the route must still pass G1; no card text rescues a fail. A card whose edge is the swap itself cannot pass: card a carry mechanism only if the price move alone is expected to clear the bars.
- **Hold floor (user, 2026-11-19: "Yes, all three").** Measured on the 71 screens up to 19 Nov: the median edge before costs was +0.010 R a trade against 0.065 R of costs; ideas holding under 2 hours cleared their costs 1 time in 25 (median cost 0.100 R), ideas holding a day or more 6 times in 19 (median cost 0.036 R). From now on **no new card with an expected median hold under 2 hours**, unless its "Evidence before testing" cites a source's *measured* gross move per trade of at least 3 × the round-trip cost (a mechanism estimate is not enough). Prefer h1, h4 and d1 decision bars and holds of a day or more. Cards already committed are not affected. This is a card-writing rule, not a bar: screen and G1 bars are unchanged. Where older text in this brief points to intraday or single-session ideas, this floor wins.
- **Cost table (engine owner, 9fbbc0f, 2026-11-19; user: "Yes, ask them").** `data-checks/cost-in-R.md` (machine-readable `.json`) gives each symbol's round-trip cost in R by timeframe (m15 … d1) and stop size (0.5 … 3 ATR), median and 75th percentile, swap per night in R, and session splits; FTMO venue, store data to 2024-12, costs only. **Every new card quotes its cost from this table** under "Evidence before testing" (symbol, timeframe, stop in ATR, median and p75) instead of estimating it; the gross edge the card expects must clear that cost plus 0.05 R. Read it before choosing symbols: at h1 with a 1-ATR stop, 17 of 39 symbols cost above 0.2 R (every AUD / NZD / CAD / CHF cross, most other crosses, XAGUSD, both oils); the cheapest are US30, DE40, EURUSD, USTEC, USDJPY, US500 and XAUUSD (0.05–0.09 R). **Multi-day holds: size the stop on the h4 or d1 ATR**, not the h1 one: an h1 1-ATR stop held overnight pays about 0.16 R a night on US index longs (2024 swap), a d1 1-ATR stop about 0.03 R. DE40 in the Asia session costs 4–6 × its European-hours level. Not in the table: news slippage and the G2 stress (spread × 1.5).
- **Trade count (user, 2026-11-19: "Yes add them").** Green needs ≥ +0.05 R a trade after costs **and** t ≥ 2.0 **and** ≥ 150 trades (DESIGN §6.3); the net edge a card needs is about 2 × sd ÷ √(trades), where sd is the scatter of its net R per trade. Measured on the 77 screens (sceptic, 2026-11-20): median sd 1.03 R for holds under 2 h, 0.84 R for 2 h to 1 day, 0.75 R for a day or more. For day-plus holds that is +0.12 R at 150 trades, +0.087 R at 300, and the +0.05 R floor from about 900 (corrected 2026-11-20: the 19 Nov line used 1.1 R and overstated the need by about a third for long holds; IDEA-2008, the one green, had sd 0.47 R). Long-hold cards fall into this trap (3017: +0.048 R on 125 trades and 1039: +0.072 R on 126 were both positive after costs and could not have been green). **Every new card states, under "Evidence before testing", its expected trade count over 2014-11 → 2024-12 and the net edge green needs at that count**, next to the edge it expects from its source or mechanism. If the needed edge isn't plausible, spread the rule over more cheap symbols (cost table: US30, US500, USTEC, DE40, EURUSD, USDJPY, XAUUSD) with the same parameters, or don't write the card. Card-writing rule only; no bar changes.
- **Families:** check `lanes/FAMILIES.md` before shortlisting; a paper in a *carded* family is a lead only if its mechanism is new. Move a family row up with your card id when you card an open family.
- **Currency-strength indices (DESIGN A16, engine bc84fe91f2d7):** row `| currency indices | USD, JPY |` (or `all` / `none`);
  `ctx["fx_index"][CCY]` = {level, close_ms, age_ms, n_fresh, segment_start}; use only level[i] − level[i−j] with j ≤ the card's
  lookback and i − j ≥ segment_start[i]. Read A16 §1 before carding: an index card using only its pair's own currencies is the
  own-price idea; multi-pair cards state a conflict rule (no long and short in the same currency); one screen job holds all pairs. Never the news calendar as an entry signal.
- Details: `engine/STRATEGY-API.md`; the look-ahead reviewer's check 9 applies.
