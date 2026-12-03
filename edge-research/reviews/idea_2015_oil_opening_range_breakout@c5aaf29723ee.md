VERDICT: PASS

I reviewed the committed versions on main, read with `git show main:`:
- <repo>/strategies/idea_2015_oil_opening_range_breakout.py
- <repo>/ideas/cards/IDEA-2015-oil-opening-range-breakout.md

They were checked against engine/STRATEGY-API.md and the DESIGN §5 entry blocks.

**Checklist**
1. **Bar timing: clean.** O is the open of the 09:00 bar. The touch test uses h[j] and l[j], the stop distance uses c[j], and the order is sent at bar j's close and goes live on the next tick. A touch inside the 09:00 bar is judged at that bar's 09:05 close. Nothing reads bar j+1: no `shift(-k)`, no negative indexing, no centred window, no forward fill. The 14:30 exit flag marks the bar whose close_ms falls exactly at 14:30 New York. That match is exact because the API defines close_ms = open_ms + timeframe. The time-zone conversion in `_local_ms` (lines 29-36) looks up the offset once per UTC hour. DST changes happen on the hour, so this is correct. The weekday formula `(day+3)%7` with Monday = 0 is right (1970-01-01 was a Thursday).
2. **Full-period statistics: clean.** There are none. The bands depend only on that day's 09:00 open.
3. **Higher timeframes: clean.** Only m5 bars are used.
4. **Calendar and news: clean.** The module never reads the news calendar.
5. **Data range: clean.** The module reads no files or paths and no dates. It uses only `bars`, `params` and `ctx`. Entries are suppressed before `ctx["first_ms"]` (line 85).
6. **Card match: clean.**
   - Covered as on the card: XTIUSD, m5, the New York clock, and trading only on Mon-Fri days that have a 09:00 bar.
   - Bands U = O·e^ρ and L = O·e^-ρ.
   - Entry on the first touching bar from the 09:00 bar on, with its close at or before 14:25.
   - A bar that touches both bands before any entry ends the day with no trade (line 84).
   - One trade a day: the loop breaks on the first touch.
   - The stop is at the opposite band (long c−L, short U−c), with no target.
   - Exit at the close of the bar closing at 14:30, plus a 6 h backstop.
   - `rho` defaults to 0.015. It is the only parameter, and the module handles every value in the grid {0.005, 0.010, 0.015, 0.020}.
   - Every constant in the code is on the card as a fixed value: 09:00, 14:25, 14:30 and 6 h.
   - The `dist > 0` guards (lines 88 and 94) can only trigger on a bar that also touched the opposite band, and that case is already excluded. They add no rule.
   - The 6 h backstop can never bind before 14:30, since the earliest entry is 09:05. The card says the same.
7. **Prop rules: clean.**
   - Every entry carries a stop distance.
   - At most one entry intent per day, with no grid and no martingale.
   - Exit flags are set on every weekday at 14:30 whether or not a position is open. This is harmless: there can be at most one position, and it is always from the same day.
   - The window from 09:05 to 14:30 New York does not overlap the 22:45 to 00:15 Amsterdam block. On normal sessions it is not inside the 2 h pre-close block either.
8. **Tick volume: clean.** `bars["vol"]` is never read.

**Notes (not failures)**
- **Stop is set from the bar close, not the fill.** The stop distance is measured from the bar's bid close (c − L), as the card states. The engine fills on the next tick at the ask, so the actual stop sits at about L plus the spread and slippage, not exactly at L. 1 R also comes out slightly different from 2ρ. This is consistent with the card, but it is worth knowing when reading the R numbers.
- **Shortened holiday sessions.** On US holidays oil may close early. Signals that fall within 2 h of such a close would then be dropped by the engine's pre-close block rather than by the strategy. These are rare one-off days, not a systematic distortion of the dropped-signal count.