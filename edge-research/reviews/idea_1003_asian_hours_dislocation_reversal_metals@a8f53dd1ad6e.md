VERDICT: PASS

# Look-ahead review: IDEA-1003 (Asian-hours dislocation reversal, metals)

- Module: `strategies/idea_1003_asian_hours_dislocation_reversal_metals.py` (last commit a8f53dd)
- Card: `ideas/cards/IDEA-1003-asian-hours-dislocation-reversal-metals.md` (v1)
- Interface: `engine/STRATEGY-API.md`
- Repo HEAD reviewed: 73bd17c (6de3acc is an ancestor); module and card have no uncommitted changes.
- Method: code read only. No runs, no results looked at.

## Verdict
PASS. I found no future-data leaks, no full-period statistics, no repainting, no calendar use and no data reads. Every rule and parameter on the card is in the code, and the code adds no rules of its own. Two advisory notes follow. Neither blocks results.

## Per area
1. **Bar timing:** clean. At bar i the code uses only `c[i]`, `c[i-W]`, `c[j-4]` (j <= i) and `close_ms[i]`. It never uses h or l, `shift(-k)`, centred windows or `.iloc[-1]`. The decision on L61-70 runs before the bar's own 4-bar move is added to today's sample (L72-74). That sample only joins the D history when the next window day starts (L55-58), so D at day d uses days < d only. The intent goes live at the first tick at or after bar i's close (engine).
2. **Full-period statistics:** clean. D is a trailing mean over the last 20 qualifying past days (`sums[-20:]/cnts[-20:]`, L62), built causally in a forward loop. Nothing is normalised over the whole sample.
3. **Higher timeframes:** clean. No resampling. The clock comes from `close_ms` (UTC) plus `engine.timeutil.local_ms(..., "Europe/London")` for the 08:00 London exit. That is pure zoneinfo offset arithmetic and reads no data.
4. **Calendar and news:** clean. The news calendar is never read. News modes are left to the engine.
5. **Data range:** clean. Only the passed `bars` and `ctx` are used. There is no file, network or path access, and no hard-coded dates. Only `oms[i] >= ctx["first_ms"]` gates decisions; bars before the period are used for D warm-up only, as the API allows.
6. **Card match:** clean.
   - Symbols XAUUSD and XAGUSD are enforced (L31-32).
   - The window covers bars closing 00:30-06:00 UTC, inclusive (L17, L44). `(uday+3)%7 < 5` is Monday-Friday, because epoch day 0 is a Thursday.
   - `r` over W bars, with all W+1 bars contiguous (L46-47, L61, L63).
   - D is the mean over every window bar j that has 4 contiguous bars behind it, over the previous 20 trading days. A "day" is a day with at least one such bar, as the docstring states.
   - Entry rule `|r| >= k*D`, a market order against `r`, first qualifying bar only, at most one per day (L50, L59, L65-70).
   - Stop `s*D*price`; target distance `|c[i]-c[i-W]|`; time exit at 08:00 London through `hold_ms`.
   - Defaults W=2, k=2.0, s=1.5 match the card. The fixed constants (20 days, 4 bars, window, 08:00 London) are all listed on the card as fixed values.
   - The `D > 0` and `hold > 0` guards are safety checks, not parameters. `hold > 0` always holds, because the latest bar (06:00 UTC) is 06:00 or 07:00 London.
   - Nothing on the card is missing from the code.
7. **Prop rules:** clean.
   - Every intent sets `sl_dist > 0`. D > 0 is guarded, so `s*D*c` > 0.
   - One intent per symbol per day: no grid, no martingale, no stacking.
   - The earliest entry (00:30 UTC = 01:30/02:30 Amsterdam) falls after the 22:45-00:15 Amsterdam block. The exit (07:00/08:00 UTC) comes well before the class A 22:45 flat time. The module emits no signals inside the blocked windows, so the dropped-signal count is not inflated.

## Advisory notes (not failures)
- **L40 (timeframe not enforced):** the card fixes m15, but the module never checks it. It infers `tf` from the first bar, so a job submitted with a different timeframe would run a different strategy without any error. Smallest fix, at the next card or module revision: `if ctx["timeframe"] != "m15": raise ValueError(...)`. As it stands, only the job file keeps the timeframe right, so check `"timeframe": "m15"` on every IDEA-1003 job.
- **L64-69 (stop/target reference and exit time):** `sl_dist` uses `c[i]` (bid close) where the card says "entry price". The target is placed as a distance from the fill, not at the level close(i-W). `hold_ms` runs from the fill tick, so the time exit lands at 08:00 London plus the fill delay. All three are causal and match the card's wording, which defines the target as a distance. The differences are a fraction of a spread, or a few seconds after a quiet fill. No change needed.
- **L61/L70:** `traded` is set when the intent is emitted, even if the engine later drops it (for example a news block). No retry that day is consistent with the card's "the first bar that qualifies".
