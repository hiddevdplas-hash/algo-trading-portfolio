VERDICT: PASS

I re-reviewed IDEA-2000, last-half-hour index momentum.
- Module: <repo>/strategies/idea_2000_last_half_hour_index_momentum.py (HEAD, last changed in fdbba1f)
- Card: <repo>/ideas/cards/IDEA-2000-last-half-hour-index-momentum.md (v4)
- Previous PASS: <repo>/reviews/idea_2000_last_half_hour_index_momentum@db5507f1e1d2.md

**What changed since db5507f1e1d2.** `git diff` shows only 2 changed lines in the module. Line 4 of the docstring and line 20 of `_SESSIONS` now say `STOXX50` instead of `EU50`, still with ("Europe/Berlin", 17:30). There is no logic change. The card's diff covers the symbol rename in Rules and Prop fit, the v4 version note, and the A10.4 / A11.3 metadata rows: seen family, data-mined, source overlap, and grid size 9. Rules, defaults, parameters and grid are unchanged. `STOXX50` is the name the engine uses: `engine/context.py:22` INDICES, `engine/costs.py:34-35`, and `engine/rules.py:50` EUR extras. So the module now matches what the loader supplies. Under the old `EU50` key it would have produced zero intents and tripped the guard at `engine/runner.py:326`. No `EU50` is left in the module's logic. On the card it appears only in the v4 change note.

## Areas
1. Bar timing: clean. The signal and exit logic is unchanged from the reviewed version. It uses the signal bar's own close and the prior cash close. Wilder ATR uses only past bars. There is no shift, negative index, `.iloc[-1]` or forward fill.
2. Full-period statistics: clean. Sigma is a trailing 60-day sd that excludes today.
3. Higher timeframes: clean. Only m15 bars are used, and the local-time keys come from the bars' own `close_ms`.
4. Calendar and news: clean. The module never reads the calendar.
5. Data range: clean. There are no file, path or date reads. The new `STOXX50` key is just a name, not a path.
6. Card match: clean. The symbols on the card (US500, USTEC, STOXX50) and their cash closes match `_SESSIONS`. The ROD signal, z = S / sd(60 days), entry at ±q, the k × ATR(14) stop, the time exit at the cash close, q = 0.5, k = 1.5, and the constants 60 / 14 / 30 are all on the card. The grid is in the job. Nothing is missing and nothing extra was added.
7. Prop rules: clean. Every entry has a finite stop, and there is at most one entry per symbol per day. There is no grid and no martingale.
8. Tick volume: clean. The module never reads `bars["vol"]`.

## Notes (none blocking)
- **N0, cosmetic:** module line 1 still says "card v3", but the card is now v4. If you want it to match, change "card v3" to "card v4" in the docstring. Nothing else needs changing.
- **N1 (carried over):** US entries at 15:30 ET fall inside the engine's 2-hour pre-close block on winter Fridays, and around holiday closes. The engine drops them, so this idea's dropped-signal count is higher by design. The card says so. No code fix is needed or allowed.
- **N2 (carried over):** the cash session is taken to be the CFD's bars at those fixed clock times, with no exchange-holiday calendar. This now also applies to STOXX50 on Eurex holidays. It is a wording issue on the card, not a look-ahead leak.