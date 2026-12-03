VERDICT: PASS

# Look-ahead review: IDEA-2006 (europe-fix-usd-reversal)

- Module: `strategies/idea_2006_europe_fix_usd_reversal.py` (last commit db5507f, clean in the working tree at HEAD 73bd17c, which has 6de3acc as an ancestor)
- Card: `ideas/cards/IDEA-2006-europe-fix-usd-reversal.md` (v1, same commit)
- Interface: `engine/STRATEGY-API.md`
- Scope: code only. I ran no backtests and looked at no results.

## Findings (none blocking)

No leak and no card mismatch. The notes below are informational. None of them needs a fix before a run.

1. **:60, `legs` value not checked.** Any value other than pre, post or both gives zero entries without an error. It is not a leak, but a typo in a job would show up as an empty run. Smallest fix (optional): `assert legs in ("pre", "post", "both")`.
2. **:70-72, timeframe assumed.** The module expects m15 bars and never checks `ctx["timeframe"]`. On m5 or m1 bars, `mod == 120` still marks the bar ending 02:00 ET, so the signal itself would not change. Optional fix: `assert ctx["timeframe"] == "m15"`.
3. **:80, :85, exit flags not gated by `live`.** Exits are set on warm-up bars too. This is harmless: no position can exist before `first_ms`.
4. **DST-gap weeks.** The windows are fixed in ET, as the card says. In the roughly 3 to 4 weeks a year when the US and European clocks differ by 5 h:
   - the 08:15 ET exit lands at 13:15 CET, an hour before the ECB 14:15 CET fix;
   - the 11:00 ET entry lands at 15:00 London, before the 4 pm WM/R fix.

   The card states the rule in ET and its Prop-fit section notes "one hour earlier" in those weeks, so the code matches the card. Card line 67 says "the engine handles the DST-gap weeks", but that only applies to class-A Amsterdam times: the engine does not shift the strategy's own windows. Wording only, no action needed.

## Areas

- **Bar timing:** clean.
  - Entries and exit flags are set at a bar's close and use only `close_ms` (clock), plus ATR from h1 hours whose end is at or before that close.
  - At :52, `searchsorted((uh+1)*HOUR, cm, side="right") - 1` picks the last hour with end <= the bar's close. For the bar ending 02:00 ET, that is the hour that bar completes.
  - Each hour's H/L/C comes only from bars inside that hour.
  - There is no forward shift, no centred window, and no `[-1]` on full-period arrays. `pc` is a backward shift.
- **Full-period statistics:** clean. The ATR is a causal Wilder recursion, seeded with the mean of the first 14 TRs of the passed history. Nothing is normalised over the whole sample.
- **Higher timeframes:** clean. The h1 bars are UTC-hour buckets built from m15 bars, and each is used only once its hour has fully closed. No h2/h4 bars are built (DESIGN 3.3 rule 4).
- **Calendar and news:** clean. The module never reads the calendar. `datetime`/`zoneinfo` are used only for the UTC-to-ET offset of each bar's own `close_ms`.
- **Data range:** clean. The module reads no file, network or path; it uses only `bars`, `params` and `ctx`. There are no hard-coded dates. Entries are gated on `open_ms >= ctx["first_ms"]` (:73).
- **Card match:** clean.
  - Entry and exit times match the card: pre leg 02:00 to 08:15 ET short, post leg 11:00 to 16:30 ET long.
  - The weekday test uses the NY date. I checked the epoch arithmetic: Monday = 0, so `< 5` means Mon to Fri.
  - The stop is k x Wilder ATR(14) on h1 built from m15, with no target.
  - The defaults are legs = both and k = 3.0. The grid {pre, post, both} x {2, 3, 4} is driven by params.
  - The only constants (`_ATR_N = 14` and the four window times) are all marked fixed on the card. Nothing on the card is missing from the code.
- **Prop rules:** clean.
  - Every entry carries a finite `sl_dist`; bars where the ATR is NaN are excluded at :75.
  - There is one direction per bar, with no grid or martingale. The legs can't overlap: the pre exit is at 08:15 and the post entry at 11:00.
  - Entries at 08:00 and 17:00 Amsterdam (an hour earlier in gap weeks) are outside the 22:45 to 00:15 entry block. They are well before the Friday cut-off, so the engine should not have to drop any of them by design.
  - News-window overlaps are left to the engine's four news modes, as the card says. No entry is placed deliberately inside a block.
