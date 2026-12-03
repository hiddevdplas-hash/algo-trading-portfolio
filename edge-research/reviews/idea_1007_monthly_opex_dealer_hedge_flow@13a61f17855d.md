VERDICT: PASS

# Look-ahead review: IDEA-1007 (monthly opex dealer hedge flow)

- Module: `strategies/idea_1007_monthly_opex_dealer_hedge_flow.py` (last changed in commit 13a61f1)
- Card: `ideas/cards/IDEA-1007-monthly-opex-dealer-hedge-flow.md` (v1)
- Interface: `engine/STRATEGY-API.md`, DESIGN §4.1 / §4.2
- Reviewed at HEAD 73bd17c (6de3acc is an ancestor). Code review only: no backtest run, no results looked at. The only thing I executed
  was the module's own holiday functions, to print the computed NYSE closed and early-close dates for 2014-2024. That reads no data.

## Findings by area
1. **Bar timing: clean.** The entry is decided at the close of the bar whose `close_ms` is 10:30 NY (lines 50-52, 66), and `sl_dist` uses
   that bar's own close (line 96), which is known at that close. The engine fills on the next tick. The 20-day `D` uses only daily bars
   strictly before the entry bar: `searchsorted(dpos, i)` (side left) counts daily indices < i. Because entry is 10:30 and the daily
   clock is 16:00, the newest daily price is the previous trading day's (lines 87-88). `r = dret[k-20:k]` gives exactly 20 returns from
   21 closed prices. Nothing uses `shift(-k)`, centred windows, `.iloc[-1]` or forward fills. `hold_ms` (line 97) is fixed at entry from
   the calendar only. Mon-Fri holds never cross a US DST switch (those fall on Sundays), so the local-day arithmetic equals UTC elapsed time.
2. **Full-period statistics: clean.** The only statistic is a trailing 20-day mean of |daily return|.
3. **Higher timeframes: clean.** Nothing is resampled. The "daily" price is the close of an already-closed m15 bar (ending 16:00 NY),
   picked by its close time.
4. **Calendar and news: clean.** No news calendar is read. The NYSE holiday and early-close sets (lines 101-166) are computed from
   published exchange rules, with no file access. They define the card's expiry-week clock and are not news. I checked the sets for
   2014-2024 against the NYSE schedule and they match, including 2018-12-05, Juneteenth from 2022, the Saturday New Year rule,
   2021-12-24 closed, and early closes on 07-03, 12-24 and the day after Thanksgiving where they apply.
5. **Data range: clean.** The module imports only `datetime`, `numpy` and `engine.timeutil.local_ms`, and uses `datetime` only for
   date/clock conversion. It does no file, network or Exports access and has no hard-coded dates past 2024-12-31. It respects `first_ms`
   (line 68).
6. **Card match: clean.**
   - Matches the card: symbols US500/USTEC; m15; third Friday = day 15-21; Good-Friday months skipped for both legs (line 80).
   - Long leg = the Mon-Fri week containing F; short leg = the week after.
   - Entry at 10:30 NY on the week's first NYSE trading day.
   - Exit at 15:45 NY on weekday X, stepped back over holidays; 12:45 on an early-close day; no trade if the exit day is not after the
     entry day.
   - Stop = s x D x entry. No target.
   - Defaults X=3, s=3.0. Constants 10:30, 16:00, 15:45, 12:45 and 20 days are all on the card as fixed values.
   - The only unstated guards are warm-up skips: fewer than 20 finite returns, or D <= 0. These are implied by the card.
7. **Prop rules: clean.**
   - Every order has `sl_dist`.
   - Trades cannot overlap: each exits by Friday 15:45 NY and the next entry is the following Monday/Tuesday. So it never opens several
     positions per symbol, and there is no grid or martingale.
   - Entry at 16:30 Amsterdam (15:30 in DST-gap weeks) is outside the 22:45-00:15 block and far from the 2-h pre-close block.
   - The Friday exit at 21:45 Amsterdam (20:45 in gap weeks) is before class B's 22:45 flat.
   - No entry relies on the engine dropping it systematically. The occasional T-6/+6 news block at 10:30 is incidental.

## Notes (not blocking, no fix required for PASS)
- Line 60: if a NYSE trading day has no m15 bar ending 16:00 (a data gap), that day is silently skipped. One "daily" return then spans
  two days, which slightly inflates D. This is a robustness point, not a leak. Optional fix: skip the trade when the 21 daily prices in
  the window are not 21 consecutive NYSE trading days.
- Card wording (Entry rule): "MLK and Presidents' Day fall on the Monday after a January / February expiry" is not always true. For
  example, in 2024 MLK (01-15) was the Monday of the long-leg week. The code applies the general rule ("Monday, or Tuesday when Monday is
  a holiday"), which is what the card's rule itself says, so code and card agree. Only the explanatory example is loose.
