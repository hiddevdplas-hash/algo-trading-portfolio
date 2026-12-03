VERDICT: FAIL

# Look-ahead review: IDEA-1001 oil settlement-window reversal

- Module: `strategies/idea_1001_oil_settlement_window_reversal.py` (last commit a8f53dd; identical at 6de3acc and HEAD 73bd17c)
- Card: `ideas/cards/IDEA-1001-oil-settlement-window-reversal.md` (v1, status inbox)
- Interface: `engine/STRATEGY-API.md`
- The ledger and queue have no IDEA-1001 rows, so no results exist yet. The card can still be clarified before the first run without any results being voided.

The verdict is FAIL because of a card mismatch only. The module has no look-ahead. Two day-selection rules in the code are not on the card. The fix is to write them on the card, or to change the code to match the card. After that, a re-review should pass.

## Findings

### F1 (card match): holidays and early-close days are dropped from the D history (lines 52-53, 57)
`if wd >= 5 or d in hol: continue` skips the day before `hist.append(...)` runs. So US closures, US early-close days and, for Brent, ICE closures are left out of the 20-day mean `D`, not just blocked as entry days. The card says D is taken "over the previous 20 trading days at the same clock", and it bars trades only on holidays and early-close days. Early-close days are trading days. For Brent, US holidays are ICE trading days too. The module docstring states this choice ("Holidays are neither trading days for D nor entry days"), but the card does not.
**Smallest fix:** add one line to the card's Signal rules: "trading days for D exclude the no-trade days below". Or change the code to block only the entry: move the `d in hol` test into the entry condition on line 63 and keep weekends out of `hist`.

### F2 (card match): Brent is blocked on US holidays and US early-close days (line 52)
`fns = (_us_closed, _us_early) + ((_ice_closed,) if XBRUSD ...)` applies the NYSE/NYMEX calendar to XBRUSD as well. That is about 9 to 12 extra Mon-Thu days a year with no Brent entry. The card says only "No trade on exchange holidays or early-close days". It does not say that US days count for Brent. The docstring's reason ("ICE Brent also closes early on them") is unverified, and it is not on the card.
**Smallest fix:** state the calendar on the card, per symbol: WTI uses the US closures and early closes listed in the module; Brent uses those plus ICE Europe's Good Friday, 25 Dec, 26 Dec and 1 Jan. Or drop the US functions for XBRUSD.

### F3 (card match, minor): a missing t0-60 bar also cancels the trade when L != 60 (lines 59-61)
`if i0 is None or i60 is None: continue` skips the whole day, both D and the entry, whenever the 60-minute bar is missing. This happens even when L = 30 or 90 and that bar exists. Missing-bar handling is not on the card. In m15 oil data this should be rare.
**Smallest fix:** check `i60` only for the `hist.append`. Or note on the card: "days without the t0, t0-60 and t0-L bars are skipped".

### F4 (calendar accuracy, unverified, note only): lines 31-33, 116, 120-126
- ICE Europe early closes on 31 Dec, and on 24 Dec where the US list does not have it, are not included. The card's "early-close days" rule may be only partly met for Brent.
- UK substitute days are not shifted. For example, 2021-12-27/28, 2022-12-27 and 2022-01-03 are not blocked for Brent, and whether ICE was shut on them is unverified.
- 2018-12-05, the Bush day of mourning, is hard-coded. It is a published fact, not a tuned constant, so it is acceptable.
- The US sets I computed for 2017-2024 match the NYSE rules: Juneteenth from 2022, a Saturday New Year not moved to Friday, July 3 / Dec 24 / Black Friday as early closes.
Whatever the card gets under F2 should list the calendar, so the reviewer can check it against the code.

## Areas
1. **Bar timing: clean.** `t0` is the bar whose close is at 14:30 NY or 19:30 London (`local_ms(close_ms)`, lines 49-51). r, D, the side and `sl_dist` use `c[i0]`, `c[iL]` and `c[i60]` from the same day, all at or before i0. `hist` is appended after the decision (line 70), so D uses only earlier days. There is no shift(-k), centred window or `.iloc[-1]`. Entries are decided only where `open_ms >= first_ms` (line 63). The weekday formula `(d + 3) % 7` is correct (1970-01-01 was a Thursday).
2. **Full-period statistics: clean.** D is a trailing 20-day mean. The year span in `_holiday_days` only sets the calendar range; no price data goes into it.
3. **Higher timeframes: clean.** Only m15 is used and no resampling is done.
4. **Calendar / news: clean.** The news calendar is not read. The exchange-holiday calendar is computed from rules in code and only blocks entries; it never triggers one.
5. **Data range: clean.** Only stdlib `datetime` and `engine.timeutil` are used, for clock conversion. There is no file or network access, no path into `~/cAlgo/Exports/`, and no date past 2024-12-31.
6. **Card match: FAIL** (F1, F2; F3 minor). Everything else matches the card: the symbols and their clocks; L/k/s with defaults 60/1.0/1.5 (grids 30/60/90, 0.5/1.0/1.5, 1.0/1.5/2.0 all usable); D fixed at 20 days of 60 min; a market entry against r; the stop at s*D*price; no target; a 2-h `hold_ms`; Mon-Thu only; one trade per symbol per day. The fixed constants HOLD=120, D_DAYS=20 and D_WIN=60 are all on the card.
7. **Prop rules: clean.** Every entry has `sl_dist > 0` (guarded by `D > 0`). There is at most one intent per symbol per day, and none while the previous one is still open, since it lasts 2 h and the next comes the next day. There is no grid or martingale. Entries are at 20:30 Amsterdam (19:30 in the DST-gap weeks), outside the 22:45-00:15 nightly block. The oil CFD's daily break is shorter than 2 h, so there is no pre-close block. Exits are at 22:30 Amsterdam or earlier, before the class-A 22:45 flat. No entry relies on the engine dropping it.
