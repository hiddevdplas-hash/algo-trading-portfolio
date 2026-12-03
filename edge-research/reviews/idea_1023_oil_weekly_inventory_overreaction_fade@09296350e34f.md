VERDICT: PASS

# Look-ahead review: IDEA-1023 oil weekly-inventory overreaction fade

- Module: `<repo>/strategies/idea_1023_oil_weekly_inventory_overreaction_fade.py`. It was last changed in 0929635 and is the same at HEAD 90d6df6: `git diff 09296350e34f HEAD` is empty and the working tree is clean.
- Card: `<repo>/ideas/cards/IDEA-1023-oil-weekly-inventory-overreaction-fade.md` (v1). It has not changed since 0929635.
- Interface: `engine/STRATEGY-API.md`.
- I reviewed the code only. I ran no backtests, read no results and read no data.

## Areas
1. **Bar timing:** clean.
   - The loop runs forward once, from bar 0 to bar n-1, and only reads `c[i]` of the current bar.
   - `ref` holds the close of the bar ending 10:15 New York for that date.
   - `r` is formed at the close of the bar ending 14:30 New York on the same date (lines 65-69).
   - Thursday's entry fires at the close of the bar ending 03:00 New York. It only uses the frozen Wednesday `(M, A)`, which was complete at 14:30 Wednesday (line 75).
   - There is no shift, no negative index into future bars, no centred window and no `.iloc[-1]`.
   - `rhist[-LOOKBACK:]` slices a list that holds past days only.
   - The intent goes live from the next tick.
2. **Full-period statistics:** clean.
   - `A` is a trailing mean of |r| over the previous 20 weekdays that have an r (line 71).
   - Wednesday's own |r| is appended only after `A` is frozen (line 73), so the current day is excluded, as the card requires.
   - There is no normalisation over the whole sample.
3. **Higher timeframes:** clean. The module uses only the job's m15 bars, with a timeframe guard at lines 41-42, and does no resampling. `engine/timeutil.local_ms` only converts clocks: it computes zoneinfo offsets and reads no data. Minute and weekday are taken from `close_ms` in New York time. This matches the card's "bar ending HH:MM".
4. **Calendar and news:** clean.
   - The module reads no news calendar and no list of inventory-release dates.
   - It derives no holiday shift from the data.
   - The trigger is a fixed rule: a Wednesday, the 10:15 and 14:30 clocks, then the next calendar day's 03:00. When a Wednesday has a holiday, it is simply a no-report Wednesday, as the card states.
5. **Data range:** clean. The module has no file, network or path access and imports only numpy and `engine.timeutil`. No decision is taken when `open_ms < first_ms` (line 78). `bars["vol"]` is never used: the only arrays read are `c`, `open_ms` and `close_ms`.
6. **Card match:** clean.
   - DEFAULTS `{"k": 1.5, "X": 660}` match the card. The keys are `k` and `X`. X is encoded as minutes after midnight New York, which the card states, with grid 480, 660 and 870.
   - The k grid (1.25, 1.5, 2.0) works with the code. Every X grid value passes the guard 180 < X < 1440 (line 43).
   - The grid has 3 × 3 = 9 points, matching `| grid size | 9 |`.
   - Every fixed constant in the module is on the card:
     - 10:15 reference (`REF_END`)
     - 14:30 settle (`SETTLE_END`)
     - Thursday 03:00 entry (`ENTRY_END`)
     - stop 0.5 × |M| (`STOP_M`)
     - 20-weekday scale (`LOOKBACK`)
     - no target
     - no calendar
   - The rules match:
     - A Wednesday with either bar missing gives no M.
     - A is built from all weekdays, Wednesdays included.
     - There is no trade until 20 such days exist (A is NaN).
     - The entry is only on the Thursday directly after the Wednesday (`wed[0] == d - 1`).
     - The order goes against M, at market, with `sl_dist = 0.5·|M|` from the fill.
     - The time exit comes from `hold_ms = (X − 180) min`.
     - There is one trade per symbol per week.
     - The symbols are XTIUSD and XBRUSD, which are the store's names.
   - Nothing on the card is missing from the code.
7. **Prop rules:** clean.
   - Every intent has `sl_dist > 0`: |M| > 0 is enforced and |M| ≥ k·A > 0.
   - There is at most one intent per symbol per week. There is no grid or martingale.
   - The module does not code the class flat, the entry blocks or the news blocks.
   - The entry is at 03:00 New York (09:00 Amsterdam), outside the 22:45–00:15 Amsterdam entry block.
   - The latest exit, 14:30 New York (20:30 Amsterdam), is before the class-A flat.

## Notes (not leaks, no fix required for a PASS)
- **L56 / L84 (time exit):** `hold_ms` is counted from the fill. The exit therefore lands at X New York plus the delay between the 03:00 bar close and the fill, normally seconds. This is the API's design. There is no DST issue, because clocks never change on a Thursday.
- **L75 (missing 03:00 bar):** if Thursday's bar ending 03:00 is missing, there is no trade that week. The card's "at the close of the bar ending 03:00" implies this, so it is behaviour, not a finding.
- **L71 (A on warm-up history):** `rhist` also collects days from before `first_ms`. That is causal warm-up and is allowed.
- **News overlap (information):** the 08:30 New York Thursday data and the 10:30 natural-gas report fall inside the 11:00 and 14:30 holds, as the card declares. The engine's news modes handle them. No entry is placed inside a known blocked window to rely on the engine dropping it.