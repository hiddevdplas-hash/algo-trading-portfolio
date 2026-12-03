VERDICT: FAIL

# Look-ahead review: IDEA-1012 (metals liquidation-day reversal)

- Module: `strategies/idea_1012_metals_liquidation_day_reversal.py` (last changed in 7629dcf; main 73bd17c, which contains 6de3acc)
- Card: `ideas/cards/IDEA-1012-metals-liquidation-day-reversal.md` (v1)
- Interface: `engine/STRATEGY-API.md`, with the event order in `engine/kernel.py` (docstring steps 1-4, lines 96-110) and blocks in `engine/rules.py`
- Code review only. I ran no backtests and looked at no results.

## Blocking finding

**F1: when two signal days follow each other, tick timing decides whether the second one trades. The card has no rule for this (card match / prop rules: the engine drops the signal).**
`strategies/idea_1012_metals_liquidation_day_reversal.py:57` sets `hold_ms = 24 h` from the fill. The fill happens on the first tick at or after
day d's 15:00 NY bar close, at T1 = close_d + delta1. The time exit therefore lands on the first tick at or after close_{d+1} + delta1. Day d+1's
signal goes live on the first tick at or after close_{d+1} (kernel.py:103). If any tick arrives in [close_{d+1}, close_{d+1} + delta1), meaning
today's first tick after 15:00:00 comes sooner than yesterday's did, the position is still open. `j < free_from` is then true and the signal
is counted as `dropped_busy` (kernel.py:107-109). Otherwise the exit and the new entry share a tick and the trade is taken.

So whether a back-to-back signal trades depends on sub-second tick arrival, roughly a coin flip. The card does not say what happens to a
signal while the previous day's trade is open. It says the exit is at "next day's 15:00 New York", which suggests the next day's decision is
meant to be free. Large days cluster: the card names vol spikes as the regime where the idea fails. So this drops an arbitrary share of trades
in exactly the regime that matters, and it inflates the dropped-signal count.

Smallest fix (pick one and write it on the card as a v2 clarification before any run):
- (a) Keep `hold_ms = 24 h` as a backstop for days without a 15:00 bar. Also set `exit_long[i] = exit_short[i] = True` on every 15:00 NY bar
  (`mnt == CLOCK`). Step 3 (bar-close exit) runs before step 4 (new intent) on the same tick, so the old trade closes at the first tick after
  next day's 15:00 and that day's signal can enter on the same tick. This matches "next day's 15:00 New York" exactly.
- (b) State on the card that a signal while a trade is open is skipped. The module cannot know about stop-outs, so this still relies on the
  engine to drop the signal. Not recommended.

## Notes (not blocking)

- N1 (prop rules: blocked windows, `:54`). Monday-Thursday entries are emitted even on the day before a holiday closure that starts at the
  normal 17:00 NY close, for example the Thursday before Good Friday. The engine blocks entries in the 2 h before a close that starts a break of
  at least 2 h (`rules.py:10, 237`), so a 15:00 NY entry on such a day is dropped as `blocked_entry`. There are very few such days (about 1 a
  year per symbol, and only when the signal fires). Optional fix: none needed in the module, because the strategy must not code engine blocks.
  Just expect a handful of `blocked_entry` counts.
- N2 (card match: stop, `:56`). The stop is `s * D * px`, where `px` is the signal bar's bid close. The card says "× entry price from the fill".
  The API takes a distance decided at bar close, so the bar close is the closest available value. The difference is spread plus latency,
  about 0.1% of the stop distance. Acceptable. Optionally add one line on the card: "entry price = the decision bar's close".
- N3 (`:54`). The `D > 0` guard is not on the card. It is harmless: D = 0 would give a zero stop, which the engine refuses anyway.
- N4. The module does not check `ctx["timeframe"]`. The rule only needs the bar closing at 15:00 NY, so a lower timeframe would give the same P.
  The card fixes h1, and the job's timeframe should match it.

## Areas
1. **Bar timing:** clean. P is `c[i]` of the bar whose `close_ms` is 15:00 NY (`:42-47`). The decision is made at that close and the order
   goes live from the next tick. No shift(-k), no negative indexing on full arrays, no forward fill. `rs[-LOOKBACK:]` is the trailing slice
   of past values only.
2. **Full-period statistics:** clean. D is a trailing 20-value mean of past |r|. Today's |r| is appended only after the decision (`:51-59`).
3. **Higher timeframes:** clean. There is no resampling. The daily series is built from closed h1 bars. `local_ms` on `close_ms` handles
   New York DST, and the weekday arithmetic `(d + 3) % 7` is correct (epoch day 0 = Thursday).
4. **Calendar and news:** clean. No calendar is read. Entry is not triggered by any event.
5. **Data range:** clean. Only the passed bars are read. Imports are numpy and `engine.timeutil.local_ms`, which only converts clocks. There is
   no path, no file or network access, no date literal, and no randomness. Decisions are gated on `open_ms >= first_ms`.
6. **Card match:** parameters k = 1.5 and s = 1.5 match the defaults. Grids are job-side. The fixed constants (15:00 NY clock, lookback 20,
   gap of at most 4 calendar days, hold 24 h, no target, Monday-Thursday, one bar a day, two-sided fade, symbols XAGUSD and XAUUSD) are all
   on the card. The only issue is the open-position overlap in F1 (plus N2 and N3).
7. **Prop rules:** every order has a stop, there is at most one signal per symbol per day, and there is no grid or martingale. F1 gives
   engine-dropped signals on consecutive days, and N1 gives a few blocked entries before holiday closes.
