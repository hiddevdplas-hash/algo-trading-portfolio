VERDICT: PASS

# Look-ahead review: IDEA-1043 (hedgers' liquidity premium, XAUUSD / XAGUSD)

- Module: `strategies/idea_1043_cot_hedger_liquidity_premium_metals.py` at d0385f9 (identical to HEAD a738f0e; `git diff d0385f9 HEAD` on module and card is empty).
- Card: `ideas/cards/IDEA-1043-cot-hedger-liquidity-premium-metals.md` (v1).
- Method: code reading plus synthetic probes only (random-walk h1 bars on a metals week, hand-made COT report lists aligned with my own copy of the published `ctx["series"]` contract). No market data, no COT files, no `engine.series` / loader import, no backtest. Scripts: `/private/tmp/edge-screen-20261119-1415/rev-1043/probe.py`, `probe2.py`.
- **Anchored average (A17.3): none.** The only averages are a mean of 24-bar ranges (the stop) and an SD of position changes. The weekly anchor is used for timing only (first 10:00 New York bar of the week). Nothing to hold for A17.6.

## What was run (3 seeds x 2 symbols, about 22,900 bars and 215 reports each; all passed)
| test | result |
|---|---|
| Truncation: run on bars[:m] equals the full run on [:m] | 540 cut points (random plus every entry bar and the bar after), 0 mismatches |
| Future perturbation: all o/h/l/c after bar m scrambled and every report released at or after bar m's close changed | 181 points, 0 mismatches |
| One report's values changed: nothing differs before the first bar closing after its release | 75 reports, 0 mismatches |
| Independent re-build of the card's rules from the raw report list (own clock via zoneinfo), sides, stops, holds; defaults and the grid corners k 0.5 / H 52, k 1.5 / H 100 | identical on every bar |
| `o`, `c`, `vol` scaled or zeroed; `vol` removed from bars | output unchanged (not read) |
| All-NaN long, short or OI; no series history; OI release_ms differing from long / short | 0 entries each |
| One NaN report | no entry that week or the next (14-day gap) |
| DST: decision bar closes 15:00 UTC in winter, 14:00 UTC in summer, incl. the US-only weeks; at k = 0, 147 consecutive Mondays all 10:00 New York | pass |
| Tuesday fallback when Monday has no 10:00 bar; no Wednesday fallback | pass |
| first_ms: no entry before it, later entries unchanged | pass |

## Per area
1. **Bar timing: clean.** Entry is a market order from bar i's close; the stop uses h / l of bars i-23..i only (`:95`), the signal uses no price. No negative shifts, no centred windows, no `.iloc[-1]`.
2. **Full-period statistics: clean.** SD over the previous 52 recorded Q values, current excluded (`:106-109`); D over the last 20 weekday 10:00 bars (`:119`). Both trailing.
3. **Higher timeframes: clean.** None; the "24-bar range" is 24 closed h1 bars.
4. **Calendar and news: clean.** No calendar read. See note N5 on the 10:00 entry time.
5. **Data range: clean.** No file, path or date in the module; only `bars` and `ctx["series"]`.
6. **Card match: clean, with two small notes (F2, F3).** k 1.0 (0.5, 1.0, 1.5), H 76 (52, 76, 100), grid 9; fixed values 52, 4 days, 6-8 days, 20 days, 24 bars, 2 x D, 10:00, Monday / Tuesday: all on the card. Market codes and the six series names equal the card's row character for character.
7. **Prop rules: clean.** Every entry has a finite positive stop; at most one decision per New York week per symbol; no grid, no martingale.
8. **Tick volume: clean.** `bars["vol"]` never read. 8a: no anchored average (above).
9. **Context symbols: n/a** (none declared, none read). **Outside series: clean on timing, one finding for the gatekeeper (F1).** Values only through `ctx["series"]`; the three series are picked by the traded symbol's own market code (a fixed map, not a parameter). The report in force must equal the last recorded one (`:101`), be at most 4 days old at the bar's close and 6-8 days after the previous release (`:103`). Card states Legacy, futures only, commercial, contract codes, current vintage.
10. **Currency indices: n/a.**

## Release timing and revisions (checked against the engine's release rules in `engine/series.py`, code only)
- A revised week is dated at its revision date, so it is invisible until then. Probed three shapes: revised 5 days late, revised on the next report's release date, revised 19 days late. In each the module skips the affected weeks through the age or the gap rule and never forms a Q from a pair it treats as weekly when it is not. The same-release-date case gives a 14-day gap (skipped), not a hidden two-week change.
- A release exactly at a bar's close is not visible on that bar (strictly before).
- What cannot be checked here: the values themselves are current vintage, so a silently corrected week (not in CFTC's announcement list) carries the corrected number at the original release time. That is the A14 §2.3 accepted exception, not a module fault.

## Findings (none is a FAIL)
- **F1, for the gatekeeper (A14 §2.3b).** The signal is a week-on-week change against a threshold: the form A14 asks cards to avoid in favour of levels or >= 52-week percentiles. The card says so openly ("a revised week can shift a z near the threshold") and the mechanism needs the change, so I did not fail it on a "prefer" clause; the decision is the gatekeeper's. Practical point: Q is a difference of four large levels (long, short, this week and last), so the G2 stress of +-1% per position value is large against a one-week change and will move many z values across k. Expect that stress to bite harder here than on a level card.
- **F2, hidden rule (`:85-88`, `:107`).** A report with OI <= 0 gives Q = NaN, and a NaN anywhere in the 52-value history blocks entries for the next 52 reports (synthetic: 18 entries lost after one such report). Not on the card. Real open interest in gold and silver is never zero, so it should never fire. Smallest fix, card wording only: "a report with OI <= 0 gives no Q; no entry while a missing Q is in the 52-report history".
- **F3, card wording (`card:95-96`).** "No entry on a release bar" is true only because CFTC releases at 15:30; the code has no such rule. With a synthetic 09:30 Monday release (and 7 days to the one before) the module enters on that bar's close. Not a leak (the release is before the close). No change needed unless a release time other than 15:30 ever enters the store.

## Notes for the gatekeeper (questions only real data could settle are left unanswered)
- **N1, holiday-shifted releases cost two weeks each.** A release moved to Monday 15:30 makes that Monday's report 9.8 days old (skipped) and the next Friday's release only 4 days after it (gap rule, skipped). Synthetic: 2 decisions lost per shifted release. With a federal holiday on a Wednesday to Friday several times a year (Thanksgiving every year), the card's 14-20 trades a year per metal may be high. This follows from the card's stated rule; it is a trade-count point, not a mismatch.
- **N2, delayed publication is not caught by the gap rule.** When late reports come out on consecutive Fridays, the pair passes as "a normal weekly pair" although the as-of date is weeks old. Synthetic: an entry on a report 27 days old. In the engine's release table this shape appears once in the research period (the 2023 outage: as-of 2023-01-31 released 2023-02-24, as-of 2023-02-07 released 2023-03-03), so the 2023-03-06 decision can trade on a four-week-old change. The card names only the 2013 and 2018-19 catch-ups as skipped. Not look-ahead; at most one decision per metal.
- **N3, warm-up.** Reports are counted from the first bar passed in, not from the series' own history: 54 reports must be seen through the bars before the first entry. If the bars start with the period (2014-11), the first entry is about a year later, so the card's "ten years" of trades is nearer nine and the first 24-month training window holds about one year of trades.
- **N4, the stop's 24-bar window** on a Monday spans the weekend (Friday 10:00 to Monday 10:00 in clock time). As the card states ("24 h1 bars"); mentioned so the range is not read as a calendar day.
- **N5, 10:00 New York entries and news.** Every entry is sent at the 10:00 close, the release time of several US figures (ISM, for one, on a first-business-day Monday). The engine's news modes will drop those entries; the module relies on the engine for that, as the API requires. How many are dropped needs the calendar and was not counted.
- **N6, both symbols give identical signals on identical series** only in my synthetic set (same report list fed to both); real gold and silver series differ. No cross-symbol read exists in the module.
