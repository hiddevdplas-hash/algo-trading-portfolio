VERDICT: FAIL

# Look-ahead review: IDEA-2005 turn-of-the-month long (US500, DE40)

- Module: `strategies/idea_2005_turn_of_month_index.py` (last commit cd8b755; HEAD 73bd17c, which contains 6de3acc)
- Card: `ideas/cards/IDEA-2005-turn-of-month-index.md` (v1, status inbox, no results)
- Interface: `engine/STRATEGY-API.md`, DESIGN §4.2 and A8 (pre-close entry block, `engine/rules.py` `preclose_blocks`)
- Method: code read only. No backtest was run and no data was read. The trigger-date counts below come from calling the module's own
  calendar functions (`_trading_days`, `_holidays`), which are pure date arithmetic, for 2014-11 to 2024-12.

The module has no future-data leak. Month-end detection is clean: day -1 / day +n come from fixed holiday rules, not from bars. The
FAIL is for an exit that can silently fail to fire, plus card mismatches and entries that only the engine drops.

## Findings

### F1 (FAIL): the time exit never fires when the 15:00-16:00 NY bar is missing (lines 164-169)
`sess = mod == close_min` only flags the bar that closes at exactly 16:00 NY (DE40: 17:00 Frankfurt). On NYSE early-close days (13:00 ET;
CME equity futures and so the CFD stop around 13:15 ET), and on the 2018-12-05 closure, the US500 h1 series very likely has no bar
ending at 16:00. Then `exit_long` is never set. The position runs until the 2.5 x ATR stop or the next month's exit day, and the next
entry is dropped by the one-position rule. Affected US500 exit days, 2014-11 to 2024-12:
- `end = +3`: 2018-12-05 (the one-off closure; the module's calendar treats it as day +3), 2019-07-03, 2024-07-03
- `end = +1`: 2017-07-03, 2023-07-03

The card says "time exit at the close of the **last** h1 cash-session bar on trading day `end`". On an early-close day that is the bar
ending 13:00 NY, not a bar that does not exist. The docstring says "the h1 bar that closes at or before the cash close", but the code
tests for equality.
Same cause for entries (lost trades, not wrong P&L): `start = -1`: 2015-11-27, 2020-11-27; `start = -4`: 2014-12-24, 2015-12-24,
2017-11-24, 2018-12-24, 2019-12-24, 2020-12-24, 2023-11-24, 2024-12-24.

**Smallest fix:** make the exit robust. Set `exit_long` on the first bar whose local close is at or after the exit day's session close.
That is any bar with `lday == x and mod >= close_min`, or `lday > x`, up to (not including) the next entry bar. Optionally also add the NYSE
early-close rule (13:00 close on the day after Thanksgiving, and on 3 July and 24 Dec when they are weekdays and not holidays) and 2018-12-05.
Using the 2018-12-05 date for an exit is not look-ahead: it was announced on 2018-12-01, before the exit day. State the chosen rule on the card.

### F2 (prop rule, check 7): US500 entries on Fridays fall inside the engine's 2-h pre-close block (lines 170-174)
The US500 entry goes live at 16:00 NY. On a Friday that is 1 h before the weekend close (17:00 NY), inside `[close - 2 h, close)`
(DESIGN §4.2, A8.5; `rules.preclose_blocks`). The module emits these entries and relies on the engine to drop them. This distorts the
dropped-signal count. It also silently removes a non-random subset (months whose day -1 is a Monday): **17 of about 122 US500 windows
at the default `start = -1`, 28 at `start = -4`**. The card's "12 x 2 = 24 trades per year" is not reached. DE40 is not affected:
17:00 Frankfurt is about 5 h before its close.
The engine owner should also confirm that the IC US500 weekday break (about 17:00-18:00 NY) is under 2 h. If it were 2 h or more,
every US500 entry would be blocked.
**Smallest fix:** a card decision before any run (v2). Either (a) the module skips Friday / pre-closure entries and the card states it
with the expected count, or (b) the card declares an earlier entry bar on those days (e.g. the bar ending 14:00 NY, 3 h before the close),
and the module implements exactly that.

### F3 (card mismatch): DE40 entry / exit bar (line 25, `_SESSIONS["DE40"]`)
The card says the DE40 bar is "16:30-17:30 Frankfurt". The module uses the bar ending 17:00 (16:00-17:00), 30 min before the Xetra close
and before the closing auction. The card's bar does not exist on the h1 grid, so the module had to choose, and the choice is not on the
card. The other option is the 17:00-18:00 bar, which contains the 17:30 close.
**Smallest fix:** amend the card (v2, before any run) to name the bar the module uses, or change the module to the one the card names.

### F4 (card mismatch, hidden rules): exchange holiday lists (lines 76-97)
The card says only "the symbol's own exchange trading calendar". The module hard-codes its own NYSE and Xetra rule sets: observance
shifts, Juneteenth from 2022, no Friday close for a Saturday New Year, Xetra 24/25/26/31 Dec, Good Friday, Easter Monday, 1 May.
One-off closures are explicitly excluded (see F1).
This is not a leak: the lists are fixed rules, not data. But they decide every entry and exit date, and they are not on the card or
checked against the exchanges' published calendars for 2014-2024.
**Smallest fix:** list the rule sets on the card (or reference the exchanges' calendar pages) and note the one-off-closure handling.

### F5 (minor, hidden choice): the stop's daily ATR definition (lines 128-145)
"Daily bars" are local calendar dates of the CFD h1 bars, including overnight hours. For US500 this creates a Sunday 18:00-24:00 NY stub
"day" each week (about 1 in 6 days), plus holiday partial sessions, and both shrink ATR(20). The ATR is a simple mean of the true range
(not Wilder). The card says only "k x ATR(20) of daily bars". These choices change R, and they will not match cTrader D1 bars in a
finalist cBot. No leak: only days strictly before the entry day are used (`atr_before[j]` = mean of `tr[j-20 .. j-1]`).
**Smallest fix:** state the day definition (local date or cash session; stub days kept or dropped) and SMA on the card, or build the days on
the cash session.

## Areas
- **Bar timing:** clean. Entry and exit flags sit on the session bar's close. The decision uses only the rule calendar and prior-day ATR.
  No `shift(-k)`, no centred windows, no `.iloc[-1]`. `live` gates on `open_ms >= first_ms`.
- **Month-end detection:** clean. The trading days come from rules only (`_trading_days`, extended 40 days past the last bar by rule, not by
  data). "Last trading day of the month" is therefore known in advance, not inferred from the next month's bars.
- **Full-period statistics:** clean. `lday.min()` / `max()` only bound the calendar range. ATR is trailing.
- **Higher timeframe:** clean. Daily bars are used only once complete (days strictly before the entry day). The day label is the local date of
  the bar's open, which is correct for a bar closing at 00:00.
- **Calendar / news:** clean. No news calendar is read. `datetime` / `zoneinfo` are used only for clock conversion and Easter / holiday
  arithmetic.
- **Data range:** clean. No file, network or path access; only the passed bars are used.
- **Card match:** F1 (exit / entry bar on early-close days), F3 (DE40 bar), F4 (holiday rules), F5 (ATR definition). Parameters `start`, `end`
  and `k` and their defaults (-1, +3, 2.5) match. The grid is not in the module (correct: it belongs to the job). ATR 20 is fixed, as on the card.
- **Prop rules:** every order has `sl_dist`; one entry per month per symbol; no grid or martingale. F2: Friday US500 entries are left for the
  engine to drop.

Results from this module do not count until a fixed version (with the card amended to v2 where noted) passes this review. There are no results yet.
