VERDICT: PASS

# Look-ahead review: strategies/idea_0002_index_cash_open_orb.py @ 5b52448 (card IDEA-0002 v2)

Reviewer: lookahead-reviewer, re-review 2026-11-19, after the FAIL at 32a2a48. Run from the gatekeeper chat; the gatekeeper saved this report from the reviewer's hand-back.

- **Scope:** code read and probed on synthetic m5 random walks and hand-made bars only. No market data, backtest, result or ledger was read.
- **Imports during the probes:** only `engine`, `engine.sessions` and `engine.timeutil`.
- **Anchored average (check 8a):** none. The module uses a session high / low range, not an average of prices since an anchor, so there is no A17.6 hold from this review.

## Version check
- `git log -- strategies/idea_0002_index_cash_open_orb.py` shows 11eb5c4, 32a2a48, 5b52448; the module is unchanged from 5b52448 to HEAD (50ee4e4).
- `git diff 32a2a48 5b52448` on the module is exactly two changes:
  - line 1 docstring "card v1" becomes "card v2";
  - the old lines 93-94 (`if not w > 0: continue`) are removed.
- The card's only change from 5b52448 to HEAD is the `source overlap` row and its reason; no rule, parameter or grid changed.

## The previous FAIL item: fixed
- **W = 0 is now a counted day.** Lines 92-94 compute `w`, compare it with the median of `past_w[-20:]`, then append it with no condition.
- **Probe, count:** with one flat-range day among the first 20 counted days, the first entry came on the 21st counted day. The old code would have made it the 22nd.
- **Probe, no trade:** a W = 0 day with a positive 20-day median produced no entry (`0 >= 0.25 * median` is False).
- **Stops stay positive:** 3,486 synthetic entries across 6 symbols, 2 spans and the 6 grid points all had finite `sl_dist > 0`, and `sl_dist` was NaN wherever `side == 0`.

## Non-blocking findings
1. **A W = 0 day can trade when the median itself is 0** (`strategies/idea_0002_index_cash_open_orb.py:93`).
   - This needs at least 11 of the previous 20 counted days to have W = 0; then `0 >= 0.25 * 0` is True.
   - It is the card's literal rule ("no trade if W < 0.25 x the median"), so it is not a card mismatch.
   - Probe: after 12 flat-range days in a row, the 12th and 13th traded, with stop distance `c - ORH` or `ORL - c` (positive, but with W = 0 the range adds nothing to it).
   - So "a W = 0 day still does not trade" holds only while the median is positive.
   - Note for the gatekeeper: whether such a run of flat opens exists in the store cannot be settled on synthetic bars. No code change is needed unless the card is amended before the first run.
2. **A NaN high or low in a range bar blocks about 20 counted days** (lines 90-94).
   - `w` becomes NaN, the day does not trade, and NaN is appended to `past_w`, so the median is NaN until it leaves the 20-day window.
   - Probe: 0 entry days in the next 24 sessions against 20 on clean bars.
   - It fails safe (no entry, never a wrong-side trade), and the card does not cover NaN bars.
   - Note for the gatekeeper: this matters only if the store's bars can hold NaN, which I did not check.
3. **Exit flags also fall on evening bars of days with no cash session** (line 68).
   - Any bar opening at or after the open minute and ending at or after the close minute is flagged, including Sunday-evening reopen bars on the New York clock.
   - This is harmless: an exit flag does nothing when flat, class A is flat before then, and the card says later flags do nothing.
4. **Entries the engine may drop (report only, carried over from the last review).**
   - On early-close days such as US half days, entries up to 12:00 NY can fall in the 2-hour pre-close block.
   - Normal-day entries are outside the 22:45 to 00:15 Amsterdam block and the Friday block.
   - News windows are left to the engine's modes.

## Clean, per area
1. **Bar timing: clean.**
   - ORH / ORL come from range bars that closed before any entry bar (line 97, `lmin >= or_end`); the signal is `c[j]` at its own close.
   - No negative shift, centred window or `.iloc[-1]`.
   - Prefix invariance and future perturbation (bars after a cut shifted by a 500-point noise) left every earlier output identical: 4 symbols, 60 cuts each.
   - Intents appear only on bars with `open_ms >= first_ms`.
2. **Full-period statistics: clean.** The median is over `past_w[-20:]`, earlier counted days only; today's W is appended after the comparison.
3. **Higher timeframes: clean.** m5 only (m15 raises `ValueError`); no resampling.
4. **Calendar and news: clean.** Not read.
5. **Data range: clean.** No file, path or network access; only `bars`, `ctx`, `engine.sessions` and `engine.timeutil`. The one dated constant (2024-11-05) lives in `engine/sessions.py`.
6. **Card match: clean.**
   - An independent reference written from the card matched the module exactly on `side`, `sl_dist` and both exit arrays for all 6 symbols and all 6 grid points (R in {15, 30, 60}, s in {0.5, 1.0}).
   - Defaults are R = 30 and s = 1.0; 0.25 and 20 are the card's fixed skip rule.
   - `_LAST` equals the card's table: UK100 11:00, DE40 12:00, JP225 11:30, US indices 12:00.
   - A missing open bar or a missing last range bar means the day is not counted and does not trade.
   - Hand-made checks passed: strict `>` / `<` on the close (a high above ORH with the close at ORH is no break); a bar closing exactly at the last-entry time is taken and the next is not; first break only, no reversal.
   - Stop distances on a range of width 20: 40 for a long at s = 1, 30 at s = 0.5, 25 for a short.
7. **Sessions: clean.**
   - Open, close and zone come from `engine.sessions` (`SS.zone`, `SS.local`) for all six; a symbol outside `_LAST` is refused (STOXX50 raises).
   - JP225's first exit bar closes at 15:00 Tokyo through 2024-11-04 and at 15:30 from 2024-11-05.
   - On US-only DST weeks (March and late Oct / early Nov 2024) the US500 exit stays at 16:00 New York (20:00 or 21:00 UTC).
   - UK100 stays at 16:30 London and DE40 at 17:30 Berlin across their own clock changes.
8. **Prop rules: clean.** Every intent has a positive stop; at most one entry per symbol per local day; no grid or martingale; see non-blocking finding 4 for blocked windows.
9. **Tick volume: clean.** `bars["vol"]` is not read; the module runs without the key.
10. **Context symbols and outside series: clean.** None, as the card says; `ctx["context"]` and `ctx["series"]` are not read.
11. **Currency-strength indices: clean.** None; `ctx["fx_index"]` is not read.

## Files
- `strategies/idea_0002_index_cash_open_orb.py`
- `ideas/cards/IDEA-0002-index-cash-open-orb.md`
- `engine/sessions.py`
- `reviews/idea_0002_index_cash_open_orb@32a2a4856f4e.md`
- Probe scripts: synthetic bars only, kept in the gatekeeper session's scratchpad, outside the repo.

VERDICT: PASS
