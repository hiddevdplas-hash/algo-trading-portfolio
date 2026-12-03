# Look-ahead review: IDEA-1036 TPO single-print zone traverse (US500, USTEC, UK100)

**PASS.** No future-data leak, no repaint, no tick volume, and no card mismatch that changes a trade.

**Not an anchored average (check 8a):** no A17.6 hold needed. The module builds a per-session TPO count profile (bars per price bin) and R20, a mean of the previous 20 session *ranges*. Nothing averages prices since a session, day or week anchor, and nothing fades toward a mean.

- Module: `strategies/idea_1036_tpo_single_print_zone_traverse_index.py`
- Card (v1): `ideas/cards/IDEA-1036-tpo-single-print-zone-traverse-index.md`
- Scratch probes (synthetic random walks only, no market data touched): `/private/tmp/edge-screen-20261118-1415/1036/probe.py`, `probe2.py`

## What the probes showed
- **Causality:** on 3 symbols with 60 random cut points each, output on a truncated prefix equalled the full run, and so did output after replacing every bar past the cut with noise. 0 mismatches.
- **Card reimplementation:** independent rules from the card (clocks from `zoneinfo`, not `engine.sessions`). Sides, stop and target distances matched on all 442 entries compared (US500 and UK100, 4 seeds, 3 (z, s) pairs, random missing bars, 12 removed days per series).
- **Entry anatomy:** entries only on Mon–Fri session bars, closing 10:00–15:00 New York or 08:30–14:30 London in the sample (code allows up to 15:30 London); at most 1 entry per local day; every entry has a finite positive stop and target, and `hold_ms` ends exactly at the cash close; market orders only.
- **DST:** exit flags at 16:00 New York in the US-only DST weeks; UK100 at 16:30 London.
- **`first_ms`:** no intent before it; intents after it identical to a full-history run.
- **Volume:** output unchanged with random `vol` and with the `vol` key removed.

## Per area
1. **Bar timing: clean.** Open of the first bar of d + 1 used only at that bar's close (lines 112–116); entry at `c[i]` at bar i's close (123–134); profile of d built only on its last bar (138–150), first used next local day; `ranges[-R_SESS:]` trailing.
2. **Full-period statistics: clean.** R20 = mean of the previous 20 counted session ranges; session d's range appended after its zone is computed (line 151).
3. **Higher timeframes: clean.** m30 only.
4. **Calendar and news: clean.**
5. **Data range: clean.** Only `numpy` and `engine.sessions` imported.
6. **Card match: clean.** Minor notes, none a fail:
   - Line 61: tie-break measures distance from the zone **midpoint** to the last close; the card says only "nearer the session's last close". No trade differs for equal-length non-overlapping zones; exact tie → lower zone (unstated). Optional card note.
   - Lines 74–79: guards raising on wrong symbol / timeframe / z ≤ 0 / s < 0; unreachable on the grid.
   - Lines 130 and 108: dead guards.
   - Lines 125 and 135: a signal on a warm-up bar before `first_ms` still spends the zone (matches "one trade per zone").
7. **Prop rules: clean, one item.** Entries up to the bar closing 15:00 New York, Fridays included (line 124); the card says so (FTMO Friday index cut-off, nothing coded). Engine drops them as blocked signals; a dropped intent still spends the zone (line 135).
8. **Tick volume: clean.** TPO card (price × time); no A13 twin needed.
8a. **Anchored averages: not applicable.**
9. **Context symbols and outside series: clean.** None.
10. **Currency indices: clean.** None.

## Notes for the gatekeeper (only real bars could settle these)
- **Holidays and early closes:** not stated on the card; `engine.sessions` has no holiday table. A full holiday carries the zone to the next session with bars. On an early-close day entries can still fire; with no `m == c_min` bar there is no exit flag, `hold_ms` runs to the nominal 16:00, and the session neither counts nor feeds R20.
- **Friday 15:00 New York bar:** how many intents land in engine entry blocks.
- **NaN bars:** a NaN in `h` or `l` of a counted session raises `ValueError` in `_zone` (line 48); a job would crash if the store ever passed NaN OHLC.
- **Trade count:** synthetic walk ≈ 9 entries a year per symbol at the defaults, against the card's ≈ 12–14 synthetic figure. Thin, as the card flags.

VERDICT: PASS
