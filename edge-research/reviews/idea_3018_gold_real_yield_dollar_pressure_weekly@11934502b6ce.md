VERDICT: PASS

# Look-ahead review: IDEA-3018 gold on real-yield and dollar pressure, weekly

- Module: `strategies/idea_3018_gold_real_yield_dollar_pressure_weekly.py` at 1193450 (unchanged on main a738f0e)
- Card: `ideas/cards/IDEA-3018-gold-real-yield-dollar-pressure-weekly.md` v1
- Method: code read, plus synthetic tests only (`/private/tmp/edge-screen-20261119-1415/rev-3018/t.py`): 35,973 random-walk h1 bars
  (2016-2021, New York week with the 17:00 break), two random-walk daily series aligned with the pure function `engine.series.align`
  on release times I built (DFII10: next business day 16:30 NY; DTWEXBGS: first business day after the week 16:30 NY; Monday holidays
  included). No market data, no FRED file, no store, no loader was read.
- **Anchored average (A17): none.** The only averages are the mean of 20 daily high-low ranges (a range, not a price level) and the
  standard deviation of weekly changes of the two outside series. No average of prices since a session, day or week anchor; no fade.
  Nothing to hold for A17.6.

## Findings (none is a FAIL)

1. **Note for the gatekeeper, entries on a scheduled-news minute (check 7).** `:28` / `:94`: every intent goes live on the first tick
   at 10:00:00 New York on a Tuesday. 10:00 New York is a standard US release minute (several monthly reports are published then, some
   on Tuesdays). If any of those is on the firms' high-impact list, the intent sits inside the T-6 to T+6 window and the module relies
   on the engine to drop it, which inflates the dropped-signal count and makes the news modes differ by whole weeks. The card's "no
   release falls on the bar" covers the FRED series only. I did not read the calendar, so the share is unanswered: only real data
   settles it. Not a look-ahead leak.
2. **Card wording, as-of days differ in Monday-holiday weeks.** Card lines 47-49 and 114 say both inputs share the previous Friday's
   as-of at Tuesday 10:00. In a week whose Monday is a US holiday that is not so: on my synthetic calendar 25 of 303 decision bars had
   DFII10 as of the previous Thursday and DTWEXBGS as of the Friday one week earlier (age 161.5-185.5 h, inside the 9-day limit).
   The rule itself is on the card ("at most 9 days old (a Monday-holiday release slip)") and the code does exactly that, so this is no
   mismatch. Side effect to know: that week's dollar sample repeats the previous week's value, so its 1-week change is 0 and the next
   week's holds two weeks of change; both enter sigma_d. Smallest fix if wanted: one card sentence saying so. No code change.
3. **Card wording, "days old".** `:30-31`, `:103-104`: the limits are tested on the engine's `age_ms`, which is time since **release**,
   not since the value's as-of day. The card says "at most 5 days old" without saying which. One clause on the card ("age since
   release, the engine's `age_ms`") would close it.
4. **Unstated details, immaterial.** `:56` uses the sample standard deviation (`ddof=1`); the card says "standard deviation" only
   (under 1 % difference at 52 changes). `:115` and `:128` skip the week when a sigma or D is zero or not finite, and `:67` refuses
   L < 1 or z_in < 0: guards, not rules.
5. **Card arithmetic, not code.** Card line 101 says "about 2 years of warm-up" but first trades "about 2015-11"; the rule needs 52
   weekly changes, and on synthetic bars the first intent came 54 weeks after the first bar. The rule and the code agree; only the
   "2 years" phrase is off.

## Per area

1. **Bar timing: clean.** Every index is `<= i` (`h[i-23:i+1]`, `rv[i]`, `ranges[-20:]` built up to i). No `shift(-k)`, no centred
   window, no `.iloc[-1]`. Market order at the close, live from the next tick. Bar i's high and low enter only the stop distance,
   known at the close. Truncation: 65 cut points (random, and at and just after intents), 0 mismatches. Future perturbation (prices
   scaled and both series shifted after bar k, 26 values of k): 0 mismatches in bars up to k.
2. **Full-period statistics: clean.** sigma is trailing (104 weeks up to t, at least 52 changes); D is the last 20 ranges.
3. **Higher timeframes: clean.** No resampling. The "daily range" is the last 24 closed h1 bars by index, as the card states.
4. **Calendar and news: clean.** No calendar read. See finding 1 for the 10:00 minute.
5. **Data range: clean.** Imports are `math`, `numpy`, `engine.timeutil.local_ms`. No file, path or date.
6. **Card match: clean.** Defaults L 4, z_in 0.5 and grids 2/4/8 and 0.25/0.5/1.0 as on the card; fixed constants (Tuesday 10:00 New
   York, 5 and 9 days, 104 / 52 weeks, sqrt(L), half-half weights, 20 ranges of 24 bars, 2 x D, 72 h, no target, XAUUSD, h1) all on the
   card, and every card rule is in the code. An independent re-computation from the card's text matched the module's sides and stop
   distances exactly at the default and at two grid corners (104, 201 and 25 intents).
7. **Prop rules: clean.** Every intent has a finite positive stop and a 72 h time exit; at most one intent per New York week; no
   grid or martingale. A removed Tuesday 10:00 bar gives no intent that week (no shift to another bar). XAGUSD and m15 are refused.
8. **Tick volume: clean.** `bars["vol"]` is never read; output identical with vol overwritten and with the key removed.
8a. **Anchored averages: none** (see top).
9. **Context symbols and outside series: clean.** No `ctx["context"]`. Only `ctx["series"]["fred:DFII10"]` and
   `["fred:DTWEXBGS"]`, by name, matching the card row. Values taken at index i only, so release timing is the engine's ("released
   strictly before the close"); on the synthetic release schedule every value used was released at least 17.5 h before the decision
   bar's close, never on a release bar and never on the day a value changes (A16 section 2). Differences across weeks only. NaN, age -1,
   age over the limit and d <= 0 each give no sample and no intent (tested one by one; age exactly 5 days still counts, as "at
   most"); an all-NaN series gives zero intents. A dropped sample also removes the intent L weeks later (no sample at t - L), as the
   card states. Current vintage for DTWEXBGS is stated on the card. `first_ms` respected (0 intents before it, identical after).
   DST: decision bars closed at 15:00 UTC in winter and 14:00 UTC in summer, all 10:00 New York.
10. **Currency indices: clean.** None declared, none read.

## Not checked (real data only)
- Whether the stored FRED release times match the card's description, and the true share of Monday-holiday weeks: engine owner's
  store, not read here.
- The share of Tuesday 10:00 entries inside a news window (finding 1).
