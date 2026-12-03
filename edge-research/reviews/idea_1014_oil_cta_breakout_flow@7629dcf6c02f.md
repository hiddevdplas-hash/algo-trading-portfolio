VERDICT: PASS

# Look-ahead review: IDEA-1014 oil CTA breakout flow

- Module: `strategies/idea_1014_oil_cta_breakout_flow.py` (last changed in 7629dcf; reviewed at main 73bd17c, which contains 6de3acc)
- Card: `ideas/cards/IDEA-1014-oil-cta-breakout-flow.md` (v1)
- Interface: `engine/STRATEGY-API.md`, plus `engine/timeutil.py` (`local_ms`), `engine/rules.py` (blocks), `engine/runner.py` (ctx)

## Per-area verdicts
1. **Bar timing:** clean. The only price used is `c[i]` of the h1 bar whose `close_ms` is 15:00 New York (l.41-44). The order is decided at that bar's close and filled from the next tick. No `shift(-k)`, no centred window, no `.iloc[-1]`, no forward fill. The channels `P[j-N:j]` and `P[j-1-N:j-1]` (l.52-53) and the vol window `P[j-20:j] / P[j-21:j-1]` (l.58) end at or before `P_d`, and the vol window excludes today, as the card says.
2. **Full-period statistics:** clean. Every statistic is a trailing window of daily `P`s. `local_ms` is a per-element clock conversion (the stdlib zoneinfo inside timeutil only builds the DST transition table).
3. **Higher timeframes:** clean. The daily series is a pick of one closed h1 bar per New York day (`mnt == 900` on `close_ms`), with no resampling. A day without that bar has no `P`, as on the card. The weekday formula `(day + 3) % 7` maps epoch day 0 (Thursday) to 3, so it is correct.
4. **Calendar / news:** clean. No calendar is read. Entries come only from prices.
5. **Data range:** clean. Only the passed `bars` and `ctx` are read: no file, network or Exports access, and no hard-coded dates. Decisions are gated on `oms[i] >= ctx["first_ms"]` (l.50), which the runner also enforces.
6. **Card match:** clean, apart from the two small notes below.
   - Parameters `N` 20, `H` 2, `s` 1.5 match the card's defaults (l.14). The grid is not coded, which is right: it belongs in the job.
   - The fixed values (15:00 NY clock, `VOL_DAYS` 20, no target) are the card's stated fixed values.
   - The rest matches the card: fresh-break logic with its mirror, Monday-Thursday only, one bar a day (so at most one intent a day), `hold_ms = H * 24 h` from the fill, market order, and no Friday flat in code (the engine applies it).
   - Warm-up `j >= max(N+1, 21)` is exactly what the two definitions need.
7. **Prop rules:** every intent has `sl_dist > 0`. There is one market order at a time, with no grid, martingale or pyramiding; overlapping signals are left to the engine's one-position rule. One area needs checking before the job runs; see finding O1.

## Findings

**O1 (check before submitting; card-level, not a code defect): Brent entries may all fall inside the engine's 2-h pre-close entry block.**
- `engine/rules.py:134` `preclose_blocks` blocks entries in `[close - 2 h, close)` before **every** market break of 2 h or more, the regular daily break included.
- DESIGN A8.6 and LOG.md:747 say XBRUSD has a regular daily break of 2 h or more.
- If Brent's daily close in the ticks is at or before 17:00 New York, the block starts at or before 15:00 NY. Every XBRUSD intent, which goes live on the first tick at or after 15:00:00 NY (module l.43, card "Clock"), would then be dropped as `blocked_entry`.
- The card's prop-fit reasoning only mentions the 22:45 Amsterdam block.
- I did not read data to confirm the close time, because the review rules allow no data reads.
- The same mechanism hits XTIUSD on Thursdays (and the other Mon-Thu days) before a holiday closure, such as Good Friday or Christmas Eve. Those are a few drops a year, and the strategy cannot avoid them without a calendar.
- This does not bias any result, but it can halve the "30-50 a year" trade count and inflate the dropped-signal count.
- Smallest fix: before the first job, the engine owner reports XBRUSD's regular daily close in New York time.
  - If that close is 17:00 NY or earlier, the lane adds a dated card change before any result: move the clock (e.g. the bar ending 14:00 NY), or drop XBRUSD.
  - If it is 18:00 NY or later, no change is needed.

**N1 (minor, no action needed): stop base.**
- Line 63 sizes the stop as `s * D * P[j]` (the bar's bid close).
- The card says "`s` x `D` x entry price from the fill".
- The distance must be fixed at decision time, so the close is the only usable stand-in for the entry price. The difference is the spread or first-tick move, under 1% of the stop distance.
- Optionally reword the card: "x the 15:00 bar's close".

**N2 (minor, no action needed): an unstated guard.**
- `if D <= 0: continue` (l.60) is not on the card.
- It only fires if 21 identical daily prices occur, which does not happen in real oil data.
- It prevents a zero-distance stop, so it is harmless.

## Verdict
PASS on look-ahead, repainting and card match. The open item is O1: an operational card or engine-hours issue to resolve before the job is submitted. It does not invalidate this code.
