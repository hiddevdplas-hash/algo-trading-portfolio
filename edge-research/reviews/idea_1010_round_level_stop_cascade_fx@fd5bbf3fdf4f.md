VERDICT: PASS

# Look-ahead re-review: IDEA-1010 round-level stop cascade (FX)

- Module: `<repo>/strategies/idea_1010_round_level_stop_cascade_fx.py`. Last changed in fd5bbf3 (blob 4c68717) and unchanged at HEAD 90d6df6.
- Card: `<repo>/ideas/cards/IDEA-1010-round-level-stop-cascade-fx.md` (v2). After fd5bbf3 the card changed only in its header fields (seen-family / data-mined / source-overlap "why" rows, grid size 27). No rule, parameter or grid changed.
- Prior review: `<repo>/reviews/idea_1010_round_level_stop_cascade_fx@2857d92d4c2d.md` (FAIL, Finding 1).
- Interface: `<repo>/engine/STRATEGY-API.md`.
- I reviewed the code only: no backtests, no results, no data reads. I checked the float behaviour with plain arithmetic in the venv, with no data loaded.

## Prior finding: fixed
Lines 81-86 now round U and D to `ctx["digits"]`, both before and after the ± step. `ctx["digits"]` comes from `runner.py:317`. Over k = 1..1999, I compared `round(step*k, digits)` with the loader's `int / 10**digits`. There were 0 mismatches at 5 digits and 0 at 3 digits. So a bar high or low that sits exactly on a level now compares equal, and the level counts as touched, as the card says.

A close exactly on a level now always moves U one step up and D one step down, so U > close > D with U - D = 2 steps (checked for all k). The runner's digits are the symbol's cTrader digits, which may differ from the store's digits. That does not matter: both divisions are correctly rounded from the same decimal, so they give the same float.

Line 48 adds the m15 guard. Both items of the REVIEW-FIXES entry are done.

## Areas
1. **Bar timing:** clean.
   - Every input at bar i is known at bar i's close: c[i], ATR[i], and the London day's running high and low including bar i.
   - The stop order goes live from the next tick, and the kernel never fills on the live tick.
   - There is no shift, no negative indexing and no `.iloc[-1]`.
2. **Full-period statistics:** clean. The Wilder ATR(14) is causal, and the day high and low are running values that reset on the first bar of a new London open-day.
3. **Higher timeframes:** clean. The module uses only the job's m15 bars. `local_ms` only converts the clock. The weekday formula `(cday+3)%7 >= 5` skips Saturday and Sunday. Bars that cross London midnight are skipped.
4. **Calendar and news:** clean. The module never reads the calendar, and news modes are left to the engine.
5. **Data range:** clean. The module has no file, path or network access and no hard-coded dates. Decisions are gated on `oms >= ctx["first_ms"]`.
6. **Card match:** clean, apart from Note A.
   - `DEFAULTS = {"b": 2, "s": 1.5, "tp": 1.5}` matches the card's defaults.
   - The grids (b 1/2/3, s 1.0/1.5/2.0, tp 1.0/1.5/2.0) all run, and the grid is not coded in the module.
   - The fixed constants are all on the card: `STEP_PIPS` = 50, `NEAR` = 1 × ATR, the 08:00–16:00 London close window (inclusive), the 2-h `HOLD`, ATR n = 14, and the reset at 00:00 London.
   - The symbols and pip sizes match.
   - The rest matches: nearer level wins, buy at U + b, sell at D − b, engine-default expiry, stop s·A, target tp·s·A.
   - Nothing on the card is missing from the code.
7. **Prop rules:** clean.
   - Every intent has `sl_dist = s*A > 0`.
   - There is one intent per bar and one side, with no grid or martingale.
   - The latest live time is 16:15 London plus a 2-h hold, so entries and holds stay clear of the 22:45–00:15 Amsterdam block, the Friday pre-close block and the class-A flat. No entry relies on the engine dropping it.
- **bars["vol"]:** not used anywhere in the module.

## Notes (no fix required for a PASS)
- **A. Line 91, tie test (EURUSD and GBPUSD only):**
  - **Problem:** when the close is exactly halfway between two levels (for example 1.13250), `du == dd` is false in float for about half the midpoints in range (EURUSD 22 of 46, GBPUSD 66 of 138; USDJPY 0). In those cases the module takes a side chosen by float noise, where the card says "ties: none".
  - **Why it rarely matters:** it can only happen when an m15 ATR is at least 25 pips, the close is exactly on the half-way point, and both levels are untouched since 00:00 London. I expect close to zero events in 2014–2024.
  - **Optional one-line fix:** compare in points, `if round(du * 10**dg) == round(dd * 10**dg): continue`.
- **B. Lines 96/99, entry price not rounded:**
  - **What happens:** `up + b*pip` and `dn - b*pip` can be one ulp off the grid. The kernel triggers on an exact equality (`ask >= price`) against asks stored on the grid (`(bid+spread)/10**digits`). So an off-grid price only matters if it sits *above* the grid for a buy, or *below* it for a sell.
  - **Correction to the prior review:** that review called this harmless "because the engine fills at the first tick that crosses it". That reason is wrong: an ask exactly at U + b would not fill if the price were an ulp too high.
  - **Why it does not matter here:** I checked every level in the pairs' ranges (EURUSD 1.03–1.26, GBPUSD 1.03–1.72, USDJPY at 3 digits) with b = 1, 2, 3. The adverse direction occurs 0 times (it starts only above about 1.75). The off-grid cases that do occur (for example 1.1301999999999999) behave exactly like the grid value.
  - **Optional hardening:** `round(up + b * pip, dg)` / `round(dn - b * pip, dg)`.
- **C. Bid-based touch:** "touched" is judged on bid highs and lows, while the buy stop fills on ask. This is consistent with the card and was noted in the prior review.

## Consequence
The module passes at blob 4c68717 (commit fd5bbf3). Results from the v1 module (2857d92) stay void. Only runs on the fixed version count.