# Strategy interface (published 2026-11-12, engine owner)

Lanes write one strategy module per idea in `strategies/` and queue jobs; the runner does the rest (`OPERATIONS.md` §1).

## The module
```python
# strategies/idea_NNNN_<slug>.py   (committed before the job is submitted; the ledger records its commit)
import numpy as np

def intents(bars, params, ctx):
    """bars:   dict of numpy arrays for the job's timeframe, every bar up to the period end, history before the period
               included for warm-up: open_ms (UTC), o, h, l, c (bid), vol (tick volume), close_ms (= open_ms + timeframe).
       params: the variant's parameters (the card's defaults, a grid point, or an amber variation).
       ctx:    symbol, timeframe, tick (price step), digits, first_ms / end_ms (the period: decide only on bars with
               open_ms >= first_ms); ctx["context"] only when the job declares context symbols (below).
       Returns a dict of arrays aligned to bars (only 'side' is required):"""
    n = len(bars["c"])
    return {
        "side":      np.zeros(n, np.int64),     # +1 buy / -1 sell / 0 nothing, decided at bar i's close
        "otype":     np.zeros(n, np.int64),     # 0 market, 1 stop order, 2 limit order
        "price":     np.full(n, np.nan),        # stop / limit level
        "sl_dist":   np.full(n, np.nan),        # stop distance from the fill (required: an order without a stop is refused)
        "tp_dist":   np.full(n, np.nan),        # target distance from the fill (NaN = none)
        "expiry_ms": np.full(n, np.nan),        # pending order life (NaN = until the next bar's close)
        "hold_ms":   np.full(n, np.nan),        # time exit after the fill (NaN = none)
        "trail_long": np.full(n, np.nan), "trail_short": np.full(n, np.nan),   # candidate stops at bar i's close (tighten only)
        "exit_long": np.zeros(n, bool), "exit_short": np.zeros(n, bool),       # close at market at bar i's close
        # optional: "flat_ms": the strategy's own flat times (UTC ms), added to its class's
    }
```

## What the engine does with it (`engine/kernel.py`, `engine/rules.py`, `cTrader-Bots/CONVENTIONS.md`)
- An intent goes live on the **first tick at or after its bar's close**.
- Fills, stops and targets are simulated on ticks, at FTMO's spread.
- One position at a time per strategy and symbol: an intent while one is open is dropped and counted.
- Results are in R; 1 R = the stop distance at the fill.
- Class rules (A flat 22:45 Amsterdam, B flat Friday 22:45, C may hold), entry blocks, the four news modes and the trade caps are
  applied **by the engine**. Never code them into the strategy.
- Costs (spread, commission, swap, slippage) are added in the trade log, on both venues.

## Rules for the module (checked by the look-ahead reviewer)
- **Closed bars only:** the value at bar i may use bars ≤ i, never i + 1. No centred windows, and no normalising over the whole period.
- **No calendar to enter:** the strategy never reads the news calendar to trade.
- **No randomness without a fixed seed** from params. **No file, network or data access:** only the bars passed in.
- **Generic engine:** a missing feature (an order type, an exit rule) is asked from the engine owner and added for every strategy.
- **Only the card's parameters,** with the card's defaults. Grids and amber variations as declared on the card.

## Context symbols (DESIGN A14.1, `engine/inputs.py`)
- A card may declare up to **3 other store symbols as inputs**: the row `| context symbols | US500, STOXX50 |` (or `none`), and every job
  of the idea carries the same list: `"context": ["US500", "STOXX50"]`. The runner refuses a job whose list differs from the card's
  row (either way), a name the store doesn't have (`STOXX50`, not `EU50`), more than 3, or a symbol the job also trades. Context symbols
  are never traded and never a grid axis; changing them is a new card.
- The module gets, per context symbol, that symbol's bars of the job's timeframe **aligned to the traded bars**:
  `ctx["context"]["US500"] = {"open_ms", "close_ms", "age_ms", "o", "h", "l", "c"}`, arrays of `len(bars["c"])`. Element i is the
  **last context bar whose close_ms <= bars["close_ms"][i]**: closed at the decision time, never a later one; `age_ms` = the traded
  bar's close minus that close_ms. Where the context market is shut **on schedule** (other sessions, weekends, holidays) the value is
  that stale last bar and `age_ms` says how old it is; the card states how the module treats staleness.
- **NaN, never stale** (prices NaN, `open_ms` / `close_ms` / `age_ms` -1): before the context history starts (DE40 2021-09, oil 2017-07),
  inside its **data holes** (A8.8 unscheduled breaks of >= 2 h, any silence over 3.5 days without a holiday, e.g. 10-19 Oct 2014; HK50 /
  JP225 / AUS200 holidays count as holes) until the first context bar after the hole has closed, and for an FX context symbol in the FX
  quarantine (May-Jul 2015). A module must handle NaN (e.g. no entry). Time in holes, 2014-11 -> 2024-12: FX 0.01%, indices 0.06-0.83%,
  HK50 2.9%, metals / oil 0.02-0.13%. No tick volume and no unaligned context bars.
- **DESIGN A14.1.3-5:** a card that differs from an idea with a result only in its context symbols is one of that idea's amber variations
  (or counts as seen); an FX context symbol makes the idea run fx2015 as an FX idea; context symbols must be available at the target firms.
- The ledger row of such a job gets `"context"`, and its `data_hash` covers the context symbols too.

## Outside series (DESIGN A14 §2, `engine/series.py`)
- A card declares them in the row `| outside series | name; name |` (or `none`); every job carries the same list as `"series"`
  (the runner refuses any difference). Names:
  - `cot:<legacy|disagg|tff>:<CFTC market code>:<column>`: CFTC Commitments of Traders, futures only, e.g.
    `cot:tff:13874A:Lev_Money_Positions_Long_All`, `cot:legacy:099741:Noncommercial Positions-Long (All)` (column names exactly as in
    CFTC's files; `engine.series._load("cot", report)["cols"]` lists them);
  - `vix:<VIX|VIX3M|VIX9D>:<open|high|low|close>`: CBOE daily values;
  - `vix:<OVX|GVZ|VVIX|SKEW>:close`: CBOE oil volatility (OVX) and gold volatility (GVZ), the VIX of VIX (VVIX) and the SKEW
    index: one daily value each, **close only** (`open` / `high` / `low` are refused), same release rule as VIX (16:15 New York on
    the day). First date in the store: OVX and GVZ 2009-09-18, VVIX 2006-03-06, SKEW 1990-01-02 (VIX 1990-01-02, VIX3M 2009-09-18,
    VIX9D 2011-01-04): all cover the whole 2014-11 → 2024-12 research period;
  - `dgs:<DGS3MO|DGS2|DGS10>`: US Treasury constant-maturity yields (FRED / H.15), in percent;
  - `fred:<DFII10|T10YIE|DTWEXBGS|WALCL>`: US 10y real yield and 10y breakeven (H.15, next US business day 16:30 New York), broad
    dollar index (H.10: the first US business day after the value's week, 16:30 New York; current vintage), Fed total assets
    (H.4.1 Wednesday level: the next US business day, 16:30 New York; current vintage);
  - `rates:<JP|UK|CA|DE|CH|AU>:<2y|10y>`: official daily government yields in percent (A16 §2): JP MoF constant maturity, UK BoE
    nominal spot curve (zero-coupon; **current vintage**, revisable: a card using it says so), CA Bank of Canada benchmark yields,
    DE Bundesbank Svensson zero-coupon, CH SNB Confederation spot rates, AU RBA F2 government bonds (2y from 2013-05). Levels or
    differences across days only;
  - `calendar:<monthly_expiry|quarterly_expiry|index_roll>`: rule-derived dates, no download. `monthly_expiry` holds the
    non-quarterly months only (Mar / Jun / Sep / Dec are in `quarterly_expiry`); declare both for every monthly expiry. Dates cover
    2010–2024 in research (the locked-period open extends them).
- The module gets `ctx["series"][name] = {"value", "release_ms", "age_ms"}` aligned to the traded bars: the value with the latest
  as-of among those **released strictly before** bar i's close (NaN / -1 before the first one). Release times: COT = the actual
  release date of each report at 15:30 New York (holiday shifts, shutdowns, revised weeks at their revision date; later candidate when
  unsure); VIX (all seven `vix:` series) = 16:15 New York on the day; DGS = the next US business day at 16:30 New York; rates = the source's next business day
  (its next observation date) at 09:30 Tokyo (JP), 12:00 London (UK), 23:59 local (CA, DE, CH, AU). Calendars: `{"dates_ms"}` (00:00 New York of each event date, 2010-2024; known in advance).
- The store (`../data/series-2014-2024/`, built by `tools/series/`) holds only values released before 2025-01-01; raw files stay outside.
- COT values are CFTC's **current vintage**, not as first published (A14 §2.3): the card says so, prefers levels or >= 52-week
  percentiles over week-on-week changes near a threshold, and fixes report, trader category, contract and futures-only.
- The ledger row of such a job gets `"series"`, and its `data_hash` covers the store files read.

## Currency-strength indices (DESIGN A16 §1, `engine/fxindex.py`)
- A card declares them in the row `| currency indices | USD, JPY |` (or `all`, or `none`); every job carries the same list as
  `"fx_index"` (the runner refuses any difference; the row records it; the row's data_hash covers all 28 FX pairs).
- `ctx["fx_index"][CCY] = {"level", "close_ms", "age_ms", "n_fresh", "segment_start"}`, declared currencies only, aligned to the
  traded bars: level = (1/7) Σ ±log(close) over the currency's 7 pairs, each at its last bar closed at or before the traded bar's close
  (+ when the currency is the pair's base). NaN when fewer than 5 of the 7 closed exactly at the traded bar's close, before every pair
  has history, and in the FX quarantine (May–Jul 2015). `age_ms` = the oldest constituent's age.
- **Use only `level[i] - level[i-j]`** for j up to the lookback the card states, and only when `i - j >= segment_start[i]` (no lookback
  across the quarantine). No nan-skipping reductions (nanmean, ffill, rolling min_periods); NaN means no entry.
- An index card is an FX idea (fx2015 on every symbol). A multi-pair index card has **one** base screen job with all its pairs; the
  runner refuses a second. The card states its conflict rule and that the unnormalised index ranks volatility (A16 §1.3, §1.5).

## Daily bars (`engine/dailybars.py`, 2026-11-25)
- The store has no d1 timeframe. A member that decides on daily bars runs as an **h4 (or h1) job** and builds its days with
  `from engine import dailybars`; stops, targets and exits still run on ticks.
- **A day = the New York trading day,** 17:00 New York to the next 17:00 New York (clock changes followed), named by the date it
  ends on: on h4 the six bars opening 17:00, 21:00, 01:00, 05:00, 09:00 and 13:00 New York. Monday's day starts Sunday 17:00.
  Stray weekend bars (a Friday 17:00 bar, a Sunday bar before 17:00) belong to Monday's day. A day holds whatever bars exist
  (US500: 5 bars on about 4% of days); the card says how the member treats a short day.
- `dailybars.aligned(bars)` gives, per bar of the job's timeframe, the **last completed day** at that bar's close: `d_o`, `d_h`,
  `d_l`, `d_c`, `d_vol`, `d_n_bars`, `d_end_ms`, `d_index`, and `bars_since_close` (0 on the bar that completes the day, 1 on the
  next, ...; NaN / -1 before the first completed day). `dailybars.daily(bars)` gives the compact daily arrays (`day`, `open_ms`,
  `end_ms`, `o`, `h`, `l`, `c`, `vol`, `n_bars`) for indicators; index them with `d_index`, never past it. The day in progress is
  never shown.
- **Entry timing:** an intent on `bars_since_close == 0` goes live at 17:00 New York (23:00 Amsterdam), inside the entry block,
  and is dropped. Decide at `bars_since_close == 1` on h4 (live about 03:00 Amsterdam) and at `== 2` on h1 (about 01:00 Amsterdam;
  `== 1` goes live at 00:00 Amsterdam, still inside the block), or later.
- **Warm-up:** an indicator over n days needs n completed days before the period start (h4 history: FX and metals from 2013-12,
  US500 from 2014-08, DE40 from 2020-11).

## Cash sessions (`engine/sessions.py`, 2026-11-17)
- **Don't hard-code an index's cash open or close; read it from the dated table.** Schedules change: JP225 closes 15:00 Tokyo, and
  15:30 Tokyo from 2024-11-05 (TSE extension). The table covers JP225, US500, USTEC, US30, DE40, STOXX50 and UK100 (the last six
  from SPEC §12.4).
- Use `from engine import sessions as SS`, then `x = SS.local(symbol, bars["close_ms"])`. It returns per-bar arrays in the exchange's
  local time: `day`, `minute`, `weekday`, `open_min`, `close_min`.
  - The close bar is `x["minute"] == x["close_min"]`.
  - `SS.in_cash(symbol, t_ms)` gives the [open, close) window on Monday–Friday.
  - `SS.session(symbol, "YYYY-MM-DD")` gives one day's (zone, open, close).
- Exchange holidays and lunch breaks are **not** in the table (TSE 11:30–12:30). A module that needs them states this on its card.
- Changing a session row is an engine change: new hash, LOG entry and bit-identity check.

## The job (`engine/runner.py submit <job.json>`)
```json
{"idea_id": "IDEA-1001", "card": "ideas/cards/IDEA-1001-....md", "lane": "market logic", "stage": "screen",
 "strategy": "strategies/idea_1001_x.py:intents", "params": {"fast": 20}, "grid_id": null, "grid_size": 1,
 "symbols": ["EURUSD", "GBPUSD"], "timeframe": "h1", "period": ["2014-11", "2024-12"], "class": "A", "note": "default run"}
```
- The card and the module must be committed and unchanged, or the job is refused.
- **DESIGN A10.4, A11.3 (luck bar):** the card must have the table rows `| data-mined | yes |` or `no`, `| seen family | yes |` or
  `no`, `| source overlap | yes |` or `no` (exactly; the reasons go in other rows, e.g. `| source overlap, why | ... |`) and
  `| grid size | N |` (the declared grid's number of points). The runner refuses a real job whose card lacks any of them or reads
  anything else, and copies them into the ledger row (`card_flags`). k reads them from the idea's **first** screen row (A11.4): a
  later card change has no effect on k.
- **Tune grids (A11.2, `engine/ideas.py`):** one `tune` row per declared grid point, same symbols, filters and other parameters as
  the route's screen row; the screen row's parameters are the defaults the walk-forward falls back to in a training window with no
  trades. `route_g1` judges the route with k from the ledger and appends the judgement to `results/g1.jsonl`.
- Every real job has a `route`: `base` (stage `screen`), `V1`-`V3` (stage `amber-V1`...`V3`; derived) and, for `tune`, `wf` and
  `stress-*` jobs, the route they belong to (required). Grid points of a route run as stage `tune` with that route.
- **Symbol names (guard, 2026-11-15):** a real job whose module returns no entry intent at all on one of its symbols over the
  period is refused before any trade runs (queue/failed, `ZERO INTENTS`, no ledger row): key on the store's names (e.g. `STOXX50`,
  not `EU50`). A symbol emptied by the job's filter still runs and is flagged in `zero_trade_symbols`.
- **Exit variation (DESIGN A18, `engine/exits.py`):** `"exit_override": {"item": "X1" | "X2", "symbols": [...]}` on the job changes
  only the exit of the module's own intents, on the listed symbols (the others keep their exit: the drift limit). X1 = finite
  `hold_ms` × 3; X2 = a trailing stop 1 R behind the best bar close since the fill (bar closes only, tighten only). Nothing in the
  module changes; the row carries the override, its symbols and the dropped / gained entries per news mode. Real routes: only on an
  amber variation route (V1-V3; the runner refuses others); the symbols must equal `python -m engine.ideas exit-coverage IDEA-NNNN`
  (the drift limit from the first screen row); every tune row of the route carries the same override; `ideas.screen_result` and
  `ideas.route_g1` judge it with item 5 (drift switch, class C X1 lag: pass `hold_h` = the grid's largest finite hold in hours) and
  store the G2 tests (65% on covered index / metal symbols, 30 per side pooled) per mode for G2 (`pipeline.g2_with_exit`).
- **G2 stress of a real route (DESIGN §6.7, A20, `engine/ideas.py`):** `ideas.route_g1` records every G1 judgement in
  `results/g1.jsonl` with its `g1_id`. Once a route's G1 is eligible at a firm mode, and only after every green route of the idea has
  its G1, `python -m engine.ideas stress-jobs IDEA-NNNN <route> [--submit]` writes one job per grid point, kind and fixed seed, copies
  of the tune rows carrying that `g1_id`: `stress-noise` (seed 7: 1 spread jitter, signals +1 bar), `stress-cost` (spread × 1.5, swap
  × 1.5 for B / C), `stress-swap0` (B / C) and, for a card reading a COT series, `stress-cot` (seeds 11-15: every COT value ± 1%; a mode
  passes if at least 3 of its 5 runs pass G1 outright, a safety bar). The runner refuses any other `stress-*` job (A20 item 4).
  **The first stress row or queued stress job freezes the idea:** no later screen, amber or tune job, and the route's G1 is never
  re-judged. Then `python -m engine.ideas g2 IDEA-NNNN <route>` judges it (neighbours, best year, top 5, long / short, best symbol,
  fx2015, COT, A18's two tests on an exit route) on the path, k and luck bar of the G1 the stress jobs were built from, and appends to
  `results/g2.jsonl`; the route's first G2 judgement governs (a second is refused). Stress rows that meet A20 item 4 stay out of k. One
  G2 function for real ideas, the null and mining: `pipeline.g2` (real routes reach it through `pipeline.g2_route`).
- The period is never past 2024-12, and the stage is never `locked`.
- All four news modes run unless `modes` says otherwise.
- **Lanes don't submit while the engine is being checked.** First real tests: after the referee comparison, the random-strategy check
  and the frozen thresholds (`OPERATIONS.md` §6).
