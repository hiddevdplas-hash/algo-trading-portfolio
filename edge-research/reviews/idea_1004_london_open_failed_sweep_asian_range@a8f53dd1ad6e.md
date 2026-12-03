VERDICT: FAIL

# Look-ahead review: IDEA-1004 (London-open failed sweep of the Asian range)

- Module: `strategies/idea_1004_london_open_failed_sweep_asian_range.py` (last changed in a8f53dd; HEAD 73bd17c, 6de3acc is an ancestor)
- Card: `ideas/cards/IDEA-1004-london-open-failed-sweep-asian-range.md` (v1, status inbox)
- Interface: `engine/STRATEGY-API.md`
- Ledger: no IDEA-1004 rows and no queued jobs, so no results exist and none are voided.

The code has no look-ahead. The FAIL is for one card-match gap: the module's "no trade" rule covers more cases than the card states (finding 1). This can be fixed on the card before the first run.

## Findings

### 1. Card match: the "both edges swept" rule is wider in the code than on the card (blocking)
- **Where:** module lines 74-77 (`up, dn = hi > ah, lo < al`; `if up and dn: done = True`) and docstring line 5 ("before or on bar i").
- **Card says:** "If both edges were swept **before** bar `i`, or **one bar sweeps both**, no trade that day."
- **Gap:** one edge is swept on an earlier bar and the other edge is swept on bar `i` itself, with close(i) back inside the range. The card's wording does not cover this case, so its signal rule still applies. At `f` = 0.5 exactly one side can qualify there: the short if c > mid, the long if c < mid. So the card's literal rule trades on that bar and the module does not. At `f` = 0.75 or 1.0 both sides can qualify at once, which leaves the card's rule undefined.
  - Example: bar j sweeps the high and closes above it (no short). Bar i then sweeps the low and closes inside, above the mid. The card shorts at bar i; the module stands aside for the day.
- **Smallest fix (preferred):** state the module's rule on the card and commit it before any job. No result exists, so this is allowed. Suggested text: "If both edges have been swept by bar `i` (on earlier bars or on bar `i` itself), no trade that day." This matches the card's reasoning that a two-sided sweep is not a failed one-sided stop run.
- **Alternative fix:** change the code to `if (up_before and dn_before) or (bar i sweeps both)`. Bar i's sweep of the second edge would then fall through to the signal checks. The code would also need a tie-break for `f` > 0.5.

### 2. Timeframe not checked (non-blocking)
- **Where:** module line 41 onward. The London-minute clock (15-minute steps, 07:15 first sweep bar) and "ATR(14) of m15" both assume m15 bars, but `ctx["timeframe"]` is never checked.
- **Effect:** a job submitted on another timeframe would run silently with the wrong Asian-range bars and the wrong ATR.
- **Fix:** add `if ctx["timeframe"] != "m15": raise ValueError(...)` next to the symbol check.

### 3. Time exit counts from the fill, not from bar i's close (non-blocking, informational)
- **Where:** line 81, `hold = (EXIT - m) * MIN`. The kernel (`engine/kernel.py:191-192`) counts `hold_ms` from the fill tick, so the exit is 12:00 London plus the delay between bar close and fill.
- **Effect:** normally milliseconds; after a quote gap, longer. This is not a leak, and it stays well before 12:30 London. No fix needed unless the engine gets an absolute-time exit.

## Per area
- **Bar timing:** clean.
  - The Asian range uses bars closing 00:15 → 07:00 London and is complete before the first decision bar (closing 07:15).
  - The sweep extreme `hi` / `lo` uses bars closing 07:15 → i, including bar i's high/low, all known at bar i's close.
  - Close(i) is the market-entry reference, filled from the next tick.
  - ATR is a causal Wilder recursion over bars ≤ i.
  - No shift(-k), no negative indexing, no centred windows, no `.iloc[-1]`, no forward fill.
- **Full-period statistics:** clean. Nothing is normalised over the whole period. ATR is run from the start of the passed bars, recursively.
- **Higher timeframes:** clean. Only m15 is used; there is no resampling.
- **Calendar / news:** clean. Nothing reads the news calendar.
- **Data range:** clean.
  - Only the passed `bars` are read; there is no file, network or path access.
  - `engine.timeutil.local_ms` (zoneinfo) is used only for clock conversion of the bars' own `close_ms`.
  - No hard-coded dates. `first_ms` gates decisions, while state builds from warm-up bars.
- **Card match:** one gap (finding 1). The rest matches:
  - symbols EURUSD / GBPUSD;
  - the London clock;
  - the Asian window 00:15 → 07:00 by close;
  - the sweep window 07:15 → 07:00 + T;
  - the signal (extreme past the edge, close strictly inside);
  - first qualifying bar only, with at most one trade per day;
  - no trade if the close is already at or past the target;
  - target = swept edge ∓ f × range;
  - stop = (extreme − close) + b × ATR(14) Wilder m15;
  - time exit at 12:00 London;
  - Monday–Friday by London date, with no holiday filter;
  - defaults T 120, f 0.5, b 0.5. The grids are run by the runner, and the module takes any grid value.
  - Hidden constants: ATR length 14, the 00:15 / 07:00 / 12:00 clocks and m15 are all listed as fixed on the card.
- **Prop rules:** clean.
  - Every intent has a positive `sl_dist`, since hi > Asian high > close (mirror for the long), plus b × ATR > 0.
  - At most one intent per symbol per day; no grid, no martingale, no stacking.
  - Entries fall at 07:15–10:00 London (08:15–11:00 Amsterdam), outside the 22:45 → 00:15 Amsterdam and pre-close blocks. News blocks are left to the engine. So no signals rely on the engine to drop them.
