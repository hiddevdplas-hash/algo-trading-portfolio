VERDICT: PASS

# Look-ahead review: IDEA-1022 PBoC fixing repricing of AUD and NZD

- Module: `<repo>/strategies/idea_1022_pboc_fix_repricing_aud_nzd.py`. Last changed in 9a32f49 and unchanged at HEAD.
- Card: `<repo>/ideas/cards/IDEA-1022-pboc-fix-repricing-aud-nzd.md` (v1). It changed once after 9a32f49, in 0929635, which only added the A11.3 `source overlap` rows. No rule, parameter or grid changed.
- Interface: `<repo>/engine/STRATEGY-API.md`
- I reviewed the code only. I ran no backtests, read no results and read no data.

## Areas
1. **Bar timing: clean.**
   - The decision is made on the bar that opens at 09:15 Beijing and closes at 09:30 Beijing (line 76).
   - `d = c[i] - o[i]` uses only that bar (lines 74, 77), so it is known at bar i's close. The intent goes live from the next tick.
   - `D` and `W` come from `dhist` / `whist`. A day is added to these lists only when the first bar of a later Beijing day arrives (lines 65-70). So today's `d` and today's 09:30-11:30 range never feed today's trade.
   - There is no shift, no negative indexing into future bars, no centred window and no forward fill. `[-LOOKBACK:]` slices only the list of completed days.
2. **Full-period statistics: clean.** `D` and `W` are trailing 20-day means. There is no other normalisation, percentile or rank.
3. **Higher timeframes: clean.** Only the job's m15 bars are used, with no resampling. `local_ms` (engine/timeutil.py) only converts clocks using zoneinfo offsets. Asia/Shanghai has no daylight saving in the sample.
4. **Calendar and news: clean.** The module never reads the calendar. The card leaves news handling to the engine's four modes.
5. **Data range: clean.**
   - There is no file, network or path access. The module reads only `bars`, `params` and `ctx`.
   - Decisions before `first_ms` are skipped (line 79). Bars before `first_ms` are used for warm-up only.
   - `bars["vol"]` is not used anywhere.
6. **Card match: clean.**
   - DEFAULTS `{"k": 1.5, "X": 690}` match the card. `X` is minutes after midnight Beijing, so 690 = 11:30. The card's grid values for `X` (690, 810, 930) are exactly what the module expects. `k` takes 1.0, 1.5 or 2.0. Grid size is 3 × 3 = 9, as on the card.
   - Each fixed constant is on the card:
     - fix bar 09:15 to 09:30 (`FIX_OPEN`, `DECIDE`);
     - `W` window 09:30 to 11:30 for every `X` (`W_END`);
     - stop 0.75 × `W` (`STOP_W`);
     - 20-day lookback (`LOOKBACK`), with no trade until 20 days exist.
   - Symbols are AUDUSD and NZDUSD (guarded at line 39).
   - Days are Monday to Friday Beijing dates that have a 09:15 bar (line 72). There is no holiday table, as the card says.
   - Entry rule: a market order if |d| ≥ k·D, in the direction of d. There is no target, and the time exit is at X through `hold_ms = (X − 570)` minutes from the fill.
   - Nothing on the card is missing from the module, and the module has no extra rule.
7. **Prop rules: clean.**
   - Every intent has `sl_dist = 0.75·W > 0` (W > 0 is checked at line 83).
   - There is at most one intent per symbol per day, and no grid or martingale.
   - Class flats, entry blocks and news blocks are not coded in the module.
   - Entries come at 02:30 or 03:30 Amsterdam, outside the nightly block (22:45 to 00:15) and away from the pre-close blocks.

## Notes (not leaks, no fix needed for a PASS)
- **News-window entries (item 7, reported as asked):**
  - In the Australian winter (AEST, UTC+10), Australian releases at 11:30 Sydney land at 01:30 UTC = 09:30 Beijing. That is exactly the decision bar's close and the entry tick.
  - So in the news modes that block AUD/NZD events (T−6 to T+6), some entries are generated inside a block and dropped by the engine. This inflates the dropped-signal count for those modes.
  - In the Australian summer the release is at 08:30 Beijing, before the fix bar, and nothing is dropped.
  - The card states this ("the four news modes split those days out"), so it is known behaviour, not a module defect.
  - Read the dropped count in the blocking modes with this in mind. Any change, such as skipping those days in the module, would have to go on the card first. It is not required.
- **L66-L69 (D and W histories can fall out of step):** `d` is added to `dhist` even when the day's 09:30-11:30 window has no bars (a data gap), but `W` is then not added to `whist`. After such a day, the last 20 entries of `dhist` and `whist` cover slightly different sets of days.
  - This is not a leak. The card's "previous 20 days with a window" is met for `W` and almost met for `D`.
  - Optional fix: append to both lists only when the window is finite, or append `d` only together with `W`.
- **L90-L92 (partial window):** if some bars inside 09:30-11:30 are missing, that day's `W` is built from fewer bars and comes out narrower. This is a data-quality edge case only.
- **Wording of `W` (card and docstring):** "mean range (high − low) of the m15 bars from 09:30 to 11:30" could be read as the mean of the single m15 bars' ranges.
  - The code takes the high minus the low of the whole two-hour window per day, then averages that over 20 days.
  - The card's own figures support the code's reading: "three-quarters of a normal morning range", and W ≈ 15–25 pips on AUDUSD, which is a two-hour range rather than one m15 bar. So code and card agree.
  - The wording could be made explicit if the card ever gets an addendum. That must not be done after results exist.
- **`hold_ms` counts from the fill, not from the 09:30 clock.** The exit lands at X Beijing plus however late the fill came, normally a few seconds. This follows the API's design.
- **No timeframe check:** the job must say `"timeframe": "m15"`. On another timeframe, no bar opens at 09:15 (or closes at 09:30), so the module returns no intents. The runner's ZERO INTENTS check would then refuse the job.
- **L83 `dv == 0`:** this test can never matter, because |dv| ≥ k·D > 0 already. It is harmless.