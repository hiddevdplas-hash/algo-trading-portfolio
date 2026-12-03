VERDICT: PASS

Reviewed `<repo>/strategies/idea_1025_narrow_range_day_breakout.py` as committed on main, against `<repo>/ideas/cards/IDEA-1025-narrow-range-day-breakout.md` and `engine/STRATEGY-API.md`. I found no blocking findings, and every checklist area is clean.

1. **Bar timing:** clean. Day d's high and low (lines 69-70) come only from bars of day d, and they are used only after a bar of a later day has arrived (lines 54-60). Entry at bar i uses c[i], which is known at that bar's close. The stop is `sl_dist` (lines 79 and 85), measured from the decision close, and the API applies it from the fill. There is no `shift`, no negative indexing, no `.iloc[-1]` and no forward-fill.
2. **Full-period statistics:** clean. The only statistic is a trailing comparison against the previous N-1 counted days (line 59).
3. **Higher timeframes:** clean. Day keys come from `local_ms(close_ms - 1, NY) + 7h` (line 43), with the real New York time zone including DST, so each bar goes to the day in which it closes, and the bar closing at 17:00 NY belongs to the day that ends then. That matches the card's 17:00 to 17:00 day. A day is used only once it is complete. The Sunday 17:00 open goes into Monday's day, as the card says.
4. **Calendar and news:** clean. The module never reads the calendar, and news modes are left to the engine.
5. **Data range:** clean. The module reads only the `bars` passed in: no file access, no `~/cAlgo/Exports`, and no dates in the code.
6. **Card match:** clean.
   - N (default 7) and H (default 2) match the card, and the grid {4, 7, 10} x {1, 2, 3} is left to the job.
   - The 12-bar minimum applies both to the narrow-day candidate and to the look-back, as the card says. Short days reset `armed` and are not counted.
   - "Strictly smaller than each of the previous N-1 counted days" matches.
   - The signal lives only on day d+1, the next day that has bars, whatever its length (line 55). If day d+1 is itself NR-N, its own signal applies on day d+2.
   - Only the first close outside counts: `done` is set even when the bar is before `first_ms`, which matches "whether or not the engine filled it".
   - Market entry, the stop at the opposite extreme, no target, and `hold_ms = H x 24h` after the fill all match.
   - Note, not a finding: `ranges` is capped at 64 entries (line 62). That is only a memory cap; it can never bind with N ≤ 10, so it is not a hidden parameter.
7. **Prop rules:** clean. Every entry has a positive `sl_dist`, and a zero or negative distance is skipped (lines 77 and 83). Each signal allows at most one entry. There is no grid, no martingale and no position stacking. Weekend-flat and entry blocks are left to the engine, and the module adds no entries meant for the engine to drop.
8. **Tick volume:** clean. `bars["vol"]` is never read.