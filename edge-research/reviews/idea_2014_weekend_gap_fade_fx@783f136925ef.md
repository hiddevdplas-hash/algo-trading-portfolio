**PASS** — IDEA-2014 weekend-gap fade FX: no look-ahead, no repaint, and every rule, constant and default matches card v2.

Reviewed: `strategies/idea_2014_weekend_gap_fade_fx.py` (783f136, unchanged since) against `ideas/cards/IDEA-2014-weekend-gap-fade-fx.md` (v2, 640800c). Synthetic bars only: a two-year m15 random walk on an FX calendar (2019–2020, NY 17:00 close and reopen, injected weekend gaps), plus hand-made edge cases. No market data, `runs/` or `ledger/` was read.

Classification for A17: not an anchored average. The only average is D, a mean of daily ranges used for the stop, not a price average since an anchor.

## Findings (none is a fail)
1. **Stale docstring** — `idea_2014_weekend_gap_fade_fx.py:1` says "card v1"; the card is v2. Card v2 changed no rule, parameter, grid or symbol, so the code is current. Editing the line would mean a new module commit; I would leave it.
2. **"Complete" weekday is by date, not by bar count** — `:70-75, :105`. A weekday counts toward D once its local date is before the reopen date and its last bar is before the reopen bar. The first, partial day of the bar history and any day with a data hole therefore count as complete. This only reaches the first 20 weekdays of history, and the 20-day minimum (`:107`) already blocks trades in the first four weeks. No fix needed; an optional card note.
3. **Reopen on a Monday** — `:89, :101`. If the reopen bar itself opens on a Monday at or after 00:15 Amsterdam, the entry is at that bar's own close. This is what the card says (Monday rule plus "first bar whose close is ≥ 00:30"). The gap uses only that bar's open, so it is not a leak.
4. **Exit flags set every week** — `:95-98`. The Monday 22:30 flags are set whether or not there was a trade, and also before `first_ms`. Harmless: they close nothing when flat, and entries are guarded by `first_ms` at `:102`.
5. **Unknown `both_sides` values** — `:85`. Any value other than 1 behaves as 0. The card's grid is {0, 1}, so this is fine.

## Notes for the gatekeeper (only real bars could settle; not answered)
- **Bid-side gap:** g is measured on bid bars (O = bid open of the reopen bar, F = bid close on Friday). The Sunday reopen spread is wide, so a bid-only gap is biased downward: positive gaps are understated and negative gaps overstated. This matters most for the `both_sides` = 1 buy leg and the 0.0005 threshold. The card does not say bid or mid.
- **Late entries after a data hole:** the entry is the first bar closing at or after 00:30, so a hole around 00:30 moves it later in the day (06:45 in my synthetic test). This is as the card states; how often it happens is a real-data question.
- **Trade counts and zero-intent risk** were not assessed.

## Per area
1. **Bar timing: clean.** The gap uses `o[i]` and `c[i-1]`, and the entry bar j is at or after i. D uses only days whose last bar is before i. On three parameter sets, 140 prefix cuts each gave identical outputs on the shared range. Scaling all OHLC after each entry bar by 1.37 changed nothing up to that bar.
2. **Full-period statistics: clean.** No normalisation or ranking; D is a trailing 20-day mean, matched an independent recomputation to 1e-12 on every entry.
3. **Higher timeframes: clean.** Daily ranges are built from closed m15 bars of fully past Amsterdam dates.
4. **Calendar and news: clean.** The module reads no calendar.
5. **Data range: clean.** Imports `datetime`, `zoneinfo`, `numpy` only; no file, loader or path access and no date constant.
6. **Card match: clean.** Defaults `gap_min` 0.0010 and `both_sides` 0 (`:48-49`) equal the card's. Constants: break ≥ 24 h, entry 00:30 Amsterdam, exit 22:30 Amsterdam, 20 weekdays for D, stop 1.0 × D, backstop hold 24 h — all card "fixed" items. Sell on g ≥ `gap_min`, buy on g ≤ −`gap_min` only when `both_sides` = 1, no target, no hidden filters.
7. **Prop rules: clean.** Finite positive stop on every intent; at most one intent per reopen; no grid or martingale; every synthetic entry outside the 22:45 → 00:15 block, including US-only DST weeks; exit 22:30 before the class A flat; non-Monday reopens gave no entry and no exit flag.
8. **Tick volume: clean.** `bars["vol"]` is never read.
8a. **Anchored averages: not applicable.**
9. **Context symbols and outside series: not applicable.**
10. **Currency-strength indices: not applicable.**

**NaN handling: clean.** A NaN reopen open, Friday close, or inside the D window each gave no entry. Inputs of 0, 1, 2 and 5 bars ran without error.

VERDICT: PASS
