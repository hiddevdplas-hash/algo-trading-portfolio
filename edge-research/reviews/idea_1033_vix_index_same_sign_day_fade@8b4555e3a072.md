VERDICT: FAIL

Module: <repo>/strategies/idea_1033_vix_index_same_sign_day_fade.py
Card: <repo>/ideas/cards/IDEA-1033-vix-index-same-sign-day-fade.md (v1)
Both are committed in 8b4555e and unchanged in the working tree. I judged the code only: no market data read, no backtest run.

There is no future-data leak. The FAIL is one card/code mismatch (check 6), with a four-line fix. The card has no results yet, so nothing is voided.

## Failing finding

**F1. t' is not the card's t' (lines 85-90).**
- **Card:** "t' = the previous date with a 16:00 bar". The module docstring (lines 7-8) says the same.
- **Code:** `prev_cash` is updated only inside the decision-bar branch (line 90). So t' becomes "the previous date that had a 16:00 bar and a 16:30 bar on the same date".
- **Effect:** on a date X with a 16:00 bar but no bar closing 16:30 (a data hole or a halt after the cash close), the module never records C_X.
  - On the next date it computes r against the older close, so `rel_days[-2] != tp` at line 96 and the date gets no trade and no record.
  - The card would evaluate that date normally, with t' = X, and it could trade.
  - The stop is not affected: `ranges` (lines 81-83) already counts every 16:00 date, as the card says.
- **Frequency:** I could not check how often this occurs, since that needs market data. It is probably rare, but it is a different rule from the card's.
- **Smallest fix:** record the cash close in the 16:00 branch.
  - Initialise `cur_cash = None` next to `prev_cash = None` (line 71).
  - Inside `if int(cmin[i]) == CASH_CLOSE:`, before the `continue` on line 84, add `prev_cash, cur_cash = cur_cash, (int(cday[i]), float(c[i]))`.
  - In the decision branch, replace lines 88-90 with `cur_close = cur_cash[1]; prev = prev_cash`.
  - The check on line 85 already guarantees `cur_cash[0] == t`.
- **Alternative:** change the card's wording to match the code before the first run. Fixing the code is the smaller change and matches the stated intent.

## Findings that do not fail

**N1. A few entries a year rely on the engine's entry block (check 7).**
- The decision bar closes 16:30 New York, which is 22:30 Amsterdam (21:30 in the DST-gap weeks). That is outside the 22:45-00:15 block.
- On a Monday-Thursday whose 17:00 New York close starts a break of 2 h or more (the eve of Good Friday, 31 December, similar full-day closures), 16:30 falls inside the "2 h before a close" block.
- The module still emits the intent and the engine drops it, so these land in the dropped-signal count.
- The module cannot see trading hours, so there is no fix in the module; the gatekeeper should know when reading that count.

**N2. Unstated guards with no practical effect.**
- Line 110: `Ar > 0 and Av > 0`, and `r == 0`. These only remove degenerate zero cases.
- Line 82: `i >= 47` skips a 16:00 date from the stop average if fewer than 48 bars exist. This applies only at the very start of the store.
- Line 107: `len(ranges) < LOOKBACK` requires 20 ranges, which the card's "last 20 dates" implies.
- None is a hidden tunable; listed for completeness.

**N3. The 15-minute margin is the live-path item the card already names.**
- The research store stamps the VIX close at exactly 16:15 New York (`tools/series/build_vix.py:34`).
- The module needs it before 16:30, so in research there is no leak.
- Live, the value must really be on a feed by 16:30; the card's Prop fit section flags this.

## Per area

1. **Bar timing: clean.**
   - C_t is `c[i-1]`, the bar closing 16:00, used at bar i closing 16:30.
   - The VIX comes through `ctx["series"]`, where `engine/series.py:146` uses `searchsorted(..., side="left") - 1`, so only values released strictly before the bar's close are visible. A 16:15 release is visible at the 16:30 close and not at the 16:00 close.
   - Line 96 requires the release to be dated t, so a stale VIX from the day before cannot stand in for V_t.
   - `hist_r` / `hist_v` are sliced before t is appended (lines 104-106), so t is excluded as the card says.
   - The stop includes t's range, which closed at 16:00, as the card says.
   - No `shift(-k)`, no forward index, no centred window.
2. **Full-period statistics: clean.** Only trailing 20-record means and a trailing 20-date range mean.
3. **Higher timeframes: clean.** No resampling; daily values come from the bar's own New York close time via `local_ms`, so daylight saving is handled.
4. **Calendar and news: clean.** No calendar read.
5. **Data range: clean.** No file or network access; only `bars` and `ctx`. The series store is cut at releases before 2025-01-01 (`engine/series.py:34`, `:138`).
6. **Card match: FAIL on F1; the rest matches.**
   - Defaults kv 1.0 and ki 0.5; the grid is job-side.
   - Symbols US500 and USTEC, m30, New York clock.
   - Monday-Thursday: the weekday arithmetic on line 65 is correct.
   - Records are also built on Fridays and before `first_ms`, which matches "previous 20 dates with both values".
   - Same-sign test, floors with `>=`, side = -sign(r), no target, hold 23.5 h, stop D.
   - The rule "v_t only if the VIX's previous release is on t'" is implemented at line 96.
7. **Prop rules: clean apart from N1.** Every intent has `sl_dist` (finite and positive, line 115); at most one intent per day per symbol; no grid or martingale.
8. **Tick volume: clean.** `bars["vol"]` is never read.
9. **Context symbols and outside series: clean.**
   - No `ctx["context"]` read; the card says none.
   - Only `vix:VIX:close` is read, by name, matching the card row.
   - The release time comes from `release_ms`, never from an as-of date.
   - NaN or missing: `rel[i] < 0`, a non-finite value (line 75 with the `rel[i] != last_rel` test on line 94) and non-positive values (line 100) all end in `continue`, which is no entry. No forward-fill or `nan_to_num`.
   - Staleness: the card's rule is "release dated t, previous release dated t'", and the code does exactly that.
10. **Currency-strength indices: not applicable.** No `ctx["fx_index"]` read.

A fixed version needs a fresh review before any job is queued.