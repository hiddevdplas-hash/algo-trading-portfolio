VERDICT: PASS

# Look-ahead review: IDEA-3003 US IB failed-auction fade

- Module: `strategies/idea_3003_us_ib_failed_auction_fade.py` (last changed in d686d3a, unchanged at HEAD 73bd17c; 6de3acc is an ancestor)
- Card: `ideas/cards/IDEA-3003-us-ib-failed-auction-fade.md` (v1, unchanged since d686d3a)
- Interface: `engine/STRATEGY-API.md`
- Reviewed the code only. No backtests run and no results read.

## Areas
1. **Bar timing:** clean. The IB high and low come only from bars that open in [09:30, 09:30+ib). Line 70 also requires the last IB bar to close at the IB end. The test bar `i` opens at or after the IB end and before 14:00 NY. The decision uses only `h[i]`, `l[i]` and `c[i]`, which are all known at bar i's close. The intent goes live from the next tick. There is no shift, no negative indexing, no centred window and no `.iloc[-1]`. The search for the first break (line 77) only picks the earliest breaking bar. Later bars never change a signal that has already been placed.
2. **Full-period statistics:** clean. There is no normalisation, percentile or rank. The only full-array operations are the per-day IB max and min over that day's IB bars, and the time-zone conversion.
3. **Higher timeframes:** clean. Only the job's m15 bars are used. There is no resampling and no lower-timeframe data. `local_ms` (engine/timeutil.py) is clock conversion only: zoneinfo offsets, with no data read.
4. **Calendar and news:** clean. The module never reads the calendar. The engine applies news modes.
5. **Data range:** clean. The module does no file, network or path access. It reads only `bars`, `params` and `ctx`. Decisions are skipped when `open_ms < first_ms` (line 81).
6. **Card match:** clean.
   - Defaults match the card: ib=60, e=0.1, f=0.5 (lines 25-27). The card's grid values {30,60,90} / {0,0.1,0.25} / {0.25,0.5,1.0} all work with the code. Every ib value gives an IB end on a 15-minute boundary.
   - Fixed constants are all on the card: test window until 14:00 NY (`_LAST_TEST_MIN`), stop buffer 0.1 x IBW (`_BUF`), exit at the 16:00 NY close (`_CLOSE_MIN`), first break only.
   - The day counts only if a bar opens at 09:30 NY (line 63).
   - Failed above: high >= IBH + e x IBW, close < IBH, low >= IBL (lines 83-85). Failed below is the mirror (line 91).
   - Stop distance = high + 0.1 x IBW - close for a short, mirrored for a long (lines 89/95). This matches the card's "distance from the close".
   - Target level is IBH - f x IBW (IBL + f x IBW for a long). The trade is skipped unless the target is beyond the close (lines 86-87 / 92-93).
   - The exit flag sits on the bar whose close is 16:00 NY (lines 48-51).
   - Nothing on the card is missing from the code, and the code has no rule the card lacks.
7. **Prop rules:** clean. Every intent has `sl_dist > 0` (IBW > 0 is enforced at line 75, so the stop distance is at least 0.1 x IBW) and `tp_dist > 0`. There is at most one intent per symbol per day. There is no grid or martingale. The module does not code the class flat, entry blocks or news blocks. Entries are only allowed until 14:00 NY (20:00 Amsterdam), well before the class-A flat at 22:45 Amsterdam, so nothing depends on the engine dropping it at the flat.

## Notes (not leaks, no fix required for a PASS)
- **L65 / L70 (IB completeness):** only the last IB bar's close time is checked. If a bar inside the IB is missing (a data gap), the IB is built from fewer bars and comes out narrower. This is a data-quality edge case, not a future leak. Optional fix: skip the day unless `ib_bars.size == ib // 15`.
- **L89-L90 / L95-L96 (distances):** the stop and target are distances measured at the bar close. The engine applies them from the actual fill (kernel.py lines 7-8). So the real stop and target levels move by the close-to-fill gap, plus the spread on the ask side for longs. This is the API's design and the card's wording ("distance from the close"), so there is no mismatch. The target is not placed exactly at IBH - f x IBW.
- **No timeframe guard:** the module does not check that `ctx["timeframe"] == "m15"`. The card fixes m15, so the job must declare `"timeframe": "m15"`.
- **L50-L51:** exit flags are also set on warm-up bars before `first_ms`. They have no effect because no position is open there.
- **Behaviour:** on US half-days or holidays when the CFD still prints a 09:30 bar, the day counts. The card's rule ("a bar opens at 09:30") allows this, so it is behaviour rather than a finding.
