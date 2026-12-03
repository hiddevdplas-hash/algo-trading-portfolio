# Edge Research: design (v1, 2026-11-06)

> **Portfolio copy.** The working design of the Edge Research project as of 2026-12-03, including its dated addenda A1–A30 (A19, A21 and A29 were drafted and never put in force). References to private planning files (capital plan, firm rulebook, venue models, logs) point to documents that are not included here. One line about specific personal trading accounts, one local file path and the own-money figures are removed or neutralised; nothing else is edited.

**What this is.** How Edge Research finds, tests and hands over strategies for the CFD prop plan (`CFD-PORTFOLIO-PLAN.md` §0).
It replaces `RESEARCH-DESIGN-DRAFT.md`; the user's decisions there (§8) are carried over unchanged.

**How to read it.** Each rule is marked:
- **[D]** decided by the user (date in `RESEARCH-DESIGN-DRAFT.md` §8 or `CFD-PORTFOLIO-PLAN.md` §0);
- **[P]** proposed by Claude and not yet decided. Every [P] is listed in §13, and is decided **before the first real idea is tested**.

**Change rule.** A rule that governs a result is changed only by a dated addendum at the end of this file, committed **before** the run it
governs. A rule is never changed for an idea whose result has already been seen.

---

## 1. Goal and what success looks like
- **Goal:** 4–8 strategies whose daily P&L is uncorrelated, that fit the core six firms' rules, ready for the first evaluation in early 2027.
  A new strategy is judged on what it adds to the pool, not only on its own numbers.
- **Success at each stage:**
  - **Week 1:** engine, ledger, cost table and locked period in place; random-strategy check run; bars frozen and reviewed by the sceptic.
  - **Weeks 2–8:** a steady flow of idea cards through the pipeline, with the batch pass rate compared against the random-strategy rate.
  - **First candidates:** strategies that pass the locked period, go to the cTrader check, the firm feed check and the 1-week bot test.
- **Failure is a valid outcome.** If nothing beats the random-strategy rate, the report says so plainly, and nothing is bought (the buying plan
  says nothing is bought until edges and a portfolio exist).

## 2. Lessons this design is built on
| lesson | source | where it lands here |
|---|---|---|
| Heavy optimisation fitted noise: in-sample vs out-of-sample correlation −0.13, −398 R over 147 OOS files | VWAP close-out | §6 simple first, three optimisation rules, test counting |
| Lucky passes grow with the number of tests: after 1,000 zero-edge tests the luckiest looks better than a real strategy | draft §1 | §7 ledger, §8 random-strategy check |
| In-sample showcases don't survive: 0 of 10 RoboQuant templates passed | RoboQuant STATUS | §5 public-scripts lane, highest bar |
| Tick volume isn't futures volume (VWAP and IVB conversions failed) | RoboQuant | volume-based ideas parked (§5) |
| The Python replica was ~100× faster than cTrader, and matched it trade for trade | VWAP `tools/fastbt` | §4 engine, referee runs |
| cTrader runs by hand were the bottleneck | VWAP close-out | cTrader only for referee runs and finalists |
| A "self-improving" loop that adds filters after seeing results is noise-fitting | review of a social-media post, 2026-11-06 | §6 amber budget, look-ahead review, no live re-tuning |

## 3. Data
### 3.1 Sources and periods
- **Research data [D]:** IC Markets tick exports, `~/cAlgo/Exports/fastbt-ic-tick/` (42 symbols, 2014-01 → 2026-11-05, 193 GB), checked in
  `data-checks/IC-TICK-CHECK.md`.
- **Research period [D]: 2014-11-01 → 2024-12-31.** The shared hole of 10–19 Oct 2014 stays out.
- **Locked period [D]: 2025-01-01 onwards** (about 22 months today; later data is locked too). Only the gatekeeper opens it, once per
  candidate (§9).
- **Firm feeds:** FTMO tick exports (`~/cAlgo/Exports/fastbt-ftmo-tick/`, 12 symbols) for costs and the firm feed check. Other firms' feeds when they become relevant.

### 3.2 Symbols [D]
**The 39 that all core firms publish:**
- 28 G8 FX pairs;
- indices: US500, USTEC, US30, DE40, JP225, UK100, EU50 (IC: STOXX50);
- metals: XAUUSD, XAGUSD;
- oil: WTI (XTIUSD), Brent (XBRUSD).

AUS200, FRA40, HK50 and US2000 are data only. Each idea card declares its own short symbol list, with a reason. More symbols means more tests (§7).

Four independent exposures (`DESIGN-CONSTRAINTS.md`, CFD plan §E3): **equities, USD, metals, oil.** Start with one two-sided strategy per exposure.

Short histories: DE40 starts 2021-09 (about 3 research years), oil 2017-07. Thin months are listed in the data check.

### 3.3 Data quality rules (in the loader, not left to each strategy)
1. **Crossed ticks** (ask < bid) are dropped for fills. FX 2017–2019 crossings of −0.1 pip are treated as zero spread.
2. **FX May–July 2015 is quarantined.** An idea that trades FX shows its result with and without those months. If it passes only with them, it fails.
3. **Thin months** from the data check are flagged on every result that uses them.
4. **h2 / h4 bars** don't line up with UTC multiples in cTrader (anchor unknown). Use the exported h2 / h4 bars or avoid them; never build them in Python until the anchor is known.
5. **Signals use cTrader's exported bars** (what the cBot sees). **Fills use ticks** (bid / ask). Bars of other timeframes are built from exported m1 (checked 100% on m5–h1).

### 3.4 Research store [D 2026-11-08]
Reading 193 GB of csv.gz for every run is far too slow, and mirroring every tick uncompressed won't fit (294 GB free).
- **Research store:** `~/Projects/Algo Trading/data/ic-research-2014-2024/`, outside the repo.
  - Per symbol: exported bars (m1 → h4) as numpy arrays.
  - Ticks per symbol-month, compressed (time and price deltas, zstd).
  - **Only 2014-11-01 → 2024-12-31 is converted.** The locked period is not in the research store at all, so a research session can't read
    it by accident.
- **Target:** ≤ 80 GB, a month of ticks decompressed in under 1 second. Measured on EURUSD and XAUUSD first.
  - **Fallback if it doesn't fit:** ticks are kept only for bars where an order level is touched, and m1 bid / ask bars are used elsewhere.
- **The raw exports stay where they are** (the shared rule: trash only after an archive is verified, and only on the user's word).

### 3.5 Costs [D 2026-11-08]
- **Research on IC prices; judged on FTMO's costs; IC's costs shown alongside** (user, 2026-11-08; replaces "worst firm" and the ×1.25 guess).
- **One simulation per run, at FTMO costs:**
  - fills use IC's bid / ask plus FTMO's extra spread, because a wider spread can hit a stop that IC's spread wouldn't;
  - each trade carries two cost lines, IC and FTMO, and the ledger stores both;
  - **pass or fail uses FTMO's number only.** IC's is information: cost sensitivity, which symbols suffer, a cheaper venue later. It is slightly approximate (the trades are FTMO's).
- **Cost table v1** (`engine/costs.json`, part of the engine hash):
  - **spread, FTMO:** IC's real tick spread at that moment, plus a per-symbol add-on = (FTMO median − IC median), by hour of day where FTMO data shows a pattern.
    FTMO's data starts 2020-04, so before that the add-on assumes FTMO's markup over IC stayed the same (flagged);
  - **spread, IC:** IC's real tick spread;
  - **commission:** each venue's published rate. **FTMO FX confirmed 2026-11-10: $5.00 per lot round trip** (test trade on the FTMO trial,
    1 lot EURUSD: price result −$7.00, net −$12.00; statement `~/cTrader/Statements/Spotware/<statement>`);
  - **swap:** modelled from past central-bank rates (the rate gap between the two currencies, or the benchmark rate for indices and gold),
    plus each venue's markup fitted on today's swaps across all symbols. The fit's quality is reported: one consistent markup = credible; arbitrary per-symbol values = weak, said so.
    **Oil:** today's rate, flagged (its swap follows the futures curve, not rates);
  - **slippage:** 0 on limit orders; on stop and market orders, one extra spread at the 5 minutes around high-impact news.
- **Stress runs (G2):** spread × 1.5; swap × 1.5 for classes B and C; **positive swap set to zero** (no strategy may pass on carry income alone; a carry idea must say on its card why the carry persists).
- **FTMO measured on 12 symbols.** The other 27 research symbols get the add-on of the most similar measured symbol, flagged, until the user exports them from FTMO's cTrader (`runlists/FTMO-EXPORTS-27.md`, the referee evening).
- **The other five firms** may be dearer on some symbols: that is caught by each firm's feed check (G3) before money goes in.

### 3.6 News calendar and news modes [D 2026-11-08]
**The calendar** (built once, in the engine week, before the random-strategy check):
1. **Events:** the union of every core firm's high-impact sources: FTMO's restricted list, FundingPips' dashboard list, ForexFactory
   high-impact (Instant Funding, BrightFunded, Aqua), FXStreet high-impact (Instant Funding), Myfxbook high-impact (Aqua). **Today's** event
   types are applied to the whole history: strategies trade under today's rules. Each event is tagged with the firms that restrict it.
2. **Dates and times** from the official release archives (statistics agencies, central banks, EIA), back to 2014-11. A public ForexFactory
   history only as a cross-check (any such dataset is itself scraped; licence unclear). Unscheduled events (emergency cuts) are left out:
   no cBot can filter them live either. The VWAP calendar (2018 →) is copied, not edited.
3. **Window, research standard:** **T−6 → T+6 min** (wider than FTMO ±2, Instant Funding ±4, the others ±5). Each firm's own window is
   used only in the firm simulation (§10), never to judge research.
   **Speeches, press conferences, testimony** (user's method, 2026-11-08): block from T−6 until 5 min after the **end**.
   - Event names come from ForexFactory and the FundingPips dashboard; start times from official sources.
   - End times from the official record where it exists (Fed and ECB press-conference videos and transcripts, Congress hearing records,
     official speech videos); each event marked "official" or "assumed".
   - Where none exists, a conservative default: **60 min** for speeches and press conferences, **3.5 h** for testimony. A longer block only
     removes trading time; it never lets a forbidden trade through.
   - Collected at a normal pace from the official sites in the engine week, before any result.
   **Firm calendar time vs official time** (user, 2026-11-08): firms judge by **their own reference calendar** (ForexFactory for Instant Funding,
   BrightFunded, Aqua; their own for FTMO and FundingPips), not the official time.
   - **Live (cBot):** the window is the **union** of the firm's calendar time and the official time. The earlier opens it, the later closes it.
   - **Research:** official actual times (ForexFactory's history can't be used). Events without a fixed time (Bank of Japan decisions,
     speeches without a fixed start) get a window covering their **whole usual release range plus the actual time**, not ±6 around one minute.
     The trading time this removes is reported.
   - **One check while building:** compare a few current weeks of ForexFactory with the official times. Event types whose times don't
     match to the minute get the wider window too. Holiday shifts (e.g. oil inventories moved a day) come from the official schedule.
4. **Symbols an event blocks:** the currency's FX pairs; USD also gold, silver and US indices; EUR also DE40 and EU50; GBP UK100; JPY JP225;
   oil inventories WTI and Brent.
5. **Tiers:**
   - **Tier 1:** rate decisions of the eight central banks (Fed, ECB, BoE, BoJ, BoC, RBA, RBNZ, SNB), US CPI, US jobs report (NFP),
     FOMC and ECB press conferences;
   - **Tier 2:** every other event in the union.

**News modes:** every run computes all four, with the same rules and parameters:
| mode | tier 1 | tier 2 | used by |
|---|---|---|---|
| **M0** | free | free | the raw edge |
| **M1** | flat at T−6 (unless far-stop), no entries until the window ends | free | Fintokei, firms without a tier-2 rule |
| **M2** | flat (unless far-stop) | **hold without target:** no entries; target removed in the window, stop kept; after the window, close at market if price is past the target | FundingPips, BrightFunded, Aqua; FTMO and Instant Funding evaluations |
| **M3** | flat (unless far-stop) | **flatten** at T−6 (unless far-stop), no entries until T+6 | FTMO and Instant Funding funded |

- **Release slippage** comes from the ticks in every mode (a stop fills at the first real tick past it), plus the buffer of §3.5 for
  firm fills worse than IC's quotes.
- **Discovery is judged on M0:** quick screen and amber variations. All four modes are computed and shown from the first run.
- **News flag (6):** a strategy keeping **less than half its M0 profit in M3** is a news strategy: not for funded accounts with a news rule.
  Shown at every stage.
- **Rule A, robust parameters:** in tuning and in each walk-forward training window, a parameter set is scored on the **worst** of M0, M2 and M3
  (neighbourhood average, §6.6). One fixed rule, not an extra look.
- **Rule B:** one parameter set for all firms; never tuned per firm.
- **Rule C, firm eligibility:** a strategy is eligible at a firm **if and only if** it passes the walk-forward bars in that firm's mode. It is never re-run,
  re-tuned or re-argued for a firm it failed.
- **Rule D:** random strategies follow the identical rules. A random strategy eligible at **at least one** firm counts as a pass (§8), so the extra
  looks from several firms are priced into the bars.
- **Rule E:** every mode check is a ledger test, linked to its variant.
- **Far-stop exemption, part of M1, M2 and M3** (user, 2026-11-08, decided before any result): a position may stay open through a tier-1 or
  tier-2 window if, at T−6, its stop is further from price than **1.5 × the 99th percentile of the high-low range in that window**, for that
  symbol and event type, measured over 2014-11 → 2024-12. The target is removed for the window and the stop kept. After the window: close at
  market if price is past the target, otherwise the target goes back. Fixed engine rule, the same for every strategy, never tuned. The
  engine reports how often each strategy used it. Purpose: swing trades with a far trailed stop ride big releases instead of being forced out.
- **No stop or target changes inside a window** (user, 2026-11-08): the only changes are the target removal before the window (M2,
  far-stop) and putting it back after. Trailing pauses during the window.
- **Firm-specific exceptions are not used for eligibility** (user, 2026-11-08). Examples: FTMO doesn't block DE40 on euro events;
  FundingPips exempts trades opened ≥ 5 h before; BrightFunded exempts the target on trades held ≥ 48 h; Aqua caps instead of forbidding.
  The generic modes are stricter than every firm's exact rules, so a pass is valid at every firm using that mode. The firm simulation applies
  each firm's exact rules (and its own symbol mapping) **for sizing, daily limits and payouts only, never to make a strategy eligible.**
- **Live calendar** for the cBots: part of the cBot risk-engine work (CFD plan §0.2), with a snapshot of each firm's rules at purchase.
- Oil stays in research (user, 2026-11-08).

### 3.7 Families already seen on parts of the data [D 2026-11-08]
Two earlier projects looked at results on parts of this data. You can't un-know a result, and an idea born from it is selected on it,
so "ignoring what we saw" isn't enough for ideas **derived from** those projects. Unrelated ideas are not affected.

| project | what we saw | contamination | rule |
|---|---|---|---|
| **VWAP** mean reversion (session, weekly, intraday dual) | heavy optimisation 2018-01 → 2026-11 on its 26 symbols: which symbols, modes, days and settings worked | **strong** | ideas derived from it count **only clean data**: 2014-11 → 2017-12; the 14 research symbols VWAP never tested (EURCAD, GBPJPY, GBPCHF, GBPAUD, GBPNZD, AUDCHF, AUDCAD, NZDJPY, NZDCAD, CADJPY, CADCHF, CHFJPY, EU50, Brent), all years; and data from 2026-11-01 on |
| **RoboQuant** templates | 5 templates tested exactly as published, 2016 → 2026, no tuning, all failed | **weak** | **normal ideas**, including opening-range and session breakouts on USTEC / US500. Only an idea that repairs a specific failed template ("template X plus filter Y, because it lost in 2022") gets the strict rule: clean data = 2014-11 → 2015-12, untested symbols, data from 2026-11-01 on |

A strict-rule idea:
- says so on its card;
- has its walk-forward and locked-period results counted on the clean parts only;
- faces the data-mined bar at the count of all tests (§7);
- goes to the back of the queue.

## 4. Engine
### 4.1 What it must do
- **One generic engine** (`engine/`), not a strategy per file of kernel code.
  - The VWAP engine is used as a reference for fill rules and cTrader traps (`../VWAP…/tools/fastbt/RULES.md`). It is not extended, because it is VWAP-specific.
- **Strategy interface:**
  - a strategy module computes, from **closed bars only**, an order intent per decision bar: side, type (market / stop / limit), price,
    stop-loss, take-profit, expiry, exit rule;
  - the kernel makes an order live from the **first tick after that bar closes**, and simulates fills, stops, targets and time exits on ticks;
  - one position per strategy per symbol (no grids or pyramiding: the firms' rules ban grids).
- **Fills:**
  - buys at ask, sells at bid;
  - a stop or target fills at the first tick that crosses it, at that tick's price (gaps fill at the gap price);
  - when both are crossed by the same tick, the stop wins.
- **Sizing in research:** every trade risks **1 R**. Firm % risk, the risk ladder and daily guards are applied later, in the portfolio and firm simulation (§10).

### 4.2 Prop rules in every run [D principle, `DESIGN-CONSTRAINTS.md`]
Research runs with the funded rules on (the strictest), except news, which runs in the four modes of §3.6:

| rule | engine behaviour |
|---|---|
| strategy class A / B / C (card) | A: flat by 22:45 Amsterdam. B: flat before the weekend. C: may hold over weekends |
| no entries 22:45 → 00:15 Amsterdam | entries blocked |
| no entries ≤ 2 h before a close of ≥ 2 h | blocked, using the symbol's exported trading hours |
| news around high-impact releases | four news modes M0–M3 per run, tiers and windows as in §3.6 |
| no strategy may enter because news is coming | the look-ahead review checks that no rule uses the calendar to enter |
| hold time | share of trades under 2 min reported; above 10% → fail. Median hold ≥ 15 min reported |
| ≤ 10 trades per strategy per day, ≤ 2 orders per symbol per 60 s | extra signals dropped and counted |
| broker-side stop on every order | an order without a stop is refused |
| one direction per bloc across the book | checked at portfolio level (§10) |

Times are converted per bar with real time zones: Amsterdam and New York change clocks on different dates.

### 4.3 Trade log, from the first run [D, §8 item 11]
For every trade:
- times, side, prices, stop, target;
- risk, and R before and after each cost (spread, commission, swap, slippage);
- **MFE and MAE** in R;
- **exit reason**;
- **market context:** session, volatility percentile, trend state, news day, day of week, month;
- symbol, timeframe, idea, variant, engine hash.

That's what the amber diagnostics and portfolio checks read.

### 4.4 Version hash and reproducibility
- Every result carries the **engine hash** (engine code + cost table + rules config), the **data hash** and the idea card's version.
- A change that alters results invalidates the old ones. They are re-run, or flagged as from an older engine.
- Same inputs → same outputs, bit for bit (a test in `tests/`).

### 4.5 Checks before the engine is trusted
1. **Unit tests:** fills, gaps, both levels crossed by one tick, time zones and DST weeks, the rules in 4.2, costs.
2. **Referee runs in cTrader [D]:** 5 simple reference strategies, run by the user in cTrader **tick mode** on IC over 3–6 months each, compared
   trade for trade with the engine. The five are an m15 EMA cross, an h1 Donchian break with an ATR stop, a timed session entry and exit,
   a limit-order fade and a trailing stop, spread over EURUSD, XAUUSD and US500.
   - **Bar:** ≥ 99% identical trade lists; every mismatch explained. One evening of cTrader runs for the user.
3. **Look-ahead review** (agent `lookahead-reviewer`): reads every strategy module before any of its results count (§6.2).

### 4.6 Speed and the job queue
- A queue of job files (`queue/`) and one runner (`engine/runner.py`) using 14 of the 16 cores, run in the background by launchd.
  - It writes trade lists to `runs/` (not in git) and one ledger row per test.
- **The Mac must stay awake and on mains power** for overnight batches. A small home machine is planned for FundingPips and Instant Funding
  anyway (no VPS allowed there), and could take over the runner later.
- **Throughput:** thousands of variants a day; 10–30 properly built ideas a day. The limit is the quality of ideas, not CPU.

## 5. Where ideas come from: the lanes [D: all lanes from the start]
| lane | source | bar | notes |
|---|---|---|---|
| **Market logic** | Claude's own hypotheses: who pays, why it persists. Trend / time-series momentum, intraday momentum, session effects, short-term reversal, carry, calendar and flow effects; price-only levels (prior-day, session highs and lows, time-based profiles) | normal | first in the queue |
| **Literature** | SSRN, arXiv q-fin, journal articles: time-series effects on indices, FX, metals and oil (not equity cross-section) | normal, + decay | published effects shrink by about half after publication (McLean & Pontiff 2016) |
| **Public scripts** | TradingView open-source scripts, public strategies, trading blogs; **X posts via the user's Strategy inbox** (no Instagram, TikTok or YouTube) | **highest** | ideas only: rebuilt from scratch, changed substantively, licence and source recorded on the card, never code copied. Many repaint or are showcases. Prop "own strategy" rules (`DESIGN-CONSTRAINTS.md` §10) |
| **Gatekeeper** | none: owns the ledger, the locked period, the random-strategy check, the sceptic, the portfolio | — | sessions can't grade their own work |

- **Volume-based ideas are parked:** IC tick volume isn't real volume (RoboQuant).
- Lanes write **idea cards only** (`ideas/cards/`). They don't run tests, change the engine or read the locked period.
- Until the engine passes its checks (§4.5), cards wait in the queue.
- Lane briefs are in `lanes/`.

## 6. The pipeline [D]
```
idea card → look-ahead review → quick screen → (green) tuning → walk-forward → stress tests → gatekeeper (locked period, sceptic, portfolio)
         → cTrader tick check + journal report → firm feed check → 1-week bot test → first evaluation (buying plan)
```

### 6.1 Idea card (G0) [D]
Template in `ideas/TEMPLATE.md`. It is written before any backtest, and includes:
- **four "why should this exist" lines:** who pays, why it persists, when it should fail, evidence before testing;
- family; lane; data-mined yes / no; seen family (§3.7); class A / B / C; symbols and timeframe with reasons;
- every parameter with a default, a reason and its allowed values (fewest possible);
- the walk-forward length;
- the expected trades per year.

### 6.2 Look-ahead review [D, §8 item 11]
A separate agent reads the strategy code and the card before any result counts. It checks for:
- data from the future: bar t's close used to enter at bar t, centred windows, full-period normalisation, reading the calendar to enter;
- repainting;
- rules the card doesn't state.

A fail sends the code back, and the fix is logged. A fixed strategy's earlier results don't count.

### 6.3 Quick screen [D]
- **Runs once, with defaults, on the full research period**, at worst-firm costs, in funded mode. No tuning.
- **Zones [D, thresholds P]:**
  | zone | what the base result shows | next |
  |---|---|---|
  | **Green** | a real edge after costs, over enough trades | tuning (fewest parameters), then walk-forward |
  | **Amber** | something there but not enough: an edge before costs that costs eat, or clearly working in one session, regime or symbol group for a reason that makes sense | the creative budget |
  | **Red** | nothing, not even before costs; looks like random entries | killed. A genuinely different idea gets a new card |
- **Cut-offs [D 2026-11-08]**, judged on news mode M0 at FTMO costs (t-stat = mean R per trade ÷ its standard error):
  - **Green:** after costs ≥ **+0.05 R per trade**, **t ≥ 2.0**, ≥ **150 trades**. At about 1.1 R spread per trade: +0.18 R at 150 trades, +0.13 R at 300, +0.07 R at 1,000.
  - **Amber:** not green, but **before costs t ≥ 1.5**, **or** one slice from the fixed list that would be green on its own.
  - **Red:** neither.
- **Fixed slice list** (the same for every idea and for the random strategies):
  - session (Asia, London, New York);
  - volatility third (low, middle, high);
  - trend vs range;
  - long vs short;
  - bloc (equities, USD, metals, oil);
  - **recent regime: the last 4 research years, 2021-01 → 2024-12.**
  A slice earns only the amber budget, never a pass.
- **The random-strategy check (§8) can raise the cut-offs, never lower them:** green is raised if more than 10% of random strategies land
  green; amber likewise if too much noise gets the budget. The final values are frozen by addendum and reviewed by the sceptic before the first real idea.

### 6.4 Amber creative budget [D]
- **At most 3 variations,** each written on the card **with its reason before it runs.**
- Each **adds information** (a session, a volatility regime, a trend filter, a real market driver), not parameter knob-turning.
- Every variation is a ledger test, judged on walk-forward unseen data.
- If none turns green, the idea dies, and **the budget can't be topped up.**
- **Regime variation [D 2026-11-08]** (the user's concern: an edge that only started working recently). One of the 3 variations may declare a
  **regime start date**, only with an **external, dated reason** written before it runs (e.g. daily-expiry US index options from 2022; the rate
  cycle turning in March 2022). Never a date chosen from the chart.
  - Walk-forward is then judged **from that date**: ≥ 200 unseen trades and the yearly rule within the new regime.
  - **The locked period counts fully** (it lies inside the new regime) and becomes the main test.
  - Random strategies get the same route: the recent slice, plus a regime date drawn from a fixed list of candidate dates.
  - Fewer unseen years means weaker evidence; this is stated on the result.
- The decayed case (worked before, not now) needs no rule: walk-forward and the locked period fail it.
- The random-entry strategies get the same treatment (§8). If they come out green too often, the budget is too loose.

### 6.5 Tuning [D: three optimisation rules]
1. **Simple first:** tuning only after the default run shows something.
2. **Every parameter combination is a test** in the ledger: a 1,000-point grid is 1,000 tests, and the bar rises with it.
3. **Fewer parameters is better:** at most 3 tuned, each with a reason on the card. Grids are declared on the card before the first run.

### 6.6 Walk-forward (G1) [D: 24 / 3]
- **Train 24 months, test 3, step 3.** 12 / 2 only when declared on the card before any run, and only if the idea trades ≥ 100 times per 12 months.
- The first test window starts 2016-11. About 33 steps, about 8 unseen years.
- **In each training window,** the parameters come from the declared grid by a declared rule: the best **neighbourhood average**, not the
  single best point (the VWAP lesson on spiky optima), scored on the **worst of news modes M0, M2 and M3** (§3.6, rule A).
- **Firm eligibility:** the bars below are checked in each news mode; a strategy is eligible at a firm only if it passes in that firm's mode (§3.6, rule C).
- **Judged only on the stitched unseen windows** [D principle, bars P]:
  - ≥ 200 unseen trades;
  - profit factor ≥ 1.15 after costs;
  - positive in ≥ 60% of the yearly blocks (D2 said windows; a 3-month window can hold only a handful of trades);
  - Monte Carlo 95th-percentile drawdown ≤ 70% of the firms' max loss at funded risk;
  - **and** above the count-adjusted bar (§7).
  These are the D2 values as a floor **[D 2026-11-08]**. **The random-strategy check may raise them, never lower them.**
  - The drawdown bar is checked per firm, at that firm's max loss and funded risk (FTMO: 10% at 0.75% → about 9.3 R).
  - The count-adjusted bar is part of G1 (§7).

### 6.6a Near-miss lane [D 2026-11-08, the user's idea]
A strategy that fails **exactly one** G1 / G2 bar by no more than a fixed margin, and passes all the others, may go on as a **near miss**:

| bar | normal | near miss down to |
|---|---|---|
| profit factor | 1.15 | 1.12 |
| profitable years | 60% | 50% |
| unseen trades | 200 | 170 |
| profit kept with jitter | 75% | 70% |
| profit factor at 1.5× spread | 1.05 | 1.03 |
| profit kept at neighbouring values | 70% | 65% |

- **Never a near miss on the safety bars:** count-adjusted bar, drawdown bar, long / short, single-symbol share, FX 2015, positive swap at zero.
- **The price:** at the locked period, a near miss needs an average per trade at or above the walk-forward's **median** (not the 10th percentile).
- Random strategies use the same lane, so it is priced into the 1% target (§8).
- A near miss is labelled as one in the ledger and the portfolio.
- The margins are fixed here; they are never widened for a result already seen.
- **TradeZella / Ergodic Labs are veto only, never a rescue:** they test the same data, so they add no new evidence.

### 6.7 Stress tests (G2) [D 2026-11-08, from D2; floor, near-miss lane §6.6a]
| test | pass |
|---|---|
| noise: prices jittered by 1 spread, signals ±1 bar | keeps ≥ 75% of the base P&L |
| cost stress: spread × 1.5 (swap × 1.5 for B / C) | profit factor ≥ 1.05 |
| positive swap set to zero (B / C) | still passes G1, or the card explains why the carry persists |
| parameter neighbours (one step each way) | keep ≥ 70% of the P&L |
| without the best year, and without the top 5 trades | still positive |
| FX May–Jul 2015 removed (FX ideas) | still passes G1 |
| long and short separately | no side below −0.05 R per trade (the firms flag one-sided bets) |
| per symbol in the declared list | no single symbol carries more than half the P&L |

### 6.8 Gatekeeper (§9), then before money [D]
1. **cTrader tick check:** the hand-written cBot vs the Python version on IC ticks over a fixed 12-month window inside the research period.
   ≥ 95% of trades the same (±1 bar); the same run's report goes to TradeZella / Ergodic.
2. **Firm feed check (G3):** the strategy on the target firm's feed for the overlap window. ≥ 80% of trades within ±1 bar; P&L per trade inside the noise-test range.
3. **1-week bot test (G4)** on free trials: mechanics only, not edge (CFD plan §0.1).
4. **First evaluation (G5) and scaling (G6)** per the buying plan; the kill rule from CFD plan D2. **A strategy is never re-tuned on live data.**

## 7. The ledger and test counting [D]
- **One ledger for every test of every session** (`ledger/*.jsonl`), written **only by the runner**, never by hand.
  - Append-only: a correction is a new row that names the row it replaces.
  - Schema in `ledger/README.md`.
- **What counts as a test:** every run of every variant at every stage (screen, each grid point, each amber variation, each walk-forward grid, each stress test that is pass / fail).
- **Count-adjusted bar [P]:** the walk-forward Sharpe must clear the 95th percentile of the best zero-edge Sharpe at the current **effective** number of ideas.
  - Effective number: grid points of one idea are correlated, so they count as one idea × a factor measured in the random-strategy check.
  - The table in `RESEARCH-DESIGN-DRAFT.md` §1 gives the scale: about 1.2 at 1,000 tests over 7 unseen years.
  - Data-mined ideas and seen families (§3.7) face the bar at the count of **all** tests, not ideas.
- **The batch test:** every week the gatekeeper compares the share of real ideas reaching each stage with the random-strategy share. If real ideas don't do better than random, single passes aren't believed.

## 8. The random-strategy check (null calibration) [D; target D 2026-11-08]
Before any real idea is screened:
- **1,000 random-entry strategies** (300 would make 1% only 3 strategies, too few to measure), matched to real ideas in trade frequency, hold time, stop and target style, symbols and class.
  - Random entry times and directions; stops and targets in ATR multiples; same costs and rules.
- **Each goes through the whole pipeline with the same news modes and rules** (§3.6; a random strategy eligible at at least one firm counts as a pass),
  including **the amber budget:**
  - 3 creative variations each, drawn from the same menu of filters (session, volatility regime, trend);
  - then tuning, walk-forward and stress tests.
- **Outputs:**
  - the share of random strategies landing green / amber / red;
  - the share rescued by the amber budget;
  - the share passing walk-forward and stress;
  - the grid-correlation factor for §7.
- **Built-in-edge strategies:** alongside the random ones, strategies with a known edge of **+0.05 R and +0.10 R per trade** go through the
  same pipeline, to measure how many real edges each target blocks.
- **Target [D 2026-11-08]:** the share of random strategies reaching the gatekeeper (through every route: amber budget, recent-regime route,
  near-miss lane, eligibility at any firm). **Default 1%.** It is **chosen with the user from the calibration's trade-off table**
  (0.5% / 1% / 2%: random through vs +0.05 R and +0.10 R through), before any real idea runs:
  - 0.5% if that blocks few real edges;
  - 2% only if 1% blocks most of the +0.10 R strategies.
  - Scale: per 100 ideas, 1% = about 1 false candidate; the locked period lets through about a quarter, so about 0.25 false finalist.
    At ~900 ideas a quarter that is about 2 false finalists a quarter, each costing about one evaluation fee before the kill rule.
    The luck bar rises as the ledger grows, and the weekly batch test checks real vs random.
- **One knob:** if too much noise gets through, the **count-adjusted (luck) bar** is raised first, not every bar a little. Turning many
  knobs to hit the target would itself be fitting.
- **The thresholds are frozen** in an addendum, the sceptic reviews them (shared rule: before every pre-registration), and only then do real ideas run.

## 9. The gatekeeper and the locked period [D: opened once per candidate]
- **The locked store doesn't exist until a candidate needs it.** `gatekeeper/open_locked.py <candidate>`:
  1. converts 2025-01-01 → latest for that candidate's symbols only;
  2. runs the **frozen** candidate (engine hash, card version, parameters fixed by the last walk-forward window's rule);
  3. writes the result to the ledger;
  4. logs the open in `gatekeeper/OPENS.md`.
  A candidate can't be changed after its open. A fail is final for that idea, and its family is noted.
- **Before the open:** the `oos-sceptic` agent reviews the candidate (ledger history, count, card, look-ahead review, stress), and its report goes to the user unedited.
- **Locked-period bar [D 2026-11-10]**, checked in each firm's news mode (as eligibility):
  - net after costs > 0;
  - expectancy per trade at or above the walk-forward's 10th percentile (a near miss: the walk-forward **median**, §6.6a);
  - drawdown inside the walk-forward Monte Carlo 95th percentile.
  - Power, honestly (normal approximation, walk-forward found +0.10 R): zero edge passes about 37% at 60 trades a year, 23% at 120, 9% at 250;
    a real edge of the walk-forward's size passes about 73%; a real edge half that size about half the time. This filters; it doesn't prove.
    Slow strategies get the weakest test here, which is why the random-strategy check and the luck bar come first.
- **Portfolio contribution:** daily P&L correlation with the pool < 0.3, and < 30% of losing days shared (CFD plan §0.2 proposal). Judged on balance **and** equity drawdown.
- **It's a rule backed by tooling, not a vault:** the raw exports still contain 2025–2026. Research sessions never read `~/cAlgo/Exports/`, and the ledger shows every open.

## 10. From strategies to accounts
- **Portfolio and firm simulation:** the candidates' R streams run through each firm's rules in Python:
  daily floors and reset times, open-winner floor raises, the risk ladder, √n sizing, 50% / 80% daily guards, open-risk caps.
  Inputs come from `DESIGN-CONSTRAINTS.md` §3–4 and the ramp model in `venue-decision/`.
- **One direction per bloc across the book; no hedges inside an account** (`rulebook/CROSS-FIRM-HEDGING.md`).
- **An account keeps its strategy set** from evaluation to funded.
- **The cBot side** (risk engine, firm config files, news filter, restart recovery): CFD plan B #12. Built once, for the first finalists.

## 11. How the sessions work together
| session | does | doesn't |
|---|---|---|
| **Engine owner** (build week; later on request) | data store, engine, costs, rules, ledger, queue, tests, referee strategies + cBots | write idea cards, judge ideas |
| **Market logic, Literature, Public scripts** | idea cards; amber variations (written before they run); queue jobs for their own cards once the engine is live | change the engine, edit the ledger, read the locked period, raise their own budget |
| **Gatekeeper** (daily) | ledger audit, batch vs random, sceptic, locked-period opens, portfolio, digest | write ideas, tune |

- **Files are the interface:** idea cards, queue jobs, the ledger, `DIGEST.md`. Sessions don't need to talk to each other.
- **Git:** each session commits only its own files. Ledger rows are committed by the gatekeeper once a day.
- **Where sessions run [D 2026-11-10]:** engine, gatekeeper, market logic and testing run locally (the data and the ledger are on the Mac).
  The **literature lane runs as a cloud session** (public scripts: local, see below) from the private GitHub repo, can be scheduled, and push idea cards only
  to their own branch (`lane/literature`, `lane/public-scripts`); the gatekeeper reviews and merges them daily. A cloud session never touches
  the ledger, the engine or `main`.
- **Strategy inbox [D 2026-11-10]:** a Notion database the user fills from the phone (link, a line of notes, source). The public-scripts lane
  reads it daily. **Sources: X posts and anything else the user comes across** (blogs, papers, scripts). Instagram, TikTok and YouTube are
  dropped (user): what is useful there usually exists as a blog, paper or script. Claude can't browse X (login, terms, paid API), so the lane
  builds each card from what the post points to, read **directly at its source**. Inbox cards are data-mined, face the highest bar and count as tests.
- **Operations plan [D 2026-11-11]:** sessions, models, sources per lane, source shares with the week-6 review, daily rhythm and timeline are in
  `OPERATIONS.md`. Change from above (user): the **public-scripts lane runs locally**, not in the cloud (TradingView pages need a real browser).
  X is deferred to the week-6 review.
- **Max plan:** start with all lanes, but watch usage in week 1 and pause a lane rather than lower quality.
- **Without you present:** Python batches run around the clock; Claude sessions stop for permission prompts and at the end of turns. Plan for a daily check-in, not true 24/7 sessions.
- **Digest [D]:** `DIGEST.md` (the source), mirrored to a Notion page:
  - tests run, ideas by zone, real vs random, candidates, locked opens, blockers;
  - an Amsterdam-time stamp.

## 12. Build order and timeline (Amsterdam dates)
**Replaced 2026-11-11 by `OPERATIONS.md` §6.** The engine build had not started by 11 Nov (7–11 Nov went into the §13 decisions), so every date
moved about a week: research store, costs and engine core Thu 12 – Sat 14; rules, ledger, runner and referees Sun 15 – Tue 17; the user's
referee evening Wed 18 or Thu 19; referee comparison and random-strategy check Fri 20 – Sun 22; bars frozen and sceptic Mon 23 – Tue 24;
**first real ideas tested Wed 25 Nov**; week-6 review about Tue 6 Jan 2027; candidates and buying Jan – Feb 2027.

## 13. Proposals waiting for the user's decision (before the first real test)
1. ~~**Research store** (§3.4): compressed ticks per month plus bars, research period only; locked period not converted.~~ **Decided 2026-11-08 (user): accepted as written**, fallback included.
2. ~~**Cost table v1** (§3.5)~~ **Decided 2026-11-08 (user), revised:** judged on FTMO's costs, IC's shown alongside; swap modelled from past rates + today's markup, oil flagged; stress run with positive swap at zero; user exports the other 27 symbols from FTMO.
3. ~~**News calendar back to 2014** (§3.6)~~ **Decided 2026-11-08 (user), extended:** union of all firms' high-impact lists, official dates back to 2014-11,
   ±6 min, two tiers, four news modes (discovery on M0, robust parameters on the worst of M0 / M2 / M3, firm eligibility by mode, same rules for
   random strategies), news flag at < 50%; oil stays.
4. ~~**Seen families** (§3.7)~~ **Decided 2026-11-08 (user), revised:** strict rule for VWAP-derived ideas (clean data only); RoboQuant ideas are normal, except repairs of a specific failed template.
5. ~~**Quick-screen starting thresholds** (§6.3)~~ **Decided 2026-11-08 (user), extended:** cut-offs as proposed, fixed slice list, raise-only adjustment; plus the recent-regime slice and the regime variation (§6.4).
6. ~~**G1 / G2 bars** (§6.6, §6.7)~~ **Decided 2026-11-08 (user), extended:** D2 values as a floor (raise only), count-adjusted bar in G1, drawdown per firm; plus the near-miss lane (§6.6a) with a stricter locked-period bar; TradeZella / Ergodic veto only.
7. ~~**Target: ≤ 1% of random strategies reach the gatekeeper** (§8)~~ **Decided 2026-11-08 (user), revised:** 1,000 random strategies plus built-in-edge strategies; target chosen together from the trade-off table (default 1%) before any real idea; one knob (the luck bar).
8. ~~**Locked-period bar** (§9)~~ **Decided 2026-11-10 (user):** net > 0, average ≥ walk-forward 10th percentile (near miss: median), drawdown inside the 95% range, per firm mode.
9. ~~**Lanes in the cloud** (§11)~~ **Decided 2026-11-10 (user):** literature and public-scripts lanes in the cloud on their own branches; Strategy inbox in Notion for X posts and other finds; Instagram, TikTok, YouTube dropped.

**All nine proposals decided (2026-11-10). Operations plan decided 2026-11-11 (`OPERATIONS.md`). Next: setup and the engine build.**

## Addenda

### A1 (2026-11-11, user): sources that show locked-period results
Written before any test. Found when the research lane's source for IDEA-2001 (Concretum, version of Sep 2025) showed Jan–Aug 2025 results.
Papers, blogs, script pages and posts published after 2024 often report 2025–2026 performance, so this will recur.
1. **Lanes never record** returns, Sharpe ratios, trade outcomes or charts for any date after 2024-12-31 from a source, on the card or
   anywhere in the repo. When a source shows them, the card gets **`locked period seen: yes`** with the source and the months it covers
   (no numbers, no direction). A lane checks every source dated after 2024 for this.
2. **Public scripts:** never open a TradingView strategy tester or performance tab; a performance snapshot on the script page counts as
   seen, flagged with its date.
3. **The locked-period open still runs** for a flagged candidate, with the same bar (§9). A fail is final, as always. A pass is labelled
   **"not independent"** in `gatekeeper/OPENS.md` and the ledger, and counts as the deciding out-of-sample proof only through its
   **unseen remainder**: the months after the last month the source showed. The candidate needs net > 0 after costs on that remainder too.
   If the remainder holds fewer than 30 trades, the sceptic says so, and the go-live decision is the user's with that in view; the 1-week
   bot test and the firm feed check then carry the weight.
4. **The sceptic checks the flag** before every locked-period open (agent attack 1).
5. **Claude's own knowledge runs to mid-2026** and can't be switched off. No lane chooses symbols, direction, parameters or a family because
   of how markets behaved after 2024; every card's reason must hold with 2014–2024 knowledge alone. The sceptic asks this for every candidate.

### A2 (2026-11-11, user: "Yes, both"): oil swap cap; 2025+ spreads for cost measurement only
Written before any test; changes §3.5.
1. **Oil: positive swap capped at 0** in every run, for all history (FTMO and IC). Today's positive long swaps (FTMO Brent +18%/yr, IC Brent
   +48%/yr, WTI +3.7% / +8%) are a backwardation snapshot; in the contango years of 2014–2024 longs paid. Negative swaps stay as modelled
   (today's swap as a share of price, flagged). G2's "positive swap = 0" is unchanged and now also covers oil by construction.
2. **2025+ spreads, cost measurement only.** The engine owner, and no other session, may read FTMO and IC ticks after 2024-12-31 for
   **XAGUSD, EU50 (IC STOXX50), JP225, Brent (XBRUSD / UKOIL.cash) and WTI (XTIUSD / USOIL.cash)**, because FTMO's history for them starts
   2025-06. One script (`engine/spread_2025.py`) computes **only spread statistics** (median and percentiles, in bp of price and in
   points, overall and per New York hour). It never outputs or stores prices, returns, ranges, volatility or charts. The script and its
   output (`data-checks/spreads-2025-26.json`) are committed and logged. The add-ons it gives replace the proxies in the cost table
   (new engine hash). The research store still holds nothing after 2024; no other session reads this data.

### A3 (2026-11-12, user: "Approve A3"): pipeline mechanics the design left open
Written before any test and before the random-strategy check; the sceptic reviews it with the frozen thresholds. Applies to real and random
strategies alike.
1. **Amber variation (§6.4).** Each variation reruns the quick screen (full research period, defaults plus its one added filter). If it
   lands green it goes on to tuning and walk-forward; its pass / fail comes only from walk-forward. Random strategies also get:
   - the **recent-regime slice** (2021-01 → 2024-12) on the fixed slice list;
   - the **regime-variation route**, with a start date drawn from this fixed list (external, dated reasons): **2018-02** (volatility
     shock, end of the short-volatility regime), **2020-03** (COVID crash, zero rates and QE), **2022-03** (Fed hiking cycle begins),
     **2022-05** (Tuesday / Thursday daily expiries for US index options). Walk-forward is then judged from that date (§6.4);
   - the **near-miss lane** (§6.6a).
2. **Walk-forward training score (§6.6).** Per grid point: total net R after FTMO costs in the 24-month training window, in the **worst**
   of news modes M0, M2, M3. Then the average over the point and its ±1-step neighbours in each dimension (fewer at the grid edges). The
   best average wins. Total net R, not the mean per trade.
3. **Walk-forward mechanics.** Each grid point runs once over the full research period; trades go to train / test windows by entry time;
   the chosen point's test-window trades are stitched together. Approximation, stated: a position opened under one window's parameters
   stays in that window's accounting, and a parameter switch applies only to new entries.
4. **"Trend vs range" slice (§6.3).** Trend when, on the last **closed** h4 bar at the entry's decision time, |close − SMA(200)| >
   2 × ATR(14); otherwise range. The share of h4 bars in each state per symbol is reported (a data description) before any idea uses it.
5. **"Bloc" slice (§6.3), in this order:** XAU / XAG → metals; WTI / Brent → oil; indices → equities; other pairs containing USD → USD;
   crosses without USD → no bloc.
6. **Random-strategy profiles (§8).** Half drawn from the declared profiles of all committed idea cards at generation time (trades per
   year, class, timeframe, symbols, stop / target style, grid size), half from a broad spread (trades per year 50 / 150 / 400; class A / B / C;
   stop 1–3 ATR; target 1–3 R, none, or a time exit; 1–4 of the 39 research symbols; m15 / h1 / h4; amber filters from the menu: session,
   volatility third, trend). Seeded; the seed and the card snapshot (ids and versions) are committed before the run. The batch covers
   all of §8: screen, amber budget, tuning, walk-forward, G2 stress, eligibility per firm news mode, and the built-in-edge strategies
   (+0.05 R and +0.10 R per trade).

### A4 (2026-11-12, user: "Yes, replace it"): the single-symbol share bar in G2
Written before any test and before the random-strategy check. Found in the engine owner's smoke test: as worded, "no single symbol carries
more than half the P&L" (§6.7) fails every 1-symbol strategy (100%) and nearly every 2-symbol one, even with an equal edge (50.1% and
54.3% in the smoke test).
1. **Replaced by: without its best symbol, the strategy is still net positive after costs** (≥ 2 symbols in the declared list). With 2
   symbols this means both make money; with more, the rest make money without the best one.
2. **1-symbol strategies:** the test doesn't apply; the strategy is labelled **"single symbol"** in the ledger and the portfolio, and its
   concentration is judged by the portfolio check (§9: correlation, shared losing days).
3. It stays a **safety bar** (§6.6a: never a near miss). Known trade-off: with 4 or more symbols it is looser than the old bar (one symbol
   at 80% with the rest slightly positive passes); the built-in-edge strategies in the calibration show what it lets through.
4. **Noise test, "signals ±1 bar" (§6.7), added the same day (user: "Approve, per symbol"):** signals shift **later only** (+1 bar). Moving an
   entry one bar earlier gave it the later bar's stop, target and level (a look-ahead found by the engine owner, E1): easier for
   breakouts, harder for fades. The jitter of prices by up to 1 spread is unchanged.
5. **"Trend vs range" threshold (A3.4), added the same day:** trend when |close − SMA(200)| > **k_symbol** × ATR(14) on the last closed h4
   bar. **k_symbol = that symbol's median** of |close − SMA(200)| / ATR(14) over closed h4 bars **2014-11 → 2016-10** (before the first
   walk-forward test window; price data only, no strategy result). A symbol with fewer than 12 months of h4 bars in that window uses the
   pooled median of the 39 research symbols, **k = 3.56** (measured 2026-11-12; with k = 2 the window was 70.5% trend). Per-symbol medians
   ran from 2.42 (CADCHF) to 4.76 (GBPJPY), which is why one shared k would sort symbols rather than conditions.

### A5 (2026-11-12, user: "ok, I approve all your recommendations"): news calendar scope and defaults
Written before the random-strategy check and before any test; changes §3.6. Raised by the engine owner while building the calendar
(`news/REPORT-usd-eur-gbp.md`).
1. **Which lists set the research blocks.** Tier-2 events = the union of **ForexFactory high-impact (red), FTMO's restricted list and
   FundingPips' dashboard list**. Event types that only **FXStreet** (Instant Funding, funded accounts only) or **Myfxbook** (Aqua, which
   caps news profit and doesn't breach) list are left out of the research modes. They are tagged per firm and checked in the firm
   simulation (§10), where they can only **remove** a firm's eligibility, never add it. So a pass in a mode stays valid at every firm
   that uses that mode.
2. **Speeches (Fed Chair, ECB President, BoE Governor, and any other red ForexFactory speech):** start time from the official source
   (central bank calendar, video or transcript) where one exists; otherwise the §3.6 rule for events without a fixed time: the bank's
   usual range for that day. Collected in the background with the rest of the calendar; the calendar is final before the calibration.
3. **Press conferences without an official end time:** default **75 min** (not 60); FOMC press conferences run 60–65 min. Speeches stay
   at 60 min and testimony at 3.5 h. Each event stays marked "official" or "assumed".
4. **ISM dates** derived from ISM's own rule (manufacturing: first business day, services: third, 10:00 ET) because its archive needs a
   login; marked "derived". Each is cross-checked against the saved ForexFactory pages; where they differ, **both dates are blocked**.

### A6 (2026-11-12, user: "Yes, do it now. Same for all three."): speeches, press conferences and testimony at the research standard
Written before any real idea has a result. The random-strategy run started at about 20:50 under the old rule; it is stopped and its partial
output is not used. The calibration reruns in full with the same plan and seed on the new engine hash. Changes §3.6 ("block from T−6 until
5 min after the end", user's method of 2026-11-08) and A5.3.
1. **Research modes M1–M3:** speeches, press conferences and testimony with an **official start** are blocked **T−6 → T+6 around that
   start**, like every other tier-2 event. The research window no longer runs to the event's end.
2. **Unchanged:** events without an official start keep the window over the whole usual range (A5.2; committee appearances 08:00–20:00
   local, user 2026-11-12); ISM mismatches keep both dates blocked (A5.4); the far-stop exemption is unchanged (thresholds rebuilt on the
   new windows).
3. **Why:** of the six firms, only FundingPips blocks a speech until its end (funded Master: "until 5 min after the end"); FTMO doesn't
   restrict speeches, Instant Funding, BrightFunded and Aqua block a fixed ±4–5 min around the calendar time, Fintokei nothing. Tuning
   every strategy on one firm's rule (robust parameters on the worst of M0 / M2 / M3, §3.6 rule A) bends all parameters for one firm.
4. **FundingPips' whole-event rule moves to where firm rules belong:** the FundingPips firm simulation (§10), which can only **remove**
   FundingPips eligibility, and the FundingPips live cBot. Window: T−6 → 5 min after the end, for speeches, press conferences and
   testimony; the end from the official record where it exists, else assumed **90 min** (speech, press conference) or **3.5 h**
   (testimony). FundingPips names no source for a speech's end (its dashboard shows a start only); the user may ask FundingPips directly,
   and its answer goes into `rulebook/FUNDINGPIPS.md` with the date.
5. **Cost, stated before any result:** a live FundingPips account skips trades during speeches that research didn't remove; the firm
   simulation reports that cost per strategy.

### A7 (2026-11-13, user: "Yes, after costs"): built-in edges in the random-strategy check are net of costs
Written before any real idea has a result. Changes §8 ("a known edge of +0.05 R and +0.10 R per trade", which didn't say before or after
costs). Raised by the engine owner after the first full run (`3ce6a6d`): the edge was added before costs, and random entries with ATR stops
pay about 0.15 R a trade, so a "+0.10 R" strategy netted about −0.03 R (median) and blocking it was correct, not a sign of strict bars.
1. **The built-in edges are +0.05 R and +0.10 R per trade after FTMO costs:** each edge strategy's planted edge = x + that strategy's own
   measured cost per trade (spread, commission, swap, slippage from its screen run), so its expected net result is x per trade.
2. **Rerun only the 200 edge strategies,** same plan and seed (`null/PLAN.json` from `8abc040`), same engine hash. The 1,000 random
   strategies and their result stay as run (0 of 1,000 reached the gatekeeper). The first run's edge rows stay in the ledger, labelled
   "gross edge (pre-A7)", and are not used for the trade-off table.
3. The trade-off table (§8) is built from the 1,000 random strategies and the rerun edge strategies.

### A8 (2026-11-13, user: "Yes, fix it"): class A and B are flat before every market break of 2 h or more
Written before any real idea has a result. Corrects the engine and the cBot to the §5 table ("A: flat by 22:45 Amsterdam. B: flat
before the weekend"), which both implemented as a fixed 22:45 Amsterdam time. Found by the cBot test run R1 (2026-11-13): in the weeks
when only the US is on summer time (about 3 in March, 1 in Oct / Nov) the FX market closes on Friday at 17:00 New York = 22:00 Amsterdam,
before 22:45, so class A and B positions open at the close were held over the weekend (3 times in R1; about 4 weekends a year in research).
1. **Class A:** flat every day at **22:45 Amsterdam or 5 min before the symbol's session close, whichever is earlier**, when that close
   starts a break of 2 h or more (weekend, holiday, early close). Daily breaks under 2 h don't move it.
2. **Class B:** flat at the same time on the **last trading session before every break of 2 h or more** (normally Friday; also before a
   holiday closure of the symbol).
3. Session closes come from the exported trading hours the engine already uses for the 2-h pre-close entry block (§5 table, entries).
4. **Consequence:** new engine hash, so the random-strategy check reruns in full (1,000 random + 200 edge strategies, A7 net edges, same plan
   and seed). The runs on engine `504406fbaacd` stay in the ledger and are not used for the trade-off table.
5. **Amended 2026-11-13, before any result on the new engine (replaces item 3):** the exported trading hours are one fixed weekly
   schedule (cTrader's backtest `TimeTillClose`), so they miss DST shifts and holiday early closes (engine owner: FX on Fri 15 Mar 2024
   scheduled 22:57 Amsterdam, last tick 21:56; US500 holiday early closes last tick 19:14 vs scheduled 21:59–22:59). **Closes come from
   the ticks:** close = the scheduled close if it falls within 1 min after the last tick before a gap, otherwise the last tick + 1 min; a
   break is reopen − close ≥ 2 h. The 2-h pre-close entry block uses the same closes.
6. **Class B means weekends and holidays, as the user approved ("before the weekend or a holiday"):** class B flattens before every break
   of 2 h or more **except the symbol's regular daily break** (a break that starts on a weekday within 1 h of the symbol's usual close for
   that weekday and ends within 1 h of its usual reopen the next weekday; e.g. STOXX50, F40, AUS200, HK50, XBRUSD overnight). Class A
   flattens before every break of 2 h or more, daily ones included, and at 22:45 Amsterdam at the latest.
7. **Unscheduled gaps** (breaks of 2 h or more that are no weekend, holiday, early close or regular daily break: data outages) are treated
   as closes, a small look-ahead; the engine owner reports their count per symbol before the calibration rerun.
8. **Unscheduled gaps, measured 2026-11-13 (engine owner, `49bb545`):** 508 of 32,512 breaks of 2 h or more (2014-11 → 2024-12, 42
   symbols) are no weekend, holiday, early close or regular daily break: FX 2 per pair (two feed outages), and data holes on some plan
   symbols in May–Jul 2015 and Sep–Dec 2017. On the pre-A8 screen trades they touch 0.29% of class B and 0.04% of class A trades.
   **Kept as closes** (gatekeeper's call, below the A8.7 threshold in effect): the engine stays as it is. **Guard:** before a candidate's
   locked-period open, the gatekeeper counts its trades flattened at an unscheduled gap; if they are more than 1% of its trades or more than
   10% of its net R, its walk-forward is recomputed without that flatten before the open.
   Regular daily break, as implemented: a break that starts Mon–Thu and matches at least 3 of the symbol's gaps of 30 min or more in the
   previous 14 days (close and length each within 61 min); past data only.

### A9 (2026-11-13, user: "if there is an edge, it needs to reach the Gatekeeper. It doesn't matter if the drawdown is too high"): drawdown is a deployment question, not a G1 bar
Written after the calibration rerun on engine `8086385d1f5f` (synthetic strategies only), before any real idea has a result. The user's
rule: an edge reaches the gatekeeper whatever its drawdown; which strategies go live, and at what size, is decided when the portfolio is
built ("If one has too big of a drawdown but does have an edge, we just don't deploy it live").
1. **The G1 drawdown bar** (§6.6: Monte Carlo 95th-percentile drawdown ≤ 70% of the firm's max loss at funded risk) **is no longer a
   pass / fail bar** and no longer decides firm eligibility. G1 still computes it in every news mode and reports, per firm, the **fit
   risk**: the largest risk per trade at which the Monte Carlo 95th-percentile drawdown stays ≤ 70% of that firm's max loss.
2. **Where drawdown is judged instead:** the portfolio contribution check (§9) and the step from strategies to accounts (§10), on balance
   and equity drawdown, with each strategy at its fit risk or lower. A strategy whose fit risk is too small to be useful reaches the
   gatekeeper and is recorded, but is not deployed.
3. **Objection on record:** this lowers a §6.6 floor, which §8 lets the random-strategy check only raise. It is the user's decision with
   that in view. The numbers it rests on (rerun report, `null/REPORT.json`, d0a5ca9): only 2 of 1,000 random strategies reached G1 at all,
   both failing other bars, so the drawdown bar did no noise filtering; without it 0 random strategies pass G1. It blocked real edges:
   recomputed on the same results, G1 passes go from 29% to 62% (+0.05 R net) and from 26% to 74% (+0.10 R net).
4. **Unchanged:** the locked-period drawdown check (§9: drawdown inside the walk-forward Monte Carlo 95th percentile; it compares a
   strategy with itself), all other G1 and G2 bars, the firm simulation (§10).
5. **Consequence:** the engine owner changes G1 (new engine hash, logged), runs the G2 stress tests for the routes that become eligible,
   and recomputes the verdicts and the trade-off table. Screen, amber and grid rows are reused only if the engine owner shows the kernel's
   results unchanged (a re-run sample, logged); otherwise the check reruns in full.
6. **Luck bar (§7), for the freeze:** the rerun report built it from the random strategies' Sharpe after costs (mean −1.93, spread 1.58,
   of which most is cost: Sharpe vs log trade count correlates −0.70; luck alone about 0.78). That sets it at the wrong level and width.
   It is built instead from the random strategies' unseen daily Sharpe **before costs** (zero edge by construction), same normal fit, and
   the trade-off table is reported with it applied at k = 10, 100 and 1,000 effective ideas. Its values are fixed in the freeze addendum
   and reviewed by the sceptic with the other thresholds.

### A10 (2026-11-14, user: "Yes, freeze"): the frozen thresholds
Written after the random-strategy check on engine `1b88e14daa9f` (report `673f1d7`, grid factor `73bd17c`), before any real idea has a
result. From here the thresholds below change only by a later dated addendum, never for an idea whose result is seen.
1. **Bars frozen as the floors in `engine/thresholds.json`** (screen §6.3, walk-forward §6.6, stress §6.7, near-miss lane §6.6a), with A4
   and A9 in force (no G1 drawdown bar; fit risk reported per firm). The check raised none: 0 of 1,000 random strategies reached the
   gatekeeper (one-sided 95% upper bound about 0.3%), against 36% of +0.05 R and 55% of +0.10 R net edges before the luck bar.
2. **Noise reference 0.5%** (`null.target_share` 0.005): the share of random strategies reaching the gatekeeper that the weekly batch test
   (§7) compares real ideas with.
3. **Luck bar (count-adjusted bar, §7) in G1, per news mode:** the daily Sharpe of the stitched unseen log must be
   ≥ μ0 + σ0 · Φ⁻¹(0.95^(1/k)), with μ0 = −0.039 and σ0 = 0.354: the unseen daily Sharpe at mid prices of the 1,000 random strategies
   (zero edge by construction; σ0 = 1/√8.17 unseen years, pure sampling error). No near miss on it. G1 stores k and the bar's value.
   - A route judged from a regime date uses σ0 · √(8.17 / its unseen years).
   - Reference values: k = 1 0.542, 10 0.869, 100 1.122, 1,000 1.334, 3,000 1.426.
4. **k, counted from the ledger when G1 runs.** Only real rows count (lane not null or referee); locked-period opens never count.
   - **Normal ideas:** k = the sum over every real idea with at least one screen row (the judged idea included) of k_eff for each of its
     screened routes (the base and each amber variation). k_eff(N, ρ) is the number of independent zero-edge tries whose best has the
     same 95th percentile as the best of N points at mean pairwise correlation ρ (simulated, `tools/nullstats/grid_factor.py`). ρ is
     the mean pairwise correlation of that route's grid points' unseen daily R at mid prices once its grid rows exist, else 0.688 (the
     null's stop / exit grids: k_eff 2.23 / 4.80 / 5.81 / 9.82 for 3 / 9 / 12 / 27 points).
   - **Data-mined ideas and seen families (§3.7):** k = the number of real test rows in the ledger at that moment, the judged idea's
     included.
   - The card fields "data-mined" and "seen family" must read exactly `yes` or `no`; the pipeline refuses any other value. IDEA-2008's
     "partly" counts as yes.
   - The smallest k an idea faces is the k_eff of its own grid.
5. **Expected power with the luck bar** (calibration, before the stricter counting in items 3–4): +0.05 R net reaches the gatekeeper 30 /
   25 / 18% at k = 10 / 100 / 1,000; +0.10 R net 54 / 51 / 45%; random 0%.
6. **Order:** the engine owner implements items 2–4 (thresholds status "frozen", new engine hash, unit tests), the `oos-sceptic` reviews
   the frozen thresholds (shared rule), its report goes to the user unedited, and only then does the first real idea run.
7. **Correction (2026-11-14, before any real result):** k_eff(N, ρ) is computed exactly by quadrature (engine `ebf01605a2fe`); at ρ
   0.688 it gives 2.26 / 4.82 / 5.83 / 9.80 for 3 / 9 / 12 / 27 points. The values in item 4 came from a 200,000-draw simulation and
   differ only by its noise (a 5,000,000-draw check gives 2.257 and 4.813). Cards carry the strict rows from `ideas/TEMPLATE.md`; the
   explanations moved to "seen family, why" and "data-mined, why" rows, values unchanged in meaning (IDEA-2008 "partly" → yes).

### A11 (2026-11-15, user: "Yes, all three"): the sceptic's gate-1 BLOCK resolved
Written after the `oos-sceptic`'s gate-1 report (`gatekeeper/sceptic/2026-11-14-gate1-thresholds.md`, VERDICT BLOCK), before any real
idea has a result (0 real ledger rows). Two items fix errors (no bar is lowered); the rest only make bars stricter or add reporting.
1. **Amber is judged before costs, as §6.3 says** (objection 1, BLOCK). The amber t ≥ 1.5 test uses R at mid prices (`r_mid`; for the
   synthetic strategies `r_mid` + their planted edge), not R after the spread (`r_gross`). The slice route ("one slice green on its
   own") stays after costs. Consequence for the random-strategy check: the engine owner re-derives every strategy's zone from the
   existing trade files, runs the amber variations, grids, walk-forward and stress for the strategies whose zone changes, and reports
   the amber share, the rescue share and the share reaching the gatekeeper with the A10 luck bar. **Raise-only follow-up:** if more than
   10% of random strategies land amber, the amber cut-off is raised (§6.3); if more than 0.5% reach the gatekeeper, the luck bar is
   raised (§8, one knob). Either goes in a dated addendum before the first real G1. Sceptic's estimate: random amber 0.3% → 4.8%,
   +0.05 R 77% → 92%.
2. **Hold-time fail applied** (objection 2, BLOCK; §4.2 as written): in every G1 news mode, more than 10% of trades held under 2 minutes
   fails the route. It is a safety bar (no near miss), with a unit test. **Walk-forward default** (objection 11): a training window with
   no trades selects the card's default parameters, not the first grid point.
3. **Source-sample overlap** (objection 4). Every card carries two strict rows:
   `| source overlap | yes/no |` and `| source overlap, why | <sources, their sample months inside 2016-11 → 2024-12, defaults from the source yes/no> |`.
   - **yes** when any cited source's sample covers any month of 2016-11 → 2024-12, or the card's defaults or parameter ranges come from
     such a source; also yes when the card cannot say (a source with no stated sample, a public script with no stated test period).
     **no** only for own reasoning that cites no tested sample.
   - **An overlapped idea counts like a data-mined one:** k = the number of real test rows in the ledger at that moment (A10.4).
   - The value must read exactly `yes` or `no`; the pipeline refuses anything else. The ledger and the candidate report carry it.
   - At the locked-period open the sceptic treats an overlapped candidate as "walk-forward = in-sample" and states its locked-period
     power; the go-live decision is the user's with that in view.
4. **Luck bar, stricter** (objections 5–8):
   - **μ0 = 0** (was −0.039): the bar is σ · Φ⁻¹(0.95^(1/k)).
   - **Serial correlation:** σ = σ0 · √(8.17 / the route's unseen years) · max(1, √VR), where VR is the Newey–West long-run variance
     of the stitched unseen daily net R (Bartlett weights, lag ⌊4 (T/100)^(2/9)⌋) divided by its plain variance. Stored with k and the bar.
   - **Re-applied before every locked-period open:** `open_locked.py` refuses to open unless the candidate's stored G1 daily Sharpe
     still clears the bar at the k in the ledger that day (same σ). A candidate that no longer clears is recorded as failing the luck
     bar at open time; its locked period stays closed.
   - **Card fields pinned to the first screen row:** "seen family", "data-mined", "source overlap" and "grid size" are read from the
     idea's first screen row for every k count. A later card change to them has no effect on k.
   - **Stress re-checks** (`swap0`, `fx2015`) use the same k and σ as the route's G1 (unit test).
5. **Weekly batch test** (objection 3): besides the 0.5% random reference, it reports the cost-neutral null (the 1,000 random
   strategies at `r_mid`: green at the screen, at least one green route, through the G1 bars before the luck bar; the sceptic's proxy
   0.9% / 8.7% / 5.6%) next to the real ideas' rates at the same stages, and the number of locked opens per quarter next to the expected
   false finalists.
6. **Before the first G1:** A10 and items 1, 2 and 4 committed with a new engine hash (logged), plus an end-to-end test of the
   real-idea route (screen → tune → G1 with the ledger's k). The sceptic re-checks only these fixes; its report goes to the user unedited.
7. **On record, not adopted as bars:** measured power is optimistic (planted edges are steady and added after the price path; at the
   k a quarter brings, +0.05 R reaches the gatekeeper about 11% of the time, +0.10 R 36–39%); a realistic-edge power run (synthetic
   only) can run any time. Short-history routes (e.g. DE40-only, about 1.3 unseen years) need an active Sharpe near 3.8 at k ≈ 10,000,
   so in effect they cannot pass; the lanes are told. Fit risk from a block bootstrap comes with the firm simulation (§10).

### A12 (2026-11-15, user: "Yes, watch list"): IC-only edges are listed, not advanced
Written after batch 1's screens (13 real rows), where 2001 and 3000 are amber at FTMO's costs and roughly green at IC's. Information
only: no bar, zone, route or count changes, for any idea.
1. **Pass or fail stays on FTMO's costs** (§3.5, decided 2026-11-08). Nothing below moves an idea forward.
2. **IC watch list** (`gatekeeper/IC-WATCH.md`, built by `gatekeeper/ic_watch.py` from the trade files): every real screen and
   amber-variation row whose result would be green by the §6.3 green test on `r_net_ic` (IC's costs) but is not green on FTMO's,
   with both numbers and the note "edge in the market, not deployable at FTMO costs". IC's numbers are approximate: the trades are
   simulated with FTMO's wider spread.
3. **It adds nothing to k** and is not a test (it re-reads existing trade files; no runner job, no ledger row). It is refreshed with each
   batch report.
4. **Use:** if a cheaper venue becomes real (a raw-spread firm or the user's own account, CFD plan §0), its rules come by a new dated
   addendum, written and reviewed by the sceptic before any idea is judged under it. Entries already on the list were seen before that
   rule, so they count as seen results under it (k = real test rows, like data-mined), never as clean.

### A13 (2026-11-17, user: "Commit A13"): volume profiles over a full session are allowed; other tick-volume uses stay parked
Written after the engine owner's two data checks (`data-checks/volume-profile/`, ee21ad3; no ledger rows, engine unchanged) and before
any volume-profile card exists. It narrows §5's "volume-based ideas are parked" for one use only. No bar, zone, route or count changes.
1. **Evidence and its limit.** IC vs FTMO daily tick profiles, 28 FX pairs, 2020-04 → 2021-07 (9,072 days): bin-share correlation 0.992,
   POC in the same bin 85%, the part TPO doesn't explain correlates 0.94 across brokers; where IC's tick POC differs from its TPO POC,
   FTMO's POC sits on IC's tick POC 74% of the time and on the TPO POC 16%. Tick vs TPO on IC (2014–2024): cash session correlation
   0.97–0.98 (POC within one bin 89%), full day 0.87–0.97, week 0.94–0.98. So tick-count profiles measure a market-wide quantity, and
   they differ from TPO mainly over a full day or a week. **Not shown:** that tick count is traded volume (no futures volume to compare),
   or that any level predicts anything.
2. **Allowed:** a **volume profile** (tick count per price bin, from `bars["vol"]`) built over **at least one full session**: a stated
   cash session, a full 24 h day, or a week; composites of whole sessions are fine. The card states: IC tick count is a proxy for
   activity, not traded volume; the session (cash or 24 h, with its clock); the bin size in ATR units; and that a profile is final only
   at its session's last closed bar (a developing profile may be used only as of closed bars, and the card says so).
3. **One family with its TPO twin (k).** Every volume-profile card names its **TPO twin** (the same rule on a price × time profile)
   and picks one of the two as its default. The other may run only as one of the card's at most 3 amber variations (§6.4), never as a
   second card. A twin that already has a screen result is a seen result: a red twin is final (§6.3), so its volume version is not a
   new card; an amber twin may take the volume version as one of its own variations, under its existing budget.
4. **Still parked (§5):** every other use of tick volume: intraday or daily volume levels, volume pace or surges, volume filters, and
   volume-weighted indicators (CCI, MFI, OBV and the like). IDEA-2010, 3007 and 3010 stay held; IDEA-2011 is unblocked only through its
   v2 (volume filter removed). A tick-volume VWAP (weekly or other) is **not** covered here; it is decided with the VWAP discussion.
5. **Checks:** the look-ahead review and the gatekeeper runs treat a module that reads `bars["vol"]` as a hold unless its card is a
   volume-profile card under 2–3; the reviewer checks that the profile uses only closed bars of whole sessions as stated.

### A14 (2026-11-17, user: "yes on the cftc"; context symbols from "I want to do everything you just proposed"): other markets and outside series as inputs
Drafted in `gatekeeper/A14-DRAFT.md`; the sceptic's review (`gatekeeper/sceptic/2026-11-17-A14-draft.md`) passed these two parts with
conditions, all included below. The mining lane (the draft's §3) is **not** part of A14: it was blocked and is decided separately. No bar,
zone, route or count changes for any idea already screened.

**1. Context symbols.**
1. A card may declare up to **3 context symbols** from the research store in the row `| context symbols | … |` (or `none`); none may be a
   traded symbol of the card. They are inputs only, never traded, never a grid axis. The runner refuses a job whose context differs from
   the card's row in either direction.
2. The module gets `ctx["context"][SYM]` arrays aligned to the traded bars at the same timeframe: element i is the last context bar whose
   close time is ≤ traded bar i's close time, with that close time and the staleness age as arrays. Before the context history starts and
   inside its data holes (DE40 2021-09, oil 2017-07, the 2015 and 2017 holes) the value is NaN, never a stale back-fill. No raw context bars.
3. **No re-carding by swapping context:** a card that differs from an idea with a result only in its context symbols is one of that idea's
   amber variations (under its budget) or, if none is left, counts as seen (k = real test rows).
4. **FX context:** an idea with an FX context symbol runs the fx2015 stress test as an FX idea.
5. **Live:** a context symbol must be tradable-data available at every target firm (AUS200, F40, HK50, US2000 are data-only); the firm feed
   check includes the context feed. Before the first finalist with context symbols, one referee comparison with a context symbol (the cBot
   takes the last context bar whose open + timeframe ≤ now).
6. Look-ahead review check 9 (alignment, staleness, declared list). The engine hash changes; rows without context stay byte-identical,
   shown by re-running a sample of committed rows (§4.4).

**2. Outside series (CFTC Commitments of Traders first; rule-derived calendars).**
1. Allowed: public, free series with a **known release time**. Every value carries its release time (UTC) and is visible from the first
   bar that closes after it. COT release = the actual date of each report (holiday shifts, Oct 2013, the 2018–19 catch-up schedule),
   never "the Friday after the as-of date"; the later candidate where unsure. Friday 15:30 New York falls in the pre-weekend entry block,
   so the first usable entry is after the weekend.
2. Research series stop at release time ≤ 2024-12-31 23:59 UTC (unit test on the stored series). The 2024 files' as-of 2024-12-31 report
   (released 2025-01-03) is on disk only, outside the research store. Download and cut are logged.
3. **Vintage, a user-accepted exception (like A2):** CFTC's history files are current versions, re-posted after release (2022–2024 on
   2026-01-15), so they may contain corrections made in 2025–26. No free point-in-time vintage exists. Conditions: (a) before any COT card
   runs, the engine owner bounds the revision size by comparing the history files with point-in-time copies of weekly report pages
   (archived snapshots dated ≤ 2024, a few dozen, read one at a time); (b) cards prefer levels or ≥ 52-week percentiles over week-on-week
   changes near a threshold; (c) a raise-only G2 stress test perturbs COT values by that bound; (d) every COT card states "current vintage".
4. The card fixes, as inputs (not tuned): the report (Legacy / Disaggregated / TFF), trader category, contract mapping, futures-only or
   combined.
5. Not allowed: the news calendar as an entry signal (firm rule), paid or private data, series without release times. Rule-derived
   calendars (monthly options expiry, quarterly index rebalance and roll dates) are computed from published rules, no download.
6. Download approved by the user 2026-11-17: 45 futures-only annual files 2010–2024 (Legacy `deacot<YEAR>.zip`, Disaggregated
   `fut_disagg_txt_<YEAR>.zip`, TFF `fut_fin_txt_<YEAR>.zip`), 57.0 MB, from https://www.cftc.gov/files/dea/history/.
7. **Revision bound measured (2026-11-17, engine owner, `data-checks/cot/README.md`):** 91 point-in-time market-weeks from CFTC's
   own archive pages (7 markets, 10 position fields) are all identical to the stored history, including the 2022–24 files re-posted
   2026-01-15; 95% upper bound on the revised share about 3.3%. The 3(c) stress therefore has no measured size; it is set now, before
   any COT card runs, as a floor: every COT position value perturbed by ±1% (seeded random sign per value), raise-only, in G2.
8. **Also approved (user 2026-11-17, "Approve download"):** CBOE VIX_History, VIX3M_History, VIX9D_History (897,835 bytes, visible
   after 16:15 New York); FRED DGS3MO / DGS2 / DGS10 (refused automated requests on 2026-11-17; not stored yet).

### A15 (2026-11-17, user: "Yes, one sweep", "Yes, full period"): one mining sweep, its own ledger and its own luck bar
Drafted in `gatekeeper/A15-DRAFT.md`. Sceptic: v1 BLOCK (`gatekeeper/sceptic/2026-11-17-A15-draft.md`), v2 PASS WITH CONDITIONS
(`gatekeeper/sceptic/2026-11-17-A15-v2-recheck.md`); every condition is in 10. Nothing in the main pipeline changes.
**1. What it is.** One sweep of **N = 50,000 rules**, drawn once, then stopped and judged. A second sweep needs a new addendum, and then
k counts every mining rule ever drawn and unopened sweep-1 candidates are re-checked at that k.
1. **Spec.** The grammar is written in `mining/SPEC.md`: entry blocks (price-only breakouts, pullbacks, time-of-day, moving-average and
   oscillator conditions, ATR bands; A14 context-symbol and CFTC blocks), each block's parameter values, filters (session, volatility
   third, trend, bloc), stops 1–3 ATR, targets 1–3 R / none / time exit, symbol sets and timeframes from the A3 menu, class. The spec
   states its compliance with A1.5 (nothing chosen from post-2024 behaviour) and §3.7. **The sceptic reviews `SPEC.md` once before the
   draw.**
2. **Non-adaptive and bound.** The 50,000 rules are drawn by a seeded sampler before any result exists; the draw never depends on a
   result. Before the first job, commit the sampler code hash, the seed and the SHA-256 of the full 50,000-rule list (rule id +
   definition hash). The runner refuses any mining job whose rule id and definition hash are not on that list. One engine hash and one
   composer hash for the whole sweep; a change that alters results voids and reruns the whole sweep (k unchanged, 4). **No tuning:** each
   rule is judged at its drawn parameters.
3. **Excluded from the grammar:**
   - unbalanced rules: every block is mirror-symmetric (the short condition is the long condition on negated price); no `side` filter;
   - the `recent` slice and any regime start date;
   - any anchored average or band (session, day, week, intraday dual: the whole §3.7 VWAP family);
   - every use of tick volume (A13); time-of-day values derived from release times;
   - context symbols not tradable at the firms (AUS200, F40, HK50, US2000; A14.1.5);
   - CFTC blocks other than levels or ≥ 52-week percentiles (A14.2.3(b)); CFTC blocks only once the A14.2.3(a) revision bound is done.
4. **Overrides, stated (all for mined rules only):** §7 "one ledger" (own ledger, 2); §6.1 and CLAUDE.md "idea card first" (the
   committed spec and rule list stand in for cards); CLAUDE.md "every test … lands in the ledger" (mined tests land in `ledger-mining/`);
   §6.2 look-ahead review (the reviewer reviews every grammar block, the composer and the spec once, a seeded sample of 50 compiled rules,
   and every rule that reaches judging); §6.6 walk-forward (replaced by in-sample judging at full multiplicity, 3.3); §5 / §11 roles (7).
   The two CLAUDE.md lines are amended with the user's go.

**2. Own ledger.** `ledger-mining/`, written only by the runner (lane `mining`), outside the main git repo (git-ignored). Each day
`mining/LEDGER-HASHES.md` gets one line per file: (byte length, SHA-256); the audit hashes today's file cut to yesterday's length. Mining
rows never enter the main k. Code guards before any mining job, each with a unit test: `is_real` excludes lanes `mining` and
`mining-null`; the runner refuses a `mining` row for `ledger/` and any mining job not on the bound rule list (1.2); `count_k_mining`;
`open_locked.py` uses the mining k for a mined candidate.

**3. Pipeline and storage.**
1. Each rule runs once over 2014-11 → 2024-12 in all four news modes (one row). For every row the runner stores **one compact trade
   array per news mode**: entry_t, exit_t, symbol, side, r_mid, r_net (FTMO). About 8 GB for the sweep (sceptic's estimate). Full trade
   folders only for rules that reach judging.
2. Screen: the §6.3 green test on M0 at FTMO costs. No amber budget.
3. **Judging, in-sample at full multiplicity** (replaces §6.6; nothing is unseen except the locked period). The green rule's own trades,
   judged by every G1 bar (trades, profit factor, yearly blocks, drawdown, hold time) and the mining luck bar (4); no near miss.
   **Window: the full research period 2014-11 → 2024-12** (user, 2026-11-17: "Yes, full period"): σ 0.317, bar about **1.51**; a rule
   with true Sharpe 1.0 / 1.5 / 2.0 passes about 5 / 49 / 94%. G2's fx2015 test applies.
4. **G2 stress** (§6.7) for every rule that passes judging, plus:
   - neighbouring values = its explicit ±1-step neighbours on each parameter (same symbols, timeframe, blocks), run as G2 rows;
   - the long / short bar for mined rules fails a side with under 25% of trades, and an empty side never passes;
   - on symbols whose FTMO add-on is flat or unmeasured (`engine/costs.json` `addon_detail`): a raise-only test at spread × 2 outside the
     cash session, or the G3 firm-feed check on research-period FTMO ticks where they exist, before any locked open.
5. **Nothing is judged until all 50,000 rows exist and the null (5) is reviewed.** Every verdict uses the same frozen k.

**4. Own luck bar.** The A10 / A11.4 bar σ·max(1, √VR)·z with **z = max(z_k, z\*)**:
- z_k = Φ⁻¹(0.95^(1/k)), **k = max(50,000, distinct drawn rules with a screen row) + the main pipeline's real rows** at the time the
  null is reviewed (49 today). k is frozen then. G2 rows, neighbour rows and reruns of the same drawn rules don't change it.
  z_k = 4.748 at k = 50,000 (bar 1.51 at σ 0.317, VR 1).
- z\* from the null (5). **There is no route to a lower bar.** The bar is never lowered, by addendum or otherwise.
- **Expected yield, stated now:** close to zero (pass rates in 3.3). Under zero edge, a mined finalist passes the locked-period median bar
  about 2% of the time at bar 1.51 (normal approximation).

**5. Own null (must pass review before any verdict).**
1. **Replicates:** the same 50,000 rules re-scored from their per-mode compact arrays, with r_mid sign-flipped by one seeded sign per
   (symbol, entry day), the same sign in every mode and every row; costs are not flipped (r_net = flipped r_mid − cost). At least 60
   replicates. No ledger rows; nothing added to k.
2. **Statistic:** per replicate, the maximum over null rules that are green at the screen and pass every judging bar except the luck bar,
   taken over modes M1–M3 (eligibility at any firm), of the standardized Sharpe S / (σ·max(1, √VR)). G2 is not replayed (conservative):
   a null finalist is a null rule that passes screen and judging including the luck bar.
3. **Rule, which only raises:** z\* = the highest standardized Sharpe of any null rule (as in 2) in any replicate, plus 0.01. Then
   z = max(z_k, z\*): no null rule in any replicate is a finalist, by construction, and the bar is at least the formula's.
4. The sceptic reviews the null (counts, z\*, distribution) before any real verdict is computed.

**6. Firewall.**
1. Mining spec, log, null and results live in `mining/` (`SPEC.md`, `LOG.md`, `REPORT.md`), `ledger-mining/` and `runs/mining/`. `LOG.md`,
   `STATUS.md`, `DIGEST.md` and the user's pushes carry counts only (rows, k, how many rules at each stage). Lane briefs list those
   folders as never read. Mined rules are excluded from `ic_watch.py` and the A11.5 batch test (own line).
2. **Reverse direction:** the mining session doesn't read `ledger/`, `runs/`, `results/`, `gatekeeper/IC-WATCH.md` or batch reports;
   the main real rows are in the mining k (4).
3. After the sweep starts, every lane-brief change the gatekeeper makes cites its non-mining reason in `LOG.md`.
4. **Backstop:** a main card that shares any traded symbol, the timeframe and the entry-block family with a mined rule that reached
   judging counts as data-mined (k = all real rows). A card that cites or copies a mining result is invalid. Mined rules are never
   hand-tuned or carded into the main pipeline.

**7. Owners.** A new **mining session** writes `mining/SPEC.md`, the sampler and the composer. The **engine owner** builds the ledger
split, the guards, the per-mode compact arrays, the null re-scoring and the 10,000-rows-a-day cap (real jobs always first). The
**gatekeeper** computes no mined verdict before the null is reviewed; then runs judging and G2 by the pipeline functions; the sceptic
reviews each mined candidate like any other.

**8. Locked period.** One open per mined candidate; at most **2 mined opens a calendar month**, first-come by G2 pass time, no carry-over,
no gatekeeper choice. A mined finalist needs locked-period expectancy at or above the judged period's **median**. For mined opens
`gatekeeper/OPENS.md` records only pass / fail and the bar values; per-symbol and per-direction results go to `mining/REPORT.md` only.

**9. Timing.** The sweep starts after: the A14 context-symbol and CFTC features are in the engine and the CFTC revision bound is done;
the guards in 2 pass their tests; the sceptic has reviewed `SPEC.md`; this addendum is committed. About 5 days at 10,000 rows a day.

**10. Conditions of the sceptic's re-check (`gatekeeper/sceptic/2026-11-17-A15-v2-recheck.md`), fixed now, before any draw.**
1. **One window in every code path:** judging, G2 (including `year_blocks` for "without best year"), the stress re-checks (fx2015,
   swap0), the null's re-scoring and the re-check at the open all use `from_ms` = 2014-11-01. Unit test: a stored mined judging result
   holds years 10.168 and σ 0.3173.
2. **The open's re-check uses the frozen k of §4**, never recounted (unit test).
3. **Null replicates: exactly 60**, seed committed with the sampler hash and rule list (§1.2). If no null rule in any replicate passes
   the non-luck bars, z = z_k. (A flipped stop gap, e.g. the 15 Jan 2015 SNB move, can inflate z\*: conservative, costs power.)
4. **Cost test order, no choice:** the G3 firm-feed check where research-period FTMO ticks exist for the symbol; otherwise spread × 2 at
   all hours outside the symbol's cash session. Cash sessions are listed per symbol in `mining/SPEC.md` (indices: their exchange
   session; metals 08:20–13:30 and oil 09:00–14:30 New York (the former floor sessions); FX: none, so × 2 at all hours).
5. **Mined-only code, on the §2 guard list with unit tests:** the side rules of §3.4 (replacing the empty-side pass for mined rules);
   fx2015 for mined rules = trades inside the quarantine months removed, judged at the same k and σ.
6. **Engine hash pinned:** mining jobs run from a pinned checkout of the engine at one commit for the whole sweep (the main engine may
   keep changing; the sweep doesn't see it).


### A16 (2026-11-17, user: "I agree that I want to add all four"): currency-strength indices; rules for rate series
Drafted in `gatekeeper/A16-DRAFT.md`; the sceptic (`gatekeeper/sceptic/2026-11-17-A16-draft.md`) passed it with conditions, all written
in below. No bar, zone, route or count changes for any idea. A16 inputs are not part of the A15 sweep.

**1. Currency-strength indices (engine feature).**
1. **Definition:** for each of USD, EUR, GBP, JPY, CHF, CAD, AUD, NZD: level_c(t) = (1/7) Σ_d ±log P_cd, using each of the 7 pairs'
   last close ≤ t (sign so that "up" means c strengthened). This equals the cumulated equal-weight per-bar change and needs no start
   date, so a cBot can reproduce it from any start. A module reads `ctx["fx_index"][CCY]` (`level`, `close_ms`, `age_ms`) for the declared
   currencies only, and may use only level[i] − level[i−j] for j ≤ a lookback stated on the card; no nan-skipping reductions (nanmean,
   ffill, rolling with min_periods).
2. **Freshness and NaN:** a constituent is fresh when its close_ms equals the traded bar's close. With fewer than 5 of 7 fresh the level
   is NaN for that bar. Stale constituents otherwise count at their last close (no hole-NaN for constituents, as live). NaN also before
   the history starts and for every currency in the FX quarantine (DESIGN §3.3.2, A14 §1.4: May–Jul 2015), and lookbacks across the
   quarantine are NaN. NaN means no entry, never "filter passes".
3. **Card row and binding:** `| currency indices | USD, JPY |` (or `all`, or `none`). The engine hands only the declared currencies; the
   runner refuses a job whose declaration differs from the card either way; the ledger row carries the declaration and its data_hash
   covers all 28 pairs; rows without indices stay byte-identical (re-run sample, §4.4). Indices are inputs, never traded, never a grid
   axis; the lookback may be one of the at most 3 tuned parameters. The card states that the unnormalised equal-weight index ranks
   volatility (JPY crosses dominate the extremes).
4. **Re-carding:** a card that differs from an idea with a result by adding, removing or swapping currency indices and/or context
   symbols is that idea's variation (A14 §1.3); for a red idea it counts as seen (k = real rows). An index card whose signal uses only the
   currencies of its traded pair(s) is the own-price idea: if an own-price card on the same pair, timeframe and rule shape has a result,
   the same applies. The look-ahead reviewer flags any card whose declared currencies are a subset of its traded pairs' currencies.
5. **Multi-pair cards:** one screen job holds all declared pairs; the runner refuses a second base screen row for the idea; pair subsets
   only through the fixed bloc slice; a hand-picked single pair needs a 2014–2024 reason (A1.5). The card states its conflict rule (what
   happens when a new entry would hold a currency opposite to an open position). The gatekeeper reports the share of trades opened while
   the card holds an opposite position in that currency or bloc; above 1% of trades or 10% of net R, G1 is recomputed without those
   entries before any open. Long / short is also reported per currency exposure, per year.
6. **FX rules:** any card declaring a currency index is an FX idea for the fx2015 stress on every symbol (`fx_idea` takes the index
   declaration; unit test).
7. **Live:** before the first finalist using indices, one referee month (containing a US-only DST week, a holiday and a Sunday open):
   ranks identical on ≥ 99.5% of decision bars, every mismatch explained; G3 builds the index from each target firm's own 28 feeds.
8. **Look-ahead review check 10:** declared currencies only; `level` at index ≤ i; lookback as declared; NaN is no entry; the subset flag
   of 4.

**2. Rate series (FX rate differentials, A14 §2 outside series).** Daily government bond yields only (no policy-rate series). A day's
yield is visible from the next business day of its source (after any news window of that day), never on the release bar; cards use
levels or differences across days, never an entry on the day a value changes. The look-ahead reviewer checks this. Downloads need the
user's approval of the exact file list.

**3. Schedule catalogue (lane theme, not an input):** only clock times and published, rule-derived dates; never an event release.

### A17 (2026-11-18, user: "Commit A17"): a tick-volume VWAP stays parked; VWAP ideas run as a price-only TWAP; fades and old-project derivatives closed
Drafted in `gatekeeper/A17-DRAFT.md` (v1 c5fd2c2 BLOCK; v2 8b9bff2 fixed the checks' bars before data; data checks bffd509; v3 789a99b;
v4 with the re-check's five fixes, `gatekeeper/sceptic/2026-11-18-A17-v3-recheck.md`: PASS WITH CONDITIONS, all met). User decisions:
"i do want to keep vwap", "Yes, keep closed" (old-project derivatives), "Commit A17". No bar, zone, route or count changes; no engine change.
1. **What the checks showed (bars fixed in v2 before the data).**
   - **(a) Across feeds, FAIL on both anchors.** 28 FX pairs, 2020-04 → 2021-07, one price series (IC) weighted by IC's vs FTMO's bar
     tick volume: p95 gap / IC's own VWAP−TWAP p95 = **0.297 (day), 0.357 (week)** against the ≤ 0.25 bar; sign of (close − VWAP)
     agrees on **97.98% (day)**, 99.01% (week) against ≥ 99%. Worst pair AUDNZD (0.515 day). The volume weighting does not carry from
     IC's feed to a firm's well enough for a rule to rely on it.
   - **(b) On IC, VWAP ≈ TWAP.** US500, USTEC, DE40, XAUUSD, EURUSD; session, day and week anchors; 2014-11 → 2024-12: the sign of
     (close − VWAP) differs from the sign of (close − TWAP) on **1.7–5.5%** of m15 closes (highest year 8.0%); never above the 10% twin
     bar. Volume weighting changes little of what a rule would see.
   - **Reading:** what volume adds is small on IC and partly feed-specific. A TWAP needs no volume, so it drops the feed-specific
     weighting; it still carries each feed's price differences (own-price side agreement IC vs FTMO 97.4% day, 99.1% week on FX; 91.7%
     within 0.05 daily ATR of the anchor). Near the anchor IC's VWAP and TWAP agree on only 85% (day) and 80% (week) of closes.
2. **Parked: every tick-volume VWAP** (all anchors, all symbols), as v2 item 1 said for a failed anchor. A13.4 stands unchanged for
   every other tick-volume use. A later re-opening needs a new addendum with new evidence, not a re-run of these checks with other bars.
3. **Allowed: VWAP ideas as a TWAP.** An **anchored average** is defined by its computation, whatever the card calls it: any average of
   prices since a session, day or week anchor (mean, median, weighted, an EMA started at the anchor, a regression line). A **TWAP** = the
   mean of the closed bars' typical price since a stated anchor (the start of a whole cash session from `engine.sessions`, a 24 h day, or
   a week, each with its clock); it is price-only and needs no tick volume. `engine.sessions` has no exchange holidays or early closes:
   a cash-session-anchor card says so and either skips those days from a list on the card or says it trades them. The
   card states the anchor and clock, the typical price, the minimum closed bars since the anchor before any signal, and that the value at
   bar i uses bars ≤ i and resets exactly at the anchor. σ-bands are allowed except under item 5. Event anchors and rolling-window VWAP
   / TWAPs are not covered here (a rolling mean is an ordinary indicator; an event anchor stays parked).
4. **One family.** TWAP and every anchored average, (tick-)VWAP, volume-profile POC and TPO POC of the same period are one family: one
   card for the same idea, never an A13 card and an A17 card for it. A TWAP card whose rule
   matches a screened card except for the central price (session open, midpoint, TPO or volume POC, another mean of the same period) is
   that card's variation (k = real rows; a red one is final; the A16 §1.4 pattern); the gatekeeper lists the matches. IDEA-2001 keeps its
   TWAP variation as decided on 2026-11-18 (REVIEW-FIXES).
5. **Closed for good: VWAP / TWAP fades** (user, 2026-11-18; IDEA-0001's pre-result line). No card fades price toward a VWAP or any anchored
   average (item 3) from a σ-band or a distance trigger, **whatever the target or exit** and **whatever the source**, on any anchor in item 3 or used by the old
   project (session, weekly, intraday dual), nor tests day-of-week cells of such fades. A fade from a developing value-area edge to the
   developing POC (A13) is the same mechanism and is closed too. Re-skins (another band width, another anchor) are the same family. A rolling
   window between half and twice the anchor period, on the old project's 26 symbols, is a re-skin and closed too. Shorter rolling
   means (Bollinger style) and fades to the session open or prior close are different mechanisms and are not covered.
6. **Closed: everything derived from the old VWAP project** (user, 2026-11-18: "Yes, keep closed"). "Other VWAP ideas are welcome" means
   **independently sourced** anchored-average ideas only.
   - **Independent** only when an external source (a paper or public script) gives its own stated rule and its own tested sample, and the
     card's symbols, anchor, direction, trigger and defaults are **all** the source's (with VWAP read as TWAP, said on the card; the CFD on the same underlying counts as the source's symbol,
     any other symbol is a departure). Any other
     departure makes it derived. **Own reasoning never qualifies**: every session in this repo can read the old project's results.
   - **Derived by definition, whatever the source:** any σ-band or distance rule, in either direction, on a session, weekly or dual
     anchor on the old project's 26 symbols, and any day-of-week cell.
   - **The gatekeeper decides**, not the lane: a card with an anchored average (item 3) is held until the gatekeeper chat records "independent" against these
     tests (the A11.3 hold pattern). A derived card is refused, not run.
   - A card that draws on the user's "VWAP × Gamma Playbook" PDF (October 2026 examples) says so and carries `locked period seen: yes`.
7. **Live.** A TWAP needs only prices: the cBot computes it from closed bars since the anchor. The finalist report names the feed the cBot
   runs on (the copy master's). For every target firm (A14 §1.5) with research-period bars of the finalist's symbols, the finalist's
   entry signals are recomputed on that firm's own bars and the share of matching entries reported; the bar is the G3 bar (§6.7 item 2:
   ≥ 80% within ±1 bar), fixed here before any anchored-average card exists. Before the first finalist using it: one referee comparison,
   engine vs cBot on that feed, over FTMO FX 2021-03-08 → 2021-04-09 (US-only DST weeks, Good Friday), including a cBot restart in the
   middle of an anchor period; TWAP within one price tick on ≥ 99.5% of decision bars, every mismatch explained.
8. **Checks.** Look-ahead check 8 stays as it is for tick volume (a module reading `bars["vol"]` for a VWAP fails). For a card with an anchored
   average the reviewer classifies from the module's code, not the card's name (any average of prices since a session, day or week
   anchor counts, and is reported to the gatekeeper for item 6's hold), and checks: closed bars since the stated anchor only, reset exactly there, anchor clocks from `engine.sessions` (tested on
   a synthetic US-only DST week); the card's minimum bars before any signal; before the day's cash-session anchor the TWAP is NaN, never
   yesterday's value carried, unless the card states it; NaN means no entry, never "filter passes". The reviewer fails a fade under item
   5. Gatekeeper runs hold every card with an anchored average until item 6's decision is recorded.

### A18 (2026-11-18, user: "Admit, k = all rows", "All 4 legs, US500 unchanged", "commit a18"): one mechanical exit-structure variation for amber ideas, calibrated on random strategies
From draft v4 (`gatekeeper/A18-DRAFT.md`, 005c0db), after three sceptic reports (`gatekeeper/sceptic/2026-11-18-A18-draft.md`, `…-A18-v2-recheck.md`, `…-A18-v3-recheck.md`; v4 = PASS WITH CONDITIONS, every condition written in). Part 4 of the user's five-part plan. **Expectation, stated before any run:** without persistence the chance of turning green is about 0 for most ambers, 14% for 3000 and 19% for 2001; X2 is expected to turn nothing green; a calibration result of 0 is not evidence that the route finds edges; the drift switch takes some real trend edge off a breakout idea such as 3000 (the conservative direction). In effect a second roll for two near-misses, guarded by the G1 luck bar at k = all rows. Sizing and risk per trade are not here (portfolio stage, after G1). **No real exit variation runs before item 7's calibration result is logged.**
1. **What.** One of an amber idea's at most 3 variations (§6.4) may change **only the exit structure**, never the entry or the symbols. It
   counts inside the budget of 3 (never topped up), is a ledger test (k), is judged like every variation on walk-forward unseen data, and
   the class (§3.4) never changes. Red ideas never get it (§6.3). **A budget closed unused stays closed** (today 1008, 1009, 1010).
   Entries dropped because a longer hold blocks later signals (one position per symbol) are counted on the ledger row.
2. **Ideas already screened (user: "Admit, k = all rows").** For every idea whose first screen came before this addendum's commit, an
   exit variation is judged with the luck bar at **k = all real test rows** at the time it runs, whatever its data-mined and source-overlap
   flags. Ideas first screened later follow their own flags.
3. **The two items (fixed now; no other values, no grid).**
   - **X1 longer hold:** the module's finite `hold_ms` × 3; exit flags, target and stop untouched.
   - **X2 trailing stop:** a trailing stop at the trade's initial stop distance (1 R) behind the **best bar close** since the fill, first
     tightened at the first bar close after the fill, then only at bar closes, never looser than the initial stop; no time-exit change;
     flags and target untouched. **X2 never lengthens a trade**: it helps only where open profit is given back before the original exit.
   - **Which one is mechanical:** X1 if eligible (item 4), otherwise X2. The lane decides only whether to spend the slot. No slice,
     symbol, period or trade-file statistic (MFE, exit reason) may be cited for it.
   - **Reason required, quoted from the card as it stood at its first screen (the screen row's `card_commit`) or from its cited source:**
     for X1 a line saying the **move within a trade** continues after the card's exit; for X2 a line saying the move tends to **give back
     or reverse before** the exit. The "Why it persists" field (an edge lasting over years) does not count. The gatekeeper checks the
     quote against that commit and records it in REVIEW-FIXES before the run. Without such a line the idea cannot use the route.
   - (v1's X3, "the source's exit", is dropped: a source's exit is an ordinary §6.4 variation with its look-ahead review.)
4. **Eligibility.**
   - X1 needs a finite `hold_ms` at the first screen. Not eligible for X1: a card whose declared grid already has a hold, lead or
     exit-time parameter, and a class A card where 3 × H runs past its flat time on more than 25% of the first screen's trades. Those
     take X2.
   - **Drift limit, per symbol:** the override is not applied to any **index or metal symbol** with more than 65% of its first-screen
     trades (M0, default parameters) on one side; that symbol keeps its original exit, and the idea runs on **all its declared symbols** and is judged whole. An
     idea where every index or metal symbol is over the limit and it has no other symbol is out of the route. Today: 1002, 2007, 2012
     out; **3000 runs on all four legs, X1 on EURUSD, USDJPY and XAUUSD, US500 (72% long) keeps its original exit** (user: "All 4 legs,
     US500 unchanged").
5. **Judging the exit variation** (each fail is recorded at the stage named).
   - **G2:** the 65% test on the variation's stitched unseen log applies to each index or metal symbol **the override covers**; one over
     it fails the whole variation. A symbol kept on its original exit is not tested, and its trades stay in the drift share.
   - **G2:** a side with fewer than 30 trades, **pooled over the idea's symbols** in the judged log (from the regime date on a regime
     route), fails (so a one-sided design such as 2004, 100% long USDJPY, cannot pass through this route).
   - **Screen and G1, drift switch:** a trade's drift term = side × the symbol's mean return per hour in its test window's own training
     window × the trade's actual hold in hours ÷ its stop distance (trades before the first test window use the first training window's
     mean); it covers every symbol, including a leg kept on its original exit. Drift share = the mean drift term ÷ the mean **net** R.
     If it exceeds one third, the green test (screen) and the luck bar (G1) use drift-adjusted R = each trade's net R minus its own drift
     term.
   - **G1:** a class C X1 variation reports VR at a Newey–West lag of at least its tripled hold; the larger VR sets σ. The row reports the long
     share per symbol, the weekend share and the drift share.
6. **Engine.** X1 and X2 are a job-level exit override on the module's own intents, applied per symbol as item 4 says (one code path,
   unit tests that flags, targets and stops behave as in item 3, applied to every grid point, new engine hash, bit-identity on rows
   without it). `strategies/null_random.py` gets a side-bias parameter for the calibration arm (default 50 / 50, bit-identical). The override name, the symbols it covers and the dropped-entry count are on the ledger row.
7. **Calibration before the first real use.** The engine owner runs, on the A11 null and its cost-neutral view (112 ambers at mid):
   - X1 on **every** random strategy with a finite hold (ignoring the grid exclusion, for coverage) and X2 on all; reported by class and
     item, with the per-amber green rate next to the filter menu's;
   - a **65%-long arm of 200 random strategies** (indices and gold, class B / C, including 72 h class B and class C holds), the worst
     case the rule admits; in the arm the override is applied to every symbol and item 5's 65% test is not applied (coverage), the
     trigger counts on that basis, and the result with the limit applied is reported next to it; a 100%-long arm for information only;
   - the planted-edge strategies, to report what X1 / X2 cost an edge that ends at the original exit.
   The calibration is the full pipeline (grid, walk-forward, luck bar at k = the real test rows in the ledger on the calibration day) on
   the 1,000; the cost-neutral view is the A11 default-path proxy and does not replay grid selection.
   **Raise-only trigger:** if any random strategy (either arm) reaches the gatekeeper through an exit variation and not through its base
   route, or more than 0.5% of the 1,000 A11 random strategies reach it through all routes together (the arm counts only in the first
   trigger), the route is closed in a dated addendum before
   any real exit variation runs.
8. **Prop fit.** Firm eligibility comes from the news modes as usual; a class B / C exit variation is reported with its weekend share.
   Overlap with other equity-long strategies is judged at the portfolio stage.

#### A18 definitions (2026-11-18, gatekeeper, on the engine owner's eight questions; before any A18 run, no result exists)
No bar, threshold or count changes; these fix how items 5–7 are computed.
1. **Calibration population.** Ambers only (item 1: red ideas never get the route, green ones don't need it), in both views (the 1,000
   full null and the 112 cost-neutral ambers). X1 (every amber with a finite hold, grid exclusion ignored) and X2 (every amber) each run
   as a separate route next to the A11 filter routes V1–V3, not inside their budget. That is more rolls than a real idea gets, so the
   trigger is conservative (raise-only). Trigger 1 = reaches through X1 or X2 and through none of its own A11 routes. The per-amber green
   rate is reported by class and item next to the filter routes' rate on the same ambers.
2. **Judging rules in the engine.** Item 5's drift switch (screen and G1), the 30-trades-per-side test, the 65% test on covered index or
   metal symbols and the class C Newey–West lag (≥ 3 × hold) are built in `engine/pipeline.py` as functions applied only to
   exit-variation routes, with unit tests on synthetic data. The calibration uses them.
3. **Drift term.** The training window's mean log return per calendar hour, μ = ln(last m15 close ÷ first m15 close) ÷ the window's
   calendar hours. A trade's drift term = side × μ × its hold in calendar hours (exit − entry) × its entry price ÷ its stop distance (in
   R). Calendar hours on both sides, so weekend hours count the same way in μ and in the hold.
4. **The 65%-long arm.** 200 strategies, seeded, same generator as the broad null:
   - symbols: 1–3 from the indices and XAUUSD;
   - class B / C at 50 / 50, h1 or h4;
   - frequency 50 / 150 / 400 a year, stop 1–3 ATR, grid 3 × 3;
   - all hold-based exits: B from {24, 48, 72} h, C from {72, 120, 240} h.
   Each runs the full A11 pipeline with X1 as the exit route (it is the drift case: X1 lengthens holds, X2 never does). The 100%-long arm
   is the same 200 draws at bias 1.0, for information only. The seeds are committed before the run.
5. **X2 mechanics.** The bar close is the module's own timeframe close, priced on the side the engine's referee-checked trail
   convention uses. Longs trail at the highest close − 1 R; shorts at the lowest close + 1 R. The trail moves only when it tightens by
   more than half a tick, and it is paused inside a news window while the best close keeps updating. Combined with any module trail, the
   tighter of the two applies.
6. **Dropped entries.** Counted per news mode: entries of the same job without the override that are missing with it. Entries gained
   (X2 can free a slot earlier) are counted separately.
7. **Planted edges.** All 200 (edge05, edge10) run the full pipeline: X1 where the hold is finite, X2 on all. Reported: reached rate,
   screen t with and without the exit route, dropped entries.

### A20 (2026-11-20, user: "Yes, draft it", "Yes, all three", "Commit A20"): real-idea G2, five readings settled
Draft history: `gatekeeper/A20-DRAFT.md` v1–v4; sceptic PASS WITH CONDITIONS on v1 (`gatekeeper/sceptic/2026-11-20-A20-draft.md`) and on
v3 (`gatekeeper/sceptic/2026-11-20-A20-v3-recheck.md`), every condition written in. Set before any real G2 or stress row exists (ledger:
0 stress rows; no `results/g1.jsonl` or `results/g2.jsonl`). Items 1, 2, 3, 5 and 7 tighten; **item 4 lowers the luck bar** for later
ideas (override and size stated there; the user committed with the 0.12 figure in view).

1. **Positive swap set to zero (§6.7 row 3): no rescue by explanation.**
   - **The §6.7 row changes** to "still passes G1"; the clause "or the card explains why the carry persists" is dropped.
   - **When it fails:** a class B / C route fails G2 if it does not pass G1 with positive swap set to zero, at its stored parameter
     path, k and σ (A11.4). The code works this way already.
   - **No rescue** by the card, the gatekeeper or the user after the result. It is a safety bar (§6.6a), as in the null and mining routes.
   - **Why:** each firm sets its own swap, can change it without notice, and offers swap-free accounts. An edge that needs positive
     swap is an edge in the firm's pricing, not in the market.
   - **Ideas whose card names carry as the mechanism** pass only if the price path alone passes G1. The lane briefs say so, so lanes stop
     spending tests on carry-only cards.
2. **COT ±1% (A14 items 3c and 7): the bar is "passes G1".** **[user 2026-11-20: 3 of 5 seeds]**
   - **Rule:** five fixed seeds, 11 to 15. The route passes if **at least 3 of the 5** perturbed runs pass G1 at its stored path,
     k and σ, **counted per news mode**: a mode passes the COT bar if at least 3 of its 5 runs pass G1 in that mode. The worst and
     the median Sharpe are reported. Seeds are never redrawn.
   - **Not chosen:** all 5 must pass (a route near the bar almost always fails), or one draw with seed 11 (a marginal route can fail on
     the draw, and a fragile one can pass on it).
   - **The test is noisier than it looks:** each COT field (Long, Short) moves on its own sign. For a net-position card (200k long,
     190k short) ±1% per leg moves the net by up to about 39%. A single draw is therefore close to a coin flip near the bar.
   - **It is a safety bar** (no near miss): `cot` joins the code's `SAFETY` set and the §6.6a safety list, with a unit test. Profit kept
     and profit factor are reported.
3. **Regime routes: G2 is judged from the regime date.**
   - G2 is judged on the stitched log from the regime date, as G1 and A18.5 do. Base, stressed and neighbour logs and the year blocks
     all start there. This confirms the code.
   - **Before the first real G2 run,** the engine owner re-scores the A11 null's 4 regime routes on this reading and logs the result.
     **Stop rule:** if any of them turns from fail to pass, no real G2 runs until the user has seen it and decided (§8, raise-only).
4. **G2 stress rows do not count in k.** **[user 2026-11-20: yes, with the override and its size in view]**
   - **Override, stated plainly:** this overrides §7 ("each stress test that is pass / fail" counts) and the "all real test rows" k of
     A10.4, A11.3 and A18.2, for stress rows only. The same count applies to the A11.4 re-check at the open and to A15 §4's "main
     pipeline's real rows".
   - **Size, at today's k = 91 (bar 1.153):** one G2 adds 18 to 216 stress rows (a 9-point class A COT route 63; a 27-point class
     B / C COT route 216, because COT runs 5 seeds). Counting them would raise the bar for the next ideas to 1.171 (18 rows), 1.205 (63)
     or 1.270 (216). Not counting them keeps it **up to 0.12 Sharpe lower** (v2 said 0.08, before the 5 seeds). At k = 1,000 the gap
     is 0.017.
   - **Why:** a stress row re-runs one already-chosen route at its fixed path. It is a filter that can only remove a route, not another
     try at the best Sharpe. A15 already does this for mining.
   - **What counts as a stress row (enforced in code; any other row counts in k):**
     - its stage is one of `stress-noise`, `stress-cost`, `stress-swap0`, `stress-cot`;
     - it matches one tune row of a G1 judgement recorded before it **and eligible at one or more firm modes**, on the fields
       `route_g2` checks;
     - it carries exactly that kind's stress spec, with its seed in the kind's fixed list (noise 7; COT 11 to 15);
     - it is the first row for its (route, grid point, kind, seed).

     The runner refuses any other `stress-*` job. FX 2015 has no row of its own on real routes: it is a re-selection from tune rows.
   - **No back doors:**
     - **(a) The idea freezes.** At an idea's first stress row its amber budget closes, and the runner refuses every later screen, amber
       or tune job for that idea. A card that cites a stress result is invalid (as A15 §6.4).
     - **(b) G1 is fixed.** G2 uses the G1 judgement its stress jobs were built from. A route with a stress row is never re-judged at
       G1, and the first G2 judgement in `results/g2.jsonl` governs.
   - **Corrections:** a rerun happens only after an engine fix logged with its reason. It reruns every kind and point of the route as
     `supersedes` rows, the new G2 judgement names the one it replaces, and it is never run for one kind alone.
   - **Order of work:** stress jobs for an idea are queued only after every green route of that idea has its G1 (the freeze refuses
     later tune jobs).
   - **Reporting:** stress rows stay in the ledger, and STATUS reports them as their own count next to the real-test count.
5. **"Passes G1" in G2 re-checks (swap0, FX 2015, COT) means every G1 bar passes outright.** **[user 2026-11-20: confirmed]**
   - **Consequence:** a route that entered G2 as a G1 near miss (§6.6a) fails these re-checks. In effect the G1 near-miss lane is closed
     for class B / C routes, FX routes and COT routes.
   - **Why:** this is the reading the null was calibrated on (the code reads `g1_fn(...)["pass"]`), so the 1% target of §8 holds as
     measured. The softer reading ("no new failed bar") was never calibrated.
6. **FX May–Jul 2015 on real routes: a note only.**
   - **Where it can act:** the unseen log starts in 2016-11, so the quarantine reaches a real route only through the training windows of
     the first three or four of about 33 steps. It never reaches a regime route dated after mid-2017.
   - **Accepted:** the test is close to empty for real routes, and stays as built.
7. **The engine owner's flagged choices are fixed:**
   - **Seeds:** the noise seed is 7, and the COT seeds are as in item 2.
   - **Exit routes (A18):** the swap0, FX 2015 and COT re-checks read the drift-adjusted Sharpe against the stored luck bar.
   - **The drift switch** is on in a stressed log if it was on in the route's G1 **or** is on in the stressed log (the stricter of the two
     builds).

**Order of implementation.**
1. Done 2026-11-20: the user's decisions, the sceptic re-check, "Commit A20"; the lane briefs carry item 1's carry line.
2. **The engine owner implements:**
   - item 2 (seeds and the COT bar in the verdict, `cot` in `SAFETY`);
   - item 3 (the re-score and its stop rule);
   - item 4 (the `count_k` filter, the runner's refusals, the frozen idea and G1);
   - item 7 (the drift switch);
   - `record()` of every G1 into `results/g1.jsonl`. IDEA-2008's G1 is only in its batch report.

   That gives a new engine hash. Unit tests show that a non-matching `stress-*` row counts in k, that a stress row on a route without an eligible G1 counts or is
   refused, that the COT 3-of-5 count is per news mode, that a post-stress screen, amber or
   tune job is refused, and that G2 refuses a G1 re-judged after stress rows. The stored null and A18 G2 route-modes are re-scored, and
   all of it is logged.
3. Then the first real G2 run, when a route passes G1. No real G2 runs before the engine owner's A20 build (its new engine hash) is logged.

**A20.3 stop-rule decision (2026-11-20, user: "Yes, that split").** The re-score (`null/A20-REGIME-RESCORE.json`, engine 5d0ec602f857)
found 9 null regime routes with a stored G2, all edge05 (planted edge), none random: 4 go fail → pass in at least one mode, mostly
because cost and neighbour failures vanish once the pre-regime years are cut. The false-pass side is unmeasured (no random regime route
ever reached G2). Decision: **real G2 is released for routes without a regime date.** **Before the first real G2 on a regime route**,
the engine owner runs a random-strategy regime calibration (random strategies given regime dates, through G1 and G2 on the A20.3
reading; seeds committed before the run) and reports the false-pass share to the gatekeeper and the user. No real regime-route G2 runs
before that report is logged; if the share exceeds the null's, the user decides with it in view (raise-only, §8).

### A22 (2026-11-21, user: "Yes, set it up" and "Agree with all" 2026-11-20; "Agree, write v5", "Agree with all", "Commit both" 2026-11-21): process 2, fixed baskets of small edges judged as one portfolio
Draft history: `gatekeeper/A22-DRAFT.md` v1–v6. Sceptic: v1–v3 (walk-forward selection from tested ideas) blocked; v4 (fixed baskets)
BLOCK (`gatekeeper/sceptic/2026-11-20-A22-v4.md`); v5 PASS WITH CONDITIONS (`gatekeeper/sceptic/2026-11-21-A22-v5.md`: luck 4.8% per
basket, 90% interval 3.7–5.6%; power table reproduced); every condition written in v6, which is committed here unchanged. Set before any
basket card, `ledger-portfolio/` row or `runs/sealed/` file exists; no bar in it was set on a real idea's result (the 0.331 spread, the
dropped profit-factor bar and the 50% drop line come from null and planted runs). **Process 1's bars and k are unchanged.** Item 17 lists
every rule this addendum overrides, for baskets only. **A19 (near-miss portfolio, never committed) is dropped** (user, 2026-11-20); its
equal-risk, bloc and firm-simulation parts are in items 6, 7 and 9. `CLAUDE.md` amended with the user's go ("Commit both"):
`ledger-portfolio/`, sealed members, the isolated writer and classifier, the basket-card sceptic gate.

Marks: **[S4 n]** = objection n of the v4 report; **[S5 n]** = condition n of the v5 report; **[EO]** = the engine owner's feasibility
answer (6cd1831 / 2ed0a09).

#### Two processes
- **Process 1, single strong edges: unchanged.** Idea lanes → screen → G1 (≈ 1.15 at k = 91) → G2 → one locked open per candidate. Its k
  counts only `ledger/`.
- **Process 2, fixed baskets:** 10–12 simple members, chosen **by prior** (mechanism plus published evidence), committed together before any
  is tested, run once over the research period and judged as one portfolio.
  - **The maths:** Sharpe ≈ s·√n ÷ √(1 + (n − 1)ρ) for n equal-risk members, with a ceiling of s ÷ √ρ. The average pairwise correlation
    cannot go below −1 ÷ (n − 1) (−0.09 at 12), so the target is an average near 0.
  - **Expected scale:** the evidence holds about 6–10 moderate conditional leads, so **one basket, perhaps two** [S4 9].

#### Rules

##### A. Basket card, members, writer
1. **Basket card** `baskets/BASKET-NN.md`. It holds:
   - the member card ids, in member order;
   - each member's weight (item 6);
   - the basket class and its named modes (item 9);
   - each member's slot (market group · mechanism · direction · hold), concept (a row of `concepts/TAXONOMY.md` §1), evidence rating
     and source, expected gross edge, cost from `data-checks/cost-in-R.md`, and expected trades a year over 2014-11 → 2024-12;
   - the list of siblings of red process-1 ideas and of cross-group siblings of barred pairs (item 3), generated by script;
   - the writer's prior for the basket Sharpe, stated before any run.
2. **Size: 10–12 members, no filler.**
   - **A member needs:**
     - evidence rated **moderate or better** in TAXONOMY §1 or by a source the card cites and reads in full;
     - the effect in its conditional or multi-day form;
     - **at least 10 expected trades a year.**
   - If fewer than 10 such members can be written, the basket waits.
   - **Excluded:**
     - practitioner frameworks with no costed published test;
     - carry via swap (A20.1);
     - entries triggered by scheduled news (A14 §2.5);
     - long-only as the main logic;
     - market-neutral index pairs (one direction per bloc, item 7).
3. **Members** follow the ordinary card rules: the template, a strategy module (`engine/STRATEGY-API.md`), the look-ahead review, the cost
   table and the hold floor. In addition:
   - **at most 2 parameters,** each at a default taken from its source, with one declared step each way (item 12); grid size 1;
   - **never judged alone, never varied, no amber budget, never a process-1 candidate;**
   - **entries:** market orders, or a stop / limit level that the cBot holds and sends as a market order when the level trades. No resting
     orders at the broker. The kernel models the fill as a market order at the trigger with the usual slippage. The card says which
     [EO];
   - **no copies:** a member never shares traded symbol, timeframe and concept with any process-1 card or with a member of an earlier
     basket;
   - **members are written only by the basket writer [S5 4].** No process-1 card is moved into a basket, and none is held back from its
     screen to keep a pair open;
   - **no siblings of a green or amber process-1 idea [S4 3, S5 1]:**
     - a member never shares **concept and market group** with a process-1 idea that is green or amber at its screen;
     - for a **green** idea, and for an amber idea **positive after costs** at its screen, the bar covers the concept across the idea's
       whole **bloc** (item 7: all indices; all USD pairs; both metals; both oils). A cross without USD has no bloc, so its market group is
       barred;
     - a mined rule (A15) that passes its screen to G1 bars its concept × bloc the same way;
     - **siblings of red ideas are allowed.** A red idea has t under 1.5 before costs, and costs come off, so on average its siblings bias
       a basket against passing. It is not "never": a red idea can be slightly positive after costs. A writer who avoids every red
       sibling ends with untested pairs, so the worst case from that side is no bias;
     - **what remains [S5 1]:** a cross-group sibling (same concept, outside the barred bloc) with a P&L correlation of 0.4 to an idea
       whose known Sharpe is 0.38 adds about 0.04 to a zero-edge basket's expected Sharpe: false passes about 6.5% instead of 5% with one
       such member, about 10% with three (the sceptic's estimate; the correlation is assumed, the direction is not). The basket card lists
       red siblings and cross-group siblings side by side;
     - the barred pairs come from item 15a's slot list and the judged mining list, by script, and are **regenerated at the basket card's
       commit** [S5 3]. A process-1 idea that turns green or amber, or a mined rule that reaches G1, before that commit removes its
       sibling member: the card goes back to the writer with the item number;
   - **"locked period seen" must be "no",** pinned at the basket card's commit;
   - **A1.5 is stated on the card** (nothing chosen from behaviour after 2024). A long- or short-biased index or metal slot justifies its
     bias from mechanism; drift control applies (item 8).
4. **Writer: one Fable 5.2 session per basket, isolated [S4 3].**
   - **Workspace:** the session works in a folder **outside** `~/Projects/Algo Trading`, so no `CLAUDE.md`, project memory or git history
     loads. The folder holds copies of the allowed files only (`lanes/BASKET-WRITER.md` lists them):
     - the four taxonomy reports, **with our results removed by script [S5 1]:** every line with a card id (`IDEA-` or a four-digit card
       number), every "carded" mention and every sentence about our ideas or results. The three found so far are
       `4-practitioner.md:597`, `3-calendar-flows.md:497` and `1-trend-momentum.md:147`;
     - a **ratings table**: TAXONOMY §1 without its "carded" column and without any sentence about our ideas or results;
     - the cost table, the card template, the strategy API and the engine's input modules;
     - `WRITER-INPUTS.md`, made by script:
       - the inputs a card may read;
       - every process-1 card's symbols, timeframe and concept (for the copy rule);
       - the barred concept × market-group pairs (item 3), with no reason given;
       - earlier baskets' member slots.
   - **The gatekeeper copies the writer's output** (cards, modules, run log) into the repo by script, with hashes, and commits it.
   - **One writer session per basket number, no re-rolls [S5 4].** A draft is discarded only when it fails an item of the mechanical
     check that the writer cannot repair; that is logged with its member slots. Any other discarded draft counts in k_b as if it had run
     and failed.
   - **There is no standing member lane.** The public-scripts lane is unchanged; it is reviewed with the other lanes on Fri 27 Nov.
5. **Checks before a basket card is committed, in this order:**
   1. **the gatekeeper's mechanical check:**
      - item 2 and 3 conditions met;
      - ratings as written in the ratings table, or a cited source;
      - each member in its own slot, and trend at most once per market group;
      - costs and expected trades stated;
   2. **a look-ahead review** for every member module;
   3. **the mechanics check** (item 15c);
   4. **the sceptic's review of the basket card**, a pre-registration gate as `CLAUDE.md` requires [S4 3]. It also checks the ratings
      table, `WRITER-INPUTS.md` and the copy; greps the whole workspace for `IDEA-`, four-digit card numbers, "red", "green" and "amber"
      [S5 1]; and re-checks a sample of the classifier's slots (item 15a) [S5 3].

   The gatekeeper never adds, drops or swaps a member on judgment. A failed check goes back to the writer with the item number.
   **Every committed basket card runs, in commit order, and counts in k_b from its commit.** Every change to the writer brief from A22's
   commit on cites a non-result reason (A15 §6.3 wording).

##### B. The run
6. **Weights from the card, a prior, not data:** member i risks w_i R per trade, w_i ∝ 1 ÷ √(its card's expected trades a year), scaled so
   the mean weight is 1.
   - This gives each member about the same yearly risk, so a member trading 12 times a year counts as much as one trading 100 times.
   - With equal risk per trade, the effective member count was 5.6 of 12 [S4 1]. With these weights it is **about 7–8 of 12** even when
     the counts are right (measured 7.6; 6.1 with counts off by a factor of two), because trade count is only part of a member's yearly
     risk: the size of R differs by stop and target style [S5 5]. The card states its expected effective count; the run reports the
     measured one as a single number.
   - The weights never change after the basket commit, even if the counts turn out different.
7. **One run job** (`basket` job) runs every member at its defaults over **2014-11-01 → 2024-12-31**, then applies the firm rules **after
   the run**, for real and null baskets alike [EO]:
   - **no opposite positions on the same symbol**, crosses included;
   - **one direction per bloc**, using the engine's bloc map:
     - metals: XAU, XAG;
     - oil: WTI, Brent;
     - equities: every index;
     - USD: pairs with USD, with the sign written out (long EURUSD = short USD, long USDJPY = long USD);
     - crosses without USD: no bloc;
   - **first in wins by fill time.** At an equal timestamp an exit comes before an entry, and then card order decides [EO, S4 9];
   - **a skipped entry is a shadow position** [S4 7]:
     - it places no trade, books no P&L and blocks nothing;
     - its member stays "in" that trade until the trade's own exit and takes no new entry meanwhile;
     - the live cBot keeps the same shadow positions (one multi-symbol cBot per basket, shared state), so live = tested;
   - **no open-risk cap in the run** (item 9 handles it by sizing).

   It writes **one row** to `ledger-portfolio/`, by the runner only.
8. **Daily series and drift control [S4 6]:**
   - **Day:** a weekday (Mon–Fri, Amsterdam date). The Sharpe uses all weekdays of the period, zero days included, annualised with √252
     (`engine/metrics.py`).
   - **Mark-to-market:**
     - entry day: from the fill to that day's last m15 close;
     - middle days: close to close;
     - exit day: from the previous close to the exit price;
     - all × side × weight ÷ the trade's stop distance.
     - Each trade's own cost legs are booked on its entry and exit days; swap per night = `r_swap_ftmo` ÷ `swap_nights`.
     - A trade open at 2024-12-31 closes at that day's last close.
     - Unit test: a trade's daily values sum to its net R × weight; the same code builds real and null series.
   - **One-sided:** a member is one-sided on a symbol if over 65% of its trades on that index or metal symbol (counted over the whole
     research run) are on one side. This is pinned from the research run and used unchanged at the locked open.
   - **Drift term, in R** (A18 definition 3's units), on every day a trade of a one-sided member is open on that symbol:
     - drift term = side × m × h_d ÷ stop distance × weight;
     - m is the symbol's mean price change per hour: over the research period for the research run, over the locked period itself for
       the locked open;
     - h_d is the hours the trade is open that day (so the entry and exit days count pro rata).
     - drift-adjusted daily R = actual daily R − the drift terms.
   - **The basket must pass every item-9 bar on actual R and again on the drift-adjusted stream.** Fit risk and drawdown use actual R
     only, so a short-biased member is never credited with P&L the account doesn't earn.

##### C. Bars (in each named mode; the worst named mode decides; no near miss)
9. **Research-period bars:**
   - **≥ 200 basket trades** (entries actually taken);
   - **positive in ≥ 6 of the 10 calendar years 2015–2024**;
   - **still positive without its best member** (best = the largest weighted net R over the run [S5 6]; the firm rules re-applied
     without it, so its blocks disappear) **and without its best year** (those days cut) [EO, S4 9];
   - **no gap over 21 days between basket trades in 2023–2024**;
   - **hold time:** at most 10% of trades under 2 minutes (A11.2);
   - **daily Sharpe ≥ the basket luck bar** (item 11);
   - **no daily profit-factor bar.** On a daily stream it only repeats the Sharpe bar at about 0.8 [S4 1]; listed in item 17;
   - **fit risk reported per firm, no pass / fail** (A9) [S4 5]:
     - the risk per weighted R at which the Monte Carlo 95th-percentile drawdown **over a 1-year path (252 weekdays)** is 70% of the
       firm's max loss (daily block bootstrap, 20-day blocks, 10,000 paths, committed seed);
     - capped so that the 99th percentile, over the run's weekdays, of each day's largest open risk stays inside the firm's open-risk cap
       (FTMO 3%, E8 1.5%, Instant Funding and Aqua Flex 1.8%, Aqua funded 0.75% in total);
     - reported with **the return a year at that risk**, per firm;
   - **basket class** = its highest member class. **Named modes** [S4 9]:
     - class A or B: **M0, M2 and M3** (the §3.6 rule A set);
     - class C: **M0 and M2** (FTMO Swing and E8 Pro have no news rule; BrightFunded and Aqua are M2).

     The basket must pass in every named mode.
10. **Sealed member results (the firewall) [S4 3, S4 9]:**
    - Per-member logs and series go only to `runs/sealed/` (git-ignored), **encrypted to a key the user creates and holds** (openssl, built
      into macOS; the runner holds only the public half) [EO, S5 6; user 2026-11-21]. No session, the gatekeeper included, can read them
      until the seal lifts.
    - **In code:**
      - the runner computes every bar that needs member data inside the job, in memory, before it writes the encrypted files;
      - it reports **basket totals and pass / fail only**, with no per-symbol, per-side or per-member figures, in the `ledger-portfolio/`
        row, the console, reports, STATUS, LOG and DIGEST;
      - the row stores the sealed files' hashes;
      - the sceptic checks code and hashes, never member P&L.
    - **What stays a rule:** a session could still re-run a member module through the engine itself. That stays a rule, like the locked
      period.
    - **Process-1 backstop:** a process-1 card that shares traded symbol, timeframe and concept with an earlier member card gets a strict
      card row "copies member: IDEA-4xxx", set by the gatekeeper's screen script. `count_k` reads it, and the card faces k = real rows +
      member cards tested.
    - **When the seal lifts:** only after a basket passes its locked open, when the user decrypts each member's trade list for the §6.8
      cTrader check. The basket is final by then, and no later member may copy its members.
11. **Basket luck bar [S4 4]:** μ0 = 0 + σ0 · max(1, √VR) · Φ⁻¹(0.95^(1/k_b)).
    - σ0 = **the larger of 0.331** (the spread of the basket Sharpe of centred null baskets, v4 report, whole strategies flipped) **and the
      spread measured in item 15** for the card's own matched null, the larger of the two centrings [S5 2];
    - VR = the basket's Newey–West variance ratio, one bar per named mode;
    - k_b = the basket rows in `ledger-portfolio/`, this one included, counted from each basket card's commit (stress and mechanics rows not
      counted).
    - At σ0 = 0.331: 0.54 at the first basket, 0.65 at the second, 0.77 at the fifth, 0.85 at the tenth.
    - **Empirical floor:** for each k_b, the bar is the larger of the formula and the empirical quantile of centred null baskets at the
      same tail probability (item 15). It can rise, never fall.

##### D. G2, locked period, live
12. **G2 on a basket that passes item 9** (§6.7 as amended; stress rows in `ledger-portfolio/`, not in k_b; safety bars, no near miss;
    committed seeds) [S4 8]:
    | test | pass |
    |---|---|
    | noise: prices jittered by 1 spread, signals +1 bar (A4.4) | keeps ≥ 75% of the base P&L |
    | cost stress: spread × 1.5 (swap × 1.5 for B / C) | profit factor ≥ 1.05 (trade level) |
    | positive swap set to zero | still passes item 9 (A20.1) |
    | parameter neighbours: every member one declared step up, then every member one step down | keeps ≥ 70% of the P&L in both |
    | without the 5 best member trades | still positive |
    | FX May–Jul 2015 removed (if any FX member) | still passes item 9 |
    | long and short separately | no side below −0.05 R per trade |
    | without its best symbol (A4.1, as §6.7 now stands) | still positive |
    | COT ±1% (A14 2.7, A20.2), if any member reads COT | passes item 9 in at least 3 of 5 seeds |
13. **Locked period: one open per basket,** after G2 and the sceptic (gate 2), with `gatekeeper/open_locked.py` in a basket mode.
    - **It runs exactly the basket as tested:** the same members, defaults, weights, firm rules and shadow positions, from 2025-01-01 to the
      open date. It uses only this basket's members, so process-1 ideas lose no open.
    - **Data:** the converted locked data (members' symbols and outside series) stays on a gatekeeper-only path. The CFTC 2025–26 files
      need the user's approval.
    - **Before the open:**
      - the A11.4 re-check: the basket's research Sharpe must still clear the luck bar at that day's k_b;
      - the A8.8 guard: if basket trades flattened at an unscheduled gap are over 1% of its trades or over 10% of its net R, the research
        run is recomputed without that flatten. **The recomputed run must pass item 9, supersedes the row, and leaves k_b unchanged**
        [S5 6].
    - **Bar (user, 2026-11-20):** net > 0 **and** Newey–West t ≥ 1.645 on the basket's actual daily stream **in the worst named mode**.
      If any member is one-sided, the drift-adjusted stream (locked-period m) must also be net > 0.
    - **Power over about 1.88 locked years:** 17% at a true Sharpe of 0.5, 25% at 0.7, 39% at 1.0; 5% for zero edge.
    - **After a fail** (item 9, G2, the sceptic, the re-check or the locked bar), the basket and its members are dead. The next basket is a
      new try at k_b + 1.
14. **Live = exactly what was tested:**
    - one multi-symbol cBot per basket runs the same members, weights, firm rules and shadow positions, sized at that firm's fit risk or
      lower (§10);
    - each member gets the §6.8 cTrader check;
    - each firm's consistency and "same strategy" clauses are checked from its own pages before purchase.

##### E. Build, calibration, pace
15. **Engine work in two stages after the mining k freeze,** plus the gatekeeper's preparation.
    - **(a) Gatekeeper, before the first basket card:**
      - **the process-1 slot list [S5 3]:** a script cuts every screened process-1 card to its "Why should this exist" and "Rules"
        sections, and each mined rule that reaches G1 to its rule text from the committed A15 rule list. A classifier subagent in an
        isolated folder like the writer's (item 4) reads only those cuts and the slot vocabulary and writes each one's concept(s) and
        market group(s). The list is committed; the barred pairs (item 3) come from it and from the judged mining list by script, so no
        session opens `ledger-mining/` for them;
      - the ratings table and `WRITER-INPUTS.md` (item 4), also by script.
    - **(b) Stage A, about 7–8 engine days [EO]** (null and planted only, no real member):
      - **the series:** daily mark-to-market and drift control (item 8);
      - **the job:** the `basket` job with item 7's rules and shadow positions;
      - **sealing:** sealed logs and hashes (item 10);
      - **the null re-run in M1–M3:** 1,000 random + 200 built-in-edge + the A18 long arm;
      - **a stand-in card** fixed in the Stage A plan before any run: 12 class B / C member profiles spanning the slot vocabulary (h1 to d1,
        10–120 trades a year, two one-sided slots);
      - **matched null:** about 100 seeded null strategies per member profile (symbols, timeframe, class, trades a year, stop and hold,
        side share), as null rows [EO, S4 2]. Arm strategies are used for one-sided slots [S4 6];
      - **the luck check:** ≥ 10,000 baskets, one null strategy per slot, **centred two ways** and cost-neutral [S5 2]:
        - per trade: each null trade's mid-price daily values × a seeded random ±1 (as A15's sign flips);
        - per strategy: each null strategy's whole series × one seeded ±1, which keeps what a strategy carries as a whole (a side tilt,
          clustered trades);

        **the larger spread of the basket Sharpe is the measured σ0, and the larger quantile is the empirical floor** for k_b = 1 … 10,
        each with a 90% interval that resamples **null strategies**, not baskets [S4 4];
      - **planted power:** planted net R = the centred value + x on the exit day, with x per member set so its expected Sharpe is s:
        x = s × its daily sd × √252 ÷ its trades a year (s = 0.25, then 0.5) [S4 2]. Pass rates with 5, 8, 10 and 12 of 12 planted, firm
        rules and shadow positions on, **"pass" = every item-9 bar at k_b = 1** (fit risk is reported, not a bar);
      - **the return a year at fit risk** per firm for passing planted baskets [S4 5];
      - **drop rule:** if 12 of 12 planted at s = 0.25 pass under 50% of the time, the route is dropped before any real basket runs.
        **Expected now:** about 70% (the sceptic's prototype: 71.5%, 62–72% across its cases). **It is a build check** [S5 5]: it fires
        only if the build is broken, and passing it is no evidence that baskets find edges;
      - the report goes to the user, who decides on Stage B with the return a year in view.
    - **(c) Mechanics check per basket, before its basket card is committed [S4 7]:** a `mechanics` job runs every member at its defaults
      over the research period and **keeps no P&L**. Its row in `ledger-portfolio/` is not counted in k_b and holds only, per member: runs
      (yes / no) and trade count against the card's expected count.
      - **Allowed fixes:** bugs only (a crash, a code error that blocks entries, a wrong session time or unit), each with its reason, a new
        look-ahead review and a LOG line. Never a parameter, rule or weight change.
      - A count that is off without a bug stays as it is.
      - **The job writes no trade file outside `runs/sealed/`, and its row schema has no R field** (unit test); each re-run after a fix
        is logged [S5 6].
    - **(d) The per-card null:** item (b)'s luck check, both centrings, is re-run on the basket card's own matched null before its judged
      run (raise only).
    - **(e) Stage B, about 4–5 engine days, only on the user's go after Stage A:**
      - `ledger-portfolio/`;
      - the runner's `basket` and `mechanics` jobs;
      - **runner refusals:** a basket card not committed before the run; a member module changed after that commit; a second run of a
        basket; a second basket run in the same calendar month; a threshold changed;
      - basket G2;
      - `open_locked` basket mode;
      - **correction path:** a judged run hit by an engine fault is re-run on the fixed engine; the new row supersedes it (A20 wording),
        k_b is unchanged, and it is logged. **Limits [S5 6]:**
        - the fault must be shown on a null or unit test that does not use the basket;
        - the re-run happens whichever way the first result went;
        - a bug in a member module is not an engine fault: the basket stands as run;
        - the runner's "second run" and "same month" refusals name this one exception;
    - **(f) The basket cBot,** about 1.5–2 weeks for the first basket [EO]: one multi-symbol cBot with shared state and shadow positions;
      the user builds.
16. **Pace: at most one basket run per calendar month** (Amsterdam). No basket runs because a card "looks good".
17. **Overrides, listed and sized [S4 8]:**
    - **§7 "one ledger" and `CLAUDE.md`'s "every test … lands in the ledger":** `ledger-portfolio/` is added, written only by the runner
      (`CLAUDE.md` amended at commit with the user's go). The writer's and the classifier's isolated folders and reading lists are a
      second `CLAUDE.md` amendment.
    - **Process 1's k is unchanged.** The exemption would be worth 0.08–0.20 Sharpe on process 1's bar if member results leaked; item 10
      seals them and adds the copy backstop (12 rows on k = 91 move the bar by about 0.01).
    - **A10.3 / §6.6a:** members never clear the single luck bar; the basket bar (item 11) replaces it for the basket only.
    - **§6.6's profit factor ≥ 1.15 is not used for baskets** (item 9). The luck bar with the measured σ0 holds luck at ≤ 5% per basket.
    - **§9 item 2:** members run at defaults.
    - **A9 fit risk:** a 1-year path is pinned for baskets. A9 set no horizon; the firm simulation (§10) still decides sizing.
    - **A11.4:** `open_locked.py` gets a basket mode; the re-check at the open is kept (item 13).
    - **§6.7:** every row ported as it now stands (item 12).
    - **§8's "through every route" target:** at most 5% of zero-edge baskets clear item 11 **per basket**; about 11% that at least one of
      five does (earlier baskets were judged at lower bars) [S4 4]. Of those, 5% clear the locked bar. Source overlap can raise the real rate
      (Known limits), and so can cross-group siblings of barred pairs (about 1.5 points per member, item 3); siblings of red ideas lower it
      on average.
18. **A19 (near-miss portfolio) is dropped at A22's commit** (user, 2026-11-20). Its equal-risk, bloc and firm-simulation parts are in
    items 6, 7 and 9.

#### Power (normal approximation; Stage A measures it)
Assumptions:
- 12 members with item 6's weights (equal yearly risk);
- the basket Sharpe is 16% below that of 12 equal, independent members (v4 report: 1.04 → 0.87): about 5% from firm-rule skips and 11%
  from unequal member risk [S5 5]. A real basket with offsetting pairs and 1–4 week holds may skip more than the null pool did (15.6% of
  entries);
- bar 0.54 at the first basket and 0.65 at the second, spread 0.331;
- locked t ≥ 1.645 over 1.88 years.

| real members | real Sharpe | avg correlation | basket Sharpe | passes, 1st basket | passes, 2nd basket | then passes locked | reaches money (1st) |
|---|---|---|---|---|---|---|---|
| 12 | 0.25 | 0 | 0.73 | 71% | 60% | 26% | **18%** |
| 12 | 0.25 | 0.05 | 0.58 | 55% | 42% | 20% | **11%** |
| 10 | 0.25 | 0 | 0.61 | 57% | 45% | 21% | **12%** |
| 8 | 0.25 | 0 | 0.48 | 43% | 31% | 16% | **7%** |
| 5 | 0.25 | 0 | 0.30 | 23% | 15% | 11% | **3%** |
| 12 | 0.50 | 0 | 1.45 | ≈ 100% | 99% | 64% | **63%** |
| 8 | 0.50 | 0 | 0.97 | 90% | 84% | 38% | **34%** |
| 0 | — | 0 | 0 | 5% | 3% | 5% | **0.25%** |

- **The sceptic's prototype reproduces the table** (v5 report, 20,000 null and 3,000 planted baskets per case, M0): first basket 71.5%,
  56%, 38% and 20% at 12, 10, 8 and 5 real of 12 at Sharpe 0.25; 88% at 8 of 12 at 0.5; zero edge 4.8%.
- Planted +0.05 R class B / C strategies have a median Sharpe of about 0.25, and +0.10 R ones about 0.5 (v3 report).
- **What a pass earns** (gatekeeper check on synthetic streams, LOG 2026-11-20 19:58): at FTMO fit risk over a 1-year path, a stream
  earns about 3.3% a year at Sharpe 0.8, 4.7% at 1.0 and 6.0% at 1.2. This holds for any stream of that Sharpe, process 1 included.

#### Known limits, stated now
- **Member quality is the main risk:** 12 of 77 process-1 ideas are positive after costs, which is what luck alone gives, and the
  literature says most short-horizon effects die after costs.
- **Source overlap:** published effects whose samples cover 2014–2024 are partly in-sample, so the research-period result flatters them.
  Only the locked period is clean.
- **Knowledge after 2024 (A1.5):** the writer model knows 2025–26; this cannot be removed. Long-biased index and metal slots are the
  exposed case (items 3, 8).
- **Locked power is low (17–39%), and each basket gets one open.**
- **Each basket is one try:** a revised basket is a new basket at k_b + 1. Sealing stops informed selection; it doesn't make retries free.
- **The neighbour row is weak** (two of many combinations); nothing is tuned, so it is a check, not a guard.
- **Returns at safe sizing are modest:** about 3–5% a year at FTMO for a basket Sharpe of 0.8–1.0. Whether that justifies an evaluation fee is
  for the firm simulation and the user.
- **The gatekeeper has seen process-1 results.** This is limited by the mechanical check, the isolated writer and classifier, the
  scripted inputs, the sibling rule, one writer session per basket number and the sceptic's basket-card gate (items 3–5, 15a).
- **The writer knows the rule.** It can infer that a barred pair did well. The bloc-wide bar removes the same-bloc case; cross-group
  siblings in other blocs remain, at the cost stated in item 3.

#### Order of implementation
1. Done 2026-11-21: the user's "Commit both"; `CLAUDE.md` amended; `lanes/BASKET-WRITER.md` in force for the first writer session.
2. **Engine owner, after the mining k freeze:** Stage A (item 15b; about 7–8 engine days). Its report (luck check both centrings, planted
   power, the drop rule, the return a year at fit risk) goes to the user, who decides on Stage B (item 15e) with it in view.
3. **Gatekeeper, before the first basket card:** item 15a (the cut-card classifier in its isolated folder, the slot list, the barred pairs
   by script, the ratings table, the stripped reports and `WRITER-INPUTS.md`), each script committed.
4. **No writer session before the user's Stage B go**, since every basket card needs the mechanics job (item 15c) before its commit. Then
   at most one basket a calendar month (item 16).
5. The user creates the sealing key when Stage B is built (item 10); the runner holds only its public half.

### A23 (2026-11-25, user: "Okay, let's get to work. I agree with all six" 2026-11-24; "Commit A23" 2026-11-25): baskets become the main route; process 1 pauses; an evidence lane; the basket's locked bar moves to a scale gate
Draft history: `gatekeeper/A23-DRAFT.md` v1 (5b0614e), v2 (23f1797). Sceptic: v1 PASS WITH CONDITIONS
(`gatekeeper/sceptic/2026-11-24-A23-v1.md`, six conditions, all written into v2 and marked **[S n]**); v2 PASS WITH CONDITIONS
(`gatekeeper/sceptic/2026-11-25-A23-v2.md`: ten wording fixes, each written in below exactly as given; no run and no new decision
needed). Both reports were shown to the user unedited. Where the sceptic offered a choice (scale gate or a middle bar at the open),
the user chose the scale gate. **Nothing here changes a bar, a count or a verdict for any idea whose result exists.** No basket card,
`ledger-portfolio/` row or `runs/sealed/` file exists, so every basket rule changed here is changed before any basket result.
Overrides of A22, for the cases named only: item 2 (size, from the second basket), item 3's sentence on holding back a screen
(the blanket pause only), item 9 (best member → best 2 for 13–20 members), item 13 (the locked bar; drift for every member and
symbol), item 15b (re-run at the card's size on its own matched null). `CLAUDE.md` amended at this commit (the isolated-sessions
rule names the evidence lane and its blind checker; layout rows for `concepts/evidence/` and `papers-inbox/`).

#### Why (numbers, 2026-11-24)
- **Process 1 after 9 days of real tests (15–23 Nov):** 80 ideas screened, 94 real rows. 48 of 80 positive before any cost, 13 after
  costs, 1 green (failed G1: unseen Sharpe 0.38), 0 candidates. Median edge before costs +0.010 R against a median cost of 0.051 R.
- **The best of 80 is what luck gives:** the highest screen Sharpe is 0.55; 80 zero-edge ideas over ten years give a best of about
  0.75 (sd of a ten-year Sharpe ≈ 0.31).
- **The mining sweep:** 50,000 rules, 0 finalists; 10 screen-green against 8.0 a null replicate.
- **Published single-concept Sharpes on our markets are 0.3–0.6** (`concepts/TAXONOMY.md`), below G1's ≈ 1.15. A Sharpe-0.3 edge has
  t ≈ 0.95 on ten years, so it cannot be recognised alone at any honest bar. Only a portfolio of such edges can be tested.
- **By lane (screens):** literature 16 → 5 positive after costs (median edge before costs +0.030 R); Claude's ideas 45 → 5 (+0.014 R);
  public scripts 17 → 3 (+0.003 R). By timeframe: m5–m30 50 → 4 positive after costs; h1 30 → 9.
- **What these numbers do not carry [S, "Why"]:**
  - the lane split is mostly a timeframe split (literature at h1: 4 of 5 positive after costs; below h1: 1 of 11), so it is no
    argument for the evidence lane, which rests on the supply problem alone;
  - the h1 rule is informed by results (9 of 30 against 4 of 50) but has a cost reason that predates them (median cost 0.043 R at h1
    against 0.074 R below); it only narrows;
  - **the power table's premise, members with a net Sharpe of 0.25, has no support in the ledger:** literature at h1, the closest
    thing tested, gave 0.55, 0.32, 0.27, 0.01 and −0.67 (mean 0.10), and the positive ones are barred for baskets;
  - the basket's last bar is loosened in the week the first two routes returned nothing. No basket result exists, so the letter
    allows it; item 7 therefore moves the old bar to the scale gate instead of dropping it.

#### The user's six decisions (2026-11-24)
1. Basket size: the first basket 10–12 members; later baskets up to 20 when the evidence carries it, never fewer than 10.
2. Baskets are the main route; single-edge testing pauses, except "your ideas".
3. The rotation's remaining designs are not carded or screened (the sceptic to rule: see "For the sceptic", 1).
4. The basket's locked-period bar becomes "net positive" (no t bar), with a small live start.
5. Extra paper finders opened now instead of at the cycle review.
6. A git-ignored `papers-inbox/` for PDFs the user downloads.

#### Rules

##### A. Process 1 pauses
1. **From A23's commit the literature lane, Claude's ideas and public scripts write no process-1 card,** and the rotation
   (`lanes/ROTATION.md`) ends. "Your ideas" stays open under every process-1 rule as it stands (card first, look-ahead review, screen,
   G1 at k = all real rows, G2, one locked open). **A "your ideas" card is never** a design of the dossiers W02–W06, a card closed as
   `unscreened (A23)`, or a design meant as a basket member [S 3c].
2. **Process 1's bars, k, ledger and verdicts are unchanged.** No screened idea is re-judged, re-run or varied because of A23. Red stays
   final; closed ambers stay closed.
3. **Cards committed but never screened at the pause** are closed as `unscreened (A23)` and are not screened later without a new
   addendum: IDEA-2018 (rotation W02 design 1; committed 24 Nov 14:06, before the user's decision at about 14:20; no job, no row),
   and the parked 2003, 2010, 3007, 3010. Designs of the dossiers W02–W06 that were never carded stay uncarded.
   - **This overrides A22 item 3's sentence "none is held back from its screen to keep a pair open", for the blanket case only
     [S 3a]:** the pause covers every lane and every concept alike, is decided with none of these cards' results seen (none
     exists), and rests on process 1's base rate, not on any one card. A22 bars siblings of green and amber ideas because a seen
     positive result selects the basket's members; an idea never screened carries no result to select on. The sceptic: no bias; it
     moves baskets from "biased against" to "neutral".
   - **It keeps almost nothing open:** the month-end pair on indices is already barred (IDEA-2012, amber, positive after costs), as
     are the pairs of W01 and W06; W04 has no cardable design. Only W05 on yen crosses and the metals part of W03 stay open. **A
     member on either is listed on the basket card as a cross-group sibling** (about 1.5 points of false pass each, A22 item 3)
     [S 3e].
   - **Revival is all-or-none [S 3b]:** the five cards are screened later only all together, in commit order, under one decision
     and a new addendum.
   - **The copy rule still binds:** a member never shares traded symbol, timeframe and concept with any process-1 card, screened or
     not (A22 item 3), and the dossiers are in neither the basket writer's nor the evidence lane's folder [S 3d].
   - The scheduled lane and screen tasks were switched off on 24 Nov 14:25 pending this ruling, so that no result on these cards
     arrived while the draft was open. **The sceptic ruled: not screened (v1 report, condition 3).**
4. **A "your ideas" card trades h1 or slower,** unless its card shows a measured move of at least 3 × its cost from
   `data-checks/cost-in-R.md` (the hold-floor steer of 2026-11-20, made a card rule).

##### B. Baskets (changes to A22; everything not named stays)
5. **Size (A22 item 2) [S 5]:** the first basket has 10–12 members, as written. From the second basket on, **the size is the number
   of members the writer can write that meet item 2, from 10 to 20.** The gatekeeper sets no target and the brief names none. "No
   filler" stands.
   - **Dilution, stated:** 20 members of which 12 are real give a basket Sharpe of about 0.56, against 0.73 for the 12 alone; it
     takes 16 real of 20 to match. A22 counted 6–10 moderate leads. A larger basket helps only if the added members are real.
   - **Before a basket of more than 12 members is committed,** the engine owner re-runs item 15b at that member count on the card's own
     matched null, with the Stage A code unchanged: the luck check (σ0, the empirical floor), the matched null, planted power, **the skip rate, the
     effective member count and the return at fit risk with the open-risk cap**. Planted power runs on the card's own matched null
     (no second stand-in card). Its luck bar uses the larger of 0.331 and the σ0 measured at its own size.
   - **Item 9's "still positive without its best member" becomes "without its best 2 members" for 13–20 members.** G2's "without
     the 5 best member trades" stays as written.
   - **The drop rule reads "n of n planted" at the new size** and stays a build check.
6. **Member timeframe:** h1 or slower. (The stand-in card already spans h1 to d1.)
7. **Locked bar (A22 item 13), replaced before any basket exists:** net > 0 on the basket's actual daily stream in the worst named
   mode, **and net > 0 on the drift-adjusted stream built for every member on every symbol, FX and oil included** (locked-period m;
   A22 built it only for members over 65% one-sided on an index or metal), both in the worst named mode [S 2]. **The Newey–West t ≥ 1.645 bar moves from the open
   to the scale gate (below); it is not dropped** [S 1]. Everything else in item 13 stands (one open, exactly the basket as tested,
   the A11.4 re-check, the A8.8 guard, a fail is final).
   - **A pass at the open is called "not failed", never "confirmed" or "passed out of sample"**, in STATUS, DIGEST, OPENS and the public showcase [S 1b].
   - **What it costs:** a zero-edge basket that clears item 11 (≤ 5%) then clears the locked bar about 50% of the time instead of
     5% (less after costs). Through the whole route: **about 2.5% per basket instead of 0.25%.** Over five baskets, item 17's
     "about 11% that at least one clears item 11" becomes about 5.5% that a zero-edge basket reaches money, instead of about 0.6%.
   - **What it buys** (normal approximation on A22's power table; locked pass = Φ(S·√1.88)):

     | real members | real Sharpe | avg correlation | basket Sharpe | passes, 1st basket | then passes locked (was) | reaches money (was) |
     |---|---|---|---|---|---|---|
     | 12 | 0.25 | 0 | 0.73 | 71% | 84% (26%) | **60%** (18%) |
     | 12 | 0.25 | 0.05 | 0.58 | 55% | 79% (20%) | **43%** (11%) |
     | 10 | 0.25 | 0 | 0.61 | 57% | 80% (21%) | **46%** (12%) |
     | 8 | 0.25 | 0 | 0.48 | 43% | 74% (16%) | **32%** (7%) |
     | 5 | 0.25 | 0 | 0.30 | 23% | 66% (11%) | **15%** (3%) |
     | 12 | 0.50 | 0 | 1.45 | ≈ 100% | 98% (64%) | **98%** (63%) |
     | 0 | — | 0 | 0 | 5% | 50% (5%) | **2.5%** (0.25%) |

     The ratio of a fully real basket to a centred zero-edge one falls from 72 : 1 to 24 : 1, and a basket with only 5 real members
     reaches money 15% of the time.
   - **The case that matters more [S 1a]:** a basket of published effects that look like 12 × 0.25 in 2014–2024 (flattered by
     source overlap, A22's Known limits) and are worth less after:

     | forward edge left | passes research | then passes locked (was) | reaches money (was) |
     |---|---|---|---|
     | none | 71% | 50% (5%) | **35%** (3.5%) |
     | a quarter | 71% | 60% (8%) | **43%** (6%) |
     | half | 71% | 69% (13%) | **49%** (9%) |

     A fully real basket against a flattered empty one is 60 : 35 = **1.7 : 1** (was 5.2 : 1): that is the evidence value of the
     open now. If one basket in five is real and the rest flattered, a basket that reaches money is real 30% of the time (was 56%).
     About 12% of flattered empty baskets end up funded (was about 1%), because a zero-edge stream passes a two-step evaluation
     about one time in three. That is the price.
   - **Why the user accepts it:** a false pass costs one evaluation ticket (one entry fee) and some months, not capital
     (`CFD-PORTFOLIO-PLAN.md` §0: one evaluation at a time, at most one ticket a month, a fixed own-money cap; gate G5 = the
     first evaluation is the forward test; G6 = ≥ 50 live trades within the backtest's range before scaling; the kill rule).
   - **Scale gate [S 1c]:** a basket that passes goes to **one** evaluation at one firm. **No second account, larger size or G6
     step-up for that basket until the Newey–West t on its actual daily stream from 2025-01-01 (locked days plus live days, the tested weights,
     worst named mode) is ≥ 1.645.** The check dates are written on the basket card before the open: at most four check dates;
     if the card lists more than one, the bar is 2.0 at every check. **This gate is in addition to G6, never instead of it; after
     the last listed check fails, the basket does not scale without a new addendum.**
   - **The alternative the sceptic sized, not taken here [S 1d]:** a middle bar at the open in place of the scale gate: t ≥ 1.0
     gives 0.8% whole-route luck and 36% to money for the fully real basket; t ≥ 0.5 gives 1.5% and 49%. The sceptic prefers the
     scale gate. **User, 2026-11-25: the scale gate** ("Commit A23").
   - **Ratings that lean on post-2024 data [S 2]:** a rating that needs a `locked period seen` source to reach "moderate" cannot
     carry a member; the ratings table marks such rows.
8. **Pace (A22 item 16), unchanged:** at most one basket run per calendar month. Each extra basket raises the luck bar (0.54, 0.65,
   …), so one larger basket is preferred to two small ones, only if the added members are real (item 5).

##### C. The evidence lane (replaces the literature lane's carding)
9. **What it does:** reads papers in full and writes one evidence note per paper in `concepts/evidence/`: the effect and its
   mechanism, markets, sample and dates, the published effect size and costs, replication and post-publication evidence, what our
   data can express, **the evidence against**, `locked period seen` (A1; no numbers after 2024), and a rating on TAXONOMY's own
   scale (strong / moderate / weak / none, definitions unchanged). **The lane's rating is final once item 11's checks pass**, and a
   rating can go down as well as up [S 4a, 4e]. The brief does not say how many members are wanted. It writes no card, no module and no design ranked for testing, and runs no test.
10. **Result-blind, by construction [S 4d]:** the lane is **a separate session, never a subagent of the gatekeeper chat**, in an
    isolated folder outside `~/Projects/Algo Trading` (like the basket writer and the classifier, A22 items 4 and 15a), prepared by
    the gatekeeper's script with the writer-grade strip: the cleaned taxonomy reports, the ratings table, the cost table, the user's
    PDFs, and its brief. No list of concepts or markets already tested, and no dossier. The sceptic greps the folder before the
    first session. It never
    reads the ledgers, `runs/`, `gatekeeper/`, `reviews/`, STATUS, LOG, DIGEST or any card. (`CLAUDE.md`'s isolated-sessions rule is
    amended to name it and the blind checker, at this commit.)
11. **The ratings table grows only from evidence notes:** a new row or a changed rating is written by the evidence lane, with its
    notes cited. **The gatekeeper never sets or changes a rating.** It has seen results and runs script-level checks only: every field present, source and pages
    listed, the PDF's hash. Whether a rating matches the scale's words is checked by **a blind checker** (a fresh isolated session,
    never a subagent of the gatekeeper chat, with the notes and the scale, nothing else). Every note is checked, never a chosen few, and every bounce is logged with its
    field [S 4b]. The sceptic samples the notes at each basket card's review (A22 item 5.4).
12. **Reading order, by rule [S 4c]:** TAXONOMY §1's rows in table order, rows without a full-text source first; within a row,
    long samples and post-publication replication first. A change to the brief cites a non-result reason. A PDF the user adds
    outside `PAPERS-WANTED.md` is logged as user-chosen.

##### D. Sources (the user's decisions 5 and 6; not DESIGN rules, recorded here and in OPERATIONS / STATUS)
13. **Finders opened now** (was: at the cycle review): Unpaywall, CORE, Semantic Scholar, and the NBER and BIS working-paper pages,
    for finding and reading full texts only, one page at a time. Every other part of the source closure stands until the cycle
    review (about Wed 16 Dec 2026).
14. **`papers-inbox/`** (git-ignored): PDFs the user downloads from `concepts/PAPERS-WANTED.md`, a list the gatekeeper keeps from
    the evidence lane's blocked reads. A paper showing data after 2024-12-31 is flagged `locked period seen` (A1).

#### What A23 does not change
**A22's drop rule and the user's Stage B decision stand** [S 6]: baskets become the main route before Stage A has reported, and
Stage A can still end the route. At this commit, `lanes/ROTATION.md`, `lanes/LITERATURE.md`, STATUS, OPERATIONS and `CLAUDE.md` (the
isolated-sessions rule) get matching edits.

The engine, its cost model and its hashes; every process-1 bar and k; A22's weights, firm rules, shadow positions, sealing, bars of
item 9 (except item 5's best-2 clause), the luck bar's formula, G2, the mechanics check, the writer's isolation, the sceptic gates, the pace; A15 (one sweep, used);
the locked period's rules.

### A24 (2026-11-25, user: "agreed lets do this", "Commit A24 fully"): basket members are designed from a paper plus a mechanism, and may carry a fixed menu chosen by walk-forward inside the seal
Draft history: `gatekeeper/A24-DRAFT.md` v1 (b74c8b9), v2 (cd7cfa8). Sceptic: v1 PASS WITH CONDITIONS
(`gatekeeper/sceptic/2026-11-25-A24-v1.md`: nine conditions, all in v2, marked **[S n]**); v2 PASS WITH CONDITIONS
(`gatekeeper/sceptic/2026-11-25-A24-v2.md`: eight wording fixes, each written in below as given; no run and no new decision). The
engine owner's feasibility answer is marked **[EO]** (part B buildable, about 5–6 engine days plus 1–2 days of runner time). All
reports were shown to the user unedited. **The user committed parts A, B and C in full, against the sceptic's advice and the
gatekeeper's** (both: part A now, the first basket without menus); the sceptic's finding that the menu lowers power unless its
options beat the default is in "Known limits", and item 9's test (ii) and item 11 decide whether any basket uses menus. Layer 3
(a free sandbox with a one-shot exam) is not part of A24. **Nothing here changes a bar, a count or a verdict for any idea whose
result exists.** No basket card, `ledger-portfolio/` row or `runs/sealed/` file exists, so every basket rule changed here is
changed before any basket result. Process 1 is untouched.

#### Why
- **The user's aim (2026-11-25):** a portfolio of many uncorrelated small edges with a portfolio Sharpe of 1 to 2; hypotheses and
  base rules from papers; Claude's market reasoning (who is on the other side, who is forced to trade, when) added to each one; the
  result unique, not a copy of a published rule.
- **Published rules decay** after publication, so a paper's rule as printed is a starting point.
- **What optimisation can and cannot do on our data:** telling a member with Sharpe 0.25 from a variant at 0.45 is a difference of
  0.2 a year: t ≈ 0.3 on a 24-month training window and ≈ 0.6 on 8 years (if the two variants correlate 0.5; 0.45 and 0.89 at
  0.8; 0.20 and 0.40 if independent) [S]. No selection method picks the better of two small-edge
  variants reliably on ten years. So most of the gain must come from design before the test (part A); the menu (part B) is a
  mechanical second layer whose gain is expected to be modest.
- **What the target needs:** with 8 effective members, a portfolio Sharpe of 1.0 needs members at about 0.35 and 1.5 needs about
  0.53; with 16 effective members, 0.25 and 0.38 (with A22's 5% skip loss: 0.37 / 0.56 and 0.26 / 0.39) [S]. A22's power table assumed 0.25, which the ledger does not support (A23, "Why").
- **What is refused, and stays refused:** adding or dropping rules after a result is seen (CLAUDE.md: no automatic loop adds
  filters after seeing results). The record: 5 amber variations, all still amber; IDEA-2008 tuned, 0.38 on unseen data against a
  bar of 1.09; 50,000 mined rules, 0 finalists; the VWAP and RoboQuant projects.

#### Rules

##### A. Member design: paper plus mechanism, before any run (changes to A22 item 2 and the writer's brief)
1. **Each member card is built in four written steps, in this order:**
   1. **Base:** the paper's hypothesis and rules as published, with the evidence note(s) it rests on (`concepts/evidence/`, A23) or
      the source read in full, and the rating.
   2. **Mechanism:** who is on the other side, why they pay, who is forced to buy or sell and when, and when it should fail.
   3. **Additions:** at most **2 added conditions**, each following from step 2 or from a source read in full, each using only the
      closed input set (context symbols, VIX family, yields, COT, currency-strength indices, sessions and calendars, A13 profiles).
      Each has at most one parameter, at a default taken from a source or a stated convention, never from a result. **A member
      still needs ≥ 10 expected trades a year with every addition on. Each added parameter has one declared step each way, and
      A22 item 12's neighbour row steps all of a member's parameters** [S 2].
   4. **Hold and exit:** the choice among the paper's hold, a longer hold and a shorter one, and the exit style, with the cost
      arithmetic from `data-checks/cost-in-R.md` (cost per trade against the expected gross move at each hold).
2. **"What differs from the published rule, and why"** is a row on every member card (the firms require our own strategy; a
   member is never a published rule unchanged).
3. **Limits:** the base keeps A22's at most 2 parameters; with the additions a member has at most 4. The writer stays blind to
   every result of ours (A22 item 4, unchanged). **Nothing from the old lanes enters the writer's folder. An added condition is
   classified like a concept (item 15a); one that shares its concept and bloc with a green or amber process-1 idea is barred, by
   script** [S 1]. (The mechanism reasoning comes from the writer itself and its sources, not from our lane files.) The
   sibling rule, the copy rule and the exclusions of A22 items 2–3 stand.
4. **The sceptic's basket-card review (A22 item 5) also checks** that each addition names its mechanism or source and that no
   default can be traced to a result.

##### B. A fixed menu, chosen by walk-forward inside the seal (changes to A22 items 2, 7, 8, 9, 11, 15)
5. **A member card may declare a menu, before any run:** up to **3 slots** (for example: an added condition on or off; exit
   style; hold length), at most 3 options on an ordered slot and 2 on an unordered one (on / off, exit style), so at most **18
   variants** (2 × 3 × 3: one unordered and two ordered slots), the base included. Every option
   meets part A (a reason from mechanism or source) and is written on the card. A22's "grid size 1" becomes "the declared menu".
   A member without a menu runs at its defaults, as in A22. **The default is the variant the writer expects to be best. A menu
   is declared only where the writer states it cannot rank the options. Slots are ordered (hold, a threshold); unordered slots
   have 2 options. Weights (A22 item 6) use the default's expected trades. Mechanics runs every variant, counts only** [S 4].
   The run uses the menu shape the card declares, not always 18 [EO].
6. **Selection is mechanical and unseen-only:** the engine's existing walk-forward (`wf_select`, §6.6: 24 months of training, 3
   months traded unseen, 3-month step, first unseen month 2016-11) picks the variant for each window. **The neighbourhood
   average applies along ordered slots only; a 2-option unordered slot is not averaged. The score is the worst of the basket's
   own named modes** (M0 and M2 for class C) [EO]; process-1 behaviour of `wf_select` stays bit-identical behind a default.
   **A trade open at a window boundary runs to its own exit; the member takes no new entry on that symbol meanwhile (as a shadow
   position)** [S 8, EO]. The stitched record is still not exactly executable (the new pick's log assumes its own earlier
   history); the share of trades a boundary touches is measured on the null and reported. **A member's stream is its stitched unseen record, 2016-11 → 2024-12.** No person and no session sees
   which variant was picked or how any variant did: the picks and every per-variant figure are member data and are sealed (A22
   item 10).
7. **One period for the whole basket:** if any member has a menu, every member's stream and every basket bar use
   **2016-11-01 → 2024-12-31** (about 8.2 years). The firm rules and shadow positions (A22 item 7) are applied after stitching.
8. **Bars that depend on the period (A22 item 9), for a basket with a menu:**
   - "positive in ≥ 6 of the 10 calendar years 2015–2024" becomes **"≥ 5 of the 8 calendar years 2017–2024"** (62.5% against
     60%; Nov–Dec 2016 count as a year only for the best-year cut, as the 2014 months do today);
   - **power on the menu period, all variants equal** (first basket, bar 0.61): 63% at 12 × 0.25 (was 71%), 47% at correlation
     0.05 (55%), 50% at 10 real (57%), 36% at 8 real (43%), 20% at 5 real, 99% at 12 × 0.5, 84% at 8 × 0.5 [S 9];
   - ≥ 200 basket trades, the gap bar, the hold-time bar, "without its best member(s)" and "without its best year" are unchanged;
   - the walk-forward's own unseen-trade minimum (§6.6) does not apply per member: no member is judged alone.
9. **The luck bar is re-measured, never assumed (A22 items 11, 15):**
   - **the null mirrors the selection:** each null member gets a menu of the same shape as its matched real member, chosen by
     the same `wf_select`, stitched the same way. **Null variants are one null strategy's entries with the same slot kinds varied
     (hold, exit, a random gate of matched trade share). Sign flips are keyed to member and entry time, common to all its
     variants** [S 5]. A gate is a seeded keep / drop mask applied after the run; 40 null strategies per slot for the mirror,
     about 9–10 hours of runner time for a full menu [EO]. **σ0 for a menu basket is the largest of 0.369, the mirrored spread (40 a
     slot) and the spread at defaults on the menu period (100 a slot); the mirrored spread and floor carry their own 90%
     interval, resampling null strategies; raise only**;
   - **planted power is pinned before any run: (i) all variants at s; (ii) default at s, others N(s, 0.10), variant
     correlation 0.8, at s = 0.25, 12 of 12 planted. Menus are used only if (ii) is at least as high as the same card at defaults over 2014-11 → 2024-12. The
     50% drop rule applies to (i) on the menu period** [S 6]; σ0, the empirical floor, the matched null and planted power
     are measured on that;
   - **the floor scales with the shorter period:** 0.331 × √(10.17 ÷ 8.17) = **0.369**; σ0 = the larger of 0.369 and the measured
     spread. At 0.369 the bar is **0.61** for the first basket and 0.72 for the second (was 0.54, 0.65; fifth 0.86, tenth 0.95) [S];
   - **k_b is unchanged** (one row per basket): the menu's variants are not counted one by one because the null carries the same
     selection. The sceptic checks the mirror before the first basket card with a menu.
10. **Locked open and live (A22 item 13, A23 item 7):** each member trades **the variant picked on the last training window
    (2023-01 → 2024-12), frozen.** Nothing is re-selected on data after 2024-12-31, at the open or live (CLAUDE.md: no strategy
    is re-tuned on live data). **`open_locked` recomputes the pick in memory from pre-2025 data, checks it against a salted hash
    in the row, and writes it only to the sealed files** [S 7, EO] (**one hash over all members' picks in member order, never one
    per member; no session enumerates it: a rule, as A22 item 10**); the cBot gets the picks in clear only after the seal lifts
    (a passed open). **G2 (A22 item 12) gains a row: picks lagged 8 windows keep ≥ 70% of the P&L; stress re-runs keep the base
    run's picks** [S 8].
11. **Order:** this is built after Stage A's report and only if the user's Stage B decision is a go. **The first basket may be
    committed without menus** (part A only) if the engine work for part B would delay it; a basket's menus cannot be added after
    its card is committed. **Test (ii) runs on the stand-in card before any writer brief allows menus, and again on each menu
    card's own matched null before its judged run. On a fail every member runs at its defaults over 2014-11 → 2024-12, with no
    rewrite.**

##### C. Evidence volume (not a DESIGN rule; recorded in OPERATIONS at commit)
12. The number that goes up is **papers read in full per day**, not cards per day. The evidence lane runs up to 3 sessions a day
    in its isolated folder, each followed by a blind-checker batch; the gatekeeper reports notes written, papers blocked and
    ratings changed in the digest. Usage is watched: the lane runs on Fable 5.2 and is the first thing cut if the weekly limit is
    at risk.

#### Known limits, stated now
- **The menu's gain is small by arithmetic** (see "Why"). Under (i) the menu always costs (63% against 71%; the shorter period
  raises the bar by 13%, 0.54 → 0.61); item 9's test (ii) alone decides whether menus are used.
- **Tested is not exactly live:** the research stream re-picks every 3 months; the locked period and live use one frozen pick.
- **More freedom for the writer means more ways to fit what the model already knows about 2014–2024.** The blind writer, the
  source-or-mechanism rule and the sceptic's card review limit it; they do not remove it. The null cannot mirror it.
- **Four parameters instead of two** raises each member's capacity to fit noise, and the null cannot mirror what the writer
  model remembers of 2014–2024. **If design freedom flatters each member by 0.03 / 0.05 / 0.10 Sharpe in-sample, zero-edge false
  passes are 8% / 10.5% / 20% instead of 5%; with A23's net-positive locked bar that is 4–10% to money instead of 2.5%** [S 3].
- **The menu can do harm** [S, finding 1]: selection adds only about +0.02 Sharpe over the menu's average at a spread of 0.10,
  and the default is picked in about 3% of windows, so the member becomes the menu's average. If the other options are worse
  than the default by 0.10 on average, the first-basket pass rate falls from 71% to 38%; if better by 0.10, it rises to 90%.
  Hence item 5's "only where the writer cannot rank the options" and item 9's test (ii).
- **Overrides, listed** [S, question 5]: §6.5 rule 2 (every combination a test: not counted one by one here, the null mirrors
  the selection), A22 item 2 / 3 (grid 1, never varied), items 7, 9, 11, 12, 13 and 15, for baskets with menus only. **Part A changes A22 item 3 (2 → 4 parameters), item 5.4 and item
  12's neighbour row for every basket from A24's commit.**
- **Gatekeeper prep added by [S 1]:** the item-15a classifier also classifies every added condition, and the barred-pairs script
  checks it; built before the first writer session.
- **Not in A24:** layer 3 (free optimisation on 2014–2022 with a one-shot exam on 2023–2024). Proposed only if part B
  disappoints, as its own addendum.

### A25 (2026-11-29, user: "no menus as you recommended", "yes, sceptic then commit"; "i agree" 2026-11-27): the first basket without menus; the menu test re-pinned; the locked open made checkable; Stage B fixed by reference
**What it is:** the sceptic's conditions of 29 Nov (`gatekeeper/sceptic/2026-11-29-stage-B-firm-sim-A24-menu.md`) written as rules,
plus the user's two decisions of 27 and 29 Nov. It adds no new freedom: every item tightens or fixes a reading.
**Written before any basket result exists.** No basket card, `ledger-portfolio/` row or `runs/sealed/` file exists. Real tests 94.
**Overrides, listed:** A22 item 13 (the engine at the open, the crash rule); A24 item 9 (the fixed variant correlation of 0.8 becomes a
measured band; "at least as high" becomes "at least 1 point higher") and A24 item 11 (the per-card re-test follows item 5 below).
Each is stricter than the text it replaces.
**Sceptic on the draft:** PASS WITH CONDITIONS (`gatekeeper/sceptic/2026-11-29-A25-draft.md`); its wording changes are applied
item by item, literally (draft record: `gatekeeper/A25-DRAFT.md`).
**Open beside it (user, 29 Nov: "i need to get funded within months not years"):** the evaluation size. Item 14 leaves it to its own
addendum; a per-firm risk-ladder simulation is ordered for it (the capital plan's §0.1 ladder is the starting point).

##### A. The first basket
1. **No menus in the first basket** (user, 29 Nov: "no menus as you recommended"). Every member runs one rule,
   fixed on the card, over the full period 2014-11 → 2024-12. The writer may still build the member its own way under A24
   part A (the paper's rule, the mechanism, at most two added conditions, the exit); if it expects its variation to beat the
   published rule, the variation **is** the member's rule (A24 item 5: "the default is the variant the writer expects to be best").
   One rule means one: a member card carries no second rule, no fallback and no comparison run of the published form.
2. **Ten well-supported members before twelve** (user, 27 Nov: "i agree"). Inside A23's 10–12: the writer fills ten slots from the
   best-supported concepts and adds an eleventh or twelfth only if its concept's rating in the ratings table is not below the
   lowest rating among the ten. No slot is filled to reach a count; with fewer than ten such members the basket waits (A22 item
   2). The count is the writer's and is fixed at the card's commit; the gatekeeper does not choose or change it (A22 item 5).
3. **Look-back limit:** no member may need more than 24 months of history of any input (its own symbols, context symbols, outside
   series, indices) before its first trade; a window that grows with all available history counts as more than 24 months (the
   locked store warms up from 2023-01). The card's mechanical check lists each member's longest look-back and refuses more.

##### B. Menus (A24 part B) are parked, and their test is re-pinned before any use
4. **A24's test (ii) does not run as planned.** Stage `null-a24-menu` and menu pieces 4–6 are not built or run now. `engine/menu.py`
   (stitching, selection, period bars) stays in the engine, unused; an ordered slot with two options is refused.
5. **Before any later basket may carry a menu, all of this holds** (sceptic, Part 3):
   - **Correlation rule:** for each cell, the correlation between the daily net results of every pair of variants of one null
     member is averaged over pairs, members, null strategies and named modes on the mirrored null, before any planted run, and
     logged. Between 0.75 and 0.85 the cell runs as is; above 0.85 the planted run brings it to 0.8 (a seeded share of each
     non-default variant's entries gets its own random sign, share = 1 − 0.8 ÷ measured; the mirrored luck check keeps the shared
     signs); below 0.75 it runs as is (the stricter side). After an adjustment the planted run's correlation is measured again;
     outside 0.75–0.85 the cell does not run and goes back to the sceptic.
   - **Two-arm mirror:** the mirrored selection runs twice on the same variants, once scoring centred mid R and once centred mid R
     minus each trade's own cost; the larger spread and the larger floor are the bar. Raise only.
   - **Comparator:** the same card at defaults over the full period, every named mode jointly, on the same 8,000 baskets (paired).
     This replaces the fixed 62.6%. A basket passes an arm when it clears every A22 item 9 bar in every named mode, each arm
     against its own luck bar (the menu arm: the two-arm mirror's). Planted strengths stay as A24 item 9 has them (0.25, 12 of 12
     planted, other variants spread 0.10).
   - **Tie rule:** the menu arm passes a cell only if its pass rate is at least 1.0 percentage point (80 of 8,000 baskets) above
     the defaults arm, on unrounded figures. Anything less, including lower, means no menus for that cell.
   - **Per shape:** each menu shape is its own cell, fixed before the run: the full 2 × 3 × 3 on 12 of 12 members; one unordered
     2-option slot on 12 of 12; the same on 3 of 12. In the third cell the three menu members are the first three in card order.
     A writer brief may allow only what a passed cell tested: its shape and at most its number of menu members; a pass at 12 of
     12 does not allow fewer. A fourth cell is an addendum.
   - **In the plan before the run:** the other variants' planted strengths are drawn afresh for every basket and member; the
     mirrored luck check runs first and its spread and floor are the menu arm's bar; every seed (baskets, planted strengths, the
     sign dilution) is committed in the plan before the run; each cell runs once. A24 item 11's re-test on a menu card's own
     matched null follows these same rules.
   - The sceptic reads the plan again before the run.

##### C. The locked open: "exactly the basket as tested" (A22 item 13), made checkable
6. **Members unchanged:** the stress runs and the locked open refuse a member card, module, imported repo module or look-ahead
   review, or a basket file or per-card null file other than the one the judged run used, newer than the judged run's basket
   file commit.
7. **The open refuses before any member runs** when the A11.4 re-check fails or an A8.8 answer is "yes". A failed re-check kills
   the basket (A22 item 13, unchanged). After a "yes", the open may follow only once the recomputed research run of A22 item 13
   has passed item 9 and superseded the row; if it fails, the basket is dead. A refused open reads no data after 2024 and is not
   the basket's one open.
8. **Engine at the open:** the judged row's engine hash; or, if the engine has changed, a replay job in a research process (never
   the locked one) first re-runs the basket's research run in memory on that engine and compares every basket figure of the
   judged row in every named mode to the last digit, writing one row that holds only "identical: yes / no" and the engine hash.
   The row is not counted in k_b and is not a second judged run; one replay per engine hash. The locked job refuses unless a
   "yes" row exists for its own engine hash. A "no" refuses the open; a mismatch alone authorises no re-run: either the open runs
   at the judged row's engine hash, or a named fault goes to the correction path with its limits. (Replaces the gatekeeper's
   reading of 25 Nov, "a logged bit-identity sample on null rows".)
9. **One open, and a crash:** the locked process seals the member files and then writes its row, in that order. A re-start after
   a crash needs a new opening line with a new token and a logged crash note, and only if no row and no sealed file exist.
   Sealed files without a row stop the open: that case goes to the user and the sceptic. The locked process shows or writes no
   result figure (console, log, temporary file) before the sealed files and the row. The crash note is committed before the
   re-start. A second crash goes to the user and the sceptic.
10. **The 2025 switch:** in a locked process the runner accepts only the basket's locked job; the opening line of
    `gatekeeper/OPENS.md` is in a commit before the run; the locked row stores the token's hash; judged, stress and locked stages
    read and write only the repo's own `ledger-portfolio/` and `runs/sealed/`; the locked store is built by the gatekeeper's
    script at the open, not earlier, and after the open the same script seals it to the user's key (or the user moves it out of
    every session's reach); a permission change alone does not count.
11. **Items 6–10 are in the engine, each with a test, and `gatekeeper/open_locked.py`'s basket mode is written and committed,
    before the first judged basket run.** A later change to that script is read by the sceptic before any open.

##### D. Stage B's readings, fixed by reference
12. The definitions the engine was built to are in `null/PLAN-A22-STAGE-B.md` at commit `800dad2` (engine hash `8538a2365493`): the
    commit, made before A25's, in which the plan file was brought up to date with the fixes of items 6–10, the correction file's
    five rows, the key pin and the replay job. Where the plan and this addendum differ, this addendum decides. Listed: the
    basket file and registry (k_b = the basket's position among counted registry entries), the per-card null file, the judged
    row's fields (basket totals and pass / fail only; named modes only), G2's four log-only tests (written only on an item-9 pass,
    pass / fail only; the per-side figure weighted by member weight; the five best trades removed without re-applying the firm
    rules; FX May–Jul 2015 and the best symbol removed with the firm rules re-applied), the A8.8 guard as two yes / no fields, the
    correction file's five rows, and the sealing key pinned on the registry entry. A change to any of them is an addendum.
    The neighbours row stores the share kept only when at least three members declare a parameter step, else pass / fail only.
    The sceptic checks the registry's order against git commit order at each basket card.
13. **Two limits the code cannot hold stay rules:** a correction is re-run whichever way the first result went; and there is no
    correction of a correction without the user's decision and the sceptic's report; and after a basket's locked open no
    correction can turn a fail into a pass or give a second open.

##### E. Money (readings of the firm simulation; the capital plan's §0 is unchanged)
14. **Live size stays A22 item 14's: each firm's fit risk or lower.** The firm simulation's 2 ×, 3 × and 4 × rows are readings,
    not options; 3 × and 4 × also breach the open-risk cap in most baskets (FTMO 3%, E8 1.5%, Instant Funding and Aqua Flex
    1.8%, Aqua funded 0.75%). A larger size needs its own addendum.
15. **No ticket at a firm whose daily-loss or max-loss rule differs from the rules simulated** (FTMO's two-step: fixed max loss,
    daily limit from the day's start) **before that firm's own rules are simulated** (trailing limits and limits from the day's
    high were not modelled).
16. **Reading rule for every money table:** medians and survival, never means (a basket with no edge averages a positive figure
    per ticket in the model, because the fee caps the loss). Figures come from the "all baskets" rows or from fresh-luck
    re-draws, never from "passing baskets" rows that re-use the stream the basket passed on.

#### What A25 does not change
A22's bars and luck bar (0.54 at the first basket on the 0.331 floor), A23's locked bar and scale gate, A24 part A (member design),
the period 2014-11 → 2024-12, the one-basket-a-month pace, the seal.

**Order of commits (sceptic):** the engine owner's fixes and the updated plan file were committed first (`800dad2`); A25 is committed after it.

### A26 (2026-11-30, user: "Yes, commit v2 as the next addendum"): one intraday evidence scout; what qualifies a published intraday rule; one new rule is enough for a literature-card proposal

**PARKED 2026-11-30, 22:00 Amsterdam (user: "Park the A26 scout and log why. Skip the oil-only search and leave the nine fixes and
cost check on hold."):** no scout session ran, no cost table was built, no fix of the pre-launch review was applied. Why: after the
sceptic's sweep 6 class × market-group pairs are new, and none shows a path to all of section 4's requirements in the notes we
hold (lead-lag into oil: the size; announcements in FX and metals: 8 events a year, nothing on other releases in notes 56 and 59;
announcements in oil: 104 events but only a surprise-conditioned move in the row-74 notes; gaps in metals and oil: about 52
weekend gaps a year). Nothing below is in force while parked. Restarting needs the user's word, the nine pre-launch fixes
(`gatekeeper/sceptic/2026-11-30-intraday-scout-prelaunch.md`) and a fresh folder; a narrower scout needs a new addendum and the
sceptic. This is a park, not the section-7 stop: no count was made.

**Sceptic (v1, 30 Nov):** PASS WITH CONDITIONS, 18 conditions (`gatekeeper/sceptic/2026-11-30-intraday-scout-v1.md`): "A v2 with the
18 conditions written in can be committed without another sceptic run, once the user has chosen on 9 and 10." Each condition is
marked **[S n]** where applied. Added after that review, on the user's word and not re-read by the sceptic: overnight financing in
both cost bars with a credit set to zero (4. item 4); one continuation under a shared 900,000-token cap (7.); scout notes kept
outside the ratings table (2. item 5).
**User, 30 Nov:** "one genuinely new qualifying rule is enough to bring me a card proposal … Complete the full planned search even
if one qualifies early, and count the six reference effects only as a check against our earlier screens." · "Use the paper's
reported gross return for the initial screen only when the rule is reproducible at tradable CFD prices. Compare it with median and
stressed costs at the actual entry and exit times, and flag where costs use the IC spread pattern as a proxy." · "make it explicit
that applicable overnight financing is included in both pass/fail cost thresholds … Any continuation should only finish the missing
classes and stay within the original 12-new-paper budget." · "Keep the cost check and scout launch on hold for separate approval."
**No result exists that this addendum governs:** no scout note, no cost-in-bp table, no card. Real tests 94. Section numbers below
(1.–9., "1.4" = section 4) are this addendum's own. **The session's brief is `lanes/EVIDENCE-SCOUT.md`,** committed with this
addendum; the card list, the instrument map and the slot definition are `gatekeeper/intraday-scout/MATCH-AND-MAP.md`.
**On hold, each for the user's separate word:** the cost check (3.) and the scout session (9. step 4).


#### 1. What the scout is
One evidence-lane session (isolated folder outside the project, prepared by `basket_prep.py`, blind to every result; A23 item 10)
reads published intraday effects in full and writes one evidence note per paper, plus one **scout block** per tradable rule the
paper prints. It sees no cost table, computes no verdict and ranks nothing **[S 6]**. Afterwards a script sets each printed gross
return against the CFD's round-trip cost at the rule's own entry and exit times. No card, no module, no backtest, no ledger row.

#### 2. Overrides and additions, listed (one dated addendum, committed before the session)
1. **A23 item 12 and `lanes/EVIDENCE.md` "Reading order"** (table order): for this one session the order is Part 2's list.
   Item 12 asks for a non-result reason. **Stated honestly:** the reason is the user's priority and a timing requirement on the
   capital side; the gatekeeper and the user have seen results, so the choice of "intraday" is result-informed. **Seven of the
   eight classes, and all six reference rows, already have a screened or closed process-1 card** (1.5) **[S 18]**. The class list
   is the gatekeeper's map of known ground; it steers toward tested ground, not toward winners.
2. **`lanes/EVIDENCE.md` "do not go back to a row":** the six reference rows are revisited, one named paper each (1.6), only to
   fill scout blocks. No rating on those rows changes from a re-read.
3. **A23 item 9** (note fields; "no design ranked for testing"): the note gains the scout block; rules are listed as printed,
   unranked.
4. **A23 item 10** (folder contents) **[S 16]:** the folder holds `reference-notes/` (the six named checked notes) and a symbol
   list with trading hours; it does **not** hold `RATINGS.md`, `reports/`, `cost-in-R.md` or any cost table.
5. **A23 item 11 and the note format [S 16]:** a note on a new class is named `S<class>-<first author>-<year>.md`, with
   "Concept row: none (scout class n)". Scout notes go to `concepts/evidence/scout/`, are checked by the blind checker, and
   **do not enter `RATINGS-EVIDENCE.md`**: `evidence_ratings.py` does not read that folder. Each still carries a rating on the
   scale. The session writes no `RATINGS-PROPOSED.md`.
6. **`lanes/EVIDENCE-CHECKER.md` [S 16]:** the checker's brief gains the scout block: every number has a table and page, own
   arithmetic is marked, no field empty.
7. **`OPERATIONS.md` [S 16]:** one scout session and one checker batch outside the evidence lane's daily count (A24 item 12).
8. **A1 [S 16]:** `locked period seen` is a field of the scout block and a column of the script's table. No number or direction
   after 2024-12-31 is recorded anywhere.
9. **A23 item 1, for scout cards only (1.8):** a rule that qualifies may be proposed as a **literature card**, lane
   "literature (scout)". It is never booked as "your ideas" **[S 9]**.
10. **A23 item 4, for scout cards only [S 10; the user's choice]:** the "measured move of at least 3 × its cost" is met by the
    paper's printed gross return against `cost-in-bp.md` under 1.4, **and only for a rule reproducible at tradable CFD prices**.
    Nothing is measured on our data before the card; any such measurement would be a test and count in k.

**Not changed:** sources (A23 item 13); every bar; the locked period; the h1 rule for basket members (A23 item 6: nothing found
here can be a basket member); "red is final" (A23 item 2). **A cost, stated [S 16]:** under A22 item 3's copy rule a later scout
card closes its concept × symbol × timeframe for baskets.

#### 3. The cost table (`data-checks/cost-in-bp.md`; engine owner; needs its own go) **[S 4, 17]**
- **What:** round-trip cost in basis points of price, per symbol and **per 5-minute slot of the New York day**, 2014-11 →
  2024-12-31, FTMO venue, through the engine loader. For a rule: half-spread at the **entry slot** + half-spread at the **exit
  slot** + commission.
- **Columns:** median; 75th percentile; **stressed** = 75th percentile with spread × 1.5 (G2's stress); swap per night, long
  and short, in bp, with the triple-swap night marked. The swap is **part of both pass/fail costs** when a hold crosses 17:00
  New York (1.4 item 4).
- **Proxy flag, per symbol:** whether FTMO's pattern through the day is **measured** (FX) or is **IC's pattern plus a flat
  add-on** (indices, metals, oil: `engine/costs.py`). Where it is a proxy, FTMO's own widening at the open, close and daily
  break is not in the number, and the 75th percentile is understated. The flag is carried into every row of the result table.
- **Also printed:** first date in the store, the daily break and rollover hour per symbol.
- **Costs only:** spreads, commission, swap, dates, hours. No price change, range or volatility by slot; no return, direction or
  signal; no ledger row; `engine/costs.json` and the engine hash unchanged. **The script is committed and read by the sceptic
  before it runs.** It need not run before the session (the scout never sees it); its slot definition and the symbol map of 1.4
  are committed with the addendum.
- **Not in the number, stated on the table:** news slippage (one extra spread within 2.5 minutes of a release).

#### 4. What qualifies a rule (computed by script from checked notes; no judgment)
A rule qualifies when **all** hold:
1. **Reproducible:** entry time or condition, direction, exit and hold are stated so that two people would code the same rule,
   from closed bars of m5 or slower and tick count alone.
2. **At tradable CFD prices [S 7; the user's condition]:** the printed return is measured between prices a dealer-quoted CFD
   can trade at those times. A return measured **to or from a closing or opening auction, a settlement price, a fix rate or an
   averaged (VWAP or TWAP) price is "on paper only" and does not count**; so does a rule whose window lies in hours the CFD's
   store does not cover, or that needs an input we do not have.
3. **Printed gross return per trade** in basis points (table and page), **for a sub-sample starting 2005 or later**, in the
   paper or in a checked replication. A rule with only a full-sample figure is reported and does not count **[S 11]**.
4. **Cost bars, both, at the rule's own entry and exit slots [S 5]:** gross ≥ 3 × the median cost, **and** gross ≥ 2 × the
   stressed cost. **Both costs include overnight financing whenever the rule's hold crosses 17:00 New York** (user, 30 Nov):
   - median cost = median half-spread at the entry slot + median half-spread at the exit slot + commission + swap;
   - stressed cost = the same with each half-spread at its 75th percentile × 1.5, + commission + swap;
   - swap = the table's swap per night for the side the rule holds, × the nights held (the triple-swap night counted as the
     table prints it); a rule that holds both sides takes the mean of the two sides' costs. A swap credit is set to zero: it
     never lowers a cost.
   Reported beside them, not deciding: both ratios at **half** the printed gross (decay after publication), and each cost with
   and without the swap.
5. **At least 100 trades a year per market,** as the paper's rule trades one market **[S 12]**.
6. **No firm-rule blocker:** hold of at least 2 minutes; no entry or exit that must fall within 5 minutes of a scheduled
   high-impact release.
7. The note passed the blind checker.

**Who computes what [S 6, 8]:** the scout copies the paper's instrument, clock times, time zone and printed figures. The
**script** maps instrument → CFD (a fixed map, committed with the addendum), clock times → New York slots (with daylight-saving
shifts), and redoes every conversion to "per trade" from the printed inputs. A rule that qualifies only through the scout's own
conversion does not count until the script reproduces it. **Before the table reaches the user, the sceptic opens the paper for
every counted rule** and checks rule, number, units and trade count.

#### 5. What is counted: distinct new rules **[S 1, 2]**
- **Distinct:** one per mechanism class × market group (indices, FX, metals, oil), at most one per paper; hold, window and
  direction variants of one rule count once.
- **New:** no screened or closed process-1 card shares the class and the market group. The match is made by script from the
  list below, which is committed with the addendum, **is not in the scout's folder**, and is read by the sceptic before the
  session. (From the sceptic's v1 review and the cards' own symbol lines; the sceptic confirms it before the session. The
  committed copy, with each card's symbols, is `gatekeeper/intraday-scout/MATCH-AND-MAP.md`.)

  | class | market groups already carded (cards) | still new |
  |---|---|---|
  | 1 forced end-of-day flows | indices (IDEA-1002, 1016, 1021, 1044) | FX, metals, oil |
  | 2 liquidity after a shock | metals (1003) | indices, FX, oil |
  | 3 settlement and benchmark windows | oil (1001) | indices, metals |
  | 4 session hand-over | indices (1013, 2007), metals (1008) | FX, oil |
  | 5 intraday lead-lag | indices (1013, in part) | FX, metals, oil |
  | 6 before scheduled announcements | indices (2003, closed unscreened) | FX, metals, oil |
  | 7 gaps | indices (3001, 3016), FX (2014) | metals, oil |
  | 8 range and volatility states | indices (2001, 1025), FX (1025), metals (1025) | oil |

- **The six reference rows never count [S 1; the user's word].** They are a check of the method only (1.6).

#### 6. The reference rows: a calibration table **[S 3, 15]**
- One named paper per row, by rule: **the row's checked note with the latest sample end.** Row 4: Baltussen et al. 2021 ·
  row 22: Boyarchenko et al. 2022 · row 23: Krohn et al. 2024 · row 29: Breedon and Ranaldo 2013 · row 30: Zarattini et al.
  2024 · row 19: no checked note covers the time-slot form, so the scout reads the original study of same-half-hour return
  continuation, as a reference paper.
- **For each reference rule the report prints the script's verdict beside the earlier screen's before-cost result.** If a
  reference rule qualifies on paper where its screen was negative before costs, that is printed **above** the table of new rules.
- These re-reads do not count against the 12 new papers.

#### 7. Continue, stop, budget **[S 9, 13, 14, 15]**
- **0 distinct new rules qualify: the intraday route stops.** Reopening needs a new dated addendum and a sceptic review. The
  3 × and 2 × bars, the 100 trades, the count unit and this bar are not changed for this table. "On paper only" rules do not count.
- **1 or more distinct new rules qualify (the user's choice, fixed now):** the gatekeeper may bring a card proposal (1.8).
- **No early stop.** The session does not know the bar and covers every class in order; the count is made afterwards.
- **Budget:** one scout session; six reference papers; at most 12 new papers, **one per class in order, then second papers in
  the same order until 12**; a stop at 600,000 tokens of its 1,000,000 window.
- **Continuation, at most one (user, 30 Nov):** only if the stop comes before every class has had its first paper. It gets the
  same brief and the list of classes not reached, and **only finishes those classes**: one paper for each, no second papers, no
  class already covered, no reference paper. **It stays inside the original 12 new papers:** it may read 12 minus the number
  already read; if that is zero, no continuation runs and the unreached classes are reported as "not reached". **Its brief states the 300,000-token
  limit in place of the first session's 600,000** (user, 30 Nov: "give it the explicit 300,000-token limit so it follows the
  shared cap"), the classes it may work and the number of papers it may read. **Total cap across both scout sessions: 900,000 tokens.** No third session. The count waits for it.
- One blind-checker session per scout session; one revision turn for bounces. A class with no paper in the allowed sources is "nothing found" and
  is not searched again. The scout is not re-run to find more.

#### 8. What a qualifying rule leads to (fixed now; the card addendum may tighten, never widen)
- **A proposal, not a card.** The gatekeeper brings every rule with its numbers, qualifying or not, and proposes at most **3**
  literature cards (1 if one rule qualifies). **Order by script:** the ratio against the stressed cost, descending; ties by
  paper year, older first.
- **Each card is the paper's rule as printed,** lane "literature (scout)", with source overlap (A11.3) and locked-period marks
  on the card, a stated placebo, and **k = all real rows, counted from 94**.
- **A failed card is final;** the list is never topped up from the same table.
- **A separate decision:** the card addendum gets its own sceptic review and the user's word before any card is committed or run.

#### 9. Order of steps (each on the user's word)
1. User approves v2. 2. Addendum committed with the card list, the symbol map and the slot definition; lane and checker briefs,
`OPERATIONS.md` and `CLAUDE.md`'s layout row amended at that commit. 3. Prep-script change with a test; folder built; sceptic
greps the folder and reads the card list. 4. Scout session. 5. Blind checker; import to `concepts/evidence/scout/`. 6. Cost
script committed, read by the sceptic, run by the engine owner. 7. Result script; sceptic checks every counted rule against its
paper. 8. Gatekeeper reports: the calibration table first, then the new rules.

### A27 (2026-12-01, user: "Yes, proceed with preparation"; "approve the A27 text subject to the sceptic checking the exclusion list"; "Apply all six recommendations and commit A27"): a literature pilot of paired cards, and a research shortlist below "candidate"

**CLOSED 2026-12-01 (user: "Close the pilot and archive both worker sessions"):** both workers ran 13:55–14:13 Amsterdam;
80 papers triaged, 1 read in full, **0 cards**, no test, no ledger row; k stays 94 (`gatekeeper/literature-pilot/THROUGHPUT.md`).
Stop reasons: inputs we do not have 34, closed to the pilot 30, not our instruments 12, return below the cost requirement 3, too
few trades 1. Under 1.6 no recurring batch may be proposed; any further batch needs its own addendum and the sceptic. The
prior-paper exclusion kept 37 papers from the workers (`PRIOR-PAPER-EXCLUSIONS.md`), to be revisited. The import and shortlist
scripts stay for later use. Nothing below is in force for a new batch.
**In force from its commit.** No result exists that it governs: no pilot card, module or ledger row. Real tests 94.
**On hold, each for the user's separate word:** launching either card worker (section 6 step 3) and queuing any test (step 4).
**User, 1 Dec (approval, conditional):** "approve the A27 text subject to the sceptic checking the exclusion list, including the
manual additions. If that clears without a material change, commit A27 … Keep the pilot capped at six papers and twelve ledger
rows, including any reruns after fixes. Report borderline cost-stress results as unconfirmed."
**Sceptic on the exclusion list, 1 Dec: PASS WITH CONDITIONS, five material findings**
(`gatekeeper/sceptic/2026-12-01-literature-pilot-exclusions.md`). Its error fixes are applied below and in
`gatekeeper/literature-pilot/` (marked **[X n]**).
**User, 1 Dec (the six choices and the commit):** "Apply all six recommendations and commit A27. Leave the 24 mining-sweep pairs
open, record overlap on each card, and apply the existing data-mined classification where it applies. Keep the cap at six
papers and twelve ledger rows, including reruns."
**History:** drafts v1 `4f6c8c1`, v2 `ea17235`, v3 `701eff8` (`gatekeeper/LIT-PILOT-DRAFT-v3.md`). Null calibration:
`null/SHORTLIST-CALIBRATION.md` (`d624a86`). Sceptic on v2: PASS WITH CONDITIONS, 18 conditions
(`gatekeeper/sceptic/2026-11-30-literature-pilot-v2.md`); each is marked **[S n]** where applied. Engine owner's written
answers (condition 16): `null/PILOT-ENGINE-ANSWERS.md` (`31b1eee`), marked **[EO n]** by question. Exclusion list:
`gatekeeper/literature-pilot/` (`8dc9da5`).
**User, 30 Nov (direction):** "research and test individual strategies as efficiently as we can, then build a diversified
portfolio from the strongest credible candidates … Finding ten basket members upfront should no longer be the prerequisite
for testing a paper."
**User, 30 Nov (the eight decisions):** "Use the engine's 0.58 one-test Sharpe threshold, scaled for history length and serial
correlation. Require the strategy to retain at least half its in-sample net return per trade after the latest relevant paper
or replication sample ends. If there are too few later trades, report it as replication only. Use the greater of the best
five trades or the best 2% for the top-trades check, and keep the best-block check. Exclude concept-and-market combinations
with an earlier screened or closed card. Keep the two workers in prepared folders outside the project, retain the existing
3× cost rule for below-H1 ideas, and report near-misses without a formal watchlist. I accept that six papers may produce an
empty shortlist. Report the paper-to-test throughput separately … The cap stays at six papers and twelve tests."
**User, 1 Dec:** "label material assumptions we add to the published rule, especially a stop the paper never used. Label the
trade-log cost stress as an estimate and flag any borderline result where a real stress rerun could change the decision."
**Kept:** every card, ledger row, verdict, note, null run and failed result. No bar changes for any idea whose result exists.
The locked period (2025-01-01 →) stays closed.

#### 0. Three kinds of evidence, never mixed
Nothing in this pilot is a genuinely unseen test.

| kind | what it is | where it sits |
|---|---|---|
| **Inside the paper's sample** | Months covered by the sample of any source on the card or on its concept row. A positive result there re-finds the effect on our instruments and costs. It is a replication. | From 2014-11 up to the **latest sample end** (below) |
| **After the paper, but selected** | Months after the latest sample end, before 2025. The papers did not see them. We are not blind to them: the literature keeps what worked; the notes were rated and the topics chosen after 94 tests of ours; the adaptation is written by a model that knows the period. | From the latest sample end to 2024-12 |
| **Genuinely unseen** | Data no choice of ours or of a source could have used. | Only the locked period and live trading. Not touched by this pilot. |

1. The window 2016-11 → 2024-12 is the **judged window**. No card, report or status calls any part of it "unseen" or "out of
   sample".
2. **Latest sample end [S 3]:** the latest sample end of any source cited on the card **or in any evidence note on the card's
   concept row, replications included**. It is written on the card before any run, read by the script from the card's first
   commit, and checked against the papers by the gatekeeper before the card's job is queued [S 18]. Trades are split by entry
   date.
3. **Every card records before any run:** each source's sample start, sample end and first public date; the latest sample end;
   `locked period seen` (A1); `source overlap` (A11.3); and the flag `source first read for a rating: yes / no`.
4. **Version A carries a mark on every result line:** "written by a model that knows 2016–2024". For A the months after the
   paper are not months the writer had not seen [S, question 4].
5. **Papers with data after 2024-12 are stopped at triage** (A1): no card, reason "sample reaches the locked period" [S 11].
6. **The run covers 2014-11 → 2024-12** as one ordinary screen row per version. Trades entered before 2016-11 are reported and
   count in the "inside / after the paper" split; they are not part of the judged window and of no bar except S8 [S 11].
7. A11.3 stays: an overlapped idea faces the luck bar at k = all real rows, and the sceptic reads its walk-forward as in-sample.
   **A15 §6.4 applies as it stands [X 5; user, 1 Dec]:** a pilot card that shares any traded symbol, the timeframe and the
   entry family with a mined rule that reached judging counts as data-mined (k = all real rows). Ten mined rules reached
   judging (green on M0 at the screen; none passed G1: `mining/JUDGE-SWEEP1.json`, `gatekeeper/basket-prep/mined-judged.json`;
   corrected 1 Dec by A28 [S 13]: the ten rules are listed in `runs/mining/g1.jsonl`, and `mined-judged.json` is empty).
   The gatekeeper checks each version against those ten by script at import, before the card's first commit, and writes the
   card row `A15 §6.4 backstop: yes / no`; yes sets `data-mined: yes`. In doubt about the entry family, yes.
8. **Mining-sweep overlap is recorded on every card [user, 1 Dec]:** the row `mining sweep overlap: yes / no` says whether the
   card's concept row × market group is one the A15 sweep traded (`gatekeeper/literature-pilot/MINING-OVERLAP.json`, by
   script from the sweep's entry families and symbols; no mined metric is read). Information only: those pairs stay open, and
   the row is printed beside the version's results. It is filled by the gatekeeper at import; the workers never see it.

#### 1. The pilot

##### 1.1 Two workers in prepared folders, one intake list
| | Worker 1 | Worker 2 |
|---|---|---|
| Topic | Currencies, and rules that use one market to trade another | Indices, gold, silver, oil |
| First source | The 123 imported evidence notes for its topic | The same, for its topic |
| New papers from | Central-bank working papers (BIS, Fed, ECB, BoE, SNB, Riksbank, Bank of Canada), NBER | arXiv q-fin (alphaXiv search), open-access journal copies through OpenAlex, AQR and Man whitepapers, free Quantpedia pages |

1. **Each worker is an isolated session in its own folder outside `~/Projects/Algo Trading`,** made by the gatekeeper's script
   (`basket_prep.py`, a new `card-worker-inputs` command with a test) **[S 14; user]**. The folder holds: its brief; the
   evidence notes of its topic; the full-text PDFs we hold for them; `cost-in-R.md`; the card template; `engine/STRATEGY-API.md`;
   the convention table (section 2 item 3); the excluded list (item 3 below); its slice of the intake list.
   It holds **no** ledger, batch report, card of ours, verdict, ratings table, `DESIGN.md`, `LOG.md`, `STATUS.md`, digest,
   brief of 30 Nov, taxonomy or project memory. The sceptic greps each folder before its session starts.
2. **Cards and modules come back by the same script.** The worker writes card and module files in its folder; the gatekeeper
   imports them, and the look-ahead review and the queue run in the project as today.
3. **Excluded list [S 7; user]:** a script lists every concept row × market group that has a screened or closed process-1
   card (the 80 screened and 5 closed unscreened). The list is committed with the addendum, read by the sceptic, and given to
   the workers **without results or card ids**. A paper whose rule falls on a listed pair is stopped at triage, reason
   "closed to the pilot" **[X 9]**. Where a rule fits two concept rows, either listed pair excludes it. Red stays final.
   - **Row names are labels [X 4]:** a row covers any rule of that kind on the listed market, whatever its name says. The
     workers' list gives each group's symbols and says: if unsure whether a rule fits a listed row, stop the paper. "In doubt,
     stop" keeps the gatekeeper, who has seen results, out of the call.
   - **A paper that spans several market groups [X 4; user, 1 Dec]:** it is carded only on a group where the paper prints
     its own headline result and the pair is open. If its headline market is closed, or which market carries the headline
     result is unclear, it is stopped. A card never moves a paper to a market it did not test.
   - **What the list covers [X 5; user, 1 Dec]:** the 85 process-1 cards, and row 32 × gold / silver for the VWAP project
     (band fades optimised on its symbols, §3.7). **Not closed:** the A15 mining sweep's pairs (23 pairs the list does not
     close anyway; recorded per card, section 0 items 7–8; by A22 item 3 a mined rule bars a pair only once it passes G1, and
     none did); the RoboQuant templates (all on USTEC, on pairs already closed: rows 6, 27, 30).
   **Built (`gatekeeper/pilot_exclusions.py`, tested):** **112 pairs closed, on 36 of the 67 concept rows** (`gatekeeper/literature-pilot/EXCLUDED-PAIRS.md`; card ids only in `EXCLUDED-PAIRS-REASONS.json`, which stays in the
   project). The slot list gives 90 pairs. By hand (`EXCLUSION-SUPPLEMENT.json`, read by the sceptic), from blind sources
   only: three cards the slot list could not place (IDEA-2018, IDEA-2003, IDEA-1023: five new pairs) and the second rows the
   classifier could not name, limited as it was to two rows a card (eleven new pairs, from its own notes and the taxonomy's
   "carded" column) **[X 1, 2, 3]**. **The user's choices of 1 Dec:** the doubtful fits the sceptic lists (rows 14 and 35 ×
   US indices, USD majors, gold / silver; row 29 × gold / silver: seven pairs), by the supplement's own standard; row 32 ×
   gold / silver (VWAP project); rows 21 × US indices and 12 × EU indices reopened, each closed only by a forced mapping of
   IDEA-2003 made before row 56 existed, with no card of that kind on that market; row 50 × US and EU indices kept closed
   (broader than the card, rated weak, conservative).
   **Notes:** of the 123, **104 sit on a pair with no earlier card** (35 on an untouched row, 69 with some market open) and 19
   are closed. This is a loose upper bound by word match (`NOTES-AFTER-EXCLUSIONS.md`): the words "indices" and "FX" open
   every group of their kind, and **79** notes have an open market other than JP225, JPY crosses or other FX crosses **[X 8]**.
   Several untouched-row notes say their signal is not in price data.
4. **Shared intake list:** `lanes/literature-intake.md` in the project, one row per paper, keyed by DOI or title: worker ·
   market · horizon · sample dates · status · stop reason · card id. Seeded by script with every paper we hold (the 123 notes,
   the 11 bounced notes, the cards' sources, `literature-shortlist.md`, `literature-backlog.md`, `PAPERS-WANTED.md`, both
   lanes' `BLOCKED.md`). **Each paper goes to exactly one worker, by script:** a paper on a cross-market row (28, 31, 57)
   or whose open markets are all currency groups → worker 1; all index, metal or oil groups → worker 2; open in both → the
   worker whose topic holds the first open market its note names. A paper with every market closed, and every source of a
   card of ours, is in neither slice (status `closed to the pilot`, in the project's list only). The gatekeeper merges the
   two slices back by script. **The prior-paper exclusion is for this pilot only (user, 1 Dec: "Keep the prior-paper
   exclusion for this pilot only"),** to be revisited after it; the papers it keeps from a worker are listed in
   `gatekeeper/literature-pilot/PRIOR-PAPER-EXCLUSIONS.md` (37 papers: 26 with an imported note, 11 from the old lists).
5. **Triage order fixed by rule [S 15]:** each worker takes its topic's notes in the ratings table's row order, then new
   papers in the order its searches return them. A paper taken out of order is logged with its reason.
6. **Cards only from the full paper [user]:** a note or an abstract may stop a paper or mark it `full text wanted`. Before
   either version is carded the worker opens the full paper and checks the rule, the sample, the printed numbers and the cost
   treatment against it. A paper whose full text is not in the folder and cannot be fetched legally goes on the PDF list.
7. **One PDF list for the user,** sent by the gatekeeper when both triages end.

##### 1.2 Size (fixed)
- Per worker: at most 40 distinct papers triaged (notes or abstracts; a paper counts once however many notes it has; user,
  1 Dec), at most 8 papers read in full, at most 3 papers carded; a stop at 600,000
  tokens.
- Pilot total: **at most 6 papers, one card each with two frozen versions = at most 12 tests; k from 94 to at most 106.**
- **Every ledger row of a pilot card counts against the twelve [EO 2].** A version that is run again after a module fix writes
  a new row and uses one of the twelve. k reaches at most 106 only if no other real test runs meanwhile.
- No quota. A worker that ends with no card has produced a valid result with its reasons.
- The five cards closed unscreened on 25 Nov stay closed and are not re-carded under another number.

##### 1.3 Before a card: cost and execution
1. **Every card** states the paper's printed gross return per trade and our round-trip cost for that symbol and timeframe from
   `cost-in-R.md`, **including swap for the nights held, a credit counted as zero [S 10]**.
2. **A card with an expected median hold under 2 hours** is written only where the existing requirements are met **[S 9;
   user: "retain the existing 3× cost rule"]**:
   - the lane's hold floor (user, 19 Nov): a source's *measured* gross move per trade of at least **3 × the round-trip cost**;
   - a timeframe the cost table covers (m15 or m30; an m5 card needs the template's reason and has no cost column today);
   - overnight financing in the cost when a hold crosses 17:00 New York, a credit counted as zero;
   - entry and exit at prices a CFD can trade: not an auction, fix or settlement price, and not an averaged price (VWAP, TWAP);
   - no entry or exit that must fall within 5 minutes of a high-impact release; the news rules and entry blocks as they stand;
   - class A flat before every market break of 2 hours or more (A8);
   - the printed return comes from a sub-sample starting 2005 or later, and the rule gives at least 100 trades a year per
     market;
   - the card flags the proxy: FTMO's index, metal and oil spreads through the day are IC's pattern plus a flat add-on, so
     costs at the open, the close and the daily break are understated;
   - G1's safety bar is unchanged (no more than 10% of trades held under 2 minutes), and the firm-feed check comes later (G3).
3. For scale: under one hour 1 of 11 literature cards and 4 of 50 cards of all lanes were positive after costs.

##### 1.4 What changes from the old literature lane
Batches instead of a schedule with a card target; a start from 123 papers already read; workers blind to our results; one
intake list; the excluded list; the cost statement on every card; two versions per paper; a throughput report.

##### 1.5 Where I expect the bottleneck
1. Papers that yield a rule we can run above costs on a pair that is not excluded.
2. The user's downloads.
3. Card to test: the import, the look-ahead review of both versions and the queue, with one engine owner.

##### 1.6 After the pilot [S 12]
- **Throughput and results are reported apart** (section 4). Whether the workflow is faster is read from throughput only.
- The gatekeeper may **propose** recurring batches if at least 3 cards passed the look-ahead review from at most 16 full
  reads, and no stop reason accounts for more than half of the stopped papers. Results do not enter this test: "at least one
  version near or on the shortlist" would be met by noise.
- A continuation changes **no S-bar and no card filter** on the pilot's results, and needs its own addendum and the sceptic.
- For scale: at one hour 9 of 30 earlier ideas were positive after costs. With six pairs, all six negative would happen by
  chance about 1 time in 8 at that rate (0.7^6), so an all-negative pilot says little.

#### 2. From paper to two frozen rules
1. **One card, two versions, both frozen in one commit before either runs.**
   - **P, the published rule:** as close as our instruments and data allow. The card lists every difference from the paper and
     what cannot be reproduced.
   - **A, one adaptation:** P with at most two added or changed conditions (A24 part A's limits), each with a written reason
     from the mechanism. The worker's folder holds no result of ours, so "not from any result of ours" holds by construction.
   - **How they run [EO 1]:** one card, one idea id, one module file with two functions (`intents_p`, `intents_a`), two jobs
     of stage `screen`, route `base`, period 2014-11 → 2024-12, the same symbols, timeframe, class and input rows, all four
     news modes. **No engine change.** The two rows differ only in their `strategy` string; the card's first commit names
     which string is P and which is A, and the shortlist script reads it there. One look-ahead review covers the file; a
     fix to either function needs a new review of both.
2. **The primary version is named on the card before the run [S 8].** If both qualify, the primary is the form that goes
   forward; the other is listed beside it.
3. **A convention table for what papers leave open [S 8],** the same for P and A, corrected to what the engine can run
   [EO 6]:

   | open choice | convention |
   |---|---|
   | Decision bar | The slowest of m15, m30, h1, h4 or the day that can express the paper's signal time. A daily rule runs as an h4 job on the days of `engine.dailybars` (the day ends 17:00 New York) |
   | Entry | Market order at the first tick after the signal bar closes. A daily signal is decided on the first h4 bar that closes after the day's end (`bars_since_close == 1`, live about 03:00 Amsterdam; a Friday signal goes live on Monday) |
   | Entry blocks | An entry whose live time falls in an entry block is dropped, as the engine does; it is not moved to a later bar |
   | Stop (the paper names none) | A broker-side stop at 3 × ATR(14) of the decision bar: Wilder's average of the true range over the last 14 completed decision bars (completed days for a daily rule). It defines R. A gap can fill beyond it |
   | Exit | The paper's own exit. If it names none: its holding period, in calendar time as `hold_ms`, or in trading days as a count of completed days where the paper counts days |
   | Class | Follows from the hold: A when flat the same day, B when held overnight within the week, C when held over a weekend. The class's flat times apply whatever the paper says |
   | Size | 1 R per trade, one position per symbol. A paper's position weights, pyramiding or re-entry while in a position cannot be run and are listed as differences |
   | Symbols | Every symbol of the market group that `gatekeeper/intraday-scout/MATCH-AND-MAP.md` section 2 gives for the paper's market; no picking. A symbol on which the rule gives no entry at all is dropped on the card before the run, with the reason. Store starts are stated (DE40 2021-09, oil 2017-07, STOXX50 2014-12) |
   | Direction | As the paper prints it; both sides if it prints both |
   | Rankings | A rule that ranks more markets than one symbol plus 3 context symbols cannot be run; the paper is stopped (inputs we do not have) |

   A card may depart from a row only where the paper states otherwise, and says so.
3a. **Assumptions added to the published rule are labelled [user, 1 Dec].**
   - Every card has a section "Assumptions added to the published rule". Each line is marked **`ADDED ASSUMPTION`** and says
     what we do, what the paper did instead (or "the paper is silent"), and what it changes.
   - **A stop the paper never used is always the first line.** It says: the stop defines R and so the cost in R; it can close
     trades the paper would have held; the paper's printed return has no such stop.
   - Also listed whenever they apply: the decision bar and the delay of a daily entry to about 03:00 Amsterdam; entries
     dropped in entry blocks and news windows; forced flats of the class; 1 R sizing in place of the paper's weights; CFD
     symbols and their start dates in place of the paper's instruments; costs the paper left out.
   - **Wherever a stop, an exit or a forced flat was added, P is called "the published rule with added assumptions"**, on the
     card and in every report line. It is never called a replication of the paper's numbers.
   - **The results report shows the weight of these assumptions for each version:** the share of trades closed by the added
     stop and by forced flats, their net R, and the entries dropped by blocks.
4. **Fixed rules only.** One parameter set per version. No grid, no tuning, no walk-forward selection. **No amber variation,
   no tuning route and no A18 exit variation for a pilot card, whatever its screen zone [S 11].** The runner does not
   refuse such jobs [EO 1], so the fence is the gatekeeper's: no `tune`, `amber-V*`, `wf`, exit-override or `stress-*` job is
   ever queued for a pilot idea, and the shortlist script fails if a pilot idea has any row other than its two screen rows
   (plus re-runs counted under 1.2).
5. **Both versions pass the look-ahead review before either is queued [S 8].**
6. **Both count:** two ledger rows, two tests in k, same dates, symbols, costs and news modes, reported side by side.
7. **Each version is judged alone against section 3.** The chance that a card has at least one version on the shortlist is
   up to twice the per-version rate [S 8].
8. **A against P is reported, not judged [S 8].** Six pairs cannot decide whether adaptations help: by chance A wins at least
   5 of 6 in 11% of pilots, and A is written with hindsight on the window. Only data after 2024 can answer it.
9. **Walk-forward selection is not proposed.** The pilot never calls `wf_pick` [EO 8], so the fix is independent of it and is
   ordered on its own. Before any later proposal the engine owner fixes the known fault, under a new engine hash:
   `wf_pick` (`engine/pipeline.py:161-179`) keeps a training trade by its entry time and sums its final P&L, so a trade that
   entered before the cut-off and exited after it brings test-window P&L into the pick. No past result is re-judged.

#### 3. The research shortlist (written before any result)

##### 3.1 What it is, and the fence around it [S 6]
- A research status, `research shortlist`, below "candidate". It is not an out-of-sample result (section 0). It is not the
  paper list `lanes/literature-shortlist.md` and not A12's IC watch list.
- **Entries are seen results under any later rule** (A12 item 4's wording): they count like data-mined ideas, never as clean.
- **No demo, bot test, evaluation or cBot build from the shortlist.**
- **No combined stream, cross-card correlation or portfolio statistic is computed before the portfolio addendum,** which needs
  the sceptic. P and A of one card are reported side by side, without their correlation.
- **The locked period opens only for a G1 candidate, or under that addendum.**
- **Every version's report prints, mechanically, the luck bar at k = all real rows and whether its Sharpe clears it.** No
  later choice moves a pilot card toward "candidate".
- **There is no watchlist [S 5; user].** A version that misses the shortlist is closed. Its numbers and the bars it missed are
  a line in the report ("near-miss" when net R is above 0 with at least 100 trades and half the blocks positive). A near-miss
  has no status and no later use. One label is kept apart: **replication only** (S8).

##### 3.2 The judged window and the modes
Entries 2016-11 → 2024-12, the card's fixed rule, FTMO costs. **Each bar must hold in each of M0, M2 and M3** (the frozen score
modes), never "the card's named modes" [S 1].

##### 3.3 The bars: all of these
| # | Bar | Source |
|---|---|---|
| S1 | Net R per trade above 0, and the engine's daily Sharpe at least the frozen luck bar at k = 1: **0.5823 × √(8.17 ÷ years) × max(1, √VR)**. Years run from the version's start month to 2024-12; the start month is the later of 2016-11 and the first month in which any of its symbols has data (2016-11 gives 0.58; a DE40-only version, from 2021-09, 0.91 before VR) | `pipeline.luck_bar(1, from_ms, vr)`, `metrics.daily_sharpe` on exit days, `pipeline.variance_ratio` **[S 1; user; EO 7]** |
| S2 | At least 200 trades | existing G1 |
| S3 | Profit factor at least 1.15 | existing G1 |
| S4 | Positive in at least 60% of the 12-month blocks | existing G1 |
| S5 | **Cost stress, an estimate from the trade log:** profit factor at least 1.05 with each trade's net R lowered by 0.5 × its spread cost (and 0.5 × its swap cost for class B and C) | G2's bar (spread × 1.5, swap × 1.5), **estimated, not run [EO 3; user, 1 Dec]**; see 3.3a |
| S6 | Net R above 0 without the greater of its best 5 trades or its best 2% of trades; and net R above 0 without its best 12-month block | G2's existing bar ("without the best year, and without the top 5 trades"), with the 2% form added **[S 13; user]** |
| S7 | Net R above 0 without its best symbol (two or more symbols) | existing G2 (A4) |
| S8 | At least 50 trades entered after the latest sample end in each of M0, M2 and M3, and their net R per trade is above 0 and **at least half** of the net R per trade of the trades entered up to the latest sample end | **new [S 3; user]** |
| S9 | Class B and C: S1 and S3 still hold with positive swap set to zero | G2's rule, computed exactly from the trade file: each trade's rollover nights and per-night rates, each night's rate capped at 0 **[S 4; EO 4]** |
| S10 | A version with more than 65% of its trades on one side on any index or metal symbol (`pipeline.drift_limit`, on the judged window, M0) is judged on drift-adjusted values: every trade's net R less A18's drift term (`pipeline.drift_terms`, the training-window mean), always on, and S1–S8 are computed on those values | **[S 4; EO 5]**; the five choices the engine owner lists are settled here as A18 has them, except that the switch is always on |

- **S8 special cases.** Fewer than 50 later trades: the version cannot be shortlisted; if it passes S1–S7, S9 and S10 it is
  reported as **replication only**. Fewer than 50 trades up to the latest sample end (an old paper): the later trades must
  have net R per trade above 0, and S1–S7 are then measured almost wholly after the paper.
- **Reported for every version, no bar:** each side's net R per trade [S 4]; the result without 2020-02 → 2020-04 and without
  2022; the result without its best 5 trading days.
- **The log is cut to the judged window before any bar [EO 7]:** entries from 2016-11; the screen file starts in 2014-11.
  "Best 5 trading days" means exit days, as G1 books them.
- **Who computes it [S 17]:** a gatekeeper script, committed and unit-tested before the first job. It reads the dates and the
  primary version from the card's first commit.

##### 3.3a The cost stress is an estimate; borderline results are flagged [user, 1 Dec; EO 3]
- **Why an estimate.** A real stress run needs a recorded G1 pass at k = all real rows first (A20 item 4), and it adds ledger
  rows. No pilot version can have one before its shortlist decision. Every report line reads **"cost stress (estimate from
  the trade log)"**, never "cost stress passed".
- **How far the estimate can sit from a real run** (933 stored pairs): it agrees on the 1.05 bar in 96%; it is lenient (30
  estimated passes that fail in a run, 8 the other way). For median holds of 4 hours or more the estimate is at most about
  0.07 above the run (1 disagreement in 132); for short class A holds it reached 0.29 at the 95th percentile and failed runs
  were estimated as high as 1.37.
- **The flag `BORDERLINE: a real stress rerun could change this decision`** is printed when the estimated profit factor is:
  - **0.98 to below 1.05** (an estimated fail; all 8 real passes were estimated at 0.986 or higher);
  - **1.05 to 1.12** for a version with a median hold of 4 hours or more;
  - **1.05 to 1.37** for a version with a median hold under 4 hours.
- **What the flag does.** The report says whether S5 alone decides the version's status.
  - A flagged estimated pass that meets every other bar is listed as **research shortlist, cost stress unconfirmed**.
  - A flagged estimated fail that meets every other bar is listed as a near-miss with the flag.
  - Neither is re-run on its own. A real rerun is the user's decision, with its cost in view: one more row per version (two
    for class B and C), in k unless a later addendum says otherwise.

##### 3.4 What the rule admits and keeps
From `null/SHORTLIST-CALIBRATION.md` (stored null trade files, one fixed path each, no screen; rates **per version**) and the
sceptic's arithmetic on the same files. The Sharpe bar 0.58 sits between the calibrated 0.54 and 0.60.

| case | per version | over 12 versions |
|---|---|---|
| Random entries, real costs | 0 of 1,000 | **not the reference**: a paper passes a cost statement first [S 13] |
| Random entries, costs removed (the hard case) | 10 of 1,000 at 0.54, 8 at 0.60 | about 0.1 expected; a 6–11% chance of at least one |
| Same, slow rules: under 50 trades a year with at least 200 trades (n 211; median hold 20 hours, two-sided) | 3–4 of 211 (1.4–1.9%; upper limit 4–5%) | 0.2 expected, up to about 0.5 |
| **A published effect real in its sample and dead after** (sceptic; sample end 2022-12; +0.10 R inside, 0 after) | 187 of 1,000 with "net above 0" · **74 of 1,000 with the half rule (S8 as now written)** | up to about 0.9 if every paper were of that kind |
| A lasting +0.05 R edge, for comparison | 168 of 1,000 with "net above 0" · 133 with the half rule | |

- **A shortlist entry separates a rule from random entries (about 15 : 1). It separates a lasting edge from a dead published
  one only weakly (about 2 : 1 with the half rule) [S 2].** Only the locked period and live trading can tell those apart.
- **Edge kept (planted, constant per trade, so optimistic):** +0.05 R after costs: 16 of 100; +0.10 R: 53 of 100; unchanged
  between 0.54 and 0.60. A typical published effect (Sharpe 0.3, about +0.036 R at 40 trades a year): expect 10–15% kept
  before decay.
- **For a slow rule S1 is nearly the whole test:** S5 is inert under 50 trades a year (4 admitted with it, 4 without). S3 and
  S5 bind for fast rules [S 13]. A rule under 24.5 trades a year cannot reach S2 at all.
- **What is kept is the luckiest part:** kept strategies have a median Sharpe 0.3–0.5 above their population's. Every
  shortlisted Sharpe must be shrunk at the portfolio stage.
- **S9 and S10 are not calibrated on the nulls** (the nulls are two-sided). A long-biased index rule would clear a flat Sharpe
  bar from drift alone about one time in three, which is why S10 exists.
- **The user accepts the price (30 Nov):** with six papers an empty shortlist is the likely outcome.

##### 3.5 Later, not now
Portfolio selection (combined P&L, shared losing days, balance and equity drawdown, firm constraints) is its own addendum,
written with the sceptic before any combined figure is computed. The goal stays a diversified portfolio.

#### 4. Two reports

##### 4.1 Throughput (paper to test), reported apart from results [user]
| stage | count | median days from the stage before |
|---|---|---|
| Papers on the intake list at the start | | |
| Notes and abstracts triaged | | |
| Stopped at triage, by reason | | |
| On the PDF list · delivered by the user | | |
| Read in full (new) · verified against a note | | |
| Yielded a reproducible rule | | |
| Cards written · imported · passed the look-ahead review (both versions) | | |
| Tests run | | |

Stop reasons, one per stopped paper or card: no legal full text · sample reaches the locked period · not our instruments ·
inputs we do not have · prices that cannot be traded · too few trades · return below the cost requirement · closed to the
pilot · failed the look-ahead review · module could not be written as specified.
Also: tokens per worker; gatekeeper and engine-owner time per card; the same counts for the old lane where the record has
them (5 cloud runs in 48 hours: 0–1 cards; 4 backlog runs: 0 cards).

##### 4.2 Results
Per version: the bars S1–S10 with pass or fail in each mode; the inside / after split with trades, net R per trade and Sharpe;
the flags of section 0; the luck bar at k = all rows; the near-miss line. Shortlist · replication only · closed.

#### 5. The design changes (one addendum)
1. **A23 decision 2 and item 1:** baskets stop being the precondition for testing a paper. The literature lane may write
   process-1 cards again **for this pilot only** (at most 6 papers and 12 ledger rows, re-runs included). Claude's ideas and public scripts stay paused.
2. **Paired cards** (section 2), and the override of §6.3–6.5 and A18: a pilot card gets no tuning route, no amber budget and
   no exit variation.
3. **The lane's hold floor is unchanged** (3 × the round-trip cost for a median hold under 2 hours); 1.3 item 2 lists the
   existing requirements beside it. No cost multiple is loosened.
4. **The `research shortlist` status and the `replication only` label** (section 3). No existing bar or verdict changes.
5. **Card workers are isolated sessions** like the evidence lane: `CLAUDE.md`'s isolated-sessions rule and layout names them.
6. **The cost to process 2, stated [S 11]:** under A22 item 3 every pilot card closes its concept, symbol and timeframe for
   baskets, and a green or amber result bars its siblings. The pilot uses up pairs a later basket could have used. Process 2
   is otherwise left as written and not used; no writer starts.
7. **Files amended at the commit:** `lanes/LITERATURE.md` (pilot section), a new `lanes/CARD-WORKER.md` (the folder brief),
   `ideas/TEMPLATE.md` (versions P and A, primary, sample dates, first public date, latest sample end, the flag, the
   added assumptions, mining-sweep overlap, the A15 §6.4 backstop),
   `OPERATIONS.md`, `CLAUDE.md`, `lanes/FAMILIES.md`, and `ledger/README.md` if a route name is added.
Not changed: **the engine (no new hash) [EO 1]**, the screen and G1 / G2 bars, the luck bar, k, the ledger's rules, the
look-ahead review, the locked period, the news rules, the source rules. A12's IC watch list is unchanged; pilot rows will
appear on it when it is rebuilt, as information only [EO 8].

#### 6. Order of steps
1. The user approves this text. **Done before it:** the engine owner's written answers [S 16]; the exclusion list by script.
2. The sceptic reads the exclusion list and its three hand additions (**done 1 Dec: PASS WITH CONDITIONS**; error fixes
   applied; the user's six choices of 1 Dec applied). Then the addendum is committed with the convention table, the exclusion list
   and the amended files.
3. **Before the pilot starts:** the folder script with its test; both folders built; the sceptic greps them [S 14]. The start
   is the user's separate word.
4. **Before any test:** the import script (cards and modules back from the folders, with the mining-sweep overlap and the
   A15 §6.4 check of section 0 items 7–8); the shortlist script, committed and unit-tested [S 17]; each card's dates checked
   against its paper by the gatekeeper [S 18]; the look-ahead review of the module file. Queuing is the user's separate word.
5. Tests through the queue, the runner and the ledger. Then the two reports.

#### 7. Where the sceptic's conditions sit
1 → 3.2, 3.3 S1 · 2 → 3.4 · 3 → 0 item 2, 3.3 S8 · 4 → 3.3 S9, S10 · 5 → 3.1 · 6 → 3.1 · 7 → 1.1 item 3 · 8 → 2 items 2, 3, 5,
7, 8 · 9 → 1.3 item 2, 5 item 3 · 10 → 1.3 item 1 · 11 → 0 items 5, 6; 2 item 4; 5 items 2, 6, 7 · 12 → 1.6 · 13 → 3.3 S6, 3.4 ·
14 → 1.1 item 1 · 15 → 1.1 item 5 · 16 → `null/PILOT-ENGINE-ANSWERS.md`, 2 items 1, 3, 4; 3.3; 3.3a · 17 → 3.3, 6 step 4 · 18 → 0 item 2, 6 step 4.

**The gatekeeper's own choices in this text (shown to the user 1 Dec, approved with the text):**
- the convention table's rows, now in the form the engine owner says can run (a daily rule enters about 03:00 Amsterdam, four
  hours after the day ends; blocked entries are dropped);
- S1's start month for the years scaling ("any of its symbols has data");
- S8's two special cases, and "above 0 and at least half" where the value inside the sample is zero or negative;
- S10 in A18's form, applied to every trade and always on once the 65% test is met;
- the three borderline bands for the cost-stress estimate (0.98–1.05; 1.05–1.12; 1.05–1.37), read off the engine owner's
  comparison;
- no engine change: the fence around pilot cards is kept by the gatekeeper and checked by the shortlist script. The engine
  owner offers a small change (a version field, and refusals in the runner) at the cost of a new engine hash; not taken here.

### A28 (2026-12-01, user: "Approve v3, including the per-pair stop"; "Commit A28"): Route A, a search-led literature batch; one reviewed card is the first milestone

**CLOSED 2026-12-01 (A28 section 6: no reviewed card):** both workers ran 16:20–16:37 Amsterdam and closed all 26 target pairs
after 78 successful searches, all empty; 14 papers triaged, 0 read in full, **0 cards**, no test, no ledger row; k stays 94
(`gatekeeper/route-a/THROUGHPUT.md`). No further batch and no filter change without the user's decision.
**In force from its commit.** No result exists that it governs: no A28 card, module or ledger row. Real tests 94.
**On hold, each for the user's separate word:** launching either worker; queuing any test (the user approves the reviewed card
first). History: drafts v1 `d090549`, v2 `82cec5d`, v3 `b5689e6` (`gatekeeper/A28-DRAFT.md`); sceptic on v2:
`gatekeeper/sceptic/2026-12-01-A28-draft-v2.md` (PASS WITH CONDITIONS; each marked **[S n]** where applied).
**User, 1 Dec (scope):** "Draft Route A only. Make it a fresh search focused on rules we can reproduce with supported inputs and
tradable instruments. Give new papers most of the triage budget. Use the existing notes and exclusions to avoid repeats. … Make the
first milestone one paper that can become a reviewed card."
**User, 1 Dec (choices on v1):** "Keep the prior-paper exclusion and run two workers in parallel. Keep the caps at 30 papers triaged
per worker, with at least 25 new, six full reads, one card, and 400,000 tokens. One reviewed card ends the batch. Keep the
three-empty-search stop, but count only searches that ran successfully. If a source rate-limits a worker, use another allowed
source. If an otherwise promising paper's abstract leaves out the trading rule, trade count, or gross return, check the methods and
tables before rejecting it. The thresholds still apply before carding."
**User, 1 Dec (on the sceptic's conditions):** "Yes, draft v3 with the sceptic's conditions. Use the fixed search order, merge the
repeat lists, and match working-paper and published versions so the same study doesn't count as new. Use 30 trades a year as a
screening guide. Base eligibility on whether the rule can plausibly reach 200 genuine trades across our usable history, including
at least 50 after the latest relevant study sample ends. A replication-only lead can be reported separately and shouldn't take the
one-card milestone."
**Expected outcome, stated now [S, verdict]:** 0 cards is the likely result. The pilot gave 0 cards from 80 papers, and the tested
cards next to this batch's targets were all flat or negative (§3.1).

**User, 1 Dec (approval):** "Approve v3, including the per-pair stop. After three successful empty searches, move to the
next pair. Keep the existing worker caps and the one-reviewed-card milestone. Commit A28, prepare and check the worker folders,
and tell me when they're ready. Wait for my separate go-ahead before launching either worker or queuing any tests."

#### 0. Currency Value: verified, and not a lead
Menkhoff, Sarno, Schmeling & Schrimpf (2017), "Currency Value", RFS 30(2). Checked from the evidence note `11-Menkhoff-2017.md`
(the evidence lane read the authors' accepted manuscript in full) and the engine code; the paper itself was not re-read.
1. **The exact price-only rule.** Per the note, Table 8 decomposes the value signal: the negative 5-year change in the log nominal
   spot rate against the USD, alone, rebalanced quarterly, with linear weights across 22 currencies (14.07% a year, Sharpe 0.81) or
   rank weights (5.87%, Sharpe 0.75). It is printed, so it could be P. Per the note, the returns are excess returns that include
   the interest differential, over a set that includes high-inflation emerging currencies, 1976–2014, gross, and the note reports
   no developed-only and no spot-only result [S 11].
2. **The engine can reproduce the ranking.** A currency's strength index is (8/7) × (its log value minus the average of the 8), so
   ranking the 8 index changes ranks the currencies as their change against the USD does (a foreign currency's change against the
   USD is (7/8) × (its index change minus the USD's)). One multi-pair currency-index card on the 7 USD pairs (A16).
3. **Usable history: about 4.4 years.** Index look-backs may not cross the FX quarantine of May–Jul 2015 (`engine/fxindex.py:13`), so
   the first 5-year signal is about 2020-08: about 17 quarterly rebalances to 2024-12.
4. **Independent bets: very few.** The paper's quarterly turnover is about 18% (footnote 17, for its real-rate signal; the nominal
   one is not given [S 11]): about 3 turnovers of the book. At 1 R a trade, about 68–119 trades; S2 needs 200. Every trade falls
   after the sample's end (2014Q1).
5. **Verdict:** not a lead [S 11: "right, and S2 alone settles it"].

#### 1. Goal, milestone, and what A28 re-enacts from A27
1. **Goal:** published rules we can reproduce with the engine's supported inputs on tradable CFDs, mostly from papers we have not
   seen. **First milestone: one paper that becomes a reviewed card** (it passes the import check, the look-ahead review and the
   gatekeeper's date check against the paper). One reviewed card ends the batch (§6). **No test without the user's approval.**
2. **A27 ended with its pilot** (its header: "Nothing below is in force for a new batch"). **A28 re-enacts, for this batch only
   [S 7]:** A27 section 0 (three kinds of evidence; item 4's mark now reads "written by a model whose knowledge runs into 2025–26;
   the model is named on the card" [S 12]); 1.1 items 1–3 and 6 (isolated folders by script; cards back by script; the excluded
   list; cards only from the full paper); 1.3 in full (cost and execution, including every requirement for holds under 2 hours);
   section 2 (paired versions P and A frozen together, the convention table, ADDED ASSUMPTION labels with an added stop first,
   fixed rules only, look-ahead review before either runs, both count, A against P reported not judged); section 3 (the research
   shortlist S1–S10, the S5 estimate and its borderline flag); section 4 (the two reports); section 5 items 1–6, with item 1 read
   as "the literature lane may write process-1 cards again for this batch only".
3. **Counting:** at most 2 cards and 4 ledger rows, re-runs included; **k from 94 to at most 98** [S 7]. With one card tested, 2
   rows remain for re-runs after a module fix; with a second card tested (§6), none [S 10].
4. **The cost to process 2, restated [S 13]:** under A22 item 3 each card closes its concept, symbol and timeframe for baskets, and
   a green or amber result bars its siblings.

#### 2. What a worker may card (every check; before a full read)
Checked from the abstract and, where the abstract is silent, from the methods and tables (§4.4). A paper must pass all of these.
1. **Inputs:** only the engine's supported inputs, as listed in the workers' `STRATEGY-API.md` and brief: price bars of the traded
   symbol (m15 … h4; days from h4); up to 3 context symbols; the 8 currency-strength indices; CFTC positioning; `vix:` VIX, VIX3M,
   VIX9D, OVX, GVZ, VVIX, SKEW (`bb3c24f`); US yields 3m / 2y / 10y; government yields 2y / 10y for JP, UK, CA, DE, CH, AU; FRED real
   yield, breakeven, broad dollar, Fed assets; expiry and roll calendars; index cash sessions.
   **Rankings [S 7]:** a ranking of the 8 currencies may run as one multi-pair currency-index card (A16); any other ranking of more
   than one traded symbol plus 3 context symbols cannot run and stops the paper (A27's convention table).
2. **Instruments:** the paper's headline result is on a market the instrument map gives a CFD for, tradable at the firms; the map
   decides, not a hand list [S 13]. Pooled results without a per-market figure, single stocks and markets we do not trade stop it.
   A paper covering several markets is carded only on an open group carrying its own headline result (as in the pilot).
3. **Not a repeat:** the concept row × market group is not on the excluded list (112 pairs); the paper is not a source of a card of
   ours (the prior-paper exclusion, kept for this batch); and it is not on the merged repeat list as "seen, skip" (§4.2).
   **Versions [S 3; user]:** a working paper, conference version, preprint or published article of the same study counts as one
   study: same authors (all, or the first author and a co-author) and the same subject. If any version is seen, every version is.
4. **Genuine trades [S 4; user].** A trade is genuine when the rule was flat on that symbol, or on the other side, just before it.
   Renewing an unchanged position at a rebalance, or re-entering the same position after a time exit with no change of signal, is
   not a new trade. **How it reads, before any result (user, 1 Dec, on the sceptic's finding 2 of
   `gatekeeper/sceptic/2026-12-01-A28-commit-and-folders.md`): "Count a new entry when the paper's own rule went flat between
   trades. Don't count a re-entry caused only by a stop, holding cap, or forced flat that we added."** So a calendar window or an
   overnight hold that the paper's rule closes and opens again counts each time; a re-entry after an exit we added does not.
   **Eligibility:** the rule as published can plausibly reach **200 genuine trades across our usable history**
   (entries 2016-11 → 2024-12, from each symbol's first data month where later: DE40 2021-09, oil 2017-07), **including at least 50
   entered after the latest relevant study sample ends** (the latest sample end of the paper and of the evidence notes on its row,
   recomputed by the gatekeeper at import). **30 trades a year is the screening guide**, not the bar. The card states its expected
   genuine trades in the judged window, after the sample end, and its distinct entry dates a year (a rule firing on the same day
   on several correlated symbols has fewer independent bets than trades).
   **Replication-only lead:** a rule that passes every check except the 50 later trades is not carded. The worker logs it as a
   "replication-only lead" (rule, markets, expected trades, sample end), and the gatekeeper reports such leads separately. It does
   not take the milestone and does not use a card.
5. **Above costs:** the paper's printed gross move per trade is at least the round-trip cost from `cost-in-R.md` plus 0.05 R at the
   card's hold (3 × the cost for a median hold under 2 hours, A27 1.3). **A long-only rule on an index or metal [S 5]** is checked on
   its printed return in excess of the market's unconditional return over the same hold, where the paper prints both; where it does
   not, the card says so on its first line and the check uses the gross return.
6. **Sample** ends before 2025 (A1).
7. **The other stops of A27, named [S 7]:** prices a CFD cannot trade (auction, fix or settlement prices; VWAP, TWAP); for a median
   hold under 2 hours, everything in A27 1.3 item 2 (the measured 3 × cost, an m15 or m30 timeframe, financing across 17:00 New
   York, no entry or exit within 5 minutes of a high-impact release, flat before breaks of 2 hours or more, a sub-sample from 2005,
   at least 100 trades a year per market, the proxy flag).

#### 3. The fixed search order [S 1; user]
1. **The target list is made by a committed script from a stated rule**, not by hand: concept rows whose rating for a trading rule on
   our CFDs is moderate or strong, × market groups the row applies to, minus the excluded pairs, minus rows whose defining signal
   the engine cannot compute.
   - **Rating for a trading rule:** the first rating word of the row in `RATINGS-EVIDENCE.md`, except where the cell gives a
     separate rating for the strategy, the price path, a single market or a market group; then that one applies. This drops row 1
     ("weak per single market"), 9 ("price-path part weak"), 14 ("weak for direction"), 23 and 29 ("weak strategy"), and keeps row
     13 for equity indices only.
   - **Groups the row applies to:** a row whose name names a market (index, FX, currency) applies to those groups only. This drops
     rows 5 (its FX groups are closed) and 26 (its index groups are closed).
   - **Signals the engine cannot compute:** row 3 (a ranking of more than 1 + 3 index symbols), row 11 (real exchange rates need
     CPI; the nominal part gives too few bets, §0) and row 56 (FOMC dates are not a supported input).
   - **Result: 25 pairs on 5 rows**, in this order: 13 × JP225; 19 × JP225, USD majors, JPY crosses, other FX crosses, gold / silver,
     oil; 20 × the same six; 22 × EU indices, JP225, USD majors, JPY crosses, other FX crosses, oil; 31 × US indices, EU indices,
     JP225, USD majors, JPY crosses, oil. By A27's topic rule, worker 1 gets the 9 currency pairs and all 6 of row 31 (a cross-market
     row): 15; worker 2 the other 10.
   - **Corrected before launch to 26 pairs on 6 rows (user, 1 Dec: "Correct the target list to 26 pairs")**, the stated rule applied
     as written (sceptic, finding 3 and 4 of the A28 commit review): row 12 is rated moderate (its cell's current statement says
     the level is unchanged; the "weak" in it is about one note), adding 12 × EU indices and 12 × JP225 (12 × US indices is closed);
     row 31's name names index, metal and FX pairs, not oil, removing 31 × oil. Worker 1: 14; worker 2: 12 (12 × EU indices and
     12 × JP225 first).
   - **The list is a ratings extract** given to the workers; A27 kept the ratings table itself out of the folders, and this list
     carries no rating, only the pairs. **Base rate, stated [S 1]:** per the sceptic's read of the ledger, the tested cards next to these rows were all flat or
     negative at M0 (overnight drift −0.005 R and −0.029 R; turn-of-month +0.002 R on 138 trades; seasonality −0.048 R; volatility-managed
     −0.066 R; overnight gold −0.022 R), and 19 × gold / silver and 19 × oil were traded by the mining sweep, where no rule passed G1.
2. **Each worker searches its pairs in that order** and logs every query, its source and its results in order. A departure from the
   order is logged with its reason. A paper found on a later pair while searching an earlier one may be triaged then; it is logged.

#### 4. Papers, budget and checks
1. **New papers get the budget:** of each worker's 30 triage places, at least 25 go to papers on no list of ours.
2. **The merged repeat list [S 2; user]:** all 240 papers we hold (the 229 seeded rows plus the 11 the pilot's workers added; 237
   distinct studies once versions are matched, as three of the 11 are working-paper versions of listed papers), in two
   labels, with keys, titles and authors and nothing else:
   - **"seen, skip"**: every paper the pilot triaged, every paper closed to the pilot, and every source of a card of ours, mixed
     together (no status, no card id). A search result matching one, in any version (§2 item 3), is skipped and uses no place.
   - **"listed, not yet triaged"**: the old shortlist, blocked and bounced rows the pilot did not reach. At most 5 places per worker,
     and only when a search returns one.
3. **No re-triage list:** the 68 pilot note papers are not triaged again. Their notes stay in the folder as background, read only when
   a new paper falls on their row.
4. **The methods-and-tables check [user; S 8]:** a paper that passes items 1–3 and 6 of §2 but whose abstract leaves out the rule,
   the trade count or the gross return is checked in its methods and results tables before it is stopped. It is part of triage, not
   a full read. **At most 10 per worker.** Items 4 and 5 are applied to what the check finds; only a paper that passes them goes to a
   full read. A check that cannot find them stops the paper with the missing item as its reason; a paywalled paper goes to the PDF
   list. Stated bias: the check favours open-access papers with backtest tables.
5. **Sources:** A27's lists for both workers; either worker may use the other's sources when one refuses or rate-limits it
   [user; S 9]. OpenAlex queries spaced and few.

#### 5. Caps (user, 1 Dec)
Per worker: at most 30 distinct papers triaged (at least 25 new), 6 full reads, 10 methods-and-tables checks, **1 card**, a stop at
**400,000 tokens** (self-reported, so a soft cap; a fetch subagent's tokens count [S 9]). Batch: 2 cards, 4 ledger rows.

#### 6. Stop rule
**A worker stops at the first of:** one card written; 30 papers triaged; 6 full reads; 400,000 tokens; its target pairs worked
through (below); **10 failed requests in a row** (reason "sources unavailable") [S 9].
**Search exhaustion, counting only successful searches [user; S 9]:** a search is successful when the source returned a results list,
even an empty one; a refused, rate-limited or failed request is not a search, is logged, and the worker moves to another allowed
source. A search is **empty** when no paper from it went to a full read. **Three successful empty searches in a row on a target pair
close that pair; the worker moves to the next pair in order** (user, 1 Dec: "Approve v3, including the per-pair stop"; with a fixed
order, a global count of three would stop most workers on their first pair or two).

**One reviewed card ends the batch [user; S 6]:**
- **Order of review:** the first card returned, by the time in its worker's run log; a tie goes to worker 1. The second card is not
  opened until the first review ends.
- **The first passes:** the batch ends. A worker still running is stopped by the gatekeeper; its triage so far is kept and
  reported. A second card already written is **closed unless the user decides on it before the first card's test**; either way it
  stays inside the 4-row cap.
- **The first fails:** one revision turn by its worker [S 7]: only what the import check or the look-ahead review names may change;
  never the rule, its parameters, symbols, timeframe, dates or sources; a module fix needs a new look-ahead review of both versions.
  If it fails again, it is reported as stopped and the second card (or the other worker) goes on.
- **No reviewed card:** Route A closes with its throughput report, which lists the replication-only leads apart. No further batch and
  no change to any filter without the user's decision.

#### 7. Before launch (tooling) [S 10]
- `lanes/CARD-WORKER.md`: this batch's order, caps, checks, the version rule, the genuine-trade rule, replication-only leads, card
  numbers (one per worker: IDEA-2104 for worker 1, IDEA-2204 for worker 2), the input list and the search log format.
- `gatekeeper/literature_intake.py`: the 11 pilot additions merged (240 rows); the two-label repeat list; the target list by script
  (`gatekeeper/route_a_targets.py`, committed with its test); the leak grep run on both (seeded rows carry phrases such as "row 25
  candidate").
- `gatekeeper/basket_prep.py card-worker-inputs`: the new slice (target pairs, repeat list; no triage list), with a test.
- `gatekeeper/pilot_import.py`: card caps 1 per worker and 2 in all; the new numbers; version matching against card sources by
  authors and subject as well as identifier.
- `gatekeeper/pilot_shortlist.py`: the row cap 4 (before any test).
- New folders `~/Projects/Route-A-Worker-1` and `-2` (the pilot's folders stay as they are); the leak check by script and the
  sceptic's grep.
- A27 section 0 item 7's citation corrected: the ten judged mined rules are in `runs/mining/g1.jsonl`, not `mined-judged.json` [S 13].

#### 8. Order of steps
1. The user approves v3. 2. A28 into `DESIGN.md` with the tooling of §7, each with its test; the sceptic reads the commit. 3. Folders
built; leak check; the sceptic's grep; the launch is the user's word. 4. Import, look-ahead review and date check of the first card;
the user's approval before any test.

#### 9. Where the sceptic's conditions sit
1 → 3 · 2 → 4.2 · 3 → 2.3 · 4 → 2.4 · 5 → 2.5 · 6 → 6 · 7 → 1.2, 1.3, 2.1, 2.7, 6 · 8 → 4.4, 5 · 9 → 4.5, 5, 6 · 10 → 1.3, 7 ·
11 → 0 · 12 → 1.2 · 13 → 1.4, 2.2, 7.

### A30 (2026-12-03, user: "Approve A30 for H2 and H4 only. [...] Run the TFF revision check before screening H2, using the method agreed in advance. If the check can't establish a usable revision bound, hold H2 and tell me what's missing."): two user-chosen gatekeeper proposals count as "your ideas"
From `gatekeeper/A30-DRAFT.md` v2, with the user's timing for item 4. The sceptic's reports:
- `gatekeeper/sceptic/2026-12-03-pilot-cards-0003-0004.md`: Q6, the reason for this addendum;
- `gatekeeper/sceptic/2026-12-03-pilot-cards-recheck.md`: v1 BLOCK; with A1–A4, PROCEED.

Written before either card is committed or run; no result exists.
1. **Scope:** IDEA-0003 (CFTC TFF asset-manager flow on five USD majors) and IDEA-0004 (US cash-session shock → USDJPY) only.
   - The user picked both on 2026-12-03 ("Use H2 and H4 as the first pilot") and froze their revised rules: "Freeze the revised card
     rules, including H2's Friday 11:00 New York exit and H4's 09:00 New York measurement start, 08:00 New York exit, and revised stop".
   - Both run in the "your ideas" lane under every process-1 rule as it stands: card first, look-ahead review, screen, G1 at k = all
     real rows, G2, one locked open per candidate.
   - **A23 item 1 is otherwise unchanged. A30 covers no other card.** A later gatekeeper proposal, including the held H3 and H5,
     needs **a new dated addendum**.
   - **After this batch, whatever its result, no further single-idea card from a gatekeeper proposal is written without a new
     addendum.**
   - A23 item 1's second sentence binds both cards: never a design of the dossiers W02–W06, never a revival of a card closed
     `unscreened (A23)`, never a design meant as a basket member. A23 item 4 binds too (h1 or slower).
2. **Who grades.** The gatekeeper drafted both cards, so nothing on them is graded by the gatekeeper's judgement:
   - the look-ahead review is the separate `lookahead-reviewer` agent's;
   - the screen zone is `engine.ideas.screen_result` on M0 at FTMO costs;
   - G1, if reached, is `engine.ideas.route_g1`;
   - G2 and its stress jobs are `engine.ideas stress-jobs` / `g2`.
   
   Any discretionary step (an amber variation, a near-miss reading, the locked open) goes to the user with the sceptic's view.
3. **IDEA-0004 and W05.** The sceptic ruled the card DISTINCT from the barred W05 dossier for the rule as written. **No amber
   variation of IDEA-0004 adds a VIX or stress gate, flips to a fade, or moves to yen crosses.**
4. **IDEA-0003 and the A14 §2.3(a) revision bound** (the bound of 2026-11-17 covers Legacy fields only). **Measured before IDEA-0003
   is screened** (user's timing), by the engine owner's role.
   - **Method:** the Legacy check's own (`data-checks/cot/README.md`).
     - Material: CFTC's point-in-time Historical Viewable archive pages for the TFF futures-only report. A page counts as
       point-in-time when its Last-Modified is within 7 days of the release.
     - Sample: about 45 market-weeks over the five markets (099741, 096742, 232741, 097741, 090741), spread over 2018-06 → 2023-10.
     - Fields: the three columns the card uses (Asset_Mgr_Positions_Long_All, Asset_Mgr_Positions_Short_All, Open_Interest_All),
       compared with the stored history.
     - Reading: one page at a time, a few seconds apart.
   - **Usable bound (fixed now):** at least 30 point-in-time market-week comparisons, across at least 4 of the 5 markets.
     **Fewer: IDEA-0003 is held, not screened, and the user is told what is missing.**
   - **Consequence, raise-only:**
     - any revision found sets the G2 COT stress to the larger of ±1% and the largest relative revision seen, and the card and row
       note "vintage not point-in-time for TFF";
     - none found: ±1% stands.
   - The screen row is never re-judged because of the bound.
5. **On record, no decision.** Each card closes its concept × symbol × timeframe for baskets (A22 item 3). An amber or green
   IDEA-0003 bars concept row 15 × USD majors from baskets.
6. **The pilot's reading at n = 2** (user: "Approve treating this two-idea batch as a pilot without an automatic stop on individual
   strategy research"). The pilot plan's §5 automatic stop does not apply. Instead:
   - the batch report states each card's before-cost R per trade with its standard error;
   - it says in words that two cards do not test the shape-first method;
   - item 1's last two bullets apply whatever the result.
7. **Nothing else changes:** no bar, count, route, zone, k rule or lane brief. Both cards' rows count in k like any real row. The
   batch has no tuning, no engine change, no data purchase and no locked-period open (user).
