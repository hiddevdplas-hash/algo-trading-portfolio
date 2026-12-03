VERDICT: PASS

# Look-ahead review: IDEA-3005 US prior-value re-entry after a balanced day

- Module: `<repo>/strategies/idea_3005_us_prior_value_reentry_balanced_day.py`. Last changed in 6e42fb4 and unchanged at HEAD 22c1a3f.
- Card: `<repo>/ideas/cards/IDEA-3005-us-prior-value-reentry-balanced-day.md`, v1. The only change since 6e42fb4 is 5a10ae8, which added the `source overlap` / `source overlap, why` rows (A11.3). No rule, parameter or default changed.
- Interface: `<repo>/engine/STRATEGY-API.md`
- I reviewed the code only. I ran no backtests, read no results and read no data.

## Areas
1. **Bar timing:** clean.
   - The prior profile is assigned at L129-130, after the current day's entry loop. Day d therefore only ever sees the profile of an earlier full session.
   - Today's decision uses `o[ii[0]]`, which is the 09:30 open, and `c[i]`. Both are known at bar i's close, and the intent goes live from the next tick.
   - There is no shift, no negative indexing, no centred window and no forward fill.
   - The loop breaks at the first bar that completes k closes inside value, whether or not it trades (L128). A later bar never changes a signal already placed.
2. **Full-period statistics:** clean. There is no normalisation, rank or percentile. The profile's L/H, POC and value area come only from one completed prior session (L30-63).
3. **Higher timeframes:** clean. Only the job's m15 bars are used, with no resampling. `local_ms` (engine/timeutil.py) only converts clocks using zoneinfo offsets.
4. **Calendar and news:** clean. The module never reads the calendar.
5. **Data range:** clean.
   - There is no file, network or path access. The module reads only `bars`, `params` and `ctx`.
   - Entries are skipped unless `open_ms >= first_ms` (L119). Warm-up history is used only to build the first profile.
6. **Card match:** clean.
   - **Defaults:** k=4, w=0.25, s=0.25 (L67-69) match the card's parameter table. All grid values ({2,4,6}, {0.15,0.25,0.5}, {0.1,0.25,0.5}) work with the code.
   - **Fixed constants:** each one is in the card's "Fixed (not tuned)" list. They are 40 rows (`_ROWS`), the 70% value area (`_VA_SHARE`), the last entry bar opening at 12:45 NY (`_LAST_ENTRY_OPEN_MIN`), the exit at 16:00 NY (`_CLOSE_MIN`), and full prior sessions only.
   - **Profile:** each bar adds 1/(rows overlapped) to the rows it touches (L39-44). POC ties go to the row nearest the middle (L47-48). The value area grows by the larger neighbour, with ties going above (L55), until it reaches 70% or more (L52). VAL/VAH are the bottom and top row edges (L61-62). p is the POC row centre as a share of the range (L45, L63). The day is balanced if |p - 0.5| <= w (L112).
   - **Full session:** the first cash bar opens at 09:30 and the last cash bar closes at 16:00 (L105-106). Early-close days do not replace the profile, so the last full session carries forward. This matches the card.
   - **Today:** the day needs a 09:30 bar (L107). A long setup needs O < VAL and a short setup needs O > VAH (L111). The k closes inside [VAL, VAH] are counted from 09:30, up to the bar opening at 12:45 (L114-118).
   - **Stop and target:** the long stop distance is c - (VAL - s x VAW) and the target distance is VAH - c. The short side is mirrored (L120-127). There is no trade if the close is at or past the target (L120/L124). There is one trade a day at most.
   - **Exit:** the exit flag sits on the cash bar that closes at 16:00 NY (L90-93).
   - Nothing on the card is missing from the code, and the code has no rule the card lacks.
   - **Tick volume:** `bars["vol"]` is never read (a grep for "vol" finds nothing). The profile is time at price only, as the card states and as DESIGN §5 allows.
7. **Prop rules:** clean.
   - **Stops and targets:** every intent has `sl_dist > 0`. The close is >= VAL (long) or <= VAH (short), and s x VAW > 0 for every grid s, since VAW > 0 is enforced at L112. `tp_dist` is also > 0.
   - **Positions:** there is at most one intent per symbol per day. There is no grid and no martingale. Class flat, entry blocks and news blocks are not coded in the module.
   - **Entry timing:** the latest entry is at 13:00 NY (19:00 Amsterdam, or 18:00 in the DST-gap weeks). The exit flag is at 16:00 NY (22:00 / 21:00 Amsterdam). Both are before the class-A flat at 22:45 Amsterdam, so nothing depends on the engine dropping it.

## Notes (not leaks, no fix required for a PASS)
- **L105-106, session completeness:** only the first bar's open time and the last cash bar's close time are checked. If a bar is missing inside the session (a data gap), the profile is built from fewer bars. The k-run also counts bars by index across the gap. This is a data-quality edge case, not a future leak. Optional fix: require `ii.size == 26` for `full`.
- **Weekday:** the card says "last earlier weekday", but the code does not check the weekday. In practice the US index CFDs print no 09:30-16:00 NY session on weekends, so the result is the same.
- **Half-days:** a half-day is excluded only if the CFD stops printing bars before 16:00 NY. If the CFD prints through 16:00 on an exchange half-day, that day counts as full. This follows the card's own operational definition ("last bar closes at 16:00"), so it is behaviour rather than a finding.
- **L40-41, row boundaries:** a bar whose high sits exactly on a row's lower edge also counts that row, through the floor. The card's wording ("rows its [low, high] touches") allows this, and the effect is negligible.
- **L48, POC ties:** if two tied rows are equally far from the middle, the lower one is chosen. The card does not specify this case. It is deterministic and harmless.
- **L122-127, distances:** stop and target are distances measured at the bar's close. The engine applies them from the actual fill, so the levels move by the close-to-fill gap and by the spread for longs. This matches the API and the card's "distance from the close".
- **No timeframe guard:** the module does not check that `ctx["timeframe"] == "m15"`, so the job must declare `"timeframe": "m15"`.
- **L92-93:** exit flags are also set on warm-up bars. They have no effect because no position is open there.