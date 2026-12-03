VERDICT: FAIL

# Look-ahead review: IDEA-3002 weekly open range dip buy

- Module: `strategies/idea_3002_weekly_open_range_dip_buy.py` (last commit d686d3a)
- Card: `ideas/cards/IDEA-3002-weekly-open-range-dip-buy.md` (v1)
- Interface: `engine/STRATEGY-API.md`. I also read `engine/kernel.py` (pending-order handling) and `engine/rules.py` (entry blocks)
- HEAD 73bd17c (6de3acc is an ancestor). Module and card have no uncommitted changes.

No future data leaks. The FAIL is because the rule on the card ("buy limit live until Friday 16:00 NY") will not actually run. The engine cancels the order the first evening, so whatever the runs produce would be results for a different rule from the one the card states.

## Findings

### F1 (blocking): card match / prop rules. The week-long limit order is cancelled on Monday evening
- Where: module lines 75-83 (`expiry[ent] = fri_end_local - lcm[ent]`, a single intent at the anchor bar). Engine: `engine/kernel.py` lines 143-163; `engine/rules.py` `nightly_blocks` (line 85) and `build_parts` (pre-close blocks, lines 236-238).
- What happens: the kernel cancels a resting pending order as soon as an entry block or a news window starts (`C_CANCELLED_BLOCK`). Entry blocks run every night from 22:45 to 00:15 Amsterdam, and also cover the 2 h before every market break of 2 h or more. So the Monday 10:00 NY order lives until about 16:45 NY Monday at most (17:45 NY in the DST-gap weeks). In M1-M3 it dies even sooner if a news window starts first. Tuesday to Friday dips never fill.
- What this breaks:
  - What gets tested is a Monday-only, roughly 6.75 h dip buy, not the card's week-long one.
  - The card's estimate of about 50-70 trades a year is for the week-long order.
  - Almost every week adds one `C_CANCELLED_BLOCK` to the dropped-signal count (checklist item 7).
- Smallest fix: write a card v2 before any run, and implement it.
  - Re-arm the same limit (level L = O_w - k x D20, with D20 and L fixed at the anchor) after each nightly block ends, or at each later session's 10:00 NY bar if the card prefers that. Keep doing so through Friday 16:00 NY.
  - Each re-armed intent expires before the next block.
  - Stop re-arming once any closed bar since the anchor has low <= L, or the anchor bar itself has. This keeps one trade a week, because the strategy cannot see fills, and it uses only closed bars.
  - The card must state the re-arm times as a fixed rule.
  - Other option: ask the engine owner whether a resting order may survive entry blocks. That is an engine/DESIGN question, and the night block exists to stop night entries, so it is probably not allowed.

### F2 (advisory, check with data via the loader): holiday Mondays and short sessions
- Where: module lines 68-69 and 84-86 (`full = lmin[ii[0]] == 09:30`).
- What happens: index CFDs usually trade a shortened Globex session on US exchange holidays (MLK, Presidents, Memorial, Labor Day). If 09:30 NY m30 bars exist on those days:
  - the Monday holiday becomes the week anchor, where the card (what-is-new item 5) says "Tuesday if Monday is a holiday";
  - holiday and early-close sessions enter D20 as "complete" sessions with small ranges.
- The module does follow the card's Rules line literally ("first session whose first bar opens at 09:30"), so the card is inconsistent with itself here. Decide in the v2 card which reading holds. If it is "skip holidays", a fixed exchange-holiday list or a "session has a 15:30 bar" test is acceptable. It is not news-calendar use.

### F3 (cosmetic): expiry reference point
- Where: module line 76.
- `life` is measured from the bar close, but the kernel adds it to the go-live tick (`end_ms = tl + expiry`). The order can therefore outlive Friday 16:00 NY by the delay to the first tick (normally milliseconds, longer after a data hole). The Friday exit flag and the class B flat bound it. No change needed. Under the F1 fix each re-armed intent gets its own short expiry anyway.

## Per area
1. Bar timing: clean. The order at the anchor bar uses only that bar's open (known at its close) and D20 from earlier complete sessions; the session range is appended after the decision (line 86). No shift, negative index or `.iloc[-1]`.
2. Full-period statistics: clean. D20 is a trailing mean of the last 20 sessions.
3. Higher timeframes: clean. m30 only; session ranges are used only after the session has closed.
4. Calendar and news: clean. No calendar is read. NY clock conversion comes from `engine.timeutil.local_ms` (allowed).
5. Data range: clean. No file, network or path access. It decides only when `open_ms >= first_ms`.
6. Card match: FAIL (F1). Parameters k, t, s, their defaults (0.5, 0.5, 1.0), 20 sessions, 09:30-16:00 NY, long only and the Friday 16:00 exit all match the card. No hidden tunables.
7. Prop rules: every order has a stop (s x D20), and the code places one order per week per symbol (no grid, no martingale). But the week-long pending order relies on the engine to cancel it at the first block (F1).

Results from runs of this module version do not count.
