PASS

# Look-ahead review (re-check): strategies/referee.py + tests/referees/referees.py

- Checked `git diff 440792a 6fb56b9 -- tests/referees/referees.py strategies/referee.py`, 2026-11-12. Code only: no backtest run, no results read. Working tree clean for these files.
  - `strategies/referee.py`: unchanged; last commit 440792a (440792ac1fdf6f455b4a105d37662711546d2400), sha256 80bbecbd7e97c308d6568e604a6df59ee4deebe8711548ad046aa8536356a813.
  - `tests/referees/referees.py`: last commit **89d1e97** (89d1e975070c4c447457b6fd5d68f735bf750272), identical at 6fb56b9; sha256 89b0accdd8ffa9b9f42270202238f1ffe185a77093d5b15c95d967ede030144d.
- Base: the full re-review at 440792a (PASS), which stands for everything outside this diff.

**Verdict: PASS.** The diff is one call in `run()` (the CLI path, l.248-249): `K.run(..., pip_size=float(store.store_meta(symbol)["pip_size"]))` replaces `digits=g.digits`. `intents()`, the indicators, `Grid`, `SPECS` and the wrapper are unchanged, so every finding of the 440792a review holds as written.

## Per area
1. **Bar timing: clean.** No decision code changed. `pip_size` only changes how the kernel stores the stop and target at the fill: `entry -/+ (distance / pip_size) * pip_size`, from the fill price and the decision bar's distances. No future value.
2. **Full-period statistics: clean.** None.
3. **Higher timeframes: clean.** None.
4. **Calendar and news: clean.** Unchanged.
5. **Data range: clean.** The new `store.store_meta` read (symbol metadata) is in the CLI `run()` only. `strategies/referee.py` still reaches no file: it calls `RF.intents` with `Grid.from_ctx(ctx)`.
6. **Card match: clean.** No rule, parameter or default changed. The pip-size arithmetic is engine behaviour (kernel docstring), not a referee rule.
7. **Prop rules: clean.** Unchanged.

## Notes (not blocking)
- Open remainder of F3 from the 440792a review, unchanged: the wrapper does not refuse a job whose period differs from the spec's `trade_from` … `end`.
- Kernel at 6fb56b9, for the engine owner: 1 R is still `sl_dist[i]` (`risk`), while the stored stop is `entry -/+ (risk / pip_size) * pip_size`. The two differ by at most a unit in the last place, so R values are unaffected in practice. The runner now passes `pip_size` on the FTMO venue too (before: unrounded); same order of size.

## Runner at 6fb56b9
- **E1: closed.** `shift_signals` (l.254-273) moves every entry intent k bars **later** only (`dst = idx + k`); an intent then executes after the bar it was decided on, with that earlier bar's levels. No future data. The E2 cut (`open_ms < first_ms`) still follows the shift.
