VERDICT: PASS

Module: <repo>/strategies/idea_1032_us2y_drift_pinned_rate_usd.py
Card: <repo>/ideas/cards/IDEA-1032-us2y-drift-pinned-rate-usd.md (v1)
Both committed in 8b4555e, no uncommitted changes. Review by reading code only: no backtest run, no market or series data read.

No leak and no card mismatch found. Four low-severity notes (none requires a fix before running) are listed under "Notes".

## Findings per area

1. **Bar timing: clean.**
   - Lines 73-75: the release list is built in the loop from `val[i]` / `rel[i]` at index i only.
   - Line 79: the range uses `h[i-23:i+1]` / `lo[i-23:i+1]`, i.e. bars up to and including the closed decision bar.
   - Line 87: `vals[-1]` / `vals[-1-L]` index a running list, not a full-period array.
   - Lines 98-100: market intent at bar i's close, which the engine makes live on the next tick. No `shift(-k)`, centred windows or forward-fill.

2. **Full-period statistics: clean.** D is a trailing mean of the last 20 recorded ranges (line 95). Nothing is normalised over the sample.

3. **Higher timeframes: clean.** No resampling. The "daily" range is 24 closed h1 bars by index, as the card states.

4. **Calendar and news: clean.** No calendar is read. The entry is on a fixed weekly clock.

5. **Data range: clean.** No file, network or loader access; the only import is `engine.timeutil.local_ms`. `engine/series.py` `align()` drops releases at or after 2025-01-01 UTC.

6. **Card match: clean.**
   - Defaults L = 20, d = 10 (line 20) match the card.
   - Dead band `d / 100` (line 88) converts basis points to percent correctly; with d = 0 the strict `delta > 0` / `< 0` still applies, as on the card.
   - USD side map (line 21): buy USDJPY / USDCHF, sell EURUSD for long USD.
   - Decision bar (lines 76-84): the week's first weekday bar closing 10:00 New York, Monday or Tuesday only. `done_week` is set whether or not it trades, so there is no retry later in the week.
   - Fixed values all on the card: 5-day maximum age (line 25), 20 ranges (line 26), 24 bars (line 79), stop 2 x D (line 99), hold 100 h (line 27), no target.
   - Warm-up: at least L + 1 releases and 20 ranges (line 85), and `open_ms >= first_ms` (line 83).

7. **Prop rules: clean.** Every intent carries `sl_dist`. At most one intent per week per symbol; no grid or martingale. 10:00 New York is outside the engine's 22:45-00:15 Amsterdam entry block.

8. **Tick volume: clean.** `bars["vol"]` is never read.

9. **Context symbols and outside series: clean.**
   - Only `ctx["series"]["dgs:DGS2"]` is read (lines 22, 48), matching the card's `| outside series |` row. No `ctx["context"]`.
   - Release timing: `align()` gives the value released strictly before bar i's close, and DGS releases are at 16:30 New York on the next US business day. At a 10:00 New York decision bar the latest visible value was released on a previous business day at 16:30 (first visible on that day's 17:00 bar). The decision day's own release is 6.5 h later. So the entry is never on a release bar or on the day a value changes (A16 §2).
   - The module uses `release_ms`, never an as-of date. The signal is a difference across days.
   - Staleness: `age[i] > MAX_AGE` gives no entry, as on the card. A normal Monday has an age of 65.5 h; a Friday holiday or a Monday-holiday Tuesday about 89.5 h.
   - NaN: non-finite values are never recorded (line 73), and `age < 0` or too few releases gives no entry. A False comparison at lines 89-94 falls to `continue`, not to the other side.

10. **Currency-strength indices: clean.** `ctx["fx_index"]` is not used.

## Notes (not fails)

- **Line 73, release counting.** Releases are counted as distinct `release_ms` seen on the aligned arrays, which differs from "L actual releases" in two cases:
  - Two yield days that share one release time are recorded as one. This happens after executive-order closures, e.g. 24 and 26 Dec 2014 both release on 29 Dec 16:30. The card's wording ("a new release_ms with a finite value") covers it.
  - A gap in the traded bars longer than one business day would skip the releases inside it. The card does not say this.
  - Both are causal and only lengthen the Δ window by a day or so. Optional card sentence: "releases are counted as seen on the traded symbol's bars".

- **Line 85, `rel[i] != last_rel`.** This is an extra guard: no entry if the latest visible release has a non-finite value. The card does not state it. It cannot bind in practice, because `tools/series/build_dgs.py` skips blank values, so NaN exists only before the first release. It is a "NaN means no signal" guard, not a hidden rule.

- **Line 100, Tuesday entries.** The 100 h hold ends Saturday 14:00 New York, so the class B Friday flat closes those trades. The card's "the class B weekend flat applies" covers it; the "Monday 10:00 to Friday 14:00" example holds for Monday entries only.

- **Dropped-signal count.** A decision bar within 2 h of a holiday early close would be dropped by the engine's entry block rather than by the module. This is rare and the module does not rely on it by design.