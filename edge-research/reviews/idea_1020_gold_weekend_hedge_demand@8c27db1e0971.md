VERDICT: PASS

# Look-ahead review: IDEA-1020 gold weekend-hedge demand

- Module: `<repo>/strategies/idea_1020_gold_weekend_hedge_demand.py`. Last changed in 8c27db1 and unchanged at HEAD 90d6df6 (working tree clean).
- Card: `<repo>/ideas/cards/IDEA-1020-gold-weekend-hedge-demand.md` (v1). Since 8c27db1, commit 0929635 added only the A11.3 rows `| source overlap | no |` and its "why" row. No rule, default or grid changed.
- Interface: `engine/STRATEGY-API.md`. Block and flat rules: `engine/rules.py` and `engine/kernel.py` (line 114: an intent that goes live inside an entry block or news window is dropped).
- I reviewed the code only. No backtests, no results, no market data read.
- I ran two checks on synthetic bars, with no store data:
  - **Holiday calendar:** printed the module's own calendar for 2014-2024 and checked it against the NYSE schedule. Easter dates, Monday and Friday closures, Juneteenth from 2022, the Saturday New Year rule, 2018-12-05, and the early closes on day after Thanksgiving, 24 Dec and 3 Jul are all correct.
  - **Future-bar test:** changed every close after bar k and confirmed that all output arrays up to k stay identical (5 different k).

## Areas
1. **Bar timing:** clean.
   - Entries fire on the bar whose close is F (Friday) or 03:00 NY (Monday). The engine places them from the next tick.
   - Stop distance = 2.0 × D × c[i], where c[i] is the decision bar's close, which is known at that bar's close.
   - D is the mean of `past[-20:]`. `past` is extended only after the current decision (L59-60), so each occurrence's own move never feeds its own stop.
   - The exit flag sits on the bar ending 16:30, which comes after the entry (`j > i`).
   - No shift, centred window, negative index on full arrays, or forward fill.
2. **Full-period statistics:** clean. The only statistic is a trailing 20-occurrence mean of earlier legs. Warm-up history before `first_ms` feeds D but places no trade (L51).
3. **Higher timeframes:** clean. Only m15 bars are used, with no resampling. `local_ms` only converts clocks with zoneinfo; it reads no data. The day and minute come from `close_ms` in NY local time.
4. **Calendar and news:** clean. The NYSE holiday calendar is computed from published rules (L89-147). It is used only to leave days out, never to enter, and the news calendar is never read.
5. **Data range:** clean. No file, network or path access, and nothing from `~/cAlgo/Exports`. Only `bars`, `params` and `ctx` are read. **`bars["vol"]` is not used anywhere.**
6. **Card match:** clean.
   - Param keys and encoding: `F` and `M`, in minutes after midnight New York, measured at the bar close.
   - DEFAULTS `{"F": 720, "M": 420}` match the card (12:00, 07:00).
   - The grid is F ∈ {600, 720, 840} and M ∈ {300, 420, 540}, 9 points, matching `grid size 9`. Every point passes the validator at L70 (F a quarter-hour below 990, M a quarter-hour above 180).
   - Fixed constants are all on the card: Friday exit 16:30 (`FRI_OUT`), Monday entry 03:00 (`MON_IN`), stop 2.0 × D (`STOP`), 20 weeks (`NWEEKS`), no target, XAUUSD only, m15 enforced (L68).
   - The excluded days match the card: Friday closures or early closes plus Fridays from 24 Dec to 1 Jan; Monday closures, Easter Monday, and Mondays from 24 Dec to 1 Jan. They are dropped from both trading and D.
   - Long on Friday and short on Monday match the card.
7. **Prop rules and class:** clean.
   - Every intent has `sl_dist > 0`, because the D > 0 guard sits at L53.
   - At most one intent per leg per day, and the legs never overlap: the Friday leg is flat by 16:30 and the Monday leg enters at 03:00. No grid and no martingale.
   - **Class:** despite the card's name, the strategy never holds over the weekend. Both legs are intraday, so the card's class "A intraday" is right.
   - **Collisions with engine blocks (`rules.py`), none at the defaults or any grid point:**
     - The latest Friday entry (14:00 NY, F=840) goes live before the 2-hour block ahead of XAUUSD's weekly close (about 15:00 NY).
     - The Monday entry at 03:00 NY (08:00 or 09:00 Amsterdam) is outside the nightly block, which runs 22:45-00:15 Amsterdam (16:45-18:15 NY, or 17:45-19:15 NY in the DST-gap weeks).
     - Gold's daily break is under 2 hours, so it adds no pre-close block.
     - The Friday 16:30 exit comes before the class-A flat in every week: 22:45 Amsterdam is 16:45 NY, and in the DST-gap weeks the flat falls at close minus 5 min, about 16:53 NY. Exits are not blocked anyway.
     - Holiday sessions with early gold closes (Monday US holidays, the day after Thanksgiving, Christmas Eve) are excluded by the module itself.
   - The module does not code any class flat, block or news rule itself.

## Notes (not leaks, no fix required for a PASS)
- **Grid point F=600 (10:00 NY) vs news windows (kernel L114):**
  - A Friday entry goes live at 10:00:00. That is inside the [09:54, 10:06) window of any 10:00 NY USD release that day: UoM sentiment (preliminary and final), ISM manufacturing when the 1st is a Friday, factory orders and similar.
  - In modes that window that release's tier (M1-M3 for tier 1, M2-M3 for tier 2), the engine drops the entry. This raises the dropped-signal count for that grid point only, not at the defaults.
  - The card's Prop-fit line says the leg "holds through Friday 10:00 New York releases at F 10:00". In fact the entry itself collides with the release and is dropped. The card wording is wrong; the code is fine. The gatekeeper should read F=600's dropped count with this in mind.
- **Card text, M=540 (09:00 NY):** the card says "the Monday leg ends before 08:30 New York releases at every M". That is false for M=09:00. Such Mondays are held through 08:30 USD releases and flattened in M1-M3. Behaviour only.
- **L59 vs card wording:** an occurrence with no exit bar is left out of D (docstring: "with both bars"), but the trade itself still runs, using hold_ms as the backstop. The card says "previous 20 allowed occurrences" without the "both bars" qualifier. This only matters for data gaps.
- **hold_ms is measured from the fill (L56):**
  - Friday leg: the time exit lands at or slightly after 16:30. The exit flag on the 16:30 bar fires first.
  - Monday leg: the time exit lands at M plus the few seconds of fill latency. This is within the card's "time exit at M".
- **Warm-up:** the first 20 allowed occurrences of each leg place no trade. With the engine's pre-period history passed in, the period start is not affected.