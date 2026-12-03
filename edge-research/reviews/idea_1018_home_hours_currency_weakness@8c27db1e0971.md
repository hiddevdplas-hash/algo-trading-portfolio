VERDICT: PASS

# Look-ahead review: IDEA-1018, home-hours currency weakness

- **Module:** `<repo>/strategies/idea_1018_home_hours_currency_weakness.py`. Reviewed at commit 8c27db1. It is unchanged at HEAD and in the working tree.
- **Card:** `<repo>/ideas/cards/IDEA-1018-home-hours-currency-weakness.md` (v1). Since 8c27db1 it gained exactly two rows: `| source overlap | no |` and `| source overlap, why | ... |` (the A11.3 migration). No rule, default or grid changed.
- **Interface:** `<repo>/engine/STRATEGY-API.md`.
- I read only the code. I ran no backtests and read no results or market data. The only thing I executed was a pure-calculation check of the module's own Easter, NYSE-closure and weekday helpers for 2013–2024. Every Easter date and NYSE closure date came out right (including 2022, where New Year fell on a Saturday and was not observed, and 2018-12-05). The weekday formula `(d + 3) % 7` matches Python's `weekday()`.

## Areas
1. **Bar timing:** clean.
   - Each entry is placed on the bar whose `close_ms`, converted to local time, equals the leg's clock (L43–46). That is the bar ending 08:00 Berlin, 09:00 Tokyo or 12:30 New York. The intent goes live from the next tick.
   - The stop uses `c[i]` and D from `past[-20:]` (L55, L58).
   - `past` gets the day's |move| only after that day's decision has been written (L60–62). That move uses the same day's exit-clock close, so it reaches D from the next allowed day on. Every exit clock (latest: 16:30 NY at H=4) comes before the next day's entry on the same leg.
   - There is no shift, no negative index into the bars, no centred window and no forward fill.
2. **Full-period statistics:** clean. D_leg is a trailing 20-day mean over earlier days only. The full-array operations are clock conversion and dicts keyed by day.
3. **Higher timeframes:** clean. The module uses m15 only and enforces it (L71). There is no resampling. `local_ms` in engine/timeutil.py only converts clocks with zoneinfo offsets. None of the entry clocks (08:00, 09:00, 12:30 local) falls in a DST-repeated hour.
4. **Calendar and news:** clean. The module never reads the news calendar. The NYSE closures are computed from the rules inside the module and are used only to skip entries, which the card declares.
5. **Data range:** clean. The module has no file, network or path access. Decisions are taken only when `open_ms >= first_ms` (L54). Warm-up history is used only for D. The module contains no dates.
6. **Card match:** clean.
   - DEFAULTS `{"H": 3, "s": 2.0}` (L18) match the card's table.
   - Grid: H is checked against {2, 3, 4} (L73–74). The s grid {1.5, 2.0, 3.0} works without any guard. Grid size is 9, as declared.
   - Symbols, sides and clocks are all as on the card: EURUSD sells at 08:00 Berlin and buys at 12:30 NY; USDJPY buys at 09:00 Tokyo and sells at 12:30 NY.
   - Time exit is H hours after the fill (L59), with no target.
   - Stop = s × D × entry close, with D over the previous 20 allowed days on which the leg had both bars (L51–62).
   - Days left out, from both trading and D: Saturday and Sunday by the leg's local date, 24 Dec–1 Jan by the leg's local date, and NYSE closure days for the USD leg only. Japanese and euro-area holidays are not filtered, as the card says.
   - The 20-day window (`NDAYS`) is on the card as a fixed value.
   - Nothing on the card is missing from the code.
7. **Prop rules:** clean.
   - Every intent has `sl_dist > 0`, because of the `D > 0` guard at L56.
   - Each leg trades at most once a day, and the two legs on a symbol never overlap in time. There is no grid or martingale.
   - No entry falls in an engine block:
     - Tokyo 09:00 is 01:00 or 02:00 Amsterdam, after the 22:45–00:15 block.
     - 12:30 NY is 17:30–18:30 Amsterdam.
     - On Fridays, 12:30 NY is before the 2-h pre-close block (15:00 NY).
   - The latest exit (16:30 NY) is before the class-A flat.
   - No class, news or block rule is coded into the strategy.

**bars["vol"]:** not used anywhere.

## Notes (not leaks, no fix required for a PASS)
- **L56 `D > 0` guard:** an unlisted guard that skips the trade if the last 20 moves were all exactly zero. It only matters with degenerate data. Optional: mention it on the card.
- **L60–62 missing exit bar:** if the exit-clock bar is missing (a data gap), the day is still traded but leaves no sample for D. This matches the card ("days on which the leg had both bars"). If the entry bar is missing, the day is neither traded nor sampled.
- **D proxy:** D is measured from the entry-clock close to the exit-clock close, while the real trade runs from the fill to fill + H. The difference is one tick or one bar boundary, which is the card's wording.
- **Card text only (Prop fit section):** "JPY leg runs 01:00–05:00 Amsterdam" is true in winter. Under CEST it is 02:00–06:00 (Tokyo has no DST). This does not affect the code.
- **Overlap:** the Tokyo leg spans the 9:55 Tokyo fix. As the card already says, the gatekeeper should check daily P&L correlation with IDEA-2004 and IDEA-2006.