VERDICT: PASS

# Look-ahead review: IDEA-1013 (EU index repricing after the US open, into the 17:30 close)

- Module: `strategies/idea_1013_eu_index_us_open_repricing_into_close.py` (last changed in 7629dcf; identical at 6de3acc and HEAD 73bd17c)
- Card: `ideas/cards/IDEA-1013-eu-index-us-open-repricing-into-close.md` (v1)
- Interface: `engine/STRATEGY-API.md`, `DESIGN.md` §4.1 / §4.2 / A8
- Code judged only. No backtest run and no results read. The only thing executed was the module's pure holiday functions, to check their dates.

## Findings by area
1. **Bar timing:** clean. The decision is at bar i, the m15 bar whose close is 10:00 New York (`cmin == SIG_NY`). `M = c[i] - o[j]`, where j is the same New York day's bar opening at 09:30, and `j > i` is guarded. No `shift(-k)`, no centred window, no `.iloc[-1]`, no forward fill. Bar i's h/l/c are not used to fill: the order is a market order (`otype` 0) that goes live at the next tick. The `first` lookup map is built over all bars, but it is only read for the current day's 09:30 bar, which comes before i.
2. **Full-period statistics:** clean. `S` is the mean of the last 20 entries of `past`. `past` gets today's |M| only after today's decision (line 72), so today is excluded and the window is trailing. Warm-up uses history before `first_ms`, which is allowed. Trading waits until 20 days exist.
3. **Higher timeframes:** clean. There is no resampling and no higher-timeframe series. New York and Amsterdam times come from `engine.timeutil.local_ms`, which uses real zones per bar. `eu_off` is taken at the signal bar's close. Clock changes happen on Sunday night, so that offset is the right one for 17:30 the same weekday, including the DST-gap weeks (hold 2 h 30).
4. **Calendar and news:** clean. The news calendar is not read. The only calendar logic is exchange holidays computed from published rules (the card requires this). It only stops trades and never triggers one. I checked the computed NYSE closures and early closes for 2014–2024 against the known dates: Juneteenth from 2022, the 2018-12-05 day of mourning, Saturday New Year not moved to Friday, July 3 and Dec 24 early closes. All correct. The Eurex / Xetra list (1 Jan, Good Friday, Easter Monday, 1 May, 24/25/26/31 Dec) matches the Eurex equity-index holiday set.
5. **Data range:** clean. There is no file, network or loader access. The imports are stdlib `datetime` (holiday arithmetic only), numpy and `engine.timeutil`. No hard-coded dates past 2024. `_holiday_days` takes its year span from the passed bars only.
6. **Card match:** clean. Symbols DE40 and STOXX50 are enforced. Parameters are `k` and `s`, both defaulting to 1.0, as on the card. The grid lives in the job, not the module. The constants 09:30 / 10:00 New York, 17:30 Amsterdam and lookback 20 are all among the card's stated fixed values. Rules checked against the card:
   - qualifying days: weekday, full NYSE session, Eurex open;
   - both bars must exist;
   - direction of M, stop `s*S`, no target;
   - time exit at 17:30 Amsterdam;
   - one trade per symbol per day.

   No card rule is missing. The extra guards `M != 0`, `S > 0` and `hold > 0` cannot change any trade for k > 0 on the grid (0.75 / 1.0 / 1.5).
7. **Prop rules:** clean. Every intent has `sl_dist = s*S > 0`. There is at most one signal bar per day and symbol: no grid, no pyramiding, no martingale. Entries are at 15:00 or 16:00 Amsterdam and the exit is at 17:30 Amsterdam. That is far from the 22:45→00:15 block and from the 2-h pre-close block for these CFDs' evening closes. Dec 24 and Dec 31 are excluded as Eurex holidays. So I expect no signals that rely on the engine to drop them.

## Notes (not failures)
- Line 67 measures `hold_ms` from the signal bar's close, but the engine counts it from the fill. The exit therefore lands at 17:30 plus the fill delay, normally seconds. That is the card's own definition ("from the signal bar's close"), and the error is not toward look-ahead. Optional fix: none needed, or ask the engine owner for an absolute exit-time field.
- The module does not assert `ctx["timeframe"] == "m15"`. On m1, m5 or m30, M (close at 10:00 minus open at 09:30) comes out the same. On h1 no 09:30 open bar exists, so it would quietly make no trades. Optional fix: `assert ctx["timeframe"] == "m15"` at the top of `intents`.
- From the card, for the gatekeeper and not the module: DE40 and STOXX50 are one exposure, and the hold overlaps IDEA-1002's window.
