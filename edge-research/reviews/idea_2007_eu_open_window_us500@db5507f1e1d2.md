VERDICT: PASS

# Look-ahead review: IDEA-2007 (US500 EU-open window)

- Module: `strategies/idea_2007_eu_open_window_us500.py` (last change db5507f; HEAD 73bd17c, descends from 6de3acc)
- Card: `ideas/cards/IDEA-2007-eu-open-window-us500.md` (v1)
- Interface: `engine/STRATEGY-API.md`
- Reviewed by reading the code only. Nothing was run and no results were looked at.

## Verdict
**PASS.** I found no future-data leak, no repainting and no card mismatch. One advisory (A1) is a definition the card leaves
ambiguous. It is not a leak, but it changes what the vol filter measures. I recommend clarifying it on the card (a v2 card, or an
addendum) **before the first run**, while no result exists.

## Areas
1. **Bar timing: clean.** Entries sit on the m15 bar whose *close* is 01:30 ET (`mod == _ENTRY_SECOND`, line 98) or 23:30 ET
   (line 96). `side` is set at that bar and goes live on the next tick. `lr` (line 85) uses c[i] and c[i-1] only. There is no
   `shift(-k)`, no negative index, no centred window and no `.iloc[-1]`. The exit flag sits on the bar closing 03:30 ET (line 99, 115-117).
   - Night vol for session D uses bars closing in (18:00, 23:30] ET on D-1 (line 89-93). In the `full` window the entry bar
     (closing 23:30) is the last bar in the sum, and it is closed at decision time. In the `second` window the vol is about 2 h old. Both are known.
   - The weekday test `((D + 3) % 7) < 5` (line 105, 116) is right: epoch day 0 was a Thursday, so it keeps Mon-Fri. It is calendar
     arithmetic on D, not a read of the exit bar.
   - DST: `_local_ms` (line 37-44) looks up the offset per UTC hour of `close_ms`. Changes happen on hour boundaries, so this is exact.
     The duplicate 01:30 bar on fall-back day is on a Sunday, which is never traded.
2. **Full-period statistics: clean.** The median is over `past[-60:]` (line 109). `v` is appended only *after* the decision (line
   113-114), so tonight's value is excluded. The Wilder ATR is a forward recursion seeded with the SMA of the first 14 h1 TRs (line 59-62).
   Warm-up history before `first_ms` feeds both, which is allowed.
3. **Higher timeframe: clean.** h1 bars are grouped by the UTC hour of `open_ms` (line 51-55). The mapping
   `searchsorted((uh+1)*HOUR, close_ms, 'right') - 1` (line 63) takes the last hour whose *end* is at or before the bar's close. At the
   01:30 ET entry the 01:00-02:00 hour is excluded and 00:00-01:00 is the latest one used. ET-UTC offsets are whole hours, so UTC hours = ET hours.
4. **Calendar / news: clean.** No calendar is read. The engine applies the news modes.
5. **Data range: clean.** No file, network or path access, and no dates. stdlib `datetime` / `zoneinfo` are used only to convert the
   clock of the passed bars (allowed).
6. **Card match: clean** (see A1-A2).
   - The `window`, `vol_filter` and `k` defaults match the card (second / on / 1.5).
   - Fixed values match the card: 60-night median, ATR 14 on h1, window edges 18:00 / 23:30 / 01:30 / 03:30 ET.
   - Card rules are all present: Mon-Fri only, strict "above" median, stop = k x h1 ATR of closed hours, exit flag at 03:30 ET, no target.
   - There are no hidden tuning constants.
7. **Prop rules: clean.**
   - Every entry has `sl_dist = k*atr`, and bars with NaN ATR are skipped (line 106, 112).
   - There is at most one entry per session, long only, with no grid or martingale.
   - Entries at 23:30 / 01:30 ET are 05:30 / 07:30 Amsterdam (04:30 / 06:30 in the DST-gap weeks). That is well outside the 22:45-00:15
     block, so no entries rely on the engine dropping them.

## Advisories (not a FAIL)
- **A1: the gap return is included in night vol** (line 85, 89). `lr` is close-to-previous-close. The first bar after the daily
  break therefore carries the 17:00 -> 18:15 ET reopen return, and **Sunday's first bar carries the whole weekend gap**. That inflates
  Monday sessions' vol. It probably makes Mondays pass the filter almost always and lifts the 60-night median for the other days.
  - The literal card text ("m15 log returns of the bars closing after 18:00 ET") supports the code. The paper's 18:00-23:30 measure
    likely excludes the gap. The card does not settle it.
  - Smallest fix: write the choice on the card before the first run. If the gap should be excluded, use `log(c/o)` for the
    first bar of each evening (or for bars whose `open_ms` is not the previous bar's `close_ms`).
- **A2: unknown `window` values run as `second`** (line 71, 95). Any string other than "full", e.g. a typo, silently runs the
  default. Smallest fix: `raise ValueError` for values outside {second, full}.
- **A3: a missing 03:30 bar leaves the trade open** (line 99, 115). If the 03:30 ET bar is missing, the trade runs until the class-A
  flat or the stop, and the next day's entry is dropped and counted. This should be rare; just note it if the dropped-signal count looks off.
  The exit flag is set on every weekday 03:30 bar whether or not a position is open. That is harmless for a long-only module.
