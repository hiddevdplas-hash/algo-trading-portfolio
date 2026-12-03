VERDICT: PASS

# Look-ahead review: IDEA-2005 turn-of-the-month long (US500, DE40), re-review after the fix

- Module: `<repo>/strategies/idea_2005_turn_of_month_index.py`. Last changed in c491d5d and unchanged at HEAD 22c1a3f.
- Card: `<repo>/ideas/cards/IDEA-2005-turn-of-month-index.md`, v2 from c491d5d. The only later change is 5a10ae8, which added the A10.4/A11.3 luck-bar rows (`seen family` no, `data-mined` no, `source overlap` yes, `grid size` 12). No rule text changed.
- Interface: `engine/STRATEGY-API.md`. I also read `engine/rules.py` `preclose_blocks` to check the pre-closure rule.
- Method: I read the code only. No backtest, no results, no data reads. To check the card's skip counts I called the module's own calendar functions (`_trading_days`, pure date arithmetic) for 2014-11 to 2024-12.
- Prior review: `reviews/idea_2005_turn_of_month_index@cd8b755baf9e.md` (FAIL, F1 to F5).

## Prior findings: all resolved
- **F1 (exit never fires on early-close days): fixed.** Line 209 sets the exit on the first bar with `lday == x & mod >= sclose(x)`, or else the first bar with `lday > x`. `sclose` returns 13:00 NY on the scheduled NYSE early closes (lines 107-114, 181-189). The one-off closure on 2018-12-05 is also covered: the first bar of that date closing at 16:00 NY or later (the evening re-open bar) triggers the exit, so the position no longer hangs. The fallback only uses bars that close after day `end` has passed, so it doesn't look ahead.
- **F2 (Friday US500 entries left for the engine to drop): fixed.** Lines 191-197 skip US500 entries when the next calendar day is not a trading day. The card states this with counts. I reproduced them from the module's calendar: 20 of 122 windows skipped at `start = -1` and 37 of 122 at `start = -4`. Both match the card.
- **F3 (DE40 bar): fixed.** The card now names the 16:00-17:00 Frankfurt bar, which is the bar the module uses (`_SESSIONS`, line 32).
- **F4 (holiday rules): fixed.** The card lists the NYSE and Xetra rule sets and early closes, and says how one-off closures are handled. I checked them line by line against `_holidays` and `_early_closes`: they match. The NYSE early-close rule gives the right dates for 2014-2024.
- **F5 (ATR definition): fixed.** The card states local calendar dates, Sunday stubs kept, true range against the previous day's close, and a simple mean of the 20 days fully before the entry day. The code matches (lines 151-162; `atr_before[j]` is the mean of `tr[j-20 .. j-1]`).

## Areas
1. **Bar timing:** clean. Entry flags sit on the bar ending at the session close, with ATR from completed earlier days. Exit flags sit on the first bar at or after the session close. There is no shift, no negative indexing, no centred window and no `.iloc[-1]`. Entries are gated on `open_ms >= first_ms` (line 194).
2. **Full-period statistics:** clean. `lday.min()` and `lday.max()` only set the calendar range. ATR is trailing.
3. **Higher timeframes:** clean. Daily bars are built from h1 bars by the local date of the bar's open, and only days strictly before the entry day are used.
4. **Calendar and news:** clean. The module never reads the news calendar. The exchange holidays come from fixed rules computed in advance, not from data.
5. **Data range:** clean. There is no file, network or path access, and only the bars passed in are used.
6. **Card match:** clean.
   - Defaults match: start -1, end +3, k 2.5 (lines 132-134).
   - The entry falls on trading day `start - 1` (line 175) and the exit on day `end` (line 176). There is no day 0.
   - The grid {-4,-1} x {+1,+3} x {2.0,3.0,4.0} (12 points) runs with this code. ATR(20), long only and the session clocks are fixed constants, and all are on the card.
7. **Prop rules:** clean.
   - Every entry has `sl_dist = k x ATR > 0`.
   - There is at most one entry per month per symbol, and no grid or martingale.
   - Windows can't overlap: the next entry is at least about 13 trading days after the previous exit.
   - US500 entries inside the 2-h pre-close block are no longer emitted.

## Notes (not leaks, no fix required for a PASS)
- **L191-L192, the Thanksgiving-eve skips may be broader than the engine's rule.** `engine/rules.py` `preclose_blocks` blocks only before breaks of 2 h or more. On the Wednesday before Thanksgiving the US500 CFD probably keeps its normal ~1 h daily break (CME trades Thanksgiving morning). If so, the engine would not block a 16:00 NY entry that day, but the module skips it anyway. Affected windows from the module calendar:
  - `start = -1`: 2014-11-26, 2019-11-27, 2024-11-27
  - `start = -4`: 2016-11-23, 2022-11-23

  The skips match the card's stated rule, so this is not a mismatch. But the card's reason ("falls inside the engine's 2-h pre-close block") may be wrong for these days. Optional: the engine owner checks IC's US500 Thanksgiving hours, and the card either calls the skip conservative or narrows it. Any change must be made before the first run.
- **The default k = 2.5 is not one of the grid points {2.0, 3.0, 4.0}.** This is allowed, but the walk-forward's no-trade fallback (the screen-row defaults) would then use a k the grid never tests. It's for the gatekeeper to note, not a code issue.
- **Docstring line 15 says "next weekday"** while the code and card say "next calendar day". The two are the same in practice: a Friday is skipped either way.
- **The `start - 1` entry on scheduled early closes (the 13:00 branch) is dead code for US500.** Every NYSE early close is followed by a holiday or a weekend, so the pre-closure rule skips it first. This has no effect.

There are no results yet. Results from this module count from commit c491d5d onward.