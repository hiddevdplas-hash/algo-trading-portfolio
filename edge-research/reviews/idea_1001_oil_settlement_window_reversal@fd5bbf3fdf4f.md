VERDICT: PASS

# Look-ahead re-review: IDEA-1001 oil settlement-window reversal

- Module: `<repo>/strategies/idea_1001_oil_settlement_window_reversal.py`. Last changed in fd5bbf3 and unchanged at HEAD 90d6df6 (blob dd0fe84).
- Card: `<repo>/ideas/cards/IDEA-1001-oil-settlement-window-reversal.md`, v2. It is also unchanged since fd5bbf3.
- Prior review: `<repo>/reviews/idea_1001_oil_settlement_window_reversal@a8f53dd1ad6e.md` (FAIL, findings F1–F3).
- I reviewed the code only. I ran no backtests and read no results or data. The only thing I ran was the module's pure calendar functions, for 2017–2024, to check them against the card.

## Prior findings
- **F1 (holidays left out of the D history): fixed.** Card v2 now says: "These no-trade days are left out of the `D` history too". The code does this at line 58: `continue` runs before `hist.append`.
- **F2 (Brent blocked on US days): fixed.** Card v2 lists the no-trade days for each symbol. XTIUSD gets US closures and early closes. XBRUSD gets the same US days plus ICE Europe's Good Friday, 25 Dec, 26 Dec and 1 Jan. Line 53 does the same: `_us_closed` and `_us_early` for both symbols, `_ice_closed` only for XBRUSD.
  - The computed 2017–2024 sets match the card's list item by item. That covers Juneteenth from 2022, a Saturday New Year not moved to Friday (none in 2022), 2018-12-05, 3 July only on a weekday that is not a closure, 24 Dec on a weekday that is not a closure, and the day after Thanksgiving.
- **F3 (a missing t0−60 bar cancelled the trade): fixed.** Lines 60–72 now handle the three missing bars separately, exactly as the card's v2 "Missing bars" line says:
  - A missing `t0` bar skips the day.
  - A missing `t0−60` bar only stops the `hist.append`.
  - A missing `t0−L` bar only blocks the entry.
  - When L = 60, `iL` and `i60` are the same bar, so that day neither trades nor adds to D. That follows from both rules together.
- **F4 (calendar accuracy notes):** unchanged. The card now states exactly the calendar the code uses, so this is no longer a mismatch.

## Areas
1. **Bar timing: clean.**
   - `t0` is the m15 bar whose `close_ms` is 14:30 New York (XTIUSD) or 19:30 London (XBRUSD), found with `local_ms(close_ms)`.
   - r, D, the side and `sl_dist` use only `c[i0]`, `c[iL]` and `c[i60]` from the same day, all at or before i0.
   - `hist` is appended after the decision, so D uses earlier days only.
   - There is no shift(-k), centred window, negative index or `.iloc[-1]`.
   - The weekday formula `(d+3)%7` is correct, with 0 = Monday.
   - Decisions are made only where `oms[i0] >= first_ms` (line 64).
2. **Full-period statistics: clean.** D is a trailing 20-day mean. The span of years in `_holiday_days` only sets the calendar range.
3. **Higher timeframes: clean.** Only m15 is used and nothing is resampled.
4. **Calendar and news: clean.** The news calendar is never read. The exchange-holiday calendar is computed from rules in code and only blocks entries.
5. **Data range: clean.** Only stdlib `datetime` and `engine.timeutil` are imported, and `timeutil` only converts clocks with zoneinfo. There is no file or network access, no path into `~/cAlgo/Exports/`, and no date past 2024-12-31.
6. **Card match: clean.**
   - The defaults match: L = 60, k = 1.0, s = 1.5 on line 18, the same as the card's table.
   - Every value in the card's grids works with the code: L 30/60/90, k 0.5/1.0/1.5, s 1.0/1.5/2.0. Every L lands on an m15 boundary.
   - The fixed constants are all on the card: HOLD = 120 min, D_DAYS = 20, D_WIN = 60, and the two settle clocks with their time zones.
   - The rules match the card: Mon–Thu only, a market order against r, stop = s × D × close, no target, a 2-h `hold_ms`, and one intent per symbol per day.
   - The only extra condition is the `D > 0` guard on line 67. It is a degenerate-case guard that prevents a zero stop, not a rule.
   - Nothing on the card is missing from the code.
7. **Prop rules: clean, with the note below.**
   - Every entry has `sl_dist > 0`.
   - There is at most one intent per symbol per day, and a trade lasts 2 h, so it is closed before the next day's intent.
   - There is no grid or martingale.
   - Exits are at 16:30 NY / 21:30 London, before the class-A flat.

**`bars["vol"]`: not used.** The module reads only `c`, `open_ms` and `close_ms`.

## Note (not a leak; to settle before the first Brent run, no module change needed)
**Some Brent entries may fall in the engine's 2-h pre-close block (rules.py, `preclose_blocks`).**

The engine owner measured XBRUSD's regular daily break as 2 h or more, with its close at 16:58–16:59 NY and at 15:59 NY in "parts of two winters" (REVIEW-FIXES row 1014; LOG.md:747, :963).

- **The 15:59 NY spans:** the block starts at 13:59 NY (18:59 London). Every 19:30 London entry in those spans would then be dropped as `blocked_entry`.
- **The DST-gap weeks:** if Brent's close is pinned to New York time, the block starts at 14:58 NY. In the DST-gap weeks 19:30 London is 15:30 NY, so those entries would also be dropped. That is about 3 weeks a year.
  - The 1014 figure, "about 94% of days blocked at 15:00 NY", fits a close that follows London instead. In that case the gap weeks are not affected.

The card's prop-fit section claims nothing about this, so it is not a card mismatch. But the dropped-signal count for XBRUSD could be inflated.

**Smallest action:** before the first XBRUSD job, the engine owner counts the Mon–Thu 19:30 London bars that fall in `preclose_blocks` over the research period. If the share is not trivial, the lane adds a dated v2 note on the card, before any result exists, saying those Brent entries are dropped by the engine (the IDEA-1011 precedent), and lowers the trade estimate. XTIUSD is not affected: its daily break is under 2 h, and its 14:30 NY entry and 16:30 NY exit are clear of the pre-holiday closes.