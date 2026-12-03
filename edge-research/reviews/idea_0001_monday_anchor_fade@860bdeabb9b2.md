# Look-ahead review: strategies/idea_0001_monday_anchor_fade.py @ 860bdea (card IDEA-0001 v1)

Reviewer: lookahead-reviewer (2026-11-17 23:15 screen run). No backtest, no market data read. PASS: no look-ahead, no repaint, code
matches the card rule for rule.

Synthetic check (random-walk m15 bars, FX-like hours, 37,540 bars, 52 signals):
- Truncation: 60 random cuts gave identical `side`, `sl_dist`, `tp_dist` on every bar before the cut.
- Independent recomputation: slow rebuild of the anchor and ADR20 from bars <= i matched target, stop and side on 6 signals checked.
- Timing: every signal closed on a Monday (Amsterdam) 03:00–17:15, at most one per Monday, each with a positive stop.

## Per area
1. Bar timing: clean. Anchor (lines 47–54) = cumulative mean of (h+l+c)/3 from the week's first bar through bar i. ADR20 (57–68) for
   NY day j taken before day j's range is appended (64–67). Entry uses `c[i]`, `anchor[i]`, `adr[i]` (83–93) at bar i's close. No
   negative shift, centred window or end-of-array indexing.
2. Full-period statistics: clean. Whole-array `cumsum` (51) used only as a difference against the week's base; `np.unique` (58) only
   groups bars into days.
3. Higher timeframes: clean. NY day labelled from each bar's open with the 17:00 boundary (57); the unfinished day never in ADR20. Week
   key from the bar's open in Amsterdam, Saturday 00:00 start (45–46); epoch arithmetic checked; real DST via `engine.timeutil.local_ms`.
4. Calendar and news: no calendar read.
5. Data range: no file / network / loader access; only numpy and `engine.timeutil.local_ms`; `open_ms >= ctx["first_ms"]` (76).
6. Card match: clean. Defaults `k` = 0.375, `st` = 1.0 (27–28) equal the card's; constants 19–23 (02:00 strict, 18:00 inclusive, 12
   bars, 20 days, 48 bars a day) are on the card as fixed rules; stop `st × k × ADR20`, target `|close − A(i)|`; first qualifying bar
   only, one trade per week-Monday; no own exit; no holiday / session logic in code or card.
7. Prop rules: clean. Every intent has a finite positive stop; one intent per symbol per Monday; no grid / martingale; window outside
   the 22:45 → 00:15 and 2-hour pre-close blocks.
8. Tick volume: `bars["vol"]` never read.
9. Context symbols / outside series: none, as the card says.
10. Currency indices: not used.

## Notes (no fix required)
- The Monday is marked done when the first intent is emitted, not when it fills: an intent the engine drops (news mode, trade cap) is
  a lost trade that Monday, not a delayed one (matches the card's "no re-entry").
- No symbol guard: the 14-symbol list lives in the job file only (gatekeeper: job checked, exactly the card's 14).
- Timeframe guard (29) accepts a missing `ctx["timeframe"]` as m15; harmless.
- A day with >= 48 bars counts as complete even if truncated by a data hole; the card's own definition.
- FX quarantine May–Jul 2015 left to the engine, as the card says.

VERDICT: PASS
