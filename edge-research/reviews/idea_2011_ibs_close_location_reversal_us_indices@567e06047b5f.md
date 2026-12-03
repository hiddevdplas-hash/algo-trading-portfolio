VERDICT: PASS

I reviewed `<repo>/strategies/idea_2011_ibs_close_location_reversal_us_indices.py` as committed on main against card v2 `<repo>/ideas/cards/IDEA-2011-ibs-close-location-reversal-us-indices.md`, `engine/STRATEGY-API.md` and the event order in `engine/kernel.py`. Nothing blocks it. There is one note under item 7 that does not fail it.

1. **Bar timing: clean.** The day's high, low and close (lines 71-79) come only from that day's session bars, and all of them close at or before the 16:00 bar, which is the decision bar. The intent goes live from the first tick after that close. There are no `shift(-k)`, centred windows, `.iloc[-1]` or forward fills. ATR(20) (lines 93-98) is a trailing sum that includes today's true range, which is known at today's close. I checked the cumsum indices: `atr[j]` is the sum of `tr[j-19..j]` for j >= 20, so it never touches index 0, where the previous close is NaN. On the same-bar exit and re-entry: the exit flags are set on every counted 16:00 bar (lines 87-88), including entry bars. In the kernel, bar-close events start at the first bar whose close is after the fill (`searchsorted(..., side="right")`), so a new trade never sees its own entry bar's exit flag. The old trade exits on the same tick that the new intent is checked (`free_from = ex`). This is the card's "the exit is never suppressed by an entry" rule.
2. **Full-period statistics: clean.** IBS is per day and ATR is a trailing 20-day mean. Nothing is normalised over the whole sample. The warm-up days before `first_ms` are used only for ATR, and entries are gated with `open_ms[db] >= ctx["first_ms"]` (line 99).
3. **Higher timeframes: clean.** No resampling. The cash day is built from m15 bars on the New York clock:
   - open at or after 09:30, close at or before 16:00, same local date;
   - the 09:15 bar and the 16:00-16:15 bar are excluded;
   - DST is handled with a per-UTC-hour offset.
   A day counts only if it has its 16:00 bar and at least 20 bars, as the card says.
4. **Calendar and news: clean.** The news calendar is not read.
5. **Data range: clean.** The module uses only the `bars` passed in. There is no file or network access, no `~/cAlgo/Exports` path and no dates.
6. **Card match: clean.**
   - Parameters: `ibs_lo` 0.2 and `ibs_hi` 0.8 are the card's defaults. The grid values {0.1, 0.2, 0.3} x {0.8, 0.9, 1.01} work, and `ibs_hi` = 1.01 gives long only. Shorts are masked with `~longs`, so the two sides never overlap.
   - Fixed constants: the minimum of 20 bars, ATR length 20, the 2.0 x ATR stop, the 4-day backstop and the 09:30-16:00 session are all on the card as fixed values. There are no hidden extras. `c_mod > _OPEN` on line 59 is redundant, not a rule.
   - Rules: no target, as on the card. The exit at the next counted 16:00 bar, carried to the next counted day when a day has no 16:00 bar, matches. The volume filter is gone, as v2 requires.
7. **Prop rules: clean, with one note.** Every entry has `sl_dist` = 2 x ATR > 0 (ATR must be finite and > 0). There is one market order per signal, and no grid or martingale. Note: Friday 16:00 entries are not filtered in the module and fall in the engine's 2-hour pre-weekend block, so they will show up in the dropped-signal count. The card states this on purpose ("the module does not filter them; they are counted as dropped"), so it is not a mismatch. Whoever reads the dropped counts should expect about 1 in 5 signals per symbol dropped for this reason alone, not as a sign of something wrong.
8. **Tick volume: clean.** `bars["vol"]` is never read.

No fix required.