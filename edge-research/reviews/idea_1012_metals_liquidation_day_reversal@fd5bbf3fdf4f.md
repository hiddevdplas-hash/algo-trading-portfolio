VERDICT: PASS

The v2 fix resolves the blocking finding (F1) from the last review. The card's defaults match the module's. `bars["vol"]` is not used.

# Look-ahead review: IDEA-1012 (metals liquidation-day reversal), re-review after the fix

- Module: `<repo>/strategies/idea_1012_metals_liquidation_day_reversal.py`. Last changed in fd5bbf3 and unchanged at HEAD 90d6df6.
- Card: `<repo>/ideas/cards/IDEA-1012-metals-liquidation-day-reversal.md` (v2). Since fd5bbf3 only the luck-bar rows were added (A11.3): data-mined `no`, seen family `no`, source overlap `yes`, grid size `9`. No rule, parameter or grid changed.
- Prior review: `<repo>/reviews/idea_1012_metals_liquidation_day_reversal@7629dcf6c02f.md` (FAIL on F1).
- Fix entry: `<repo>/gatekeeper/REVIEW-FIXES.md` line 47.
- Interface: `engine/STRATEGY-API.md`. Event order checked in `engine/kernel.py`.
- Code review only. I ran no backtests and read no results or data.

## Prior finding F1: resolved
- Lines 41 and 46-48 set `exit_long` and `exit_short` on every bar that closes at 15:00 NY (`mnt == CLOCK`).
- The fill's own decision bar cannot close the trade: in kernel.py, bar-close exit events start at the first bar whose close is after the fill (`searchsorted(bar_close_ms, t[j], side="right")`).
- On the next day's 15:00 NY bar the exit fires on the first tick at or after that bar's close. The kernel then sets `free_from = ex` (that same tick).
- The new intent's live tick `j = searchsorted(t, close_{d+1})` is that same tick, so `j < free_from` is false. Back-to-back signal days now both trade, whatever the tick timing.
- The 24 h `hold_ms` stays as a backstop (line 62). It can only exit at the same tick as the 15:00 bar exit or earlier, so it never blocks the next entry.
- The card states all of this in v2 (lines 73-77).

## Areas
1. **Bar timing:** clean.
   - P is `c[i]` of the h1 bar whose `close_ms` is 15:00 NY (lines 44-52).
   - r, D and the side are known at that bar's close, and the order goes live from the next tick.
   - There is no shift(-k), no negative indexing on full arrays, no centred window and no forward fill. `rs[-LOOKBACK:]` is a trailing list of past |r| values.
   - The exit flags use only the bar's own close time.
2. **Full-period statistics:** clean. D is the mean of the last 20 past |r| values. Today's |r| is added only after the decision (lines 56-64).
3. **Higher timeframes:** clean.
   - No resampling: the daily series is built from closed h1 bars.
   - `local_ms` on `close_ms` handles New York DST.
   - The weekday formula `(d + 3) % 7` is correct (epoch day 0 was a Thursday).
4. **Calendar and news:** clean. The module reads no calendar, so no entry comes from an event.
5. **Data range:** clean.
   - The module reads only `bars` (`c`, `open_ms`, `close_ms`), `params` and `ctx`. No `bars["vol"]`.
   - Imports are numpy and `engine.timeutil.local_ms`, which only converts clocks.
   - No path, file or network access, no date literals, no randomness.
   - Decisions are gated on `oms[i] >= ctx["first_ms"]`.
6. **Card match:** clean.
   - Defaults are the same in code (line 14) and on the card (lines 85-86): k = 1.5, s = 1.5.
   - The grid {1.25, 1.5, 2.0} × {1.0, 1.5, 2.0} has 9 points, which matches the `grid size | 9` row. Both values are plain floats, so every grid point works.
   - Every fixed constant is on the card: 15:00 NY clock, lookback 20, gap of at most 4 calendar days, 24 h hold, no target, Monday-Thursday entries, entry against r, symbols XAGUSD and XAUUSD, stop = s × D × the decision bar's close (v2), and the exit at every 15:00 NY bar (v2).
   - Nothing on the card is missing from the code.
7. **Prop rules:** clean.
   - Every intent has `sl_dist = s * D * px > 0`, because D > 0 is guarded.
   - There is at most one intent per symbol per day, and no grid or martingale.
   - Engine blocks, the class flat and the news modes are not coded into the module.

## Notes (not blocking, no fix needed for a PASS)
- **N1 (carried over, now on the card):** an entry on the session before a holiday closure falls in the engine's 2 h pre-close block and is counted as `blocked_entry`, about one a year per symbol. The card says so in v2. It is not a module bug, since the strategy must not code engine blocks.
- **N2 (engine behaviour, not the module):** in a news mode that holds through a news window, a 15:00 exit that falls inside an active window is deferred to the window's end (kernel `deferred = 4`). If the same 15:00 bar also gives a signal, that signal is counted as `dropped_busy`.
  - This is rare: in most modes only a window that spans 15:00 NY could do it.
  - It shows in the per-mode dropped counts, not as a module error.
- **N3 (carried over):** the `D > 0` guard (line 59) is still not on the card. It is harmless, because D = 0 would give a zero stop, which the engine refuses anyway.
- **N4 (carried over):** the module does not check `ctx["timeframe"]`. The card fixes h1, so the job must declare `"timeframe": "h1"`.
- **N5:** the exit flags are also set on warm-up bars before `first_ms` and on Friday 15:00 bars. They have no effect when no position is open.
- **N6 (behaviour):** if the next day has no 15:00 bar (an early close, such as Thanksgiving Thursday after a Wednesday entry), the 24 h backstop fires on the first tick after the time is up. That is the next session's open, so the exit price takes the overnight gap. The card's "backstop for a day without that bar" covers this.