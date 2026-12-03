VERDICT: PASS

# Look-ahead review: IDEA-1016 US close-auction pressure reversal

- **Module:** `<repo>/strategies/idea_1016_us_close_auction_pressure_reversal.py`. Last changed in eb711aa and unchanged at HEAD 90d6df6.
- **Card:** `<repo>/ideas/cards/IDEA-1016-us-close-auction-pressure-reversal.md`, v1.
  - Since eb711aa only the flag rows changed (ba7d77a, 0929635): seen family / data-mined / source overlap split into value and "why" rows, and `grid size | 18` added. No rule, parameter or grid changed.
- **Interface:** `engine/STRATEGY-API.md`. Entry blocks checked against `engine/rules.py`.
- **What I did:** read the code only. No backtests, no results, no data reads. To check the calendar, I called the module's pure holiday functions (`_us_closed`, `_us_early`, `_easter`) for 2014-2024. They read no data.

## Areas
1. **Bar timing:** clean.
   - T is the m15 bar whose `close_ms` is 16:00 New York (line 47-48, `local_ms(close_ms)`). T-L is the bar closing L minutes earlier. L = 15, 30 and 60 all land on m15 boundaries.
   - `r = c[i0]/c[iL] - 1` (line 58) uses only closes at or before bar i0.
   - `D` is the mean of `hist[-20:]`, which holds earlier valid days only. Today's |r| is added after today's decision (line 65).
   - The market order is placed on bar i0 and goes live from the first tick at or after 16:00.
   - No shift, no negative indexing on the bar arrays, no centred window, no forward fill.
2. **Full-period statistics:** clean. The only normaliser is D, a trailing mean of the previous 20 valid days. Warm-up history before `first_ms` feeds D but never makes a decision (line 59: `oms[i0] >= ctx["first_ms"]`).
3. **Higher timeframes:** clean. Only the job's m15 bars are used, with no resampling. There is a guard that the timeframe is m15 (line 37). `local_ms` only converts clocks. The weekday formula `(d+3)%7` is correct: 1970-01-01 was a Thursday, and 2024-01-01 gives 0 (Monday).
4. **Calendar and news:** clean. No news calendar is read. The holiday sets are computed from published exchange rules inside the module (no file access) and only *exclude* days, never trigger entries.
5. **Data range:** clean.
   - No file, network or path access. The only import is `engine.timeutil`.
   - Inputs used: `bars["c"]`, `bars["open_ms"]`, `bars["close_ms"]`, `params` and `ctx`.
   - **`bars["vol"]` is not used anywhere.**
6. **Card match:** clean.
   - **DEFAULTS** (line 16) = `{"L": 30, "k": 1.5, "H": 30}`, matching the card.
   - **Expected keys and encodings:**
     - `L`: int, minutes, from {15, 30, 60}.
     - `k`: float, a multiple of D, from {1.0, 1.5, 2.0}.
     - `H`: int, minutes, from {15, 30}.
     - 3 × 3 × 2 = 18, which matches the card's `grid size | 18`. Every grid point runs with this code.
   - **Fixed constants, all on the card:**
     - T = 16:00 New York.
     - `STOP_D` = 2.0.
     - `D_DAYS` = 20.
     - m15 bars.
     - Symbols US500 and USTEC (the module raises an error on any other symbol).
   - **Rules, each checked against the card:**
     - Fade against r: side = -1 if r > 0, else +1 (line 62).
     - Trade only if |r| ≥ k·D with D > 0.
     - Stop distance = 2.0 · D · c[i0] (line 63), as on the card: entry price = the decision bar's close.
     - No target.
     - `hold_ms` = H minutes (line 64).
     - Entries Monday-Thursday only (`wd <= 3`). Fridays are valid days for D.
     - One entry per day per symbol (only bar i0).
     - A day missing the T or T-L bar gets no r and does not count in D.
   - **Holiday calendar matches the card for 2014-2024:**
     - New Year is not moved to Friday when it falls on a Saturday (2022 has no closure).
     - Juneteenth from 2022 (2022-06-20 observed).
     - 2018-12-05 included.
     - Good Friday dates are correct.
     - Early closes are 3 Jul / 24 Dec when a weekday and not a closure, plus the day after Thanksgiving. For example, 2017-07-03 is included, and 2015/2020 are dropped because 3 Jul was the closure.
   - Nothing on the card is missing from the code, and the code has no rule the card lacks.
7. **Prop rules:** clean, with one item to report (N1 below; the card declares it).
   - Every intent has `sl_dist > 0`.
   - One position per day per symbol. No grid, no martingale.
   - The module codes no class flat, entry block or news block.
   - **Is the 16:00 NY entry in an engine entry block for US500 / USTEC?** On normal Monday-Thursday sessions, no:
     - **Nightly block:** 22:45-00:15 Amsterdam. 16:00 NY is 22:00 Amsterdam, or 21:00 in both DST-gap weeks, so it is outside.
     - **Pre-close block** (`build_parts` line 237: [close - 2 h, close) before every break of 2 h or more, daily breaks included): the US index CFDs' daily break is about 1 h (17:00-18:00 NY), so no pre-close block applies.
     - **Class-A flat:** at 22:45 Amsterdam. The exit comes H minutes after the fill, about 22:15 / 22:30 Amsterdam (21:15 / 21:30 in the gap weeks), so the exit never relies on the engine flat.

## Notes (not leaks, no fix required for a PASS)
- **N1. Some pre-holiday sessions emit entries that the engine will drop.** This applies to sessions where the CFD's next break is 2 h or more:
  - **Which days:** Thursday before Good Friday (every year), and 31 December when it falls Monday-Thursday (2014, 2015, 2018, 2019, 2020, 2024). Also possibly the Wednesday before Thanksgiving, though the CFD likely keeps its 1-h break that day, as noted in the IDEA-2005 review.
  - **Why they are blocked:** the CFD closes at about 17:00 NY into a break of 2 h or more, so 16:00 sits inside [close - 2 h, close).
  - **Why the module still emits them:** they are full NYSE days with a 16:00 auction, so the module treats them as valid.
  - **What the card says:** it states this explicitly ("if the engine blocks the 16:00 entry, it is dropped (reported, not coded)"), so code and card agree.
  - **Size:** about 14 days × 2 symbols × the 20-25% firing share ≈ 6 signals over 2014-2024, which inflates `dropped` by that much.
  - **Optional, before the first run only:** a card addendum plus a module skip for those days. Not required.
- **N2. Stop distance at the close vs the fill.** `sl_dist` is computed at the bar close and applied from the actual fill (API design). After 16:00 the CFD spread may widen. This is a cost matter, not a leak.
- **N3. Early closes the module doesn't model.** Days when the CFD stops early but NYSE does not are not modelled. If the 16:00 bar is missing, that day simply has no r, which matches the card.
- **N4. D is counted in observed days, not calendar days.** `hist` holds the last 20 valid days that *had* an r. Days with a data gap are skipped rather than counted as zero. The card's wording ("a day without the T or T−L bar has no r") supports this.
- **N5. Pairing with IDEA-2000 / IDEA-1002.** The gatekeeper should check this card's P&L correlation with them, as the card says. That is outside this code review.

There are no results yet. Results from this module count from commit eb711aa onward. The card change since then (flag rows only) does not touch any rule.