VERDICT: PASS

I reviewed `<repo>/strategies/idea_1027_key_reversal_day_follow_through.py`, committed in 0f26bfa with no working-tree changes, against `<repo>/ideas/cards/IDEA-1027-key-reversal-day-follow-through.md` (v1) and `engine/STRATEGY-API.md`. I found no blocking issue and one minor note.

Checklist:
1. **Bar timing:** clean. The running H/L, which bar first touched each one (strict `>`/`<`), the bar count and C come only from bars up to and including bar i. The decision is taken at the close of the 16:00 New York bar, and the market order goes live from the next tick. Yesterday's H/L/C (`prev`) is written only after day d's decision (line 99). There is no shift, negative index, `.iloc[-1]` or forward fill.
2. **Full-period statistics:** clean. None are used.
3. **Higher timeframes:** clean. The daily H/L/C are built from closed h1 bars in New York time with daylight saving (`local_ms`, America/New_York):
   - Bars closing after 17:00 go to day d+1, and bars closing at or before 16:00 go to day d.
   - Bars closing in (16:00, 17:00] belong to no day, as the card says.
   - A day missing its decision bar, or with fewer than 16 bars, does not count and leaves `prev` unchanged. That matches the card's rule for holidays.
4. **Calendar and news:** clean. The news calendar is never read.
5. **Data range:** clean. The module reads only the bars passed in: no file, network or `~/cAlgo/Exports` access and no dates. Only signals with `open_ms >= first_ms` are allowed, while bars before the period still feed yesterday's values for warm-up. All three symbol names exist in the store.
6. **Card match:** clean.
   - Symbols are XAGUSD, XTIUSD and GBPUSD, on h1 only.
   - Defaults are q = 0.75 and H = 2. The grid values (q 0.6/0.75/0.9, H 1/2/3) pass the validation.
   - All five bullish conditions and their bearish mirror are coded. When the high and low are first reached on the same bar, neither is "earlier", so there is no signal. That matches the card's wording.
   - There is no entry on New York Fridays. `(d+3)%7 == 4` is correct, since 1970-01-01 was a Thursday.
   - The stop sits at the day's extreme (C−L long, H−C short). There is no target, and the time exit is H×24h.
   - The only constant not tuned is the 16-bar minimum, which the card lists as fixed. Nothing on the card is missing from the code.
7. **Prop rules:** clean. Every entry has a stop, only market orders are used, and there is no grid, martingale or position stacking. The decision bar closes at 22:00 Amsterdam (21:00 in the weeks when the US and Europe change clocks on different dates), before the 22:45–00:15 entry block. The daily breaks for FX, oil and silver are under 2 h, so the engine's pre-close block does not apply on Monday to Thursday.
   - Minor note, not blocking: on Holy Thursday, XAGUSD and XTIUSD close at 17:00 New York for the Good Friday weekend. A signal on that day would fall inside the engine's "2 h before a break of 2 h or more" entry block and be dropped by the engine. This could happen at most once a year per symbol, and only if a key reversal happens that day (about 5%), so the effect on the dropped-signal count is negligible.
   - Optional fix: the card could say that the engine's pre-close block covers this case. No code change is needed.
8. **Tick volume:** clean. `bars["vol"]` is never read.

No fix is required.