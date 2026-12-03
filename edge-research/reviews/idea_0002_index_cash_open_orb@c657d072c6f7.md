VERDICT: PASS

# Look-ahead review: strategies/idea_0002_index_cash_open_orb.py @ c657d07 (card IDEA-0002 v2, amber V1 `gap_skip`)

Reviewer: lookahead-reviewer, 2026-11-19, after the PASS at 5b52448. Nothing committed, no file in the repo edited. Run from the gatekeeper chat; the gatekeeper saved this report from the reviewer's hand-back.

- **Scope:** code read and probed on synthetic m5 random walks and hand-made bars only. No market data, backtest, result or ledger was read.
- **Imports during the probes:** only `engine`, `engine.sessions` and `engine.timeutil`.
- **Anchored average (check 8a):** none. V1 adds a previous-day session high / low, not an average of prices since an anchor, so there is no A17.6 hold from this review.

## Version check
- The module's history is 11eb5c4, 32a2a48, 5b52448, c657d07; module and card are unchanged from c657d07 to HEAD (659337a).
- `engine/sessions.py` and `engine/timeutil.py` are unchanged from 5b52448 to HEAD.
- `git diff 5b52448 c657d07` on the module is the V1 change only:
  - docstring lines 12-16;
  - line 41 reads `gap_skip` (default False) and line 50 reads `bars["o"]`;
  - line 86 adds `prev = None`;
  - lines 100-105 are the gap check and the `prev` update, both inside `if gap_skip:`;
  - line 108 changes `if not ok` to `if not ok or not gap_ok`.
- The card's only change is the amber rows (V1 written, V2 and V3 "none"); no base rule, parameter, default or grid changed.

## 1. `gap_skip` absent or False reproduces 5b52448: confirmed
- All four output arrays were byte-identical (same dtype, same bytes) to the 5b52448 module in 288 of 288 comparisons.
- That covers 6 symbols, 2 spans (Jan-Apr 2024 and Sep-Dec 2024), 2 seeds and the 6 grid points, each with `gap_skip` absent and with `gap_skip: False`.
- An empty params dict also matched.
- By the code, `gap_ok` stays True and `prev` is never touched when `gap_skip` is False; `o` is read but unused.

## 2. `gap_skip` True matches the card's V1 row: confirmed
- **Independent reference:** a reference written from the card (zoneinfo, per-day loops) matched the module on `side`, `sl_dist` and both exit arrays in 144 of 144 runs with `gap_skip` True.
  - The synthetic bars had random holes: missing open bars, missing range bars, missing last session bars and early stops.
  - Across those runs the gap check was true on 2,342 counted days and false on 6,116, so both branches were exercised.
- **V1 only removes entries:** every V1 entry is a base entry on the same bar with the same `sl_dist` (1,504 of 5,262 base entries kept), and the exit arrays are identical to base.
- **Today's open** is `o[ii[0]]` (line 102), the bar opening exactly at the cash open (guaranteed by line 91).
- **What `ii` spans:** only bars opening in [cash open, cash close) of one local exchange day (line 78, `lmin >= omin and lmin < cmin`, clocks from `engine.sessions`). No card mismatch.
  - Pre-open bars with high 500 / low 1 on the previous day did not widen its range: today's open at 103 against a session high of 102.5 did not trade.
  - The same held for bars opening at or after the cash close.
  - An extreme in the bar opening 15:55 (the last in-session bar) did count.
- **Boundaries:** an open equal to the previous high or low trades; 0.0001 beyond either does not. This is the card's strict "> that high or < that low".
- **No full previous session:** if the previous counted day lacks its last session bar or stops an hour early, the next counted day does not trade, and the day after does.
- **No previous counted day:** the first counted day has `prev is None`, so no trade. In practice the 20-day rule already blocks it; the first V1 trade came on counted day 21, the same as base.
- **JP225:** "full" uses the dated close. With bars ending at 15:00 Tokyo from 2024-11-01, the session of 11-04 is full (close 15:00), so 11-05 trades; 11-05 is not full (close 15:30), so 11-06 onward does not.
- **US-only DST week (March 2024):** hand-made New York days straddling 2024-03-10 traded every day, with pre-open and post-close extremes ignored.
- **NaN:** a NaN open today gives no trade; a NaN high in yesterday's session gives no trade today. NaN never becomes a trade.

## 3. No look-ahead: confirmed
- **Order of operations:** line 103 computes `gap_ok` from the old `prev`; only then does line 105 overwrite `prev` with today's session. Today's session high / low is used for the next counted day only.
- **Prefix invariance and future perturbation:** 360 cuts (6 symbols, 60 each, `gap_skip` True), bars after the cut shifted by a 500-point noise; 0 differences at or before the cut.
- **Targeted probe:** on 120 entry days, every in-session bar after the entry bar had its high multiplied by 1.5 or its low by 0.5.
  - Outputs through the end of that day were unchanged in all 120.
  - Later days' decisions changed in 38, so the value is carried forward, just not into the same day.
- The previous day's session ends at its cash close, before today's cash open, so every input to the check is closed before the first entry bar.

## 4. `prev` with uncounted days and the 20-day skip rule
- **Uncounted days never update `prev`:** a day with a missing open bar or a missing last range bar hits `continue` at lines 92 or 96 before the V1 block.
  - The next counted day is compared with the last counted day before it, which matches the card's "previous counted day".
  - Probe: D-1 uncounted with a session high of 110, today's open 105, D-2 range [99, 102.5]: no trade.
  - Probe: three uncounted days in a row, then an open inside the range of four days earlier: trade.
  - Probe: D-2 not full, D-1 uncounted: today does not trade, since the stale "not full" carries.
- **The 20-day rule is untouched:** `past_w.append(w)` runs for every counted day whatever `gap_ok` is.
  - Probe: 20 gap-skipped days, then an open inside the range: trade on day 21.
- **Days the base rule skips still set `prev`:** this covers days before the 20th counted day, days under the 0.25 x median W rule, and days V1 itself skipped. They are counted days, so this is the card's wording.

## Non-blocking findings (notes for the gatekeeper)
1. **"Full session" checks only the first and last bar** (`strategies/idea_0002_index_cash_open_orb.py:105`).
   - A previous day with a hole in the middle counts as full, and its high / low come from the bars present.
   - Probe: a one-hour hole (13:00-14:00) still let the next day trade; a hole over the day's extreme bar narrowed the range and blocked an open that the full range would have allowed.
   - The card's wording ("its bars do not run from the bar opening at the cash open to the bar closing at the cash close") reads the same way, so this is not a mismatch.
   - Whether the store has such mid-session holes cannot be settled on synthetic bars.
2. **"Previous counted day" can be several calendar days old, and depends on `R`.**
   - The counted test includes the last range bar closing at open + `R`, so the comparison day can differ between grid points.
   - V1 runs at `R` = 30 only, so this has no effect on the declared run.
3. **A degenerate holiday open that the W rule skips is still the previous counted day.**
   - If the CFD quotes a narrow session that day, the next normal day's open is more likely to be outside it and be skipped.
   - Probe: a W-skip day with range [99.9, 101.05], next open 101.5: no trade.
   - This is the card as written; how often it happens needs real bars.
4. **Expected trade count:** V1 removes entries only. The share kept cannot be judged on synthetic bars (29% on my random walks says nothing about the market), so the card's trade-count estimate does not carry over to V1.
5. **Carried over from the 5b52448 review, unchanged:**
   - a W = 0 day can trade when the 20-day median is 0;
   - a NaN range bar blocks about 20 counted days;
   - exit flags fall on evening bars of days with no cash session;
   - on early-close days, entries can fall in the engine's pre-close block.

## Clean, per area
1. **Bar timing: clean.** See section 3; the base path is byte-identical to the reviewed 5b52448.
2. **Full-period statistics: clean.** `prev` is one earlier day; the median is still over `past_w[-20:]` of earlier counted days.
3. **Higher timeframes: clean.** m5 only. The previous day's session high / low is built from closed m5 bars of a finished session, labelled by the bars' own local day.
4. **Calendar and news: clean.** Not read.
5. **Data range: clean.** No file, path or network access; only `bars`, `ctx`, `engine.sessions` and `engine.timeutil`.
6. **Card match: clean.**
   - `gap_skip` is the only new name, a boolean with default False and no grid axis; the card says V1 has no parameter beyond the switch and runs at `R` = 30, `s` = 1.0.
   - No new constants; `R`, `s`, the skip rule, exits and `_LAST` are unchanged.
7. **Prop rules: clean.** Every V1 intent has a finite positive stop and `sl_dist` is NaN elsewhere; at most one entry per symbol per local day; no grid or martingale.
8. **Tick volume: clean.** `bars["vol"]` is not read; the module ran without the key.
9. **Context symbols and outside series: clean.** None; `ctx["context"]` and `ctx["series"]` are not read.
10. **Currency-strength indices: clean.** None; `ctx["fx_index"]` is not read.

## Files
- <repo>/strategies/idea_0002_index_cash_open_orb.py
- <repo>/ideas/cards/IDEA-0002-index-cash-open-orb.md
- <repo>/engine/sessions.py
- <repo>/reviews/idea_0002_index_cash_open_orb@5b524482eb9f.md
- Probe scripts (synthetic bars only, outside the repo):
  - <scratchpad>
  - <scratchpad>
  - <scratchpad> is superseded by probe2b.py: two of its hand cases had wrong expectations of mine (the open I chose was inside the previous range), not module faults.

VERDICT: PASS
