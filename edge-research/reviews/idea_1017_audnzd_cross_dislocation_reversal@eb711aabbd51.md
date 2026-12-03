VERDICT: PASS

# Look-ahead review: IDEA-1017 AUDNZD cross dislocation reversal

- Module: `<repo>/strategies/idea_1017_audnzd_cross_dislocation_reversal.py`. It was last changed in eb711aa and is unchanged at HEAD. I checked this with `git log eb711aabbd51..HEAD`: no later commit touches the module.
- Card: `<repo>/ideas/cards/IDEA-1017-audnzd-cross-dislocation-reversal.md` (v1). It changed after eb711aa in ba7d77a and 0929635. Those commits only added the table rows that DESIGN A10.4 and A11.3 require: `seen family` no, `data-mined` no, `source overlap` yes, `grid size` 27, and their "why" rows. No rule, default or grid changed.
- Interface: `<repo>/engine/STRATEGY-API.md`
- I reviewed the code only. I ran no backtests, read no results and read no data.

## Areas
1. **Bar timing:** clean.
   - `idx` holds the bars whose close time (`close_ms`, converted to London) is 00:00. So P_d is the close of a finished bar.
   - At index j, the module uses `lp[j]`, `lp[j-N]` and `lp[j-VOL_DAYS-1 : j]` (L62, L66). That is the 60 returns ending at P_{d-1}, so today's return is excluded, as the card says.
   - The stop uses `c[i]`, the decision bar's close.
   - No value later than bar i is used. There is no shift, centred window or `[-1]` on full arrays.
   - Warm-up (L56) is `j >= max(N, 61)`. That covers both `lp[j-N]` and the 61 prices σ needs, for every grid value of N (3, 5, 10).
2. **Full-period statistics:** clean. σ is a trailing 60-day sample std (`ddof=1`) built fresh at each decision. Nothing is normalised over the whole sample.
3. **Higher timeframes:** clean. The module builds the daily P series from the job's own h1 bars by picking bars whose close falls at 00:00 London. Nothing is resampled. A daily value exists only once its h1 bar has closed. `local_ms` (`<repo>/engine/timeutil.py`) only converts clock times with zoneinfo offsets and reads no data. London has a single 00:00 each day, and the DST changes happen at 01:00 UTC, so no day gets two P values.
4. **Calendar and news:** clean. The module never reads the calendar.
5. **Data range:** clean. The module accesses no files, network or paths, and reads only `bars`, `params` and `ctx`. Decisions are skipped when `oms[i] < ctx["first_ms"]` (L60).
6. **Card match:** clean.
   - **Defaults:** `DEFAULTS = {"N": 5, "k": 1.5, "H": 2}` (L15) equals the card's defaults. The card's grid {3,5,10} × {1.0,1.5,2.0} × {1,2,3} = 27 points, which matches `grid size 27`. All grid values work with the code.
   - **Fixed constants:** all are on the card.
     - 00:00 London clock (`CLOCK`).
     - σ over 60 returns (`VOL_DAYS`).
     - Stop 2.0 σ × entry price (`STOP_SIG`, L70).
     - No target.
     - Time exit `H × 24 h` after the fill (`hold_ms = H*DAY`, L71).
   - **Signal:** `z = r_N / (σ√N)`. The trade is short if z ≥ k and long if z ≤ −k (L67–69: `abs(z) < k` skips, so equality at k trades, as the card's ≥ says). This matches the card.
   - **Days:** `(d+3)%7` gives Monday = 0 (1970-01-01 was a Thursday), so `1..4` means Tuesday–Friday. Monday's bar still enters `lp`, so it still counts in σ and r_N, as the card requires. 24 Dec – 1 Jan is excluded (L32–34). "Only days with a P count" is honoured because `lp` is indexed by P-days, not calendar days.
   - **Missing or extra rules:** nothing on the card is missing from the code. The code adds only an h1 / symbol guard (L40–43) and a σ > 0 guard (L64), and neither changes the strategy.
7. **Prop rules:** clean.
   - Every intent has `sl_dist = 2σ·c > 0`. σ > 0 is enforced, and NaN is rejected by `not sig > 0`.
   - There is at most one intent per day and one symbol. There is no grid or martingale.
   - The module does not code the class flat or any blocks.
   - Entries at 00:00 London are 01:00 Amsterdam all year, because the UK and EU change clocks on the same dates. That is after the nightly block (22:45 → 00:15 Amsterdam, `engine/rules.py` L10/L85). The pre-close block (2 h before a ≥ 2 h break) does not reach a 00:00 bar from Tuesday to Friday. The year-end closures fall inside the module's own 24 Dec – 1 Jan exclusion. So no entry depends on the engine dropping it.

## bars["vol"]
Not used. The module reads only `c`, `open_ms` and `close_ms`.

## Notes (not leaks, no fix required for a PASS)
- **L59–60 / L32 (which date the "London date of the bar" means):** weekday and year-end use the date of the bar's close. The 00:00 bar's open falls on the previous date. So the bar ending 00:00 on 24 Dec (it opens 23:00 on 23 Dec) is excluded, and the bar ending 00:00 on 2 Jan (it opens on 1 Jan) is allowed. This is consistent with the card's own reading of "Monday's 00:00 bar" as the close date, so it is behaviour rather than a mismatch.
- **L70 (stop distance):** the stop is set as a distance at the decision bar's close. The engine measures it from the actual fill, which is ask-side for longs (API design). The card's "entry price = the decision bar's close" refers to the size of the stop, so this is consistent.
- **Thin sample:** the card's own estimate is 15–25 trades a year. Thursday and Friday entries are cut at the class B Friday flat, so H = 2 and H = 3 differ only on Tuesday and Wednesday entries. This is a matter of judging the results, not of the code.
- **Stray weekend bars:** if the store has a stray bar ending 00:00 on a Saturday or Sunday, it would become a P. That follows the card's rule that "a day with that bar has a P", and Saturdays and Sundays never trade. AUDNZD should have no such bars anyway: the Friday close is 22:00 London.