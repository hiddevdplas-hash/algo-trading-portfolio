VERDICT: PASS

# Look-ahead review: IDEA-3008 variance-ratio regime switch

- Module: `<repo>/strategies/idea_3008_variance_ratio_regime_switch.py`. Last changed in 3b29338 and unchanged at HEAD 90d6df6.
- Card: `<repo>/ideas/cards/IDEA-3008-variance-ratio-regime-switch.md` (v1). The only change after 3b29338 is 5a10ae8, which added the A11.3 rows `source overlap` and `source overlap, why`. That is metadata only. Card commit for the JSON record: 5a10ae8.
- Interface: `engine/STRATEGY-API.md` and DESIGN §4.1/§4.2.
- I reviewed the code only. I ran no backtests, read no results and read no data.

## Areas
1. **Bar timing:** clean.
   - Returns: `r[i]` uses only `c[i]` and `c[i-1]` (L57-59). Across a time gap the return is set to 0.
   - Lagged series: `_lag` (L31-35) shifts forward and pads the start with zeros. A positive lag `j` only ever reads index i-j.
   - Rolling sums: `_roll_sum` (L22-28) gives the trailing sum over i-M+1 .. i, built as `cs[i+1] - cs[i+1-M]`. No centred window.
   - Channel: HH/LL (L75-76) use `sliding_window_view(h, N)[:n-N]` placed at `[N:]`, so HH[i] = max h[i-N .. i-1]. This excludes bar i, as the card requires.
   - Break test: it compares `c[i]` with HH[i] and `c[i-1]` with HH[i-1] (L86-87).
   - ATR(24) is the trailing mean of TR over bars i-23 .. i (L78-81).
   - Everything is known at bar i's close. There is no `shift(-k)`, no negative indexing into future bars, no `.iloc[-1]` and no forward fill.
2. **Full-period statistics:** clean. VR, theta and z use only the trailing M-bar window. The cumsum covers the full array, but each window difference reads only indices up to i. There is no full-period mean, percentile or normalisation.
3. **Higher timeframes:** clean. Only the job's h1 bars are used. There is no resampling.
4. **Calendar and news:** clean. The module never reads the calendar. The engine applies the news modes.
5. **Data range:** clean.
   - There is no file, network or path access. The module reads only `bars`, `params` and `ctx`.
   - Decisions are gated on `om >= ctx["first_ms"]` (L90).
   - The module never touches `~/cAlgo/Exports/` and uses no date literals.
   - **Tick volume:** `bars["vol"]` is not used anywhere, so it does not touch the parked feature (DESIGN §5).
6. **Card match:** clean.
   - **Defaults:** Zc=1.5, M=480 and N=24 (L39-41) equal the card's defaults table. Grid {1.0,1.5,2.0} x {240,480,960} x {12,24,48} = 27, which matches `grid size | 27`. All grid values work with the code.
   - **Hidden constants are all on the card:**
     - `_Q=4`: "q = 4 fixed".
     - `_ATR_N=24`: ATR(24).
     - `_HOLD_H=8`: 8 h time exit.
     - Stop and fade target of 1 x ATR: stated on the card.
   - **Statistic:**
     - A = sum r²; B = sum of (4-bar overlapping sum)² (the sums may reach 3 bars before the window, as the card allows).
     - VR = B/(4A).
     - theta = sum over j=1..3 of (2(4-j)/4)² x sum r(t)² r(t-j)², all divided by A² (L64-70).
     - z = (VR-1)/sqrt(theta), with no trade if A = 0 or theta = 0 (L71). This is the card's form, and algebraically the same as the Lo-MacKinlay robust z (the nq factors cancel).
   - **Modes:** z > Zc follows the break, z < -Zc fades it, and anything in between does not trade (L92-97). Up and down breaks cannot coincide, because LL <= HH.
   - **Stops, targets and exits:** every signal gets `sl = ATR` and `hold = 8 h`. Only the fade mode gets `tp = ATR`; the trend mode has no target (NaN) (L99-101). Entries are market at the close (default otype).
   - **Gates:** bar i must follow bar i-1 with no gap (`cont`), and the warm-up is `idx >= M+N+24` (L90). These match "at least M + N + 24 bars of history lie before i". Returns are 0 across a gap, as on the card.
   - Nothing on the card is missing from the code, and the code has no rule the card lacks.
7. **Prop rules:** clean.
   - Every intent has a finite `sl_dist > 0`, guarded by `isfinite(atr) & atr > 0` (L91).
   - There is at most one market intent per bar. There is no grid, no martingale and no pyramiding. The engine enforces one position per symbol.
   - Class flats, entry blocks and news modes are not coded into the module, which follows the API.

## Notes (not leaks, no fix required for a PASS)
- **L92-97, entries in blocked windows:** triggers fire on any h1 close. Some will land inside the engine's entry blocks:
  - the nightly block, 22:45 → 00:15 Amsterdam (for example h1 closes at 23:00 and 00:00 Amsterdam);
  - the 2 h before a close of 2 h or more (the Friday close and the index daily breaks).

  The API says not to code these blocks into the module, so this is correct. But the dropped-signal count will mix blocked-window triggers with triggers that arrive while a position is open. Read it that way.
- **8 h hold vs the class-A flat:** late-day entries will often be closed by the 22:45 flat before 8 h. The card says so ("holds until stop, 8 h or the class A flat"). This is behaviour, not a mismatch.
- **Window across gaps:** the HH/LL channel and the 4-bar sums span weekend and daily-break gaps (the gap return is 0, but returns on both sides still sit in one 4-bar sum). The card's wording allows this.
- **No timeframe guard:** the module does not check `ctx["timeframe"] == "h1"`. The job must declare `"timeframe": "h1"`, because M, N, ATR(24) and the 8 h hold all assume h1.
- **NaN robustness:** one NaN in `h`, `l` or `c` would poison the cumsum-based sums (A, B, theta, ATR) from that bar to the end of the array. This is only a concern if the store can hold NaN bars. Optional fix: skip the job, or assert `np.isfinite(c).all()`.
- **Symbol names:** the card names US500, USTEC and EURUSD. Make sure the job uses the store's names, or the ZERO INTENTS guard will refuse it.
- **Overlap:** the card itself flags overlap with IDEA-3000, 2001 and 3004. That is a gatekeeper correlation check, not a code issue.