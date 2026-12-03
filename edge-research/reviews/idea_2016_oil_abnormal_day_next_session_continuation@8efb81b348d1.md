VERDICT: PASS

I reviewed the module and card as committed on main. I found no look-ahead and no mismatch with the card, so there is nothing to fix.
- Module: <repo>/strategies/idea_2016_oil_abnormal_day_next_session_continuation.py
- Card: <repo>/ideas/cards/IDEA-2016-oil-abnormal-day-next-session-continuation.md

**1. Bar timing: clean.**
- The trading-day key (line 51) assigns bars opening at 17:00 New York on date D-1 to day D.
- The signal for day D uses `c[ends[j]]`, the close of a bar that closes no later than 17:00 New York on date D.
- The entry is the first bar of day D+1 that closes at or after 19:30 New York on the evening of date D (line 95, `(days[j]-1)*DAY + ENTRY_MIN*MIN`). That is after day D has fully closed.
- There is no `shift(-k)`, no centred window and no `.iloc[-1]`. The entry fills at the next tick after the entry bar's close, and the stop uses `c[i]` of that closed bar.
- Exit flags are placed only on bars after the entry bar (`seg > i`, line 105).

**2. Full-period statistics: clean.**
- Mean and sigma come from a trailing list of the last 250 counted days (lines 72–85). Day D is added to the list only after its own test, so it is excluded.
- No signal is given before 250 counted days exist.
- Warm-up uses bars before the period, which the API allows. Entries are only placed on bars with `open_ms >= first_ms` (line 100).
- Detail not on the card: sigma uses `ddof=1`. This is the usual sample convention and has no material effect, so I don't count it as a finding.

**3. Higher timeframes: clean.** No resampling is done. Daily values are built from closed m15 bars, grouped by the card's 17:00 New York roll.

**4. Calendar and news: clean.** The module never reads the news calendar.

**5. Data range: clean.** The module reads no files and touches no paths or dates; it uses only `bars` and `ctx`.

**6. Card match: clean.**
- Defaults and grid parameters: `k` = 2.0 and `exit_ny` = 990 are the only parameters, matching the card's declared grid of {1.5, 2.0, 2.5} × {180, 990}.
- Fixed constants, all on the card: 250-day lookback, 1.5 sigma stop, 19:30 New York entry clock, 16:45 New York last-close test for a full day, 21:00 New York first-open test, and the 24 h backstop exit.
- The extra check that the first bar opens at or after 17:00 (line 63) follows from the card's "the evening before". Likewise, requiring the last bar to close on date D (line 64) follows from the card's day definition.
- Rules match the card:
  - open-to-close return;
  - positive and negative thresholds at mean ± k sigma;
  - D must be counted and must be the trading day directly before in the data (j-1);
  - buy after a positive day, sell after a negative one;
  - stop = 1.5 × sigma × entry-bar close, with the same sigma used for the signal;
  - no target;
  - exit at the bar of D+1 closing at `exit_ny`, on the correct date (`c_day == days[j]`) for both 180 and 990.
- Both symbols are handled the same way. On XBRUSD, a session that reopens around 20:00 New York still counts as a full day (≤ 21:00), and the entry is then the 20:00–20:15 bar.

**7. Prop rules: clean.**
- Every entry has a stop (`sl_dist > 0` whenever `side != 0`, because sd > 0 is required for a signal).
- There is at most one entry per trading day per symbol: no grid, no martingale, no stacking.
- No entry relies on the engine to drop it:
  - 19:30 New York is 01:30 Amsterdam, or 00:30 in the DST-gap weeks, so both are after the 22:45–00:15 Amsterdam night block.
  - The entry is about 21 h before the 17:00 New York close, so it is outside the 2-h pre-close block.
  - The exit at 16:30 New York (22:30 Amsterdam, 21:30 in the DST-gap weeks) comes before the class A flat and before the close minus 5 min.
- On early-close days where the `exit_ny` bar is missing, the engine's class A flat closes the trade, as the card intends.

**8. Tick volume: clean.** `bars["vol"]` is never read.