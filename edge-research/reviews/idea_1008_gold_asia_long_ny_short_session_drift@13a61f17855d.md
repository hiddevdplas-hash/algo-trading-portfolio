VERDICT: PASS

# Look-ahead review: IDEA-1008 (gold Asia long / NY short session drift)

- Module: `strategies/idea_1008_gold_asia_long_ny_short_session_drift.py` (last commit 13a61f1)
- Card: `ideas/cards/IDEA-1008-gold-asia-long-ny-short-session-drift.md` (v1)
- Interface: `engine/STRATEGY-API.md`
- Repo HEAD at review: 73bd17c (6de3acc exists in the object store; neither file changed after 13a61f1)

## Checks run (synthetic bars only, no data read)
- **Truncation test:** I ran `intents` on 400 days of synthetic m15 bars, then on 40 random truncations of them. Every output array matched
  the full run on the shared prefix (0 differences), so no value at bar i depends on bars after i.
- **Entry clocks:** every long sits on a bar whose close is 01:00 UTC. Every short sits on a bar whose close is 09:30 New York. hold_ms is
  345 min (long) and 330 min (short), matching the card.
- **Holidays:** `_us_closed` reproduces the NYSE full-day closures for 2014-2024 exactly. That includes Juneteenth from 2022 (2022-06-20
  observed), no Friday make-up for a Saturday New Year (2022), and 2018-12-05.

## Per area
1. **Bar timing:** clean. Entry uses c[i] at bar i's close (L42-44). The D sample appends day d's move after day d's decision (L45-47) and
   uses it only from day d+1. Days are processed in sorted order. No shift, negative index or `.iloc[-1]`.
2. **Full-period statistics:** clean. D is a trailing mean of the last 20 completed days (L40). `_holiday_days` spans the bar years only to
   generate rule-based dates. It reads no prices.
3. **Higher timeframes:** clean. Only m15 bars are used, and the clocks come from close_ms through `engine.timeutil.local_ms`.
4. **Calendar and news:** clean. The news calendar is never read. The NYSE holiday rule only blocks entries (the card's "NYSE trading days
   only"), which is allowed.
5. **Data range:** clean. No file, network or path access. The stdlib `datetime` is used only to compute holiday dates. The code holds no
   date past 2024-12-31.
6. **Card match:** clean for the research period, with two notes below.
   - Parameter `s` default is 2.0, matching the card.
   - NDAYS = 20 and the four clocks are fixed values the card declares.
   - Long leg: Monday-Friday by UTC day (L67-68: day 0 is Thursday, so `(d+3)%7` gives Monday = 0).
   - Short leg: Monday-Friday by New York day, and not on NYSE holidays.
   - No target and no filter.
   - The grid {1.5, 2.0, 3.0} lives in the job, not the module.
7. **Prop rules:** clean.
   - Every intent has a finite sl_dist > 0 (it is guarded by D > 0).
   - The module produces one entry per leg per day. The short entry (09:30 NY) comes after the long exit (06:45 UTC), so the two never
     overlap.
   - Entries are at 02:00/03:00 Amsterdam and 15:30/14:30 Amsterdam. Both are outside the nightly 22:45-00:15 Amsterdam block, and the
     card excludes US holidays, so few if any intents should land in a pre-close block. The module has no grid or martingale logic.

## Findings (none void the research results)
1. **Locked period only: L110-119 `_us_closed` misses the NYSE closure of 2025-01-09** (national day of mourning for President Carter).
   When the gatekeeper runs this module on 2025 data, it will take a short-leg trade on a day the card excludes ("NYSE trading days only").
   Output up to 2024-12-31 does not change.
   - Smallest fix, before the locked open: add `if y == 2025: out.add(date(2025, 1, 9))`. The output through 2024 stays identical, which
     the gatekeeper can check by diff.
   - If the module must stay frozen, the gatekeeper should drop that one trade and log it.
2. **Minor rule not on the card: L46 builds the D sample from leg days only.** The card defines D over "the previous 20 days on which that
   leg's two clocks both had a bar". The code also requires `ok_day(d)`: a weekday for the long leg, and a weekday that is not an NYSE
   holiday for the short leg.
   - For the long leg this has no effect, because XAUUSD has no 01:00 UTC bar on a weekend.
   - For the short leg it changes something only on a US holiday where IC still printed both the 09:30 and the 15:00 NY bars. CME metals
     usually halt near 13:00-13:30 ET on those days, so this should be rare.
   - The reading "the leg's days" is defensible, so I don't count it as a FAIL. Smallest fix: a one-line clarification on the card ("D over
     the leg's own trading days"), committed before the first run. Alternatively, drop `ok_day(d)` from L46.
3. **Note (not a defect): L43 sizes the stop from c[i], the bid close.** The card says "x entry price". The fill is at the next tick (the
   ask for longs), so the gap is a fraction of a spread on a stop worth about 2 x a session's mean move. Immaterial. No change needed.

Results on research data (up to 2024-12) may count. Fix or handle finding 1 before the locked-period open.
