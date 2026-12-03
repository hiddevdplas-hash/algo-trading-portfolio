PASS

Reviewed `strategies/idea_2013_mac5_multiday_reversal_nonus_indices.py` at c03d684 (identical at HEAD 2eab7c0) against `ideas/cards/IDEA-2013-mac5-multiday-reversal-nonus-indices.md` (v1), `engine/STRATEGY-API.md`, `engine/kernel.py` and `engine/sessions.py`. Synthetic m15 random walks only; no market data, `runs/` or `ledger/` was read.

Not an anchored average (A17), no tick volume, no context symbols, outside series or currency indices: checks 8, 8a, 9 and 10 don't apply.

## The fix from the previous FAIL
**Fixed.** `strategies/idea_2013_mac5_multiday_reversal_nonus_indices.py:90` is now `for j in range(_SIG_N + 3, m)`, so the first z is at mark index 63, the 64th counted day.
- With exactly 63 counted marks there are 0 entries on all three symbols.
- With exactly 64, the last mark can signal (JP225 gave a sell there; UK100 and STOXX50 had |z| < 0.5 on that mark and first traded at index 64).
- `side` is 0 on mark indices 0–62 in every run.
- The diff between 037151a and c03d684 is this one line plus a comment.

## Findings (none is a fail)
1. **Hard-coded cash-close clocks, lines 31–35 and 70–71.** STRATEGY-API "Cash sessions" (2026-11-17) says to read them from `engine.sessions`. The module's marks equal `SS.local(sym, close_ms)["minute"] == close_min` on two synthetic years for all three symbols, apart from the 24 Dec skip the card states (31 Dec fell outside my synthetic span; the independent mark rebuild covers the skip rule itself). The card states the clocks, so this is a style point for the engine owner, not a card mismatch.
2. **A NaN close at one mark blocks entries for 61 marks** (that mark and the next 60), because σ's window then holds a NaN return. The card is silent; the outcome is "no entry", the safe side. The exit flag still fires on that mark.
3. **No weekday filter.** On synthetic 7-day bars, Saturday and Sunday count as days. This is the card's rule ("a day counts if that bar exists"). Whether the store has weekend bars at those clocks needs real bars: left for the gatekeeper, unanswered.
4. **News-deferred exits can drop the next signal.** The kernel defers an exit flag inside a news window; the same mark's new intent is then dropped as busy. This is engine behaviour in the news modes, not module logic, but it adds to the dropped-signal count.
5. **`sig > 0` guard, line 96.** Not on the card, but it only prevents an order with a zero stop (flat prices gave 0 entries).

## Areas
- **Bar timing:** clean. Truncating the bars at five cut points left every output array identical up to the cut, per symbol. Multiplying all closes after mark 150 by 1.37 changed nothing before it. An independent recompute of r, S, σ, z, side and stop distance matched on every mark from index 63. `first_ms` gating works: no entries before it, identical after.
- **Full-period statistics:** clean. σ is a trailing 60-return sample SD (ddof 1) with r_d included, as the card states.
- **Higher timeframes:** clean. The daily marks are closed m15 bars; no resampling.
- **Session clocks and DST:** clean. Marks close at 16:30 / 15:30 UTC across the March 2024 clock change for UK100 and STOXX50, and at 06:00 UTC for JP225. The JP225 switch is exact: 15:00 through 2024-11-04, 15:30 from 2024-11-05.
- **Calendar and news:** clean. Nothing is read.
- **Data range:** clean. No file, network or loader access; the only hard-coded date is 2024-11-05.
- **Card match:** clean. Symbols, clocks, the same-local-date rule and the 24 / 31 Dec skip (UK100 and STOXX50 only) match. Weights 4/3/2/1, √30, stop 3.0 × σ × C, no target, exit flags on every counted mark and the 6-day backstop match. `z_min` defaults to 0.5 and `long_only` to 0; `long_only = 1` keeps exactly the buys. A missing mark bar means that day is not counted and returns span consecutive counted marks, as the card says. About 61–63% of marks signal at the defaults, in line with the card's 62–66%.
- **Prop rules:** clean. Every entry has a finite stop distance above 0 and a 6-day hold; non-entries are NaN. One position per symbol, no grid or martingale. Same-bar exit and re-entry holds in the kernel: `free_from = ex` lets the new intent go live on the exit tick, and the new trade's bar-close scan starts after its fill. No mark falls in the rollover or Friday-close windows.

VERDICT: PASS
