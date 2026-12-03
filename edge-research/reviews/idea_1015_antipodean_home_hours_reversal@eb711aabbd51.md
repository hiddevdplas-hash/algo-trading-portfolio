VERDICT: PASS

# Look-ahead review: IDEA-1015 antipodean home-hours reversal

- Module: `<repo>/strategies/idea_1015_antipodean_home_hours_reversal.py`. It was committed in eb711aa and has not changed since, up to HEAD 90d6df6.
- Card: `<repo>/ideas/cards/IDEA-1015-antipodean-home-hours-reversal.md` (v1). Since eb711aa it has only had flag-row migrations (ba7d77a, 0929635): data-mined, seen family and source overlap are all `no`, and grid size is 27. No rule, default or grid changed.
- Interface: `<repo>/engine/STRATEGY-API.md`
- I reviewed the code only. I ran no backtests, read no results and read no data.

## Areas
1. **Bar timing:** clean.
   - `r` uses `c` from the bar closing at 08:00 London and the bar closing at 23:30 London on the same London date (L62-65). The intent sits on the 23:30 bar (`ie`), so every input is known at that bar's close.
   - `D` is the mean of the last 20 values in `hist`. Today's `|r|` is appended only after today's decision (L66-72), so `D` uses earlier days only.
   - There is no shift, no negative index into the bars, no centred window and no forward fill.
   - Days are keyed on `close_ms` converted to London wall-clock time with `engine/timeutil.local_ms`, which uses zoneinfo offsets only.
2. **Full-period statistics:** clean. `D` is a trailing 20-day mean of past `|r|`. There is no normalisation over the whole sample.
3. **Higher timeframes:** clean. The module uses only the job's m15 bars and does no resampling. L43 refuses any timeframe other than m15.
4. **Calendar and news:** clean. The module never reads the calendar. The engine applies the news modes.
5. **Data range:** clean. The module does no file, network or path access and reads only `bars`, `params` and `ctx`. Decisions are made only when `open_ms[ie] >= first_ms` (L66). Days before `first_ms` only build up `D`, which is allowed warm-up history.
6. **Card match:** clean.
   - **Defaults:** `DEFAULTS = {"k": 1.5, "s": 1.5, "X": 420}`, which matches the card's k 1.5, s 1.5 and X 07:00.
   - **Value encoding the module expects:**
     - `k` and `s` are floats (multiples of D).
     - `X` is an **int in minutes after midnight London**, and must satisfy 0 <= X < 480 (guard at L45).
     - The card's grid {03:00, 05:00, 07:00} must therefore be submitted as `X` = 180, 300, 420. Do not send "07:00" strings or hours.
     - The grids k {1.0, 1.5, 2.0} and s {1.0, 1.5, 2.0} need no conversion.
     - All 27 points pass the guard, which matches `| grid size | 27 |`.
   - **Fixed values on the card:**
     - `r` starts at 08:00 London (START = 480).
     - The entry bar closes at 23:30 London (ENTRY = 1410), which is 00:30 Amsterdam, after the engine's 22:45-00:15 Amsterdam entry block.
     - `D` runs over 20 days (D_DAYS).
     - The bars are m15, the symbols are AUDUSD and NZDUSD, and the module refuses any other symbol.
   - **Days:**
     - The weekday rule `(d + 3) % 7 > 3` gives Mon=0 … Thu=3, so only London Monday-Thursday dates count.
     - London dates 24-31 Dec and 1 Jan are skipped, and they are also left out of `D` (L60). This matches the card.
     - A day missing either bar has no `r` and does not enter `D` (L63-64). This matches "previous 20 days with an r".
   - **Rules:**
     - The order is a market order against `r` (L69).
     - The stop is `s*D*c[ie]` (L70), which is the card's "s x D x entry price (decision bar's close)".
     - There is no target.
     - The exit is a time exit after `hold = X + 1440 - 1410` minutes, which is 450 min = 7.5 h at the default (L57). That is 07:00 London the next morning.
     - A fixed hold is the same as the clock exit here: entries are Mon-Thu nights, and UK/EU clock changes happen early on Sunday morning, so no hold crosses one.
   - **Coverage:** there is no hidden tuned constant. Nothing on the card is missing from the code, and the code has no rule the card lacks.
7. **Prop rules:** clean.
   - Every intent has `sl_dist > 0`: it is only set when `D > 0`, and the price is positive.
   - There is at most one intent per symbol per London date.
   - The 7.5 h hold ends long before the next day's 23:30 signal, so no intent overlaps an open position and none is dropped for that reason.
   - There is no grid or martingale.
   - The module does not code class flats, entry blocks or news blocks.
   - Entry is at 00:30 Amsterdam, after the block, and the exit is at 08:00 Amsterdam. This sits inside one Amsterdam day, before the 22:45 class-A flat, so nothing relies on the engine dropping entries.
   - FX has no daily break of 2 h or more, so the pre-close entry block does not apply to the 00:30 entry.

**bars["vol"]:** not used anywhere in the module.

## Notes (not leaks, no fix required for a PASS)
- **L66 (warm-up):** the module needs 20 earlier qualifying days in the bars passed in. If the loader supplies less than about 5 weeks of history before `first_ms`, the first weeks of the period produce no trades. This is a coverage issue, not a leak.
- **L70 (stop as a distance):** the engine applies the stop distance from the actual fill, which is the first tick after 23:30 London, on the ask side for longs. The stop level therefore moves by the close-to-fill gap and by the spread, which can be wide in the Asian session. This is how the API is designed and matches the card's "1 R = that distance".
- **Job encoding:** grid and job files must pass `X` as minutes (180/300/420), as noted under area 6. A job carrying `"X": "07:00"` would raise an error at L40 (`int("07:00")`) rather than run wrongly.
- **Behaviour:** the card already notes that in the northern winter the first home-hours minutes before 23:30 London fall inside `r`. The code follows the card.