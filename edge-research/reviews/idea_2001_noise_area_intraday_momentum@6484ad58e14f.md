VERDICT: PASS

# Look-ahead review: strategies/idea_2001_noise_area_intraday_momentum.py @ 6484ad5 (card IDEA-2001 v3, amber V1 `twap_trail`)

Reviewer: lookahead-reviewer, 2026-11-19, after the PASS at db5507f. Nothing committed, no file in the repo edited (tree clean at HEAD 6484ad5 before and after). Run from the gatekeeper chat; the gatekeeper saved this report from the reviewer's hand-back.

- **Scope:** code read and probed on synthetic m15 random walks and hand-made bars only. No market data, backtest, result or ledger was read.
- **Imports during the probes:** only the two module versions, `engine.sessions` and `engine.timeutil`.
- **Anchored average (check 8a): yes.** By its code, V1's TWAP is a mean of closes since the day's cash-session anchor, so the card falls under the A17.6 hold.
  - DESIGN A17.4 already says IDEA-2001 keeps its TWAP variation as decided on 2026-11-18 (`gatekeeper/REVIEW-FIXES.md`, entry of 11:58); the gatekeeper confirms that record covers the hold.
  - **Not a fade (A17.5):** the TWAP is a trailing exit level, and an entry condition in the direction of the break (a long needs a close at or above it). Nothing enters toward the average.

## Version check
- The module's history is db5507f, 6484ad5; the worktree file equals 6484ad5.
- `git diff db5507f 6484ad5` on the module is the V1 change only (34 insertions, 7 deletions):
  - docstring lines 14-20;
  - line 28 imports `engine.sessions`;
  - line 50 reads `twap_trail` (default False);
  - lines 73-77 build the anchor index, inside `if twap_trail:`;
  - line 85 sets `ia`; line 90 adds `or ia is None`;
  - lines 98-106 are the V1 branch; lines 107-113 are the old decision lines, moved under `else:`.
- The card's changes since db5507f are the flag rows (seen family, data-mined, source overlap, grid size) and the amber rows. No base rule, parameter, default or grid changed.

## 1. `twap_trail` absent or False reproduces db5507f: confirmed
- All four output arrays were byte-identical (same dtype, shape and bytes) to the db5507f module in 11,664 of 11,664 comparisons.
- That covers:
  - 3 spans, each holding US-only DST weeks (Jan-Apr 2024, Aug-Dec 2024, Feb-May 2021);
  - 3 seeds, with and without holes, raw and tick-rounded prices;
  - US500 and USTEC, 2 values of `first_ms`, all 27 grid points;
  - the param absent, `False`, and `0`.
- The holes were: random single bars, missing 09:30 bars, missing 16:00 bars, early closes at 13:00 and 13:15, whole days, 1-3 h holes inside the session, and the first three session bars missing.
- Empty params, a `ctx` without `"symbol"`, and empty bars also matched.
- By the code, with the param off `tw_idx` stays empty, `ia = io`, `engine.sessions` is never called, and the decision lines are the old ones.

## 2. `twap_trail` True matches the card's V1 row and its clarification: confirmed
- **Independent reference:** a reference written from the card matched the module on `side`, `sl_dist` and both exit arrays in 192 of 192 runs.
  - It uses per-bar zoneinfo clocks, per-day loops, the open minute from `SS.session`, and a TWAP by `math.fsum` over a mask of today's session bars.
  - The runs span 3 spans, 4 seeds, raw and 0.25-rounded prices, both symbols and 4 grid points each, with the holes above.
  - The same reference with the param off matched the base module in 192 of 192, so the reference itself is sound.
- **Both branches exercised**, over 128,837 decision bars:
  - 403 where the TWAP alone fires the exit, which are the same bars where the clarification blocks the same-side entry (169 long, 234 short);
  - 95,413 where the band alone fires the exit;
  - 33,703 entries;
  - 14,322 decisions with a hole inside the TWAP window.
- **Branch stress:** with `m` = 0.05 (not a card value, used for coverage only) the TWAP was the binding level on 243 of 4,080 decisions, and the module matched the reference in 6 of 6 runs.
- **Float ties:** the reference also computed the TWAP in exact fractions. Close equalled TWAP exactly on 293 decisions, and the float comparison agreed with the exact one on every decision.
- **Hand-made days** (σ = 1%, Upper 101, Lower 99): all checks passed in each of four weeks.
  - The weeks were: EST (2024-02-26), US-only DST spring (2024-03-11, open 13:30 UTC), US-only DST autumn (2024-10-28, open 13:30 UTC), and after both changes (2024-11-04, open 14:30 UTC).
  - Close 102 above Upper but below TWAP 106: no long, long exit on. Under base rules the same bars give a long with no exit.
  - Close 102, TWAP 101: long, no long exit, stop 1.0.
  - Tie, close equal to TWAP: the entry is taken and no exit fires, which is the card's "≥ TWAP" and "closes below".
  - Shorts mirror all three.
- **The window starts at the cash open, with no pre-open bars:**
  - All 66 bars between the previous 16:00 ET and today's 09:30 ET, including the bar closing at 09:30, were set to 1000 and then to 1. Every output was unchanged.
  - Changing only the 09:30 bar's close flips the 10:00 decision (the first two hand cases).
  - Together these pin the anchor to the bar opening 09:30 ET in all four weeks.
- **Reset each day:** a 500 close inside yesterday's session leaves today's 10:00 decision on today's own TWAP. Nothing is carried over.
- **The decision bar is included, the next bar is not:**
  - Line 99 averages `c[ia:i+1]`.
  - Setting every bar after the 10:00 decision bar to 1e6 left the outputs through that bar unchanged.
- **Minimum bars:** the window held 2 to 24 bars in every run, never 1. The earliest decision (10:00) averages the 09:30 and 09:45 bars.
- **Missing open bar:** no decisions that day; only the 16:00 flags are set. This is the same as base, since Open is missing too.
- **Missing 09:45 bar:** no 10:00 decision; the 10:30 decision averages the three bars present.
- **Early close (no bars 13:00-18:00 ET):** decisions run through 13:00, with no forced exit flag that day. This is unchanged from base (see note 1 of the db5507f review).
- **NaN:** a NaN close inside today's window gives no entry at any later decision that day. It also switches off the exit flags there; see finding 1.

## 3. No look-ahead with the param on: confirmed
- **Order of operations:** at decision bar i the V1 branch reads `c[ia..i]`, `o[io]`, the earlier-day `prev_close`, and `moves[t][-N:]` of earlier days. Today's moves are appended after today's decisions (lines 116-119), as before.
- **Prefix invariance:** 1,080 cuts, 409 of them on a decision bar, across 3 spans, 2 seeds, raw and rounded prices, both symbols and 3 grid points.
  - Truncating the bars at the cut: 0 differences at or before the cut.
  - Rescaling o, h, l and c of every later bar by random factors of 0.5 to 2: 0 differences at or before the cut.
- **Control:** the same kind of perturbation changed later outputs in 40 of 40 runs, so the test is not blind.

## 4. What the card does not state (non-blocking findings, notes for the gatekeeper)
1. **A NaN TWAP also switches off the band exit** (`strategies/idea_2001_noise_area_intraday_momentum.py:100`).
   - With a NaN close anywhere in today's window, every later decision bar that day has no entry and no exit flag at all. An open position then waits for its stop or the 16:00 flag.
   - Base rules on the same bars still flag the band exit (11 of 11 later decisions in the probe).
   - "NaN means no entry" holds; the card is silent on the exit.
   - Smallest fix, if wanted: in the NaN case fall back to `exl[i] = x < up; exs[i] = x > lo`. Otherwise one line on the card.
   - It only matters if m15 closes can be NaN in the store, which synthetic bars cannot settle.
2. **A17.3 statements missing from the V1 row.** A17.3 asks a cash-session-anchor card to state three things; the module's behaviour on each is:
   - **Holidays and early closes (skip from a list, or trade them):** not stated. The module trades them: a day counts if it has a bar opening at 09:30 ET, the TWAP averages whatever session bars exist, and `engine.sessions` has no holiday table.
   - **Minimum closed bars since the anchor before any signal:** not stated. It is 2 by construction.
   - **Typical price:** stated, as closes. A17.3's generic wording is "typical price", so the card's choice of the close stands as written.
   - One line on the card would settle the first two; no code change is needed. It is the same gap as note 1 of the db5507f review, which is still not on the card.
3. **The reverse rule changes under the clarification.**
   - A long whose bar closes below Lower but above the TWAP exits without reversing (hand case: close 98, TWAP 94).
   - The V1 row says "the reverse rule ... unchanged", while the clarification says a short needs close ≤ TWAP. The code follows the clarification.
   - The card's budget line "both trailing exits on the same entries" is also no longer exact: V1's entries are a subset of base entries.
4. **Holes inside the session:** the TWAP is the mean of the bars present, with equal weight per bar and no weighting across the gap. This matches the card's "every closed m15 bar".
5. **Two clocks.** Open and the decision grid still use the module's own 09:30 ET constant (lines 30-33, 67); the TWAP anchor uses `engine.sessions` (lines 75-77).
   - For US500 and USTEC they are the same bar on every day; the reference match and the four DST weeks confirm it.
   - A symbol outside the sessions table raises KeyError with the param on.
6. **`bool()` on the param** (line 50): a job that passes the string `"false"` would turn V1 on. Use JSON booleans in the job.
7. **Dropped-intent counters:**
   - As in base, same-side intents while a position is open land in `dropped_busy`.
   - Winter Friday 15:00 and 15:30 ET entries are left for the engine's block.
   - V1 removes about 1 entry in 80 on my random walks, which says nothing about the market. The card's trade-count estimate cannot be checked on synthetic bars.

## Clean, per area
1. **Bar timing: clean.** See section 3; the base path is byte-identical to the reviewed db5507f.
2. **Full-period statistics: clean.** The TWAP is a mean over today's closed session bars up to bar i; σ(t) is unchanged.
3. **Higher timeframes: clean.** m15 only, no resampling.
4. **Calendar and news: clean.** Not read.
5. **Data range: clean.** No file, path or network access; only `bars`, `ctx`, `engine.sessions` (which pulls `engine.timeutil`) and stdlib clocks.
6. **Card match: clean, with findings 2 and 3.**
   - `twap_trail` is the only new name: a boolean, default False, not a grid axis.
   - No new constants.
   - N, m, s, the decision grid, the stop and the 16:00 exit are unchanged.
7. **Prop rules: clean.** Every V1 intent has a finite positive `sl_dist` and it is NaN elsewhere (reference match); no grid or martingale.
8. **Tick volume: clean.** `bars["vol"]` is not read. A recording dict saw only `open_ms`, `close_ms`, `o` and `c` from bars, and `symbol` and `first_ms` from ctx.
8a. **Anchored average: clean, with findings 1 and 2.**
   - Closed bars since the anchor only; reset exactly at the cash open; clock from `engine.sessions`, tested on both US-only DST weeks.
   - No value exists before the anchor, since the first decision is at 10:00.
   - NaN gives no entry.
   - Not a fade.
9. **Context symbols and outside series: clean.** None read.
10. **Currency-strength indices: clean.** None read.

## Files
- <repo>/strategies/idea_2001_noise_area_intraday_momentum.py
- <repo>/ideas/cards/IDEA-2001-noise-area-intraday-momentum.md
- <repo>/engine/sessions.py
- <repo>/reviews/idea_2001_noise_area_intraday_momentum@db5507f1e1d2.md
- Probe scripts (synthetic bars only, outside the repo):
  - <scratchpad> (bar builder, grid, loaders)
  - <scratchpad> (check 1)
  - <scratchpad> (check 2, reference from the card)
  - <scratchpad> (hand-made days, DST weeks, missing bars, early close, NaN; one expectation of mine was corrected before the final run: 11 base exit flags, not 10, because the NaN bar is not a decision bar)
  - <scratchpad> (check 3, plus the branch stress)
  - <scratchpad> and <scratchpad> (the two module versions, from `git show`)

VERDICT: PASS
