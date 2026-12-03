VERDICT: PASS

# Look-ahead review: IDEA-1019 same-slot intraday persistence (index)

- Module: `<repo>/strategies/idea_1019_same_slot_intraday_persistence_index.py`. It was last changed in 8c27db1 and is unchanged at HEAD.
- Card: `<repo>/ideas/cards/IDEA-1019-same-slot-intraday-persistence-index.md` (v1). The only change since 8c27db1 is 0929635, which added the two A11.3 source-overlap rows. No rule, parameter or grid changed.
- Interface: `<repo>/engine/STRATEGY-API.md`
- I reviewed the code only. I ran no backtests, read no results and read no data. The one thing I executed was the module's pure calendar helpers, `_easter` / `_us_closed` / `_us_early`, to check that the dates they produce are right.

## Areas
1. **Bar timing:** clean.
   - Bars are keyed by their local close time (L57-59). Bar `i` closes at the slot start and is the decision bar. Bar `j` closes at the slot end.
   - The decision at (day d, slot t) uses only `hist[t][-N:]`, which holds earlier allowed days only, plus `c[i]` for the stop.
   - Today's slot return `c[j]/c[i]-1` is appended only after today's decision (L78-79), so the return being traded never feeds its own signal.
   - There is no shift, no negative index into bar arrays, no centred window and no `.iloc[-1]`.
   - The intent goes live from the next tick after bar i closes, which is the slot start.
2. **Full-period statistics:** clean. The mean and sample SD are taken over a trailing N-day window per slot (L72-73). There is no whole-sample normalisation, percentile or rank.
3. **Higher timeframes:** clean. Only the job's m30 bars are used, with no resampling. The module refuses any other timeframe (L45-46). `local_ms` only converts clock time with zoneinfo offsets. Both zones use whole-hour offsets, so the m30 bar edges fall on the local half-hours.
4. **Calendar and news:** clean.
   - The news calendar is never read.
   - The exchange-holiday calendar is computed from published rules, with no file access, and is used only to leave days out. It is never a reason to enter.
   - I checked the rules. Easter matches dateutil for 1900-2099. The NYSE closures and early closes for 2014, 2018 and 2020-2024 are correct: the Saturday New Year not moved to Friday, Juneteenth from 2022, the Bush day of mourning on 2018-12-05, and the observed 3 Jul 2020 / 24 Dec 2021 / 26 Dec 2022.
5. **Data range:** clean. The module does no file, network or path access and reads only `bars`, `params` and `ctx`. Decisions are skipped when `open_ms < first_ms` (L71). Warm-up bars feed only the history, which is allowed.
6. **Card match:** clean.
   - DEFAULTS `{"N": 20, "zmin": 1.5}` (L20) match the card.
   - The grid values N ∈ {10, 20, 40} and zmin ∈ {1.0, 1.5, 2.0} all run. The `N >= 2` guard never binds on the grid.
   - Slots:
     - US500: 10:00…15:30 NY, 12 entry clocks.
     - DE40: 09:30…17:00 Frankfurt, 16 entry clocks (L27-28).
   - Signal:
     - z = m / (sd/√N) with ddof=1.
     - Trade when |z| ≥ zmin and N returns exist.
     - Side = sign(m).
   - Market order (otype 0). Stop = `STOP_SD * sd * c[i]`, where STOP_SD = 2 is on the card as fixed. Hold 30 min (`SLOT`, on the card). No target.
   - Day exclusions:
     - Weekends by local day: `(d+3)%7 >= 5` is correct for an epoch day 0 that falls on a Thursday.
     - US500: NYSE closures plus early closes.
     - DE40: the Xetra closure list.
     - These days are left out of both trading and history, as the card says.
   - Small guards that are not on the card: `sd > 0` and `m != 0` (L74). Both only skip cases where z is undefined or 0, so they are not hidden parameters.
   - Nothing on the card is missing from the code.
   - **bars["vol"]:** not used anywhere in the module.
7. **Prop rules:** clean, with one item reported as the checklist asks (see Notes, N1).
   - Every intent has `sl_dist > 0`, because sd > 0 is enforced.
   - There is at most one intent per slot. Consecutive slots chain because each 30-min hold ends at the next decision.
   - There is no grid, martingale or pyramiding.

## Notes (not leaks; no fix required for a PASS)
- **N1 (blocked entries left to the engine):** on Fridays the US500 15:00 and 15:30 NY entries fall inside the "no entries ≤ 2 h before a close of ≥ 2 h" block, measured against the 17:00 NY weekend close. The engine will drop them, which raises the dropped-signal count by up to 2 per Friday on US500.
  - The card states this openly ("the engine applies it; stated here, not coded"), and STRATEGY-API says entry blocks must not be coded into the strategy. So this is not a FAIL.
  - The gatekeeper should read US500's dropped-signal count with this in mind.
  - I found no other slot inside a blocked window. The latest exit is 16:00 NY, which is 22:00 Amsterdam, or 21:00 in the DST-gap weeks. That is before the 22:45 class-A flat. The US500 daily break is 1 h, and DE40's last entry at 17:00 Frankfurt is far from its close.
- **N2 (L76, stop distance):** the stop is 2·sd times the bid close of bar i. The engine applies it from the actual fill, so for longs it is measured from the ask. That is API-standard and immaterial, and it matches the card's "× entry price" to within the spread.
- **N3 (L67-79, missing end bar):** if bar i exists but bar j does not, the trade still fires and that day adds no return to the history. This matches the card ("Any other day on which a slot's bars are missing simply has no return").
- **N4 (warm-up):** N = 40 needs about 40 allowed days of history before `first_ms`. If the runner's warm-up is shorter, the first weeks of the period simply produce no trades. That is not a leak.
- **N5:** history keeps accumulating Friday-late US500 slot returns even though those entries are dropped (N1). This is consistent with the card, which only excludes weekends and holiday days from the history.