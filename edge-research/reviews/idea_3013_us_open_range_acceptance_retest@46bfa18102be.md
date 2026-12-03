VERDICT: PASS

# Look-ahead review: IDEA-3013 US opening-range acceptance retest

- Module: `<repo>/strategies/idea_3013_us_open_range_acceptance_retest.py`. Last changed in 46bfa18, with no diff from 46bfa18 to the working tree.
- Card: `<repo>/ideas/cards/IDEA-3013-us-open-range-acceptance-retest.md` (v1, unchanged since 46bfa18).
- Interface: `<repo>/engine/STRATEGY-API.md`
- I reviewed the code only. I ran no backtests and read no results or data.

## Areas
1. **Bar timing: clean.**
   - ORH and ORL come only from bars that open in [09:30, 09:30+R) (L69). L71 also requires the last range bar to close exactly at 09:30+R.
   - Every bar the state machine sees (L70) opens at or after the range end, so the range is fully closed before any decision uses it.
   - Each decision on bar j uses only o/h/l/c[j] and the state carried from earlier bars. All of these are known at bar j's close, and the intent goes live from the next tick.
   - There is no shift, no negative indexing, no centred window and no `.iloc[-1]`. Later bars never change an earlier signal, so the truncation check is satisfied.
   - The bar that arms a side cannot also enter on it, because of the `if/elif` on L81-87 and L94-100. This matches the card's "that bar never enters".
2. **Full-period statistics: clean.** There is no normalisation, percentile or rank. The only full-array work is the per-day max and min over that day's range bars and the clock conversion.
3. **Higher timeframes: clean.** The module uses only the job's bars, with no resampling. `local_ms` is time-zone conversion only (already cleared in the IDEA-3003 review).
4. **Calendar and news: clean.** The module never reads the calendar.
5. **Data range: clean.**
   - The module does no file, path or network access. It imports only numpy and `engine.timeutil`.
   - It reads only `bars`, `params` and `ctx`. Entries are suppressed when `open_ms < first_ms` (L89, L102).
   - **`bars["vol"]` is not used anywhere.** The module reads only o, h, l, c, open_ms and close_ms, so the tick-volume park (DESIGN §5) is respected.
6. **Card match: clean.**
   - **Defaults:** the module's R=30, tol=0.10 and T=2.0 (L28-30) equal the card's defaults (also restated in the docstring, L12).
   - **Grid:** all 27 points of the grid R {15,30,60} × tol {0.05,0.10,0.20} × T {1.5,2.0,3.0} work with the code. Every R ends the range on a 15-minute bar boundary, so the L71 check can pass. R=15 gives a one-bar range, as the card says.
   - **Fixed constants:** each one in the code is on the card.
     - Stop buffer 0.25 × W (`_B`).
     - Signal cut-off on bars opening before 12:00 NY (`_LAST_SIG_MIN`; arming and cancelling are also limited to that window).
     - Exit at the close of the bar ending 16:00 NY (`_CLOSE_MIN`, L52-55).
     - A 1-tick offset from `ctx["tick"]`.
   - **Day filter:** a day counts only if a bar opens at 09:30 NY and the range is complete (L67, L71). Days with W <= 0 are skipped (L76).
   - **Rules:**
     - A side is armed by the first bar that closes beyond the edge.
     - After arming, a close back at or inside the edge cancels that side (L85, L98).
     - Entry is on the first bar that touches within tol × W, closes beyond the edge and closes in the breakout direction (L87, L100). "Close > ORH" is implied because the cancel branch runs first.
     - Each side gets at most one signal a day.
     - The stop is min(low, ORH − 0.25W) − tick, as a distance from the close (L90-92). The short side mirrors it (L103-105).
     - The target is T × the stop distance.
   - Nothing on the card is missing from the code, and the code has no rule that is not on the card.
7. **Prop rules: clean.**
   - Every intent has `sl_dist > 0`. For a long, c > ORH > ORH − 0.25W ≥ the stop level; the short side mirrors this. Every intent also has `tp_dist > 0`.
   - There is no grid, martingale or pyramiding.
   - Class flat, entry blocks and news are not coded into the module.
   - Entries stop at 12:00 NY, long before the class-A flat at 22:45 Amsterdam, so no entry relies on the engine dropping it at the flat.

## Notes (not leaks, no fix required for a PASS)
- **L80-106 (long and short on the same day):** a long and a short can both fire on the same day. If the first trade is still open when the opposite signal comes, the engine drops the second and counts it. The card says this explicitly ("one position at a time: the engine"), so it is declared, but it will add to the dropped-signal count.
  - Both sides cannot fire on the same bar: one needs c > ORH and the other c < ORL. The `side[j] == 0` guard on L102 is therefore only defensive.
  - Optional fix, if the dropped count matters: stop processing a day once one side has entered. That would be a card change and needs a new card version before any run.
- **L69/L71 (range completeness):** only the last range bar's close time is checked. If a bar inside the range is missing (a data gap), the range is built from fewer bars and comes out narrower. This is a data-quality edge case, not a leak. Optional fix: also require `orb.size == R // 15`.
- **L90-93 / L103-106 (distances):** the stop and target are distances measured from the signal bar's close. The engine applies them from the actual fill, so the real stop level moves by the close-to-fill gap and, for longs, by the spread. This matches the API and the card's wording ("as a distance from the close").
- **L31 (tick fallback):** if `ctx["tick"]` were missing, the 1-tick offset would silently become 0. The engine supplies the tick, so this has no effect in practice.
- **No timeframe guard:** the card fixes m15, so the job must declare `"timeframe": "m15"`. On another timeframe the 15-minute-boundary logic would behave differently.
- **L54-55:** exit flags are also set on warm-up bars before `first_ms`. They have no effect because no position is open there.
- **Behaviour:** on US half-days, any day when the CFD prints a 09:30 bar counts. The 16:00 exit flag then never fires and the class-A flat closes the trade. The card's rule allows this, so it is behaviour rather than a finding.