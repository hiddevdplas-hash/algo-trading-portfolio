VERDICT: FAIL

# Look-ahead review: IDEA-1005 (Friday weekend de-risking, oil)

- Module: `strategies/idea_1005_friday_weekend_derisking_oil.py` (last commit a8f53dd)
- Card: `ideas/cards/IDEA-1005-friday-weekend-derisking-oil.md` (v1)
- Interface: `engine/STRATEGY-API.md`
- Repo HEAD reviewed: 73bd17c (6de3acc is an ancestor). The working tree is clean. The ledger and queue have no IDEA-1005 rows, so no result exists yet.
- Method: I read the code. I also ran the module's pure functions on **synthetic** random-walk bars only, as a causality check. I read no market data, ran no engine job and looked at no results. Checks done:
  - perturbing every bar after t left the intents up to t unchanged (40 cut points per E value, for E = 09:30 / 11:00 / 12:30);
  - truncating the bars at t gave the same intents (20 cut points);
  - every intent fell on a Friday at E New York;
  - the Easter and holiday dates for 2014-2024 match the published NYSE calendars.

## Verdict
**FAIL, on card match only.** I found no future-data leak, no full-period statistic, no repainting, no calendar-driven entry and no data read. The module adds one entry filter the card does not state (F1). It also has one smaller unstated exclusion (F2), and its docstring contradicts its own code (F3). The effect is small, roughly 1 to 2 Fridays a year per symbol. Still, it is a rule that is not on the card. No result exists yet, so either fix below is allowed before the first run.

## Findings

### F1 (blocking): L54, the previous Friday's holiday status blocks the trade even when its E bar exists
```python
ip = idx.get((d - 7, E))
if ip is not None and (d - 7) not in hol:
```
- **What the card says:** "If the previous Friday's `E` bar is **missing** (holiday), no trade."
- **What the code does:** it also skips the Friday whenever the previous Friday is in `hol`. That set holds US closures **and early-close days** (L45), even if that Friday's E bar exists.
  - The Friday after the day after Thanksgiving is never traded, although CFD oil normally has an 11:00 NY bar on that day.
  - The same goes for Fridays that follow a Friday-observed holiday on which the CFD still printed an E bar.
- **Second effect:** those Fridays' r_w also never joins the D_w history (L64), which changes the next 26 D_w values.
- **Smallest fix (either):**
  - (a) Change L54 to `if ip is not None:`, so only the missing bar decides, as the card says.
  - (b) Keep the code and add the rule to the card, committed before the first job: "no trade if the previous Friday was a US exchange holiday or early-close day, even if its `E` bar exists; such Fridays give no `r_w`".
- With (a), check whether the card's "valid r_w" should still exclude r_w measured from a holiday Friday's thin print. If it should, that is option (b).

### F2 (minor, but also unstated): L49, US closures and early-close days are left out of D_d
- **What the card says:** "`D_d` ... over the previous 20 trading days (Mon–Fri)".
- **What the code does:** L49 drops every day in `hol` from the D_d sample, early-close days included. Only the module docstring (L7) says early-close days are left out of D_d.
- Treating US closures as non-trading days is a fair reading of "trading days". Treating early-close days (Jul 3, Dec 24, the day after Thanksgiving) as non-trading days is not.
- The practical effect is near zero: on those days the 16:00 NY bar is usually missing anyway, so `ix is None` drops them.
- **Smallest fix:** add one line to the card ("US closures and early-close days are not counted in D_d") in the same commit as F1(b), or skip only `_us_closed` days at L49 for D_d.

### F3 (documentation): L4, the docstring contradicts L54
- The docstring says the trade is skipped if the previous Friday "was a US closure", but `hol` also holds early-close days.
- **Fix:** make the docstring match whichever F1 option is chosen.

## Per area
1. **Bar timing: clean.**
   - The clock comes from `close_ms` through `engine.timeutil.local_ms` (zoneinfo offsets only).
   - The decision at the E bar uses `c[ie]`, the previous Friday's `c[ip]`, `rw_hist` (earlier Fridays only; today's |r_w| is appended at L64, after the decision) and `dd_hist` (earlier days only; today's hold-window move is appended at L66, after the decision).
   - There is no h/l use, no shift(-k), no centred window and no full-array `[-1]`.
   - The synthetic perturbation and truncation tests found 0 mismatches.
2. **Full-period statistics: clean.** D_w is the trailing mean of 26 past valid |r_w|, and D_d is the trailing mean of 20 past days. Both are built in a forward loop.
3. **Higher timeframes: clean.** There is no resampling. The weekly return uses m15 closes at E on two Fridays, both closed by decision time.
4. **Calendar and news: clean.**
   - The news calendar is never read.
   - The holiday set is computed from published exchange rules (Easter algorithm, nth-weekday rules, observance rules, 2018-12-05 mourning day, Juneteenth from 2022). It only blocks trades, which the card requires.
   - The dates match the NYSE calendars for 2014-2024.
5. **Data range: clean.**
   - The module reads only the passed bars and ctx. There is no file, network or path access.
   - The only hard-coded date is 2018-12-05. `datetime` and `zoneinfo` are used for clock and date arithmetic only.
   - Decisions are gated on `oms[ie] >= ctx["first_ms"]`.
6. **Card match: FAIL (F1, F2).** Everything else matches the card:
   - symbols XTIUSD and XBRUSD (enforced);
   - New York clock; Fridays only; market order against r_w; one intent per symbol per Friday;
   - the trade condition `|r_w| >= k * D_w`; stop `s * D_d * price`; no target;
   - the time exit at 16:00 NY through `hold_ms = (16:00 - E)`, giving 6.5 / 5.0 / 3.5 h for the three grid values;
   - defaults E = 660, k = 1.0, s = 1.5; the fixed 26 / 20 / 16:00 values are on the card;
   - the day-after-Thanksgiving Friday is excluded, as the card says.
   
   The `Dw > 0` and `Dd > 0` guards are safety checks, not parameters.
7. **Prop rules: clean.**
   - Every intent has `sl_dist > 0`.
   - There is at most one intent per symbol per Friday: no grid, no martingale, no stacking.
   - Entries fall at 15:30-18:30 Amsterdam (14:30-17:30 in the DST-gap weeks) and exits at 22:00 (21:00) Amsterdam. That is outside the 22:45 class A flat and the 2-h pre-close block, so the module does not rely on the engine to drop signals.

## Advisory notes (not failures)
- **Timeframe not enforced:** the card fixes m15, but the module never checks `ctx["timeframe"]`. On another timeframe it would silently compute something else, or, on h1 with E = 09:30 or 12:30, never trade. Optional fix: `if ctx["timeframe"] != "m15": raise ValueError(...)`. Until then, check `"timeframe": "m15"` on every IDEA-1005 job.
- **L62 / L63, stop reference and exit time:**
  - `sl_dist` uses `c[ie]`, the bid close, where the card says "entry price". The difference is a fraction of a spread.
  - `hold_ms` runs from the fill tick, so the exit lands at 16:00 NY plus the fill delay, normally seconds.
  - Both are causal. No change needed.
