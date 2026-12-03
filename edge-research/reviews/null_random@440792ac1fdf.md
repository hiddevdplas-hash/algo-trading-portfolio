PASS

# Look-ahead review (re-review): strategies/null_random.py

- Reviewed: `strategies/null_random.py` at commit 440792a (sha256 20af08099885…), 2026-11-12. Code only: no backtest run, no results read.
- Card: DESIGN.md §8 + A3 item 6, and `engine/nullcheck.py` (docstring, `AXES`, `grid_points`).
- Also read at 440792a: `engine/STRATEGY-API.md`, `engine/runner.py` (`work()`, `validate()`, `local_imports`), `engine/reviews.py`, `engine/kernel.py`, `engine/context.py`.
- Change since the first review (f5fd16d): one line. `entry_variant` joined the seed list (l.34) and the docstring (l.12).

**Verdict: PASS.** No price from after bar i reaches the decision at bar i. The new axis only changes which seeded stream is drawn.

## Per area
1. **Bar timing: clean.** `_atr` (l.19-28) is a forward Wilder loop; `sl_dist[i]` and `tp_dist[i]` use `atr[i]` only; market intent at bar i's close.
2. **Full-period statistics: clean on prices.** N1 and N2 below are unchanged.
3. **Higher timeframes: clean.** None.
4. **Calendar and news: clean.** None.
5. **Data range: clean.** No file, network or data access. Randomness is seeded from `params` (seed, entry_variant) and the symbol only.
6. **Card match: clean, two notes (N3, N5).**
7. **Prop rules: clean, one note (N4).** Every intent has a stop; one market order per bar.

## Notes (not blocking)
- **N1, l.38-40 (unchanged):** the entry probability uses the period's bar count. No price information.
- **N2, l.35-36 (unchanged):** the draw also depends on the length and start of the bar array. Fixed today (one `PERIOD`, one store). Fix if that changes: two spawned generators.
- **N3, l.48 (unchanged):** with both a target and a hold, `exit_mult` scales only the target, as documented.
- **N4 (unchanged):** entries in blocked windows are left to the engine to drop; realised frequency is below `freq`.
- **N5 (new), l.1-3, l.12, l.34: `entry_variant`.**
  - The module docstring still says "every grid point and filter variation trades the same random entry moments". With an `entry_variant` axis that holds only within one variant. Fix: one sentence.
  - "0 = the base draw" does not match use: `nullcheck.axis_values` gives 0, 1, 2 and the grid centre (the screened default) is variant 1. Harmless; fix the wording.
  - The nullcheck docstring (phase 3, "3 x 3 (stop x exit multipliers)") does not mention the third axis; `AXES` l.39 does. Fix: one line.
  - Calibration point for the sceptic, not look-ahead: neighbouring variants are **independent** draws, while a real idea's neighbouring entry parameters give correlated trades. On that axis random strategies will fail the neighbour test (§6.7) and smooth less in the walk-forward score (A3.2) more often than a lucky real idea would, so the measured share of random strategies getting through can be too low. Report the grid-correlation factor with and without that axis.

## Runner at 440792a (engine owner's code)
- **E2: fixed.** `work()` l.314-316 zeroes `side` on bars with `open_ms < first_ms`, after the strategy, the filters and the noise shift, before any mode runs. A stale intent can no longer go live on the first tick.
- **E1: unchanged, open as a design decision.** The "earlier" half of the ±1 bar shift (`shift_signals`) still executes a signal one bar before its inputs exist. Until decided, the G2 noise result of every idea, and the null calibration's noise stress, carries that bias.
- **F1 (pinned imports): works for the referee case; see the referee report for its gaps.** This module imports only `zlib` and `numpy`, so its `strategy_deps` is empty and the review key is its own commit.
- Clean otherwise: bars are still cut at the period end before the strategy; `tradelog.build` now gets `decision_ms = close_ms[bar]` (the decision bar's close, no future).
