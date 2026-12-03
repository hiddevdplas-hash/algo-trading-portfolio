VERDICT: PASS

# Look-ahead review: IDEA-3001 European cash-open breakaway gap

- Module: `strategies/idea_3001_eu_cash_open_breakaway_gap.py` (last commit 08c89c6, clean in the working tree)
- Card: `ideas/cards/IDEA-3001-eu-cash-open-breakaway-gap.md` (v1, commit 08c89c6)
- Interface: `engine/STRATEGY-API.md`
- Repo HEAD at review: 73bd17c (contains 6de3acc)
- Method: code read only. No backtest run, no results looked at.

## Areas

1. **Bar timing: clean.** The intent sits on `ent = ii[w-1]`, the w-th cash bar. It uses only `o[ii[0]]` (the 08:00 open), `l/h[ii[:w]]` (bars up to and including `ent`) and `c[ent]` (lines 70-77). All of these are known at `ent`'s close. `hist_ph`, `hist_pl` and `ranges` are updated only after the day's decision, at lines 86-88, so PH / PL / R20 come only from finished earlier sessions. There is no `shift(-k)`, no centred window, no `.iloc[-1]` and no forward fill. The exit flag (line 51) sits on the bar whose close is 16:30 London, decided at that close.
2. **Full-period statistics: clean.** R20 is a trailing mean of the 20 previous counted sessions (`ranges[-20:]` before the append). Nothing is normalised over the whole sample.
3. **Higher timeframes: clean.** The module does no resampling. The "session" high and low are built from finished m15 bars of a finished earlier day only.
4. **Calendar and news: clean.** The module never reads the calendar. News modes are left to the engine.
5. **Data range: clean.** The module has no file, network or loader access and no dates. Its only import besides numpy is `engine.timeutil.local_ms`, which converts clocks with zoneinfo and reads nothing. It decides only on `om[ent] >= ctx["first_ms"]` (line 72). Bars before that are warm-up only.
6. **Card match: clean.**
   - Defaults match the card: g = 0.1, w = 2, t = 0.
   - The fixed constants are all declared on the card as fixed: the 08:00 / 16:30 London session, R20 over 20 sessions and the 0.1 × R20 stop buffer.
   - The rules match the card:
     - a day counts only if its first cash bar is at 08:00 (line 65);
     - PH / PL come from the previous counted session;
     - the gap and hold tests are strict (`>` and `<`), as the card says;
     - entry is at the w-th bar's close;
     - the stop distance is `close − PH + 0.1 × R20` (short: `PL + 0.1 × R20 − close`);
     - the target is `t × dist` when t > 0;
     - there is at most one intent per day per symbol.
   - The warm-up gate `len(ranges) >= 20` and the `r20 > 0` guard follow from the card's definition of R20. They are not new rules.
7. **Prop rules: clean.**
   - Every intent carries `sl_dist`. It is always > 0.1 × R20 > 0, because the hold test puts the close beyond PH / PL.
   - There are no grids and no martingale, and the module emits at most one intent per day.
   - Entries fall between 08:00 and 09:00 London (09:00-10:00 Amsterdam). That is outside the 22:45-00:15 block and outside any 2-h pre-close block for the DE40 / UK100 hours, so no entries rely on the engine to drop them.

## Notes (no fix required)

- **Exit with a target set:** the card's Exit line ("target ... (if t is set); otherwise exit flag at 16:30") can be read as "no cash-close exit when t > 0". The module always sets the 16:30 exit flag, so with t > 0 the trade leaves at the target or at the cash close, whichever comes first. This matches the card's Prop fit ("flat by 16:30 London", "holds 15 min - 8 h") and the parameter table ("0 = none, hold to cash close"). I read it as the intended behaviour. The lane may want to reword the Exit line in a later card version, not now.
- **Actual stop level after the fill:** the engine measures `sl_dist` from the fill, which is the next tick at ask for longs. The actual stop is therefore `fill − dist`, not exactly `PH − 0.1 × R20`. The card defines the stop by this same distance, so the module matches the card.
- **Bars missing from the data:** "the first w cash bars" means the first w bars that exist after 08:00. If the 08:15 bar were missing, the hold test would run on 08:00 and 08:30. Likewise, if the 16:15 bar is missing, no 16:30 exit fires and the engine's class-A flat at 22:45 Amsterdam applies. Both are edge cases on m15 index data, and both read the card literally.
- **PC:** the card defines PC (the prior session's close) but no rule uses it, and the module doesn't compute it. This is consistent.
