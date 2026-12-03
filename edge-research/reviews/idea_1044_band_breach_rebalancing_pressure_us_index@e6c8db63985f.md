## Look-ahead review: IDEA-1044 band-breach rebalancing pressure (US500, US30)

**PASS.** No future-data leak, no repainting, and the module implements the card's rules and defaults. Five small differences from the card and three notes for the gatekeeper are below; none voids a result.

**Anchored average (A17.3):** none. Only close-to-close returns between cash-close bars and a trailing 20-value standard deviation of those returns. No hold for A17.6.

Reviewed: strategies/idea_1044_band_breach_rebalancing_pressure_us_index.py (e6c8db6); card v1. Synthetic bars only (probe /private/tmp/edge-screen-20261121-2015/probe1044.py): 4 random-walk seeds, ~5 years h1 each, simulated yield released next business day 16:30 NY; 373 signals.

Probes: truncation at 55 points per seed -> output identical up to the cut; perturbing later prices (x1.37) and yields (+3) -> earlier output identical; independent re-implementation from the card, all 9 grid points, 4 seeds -> side, stop, hold identical; every signal at 16:00 NY Mon-Fri incl. US-only DST weeks; market orders, finite positive stop, no target, hold 47 h at H=2; nothing before first_ms; hand case (+5%,+5%,-6%): nothing on first breach, short on second, long on third; NaN yield 40 days / stale yield >7 days / NaN close / 6-day gap -> no signal, state reset; USTEC or m15 refused. Keys read: bars c, close_ms, open_ms; ctx symbol, first_ms, timeframe, series["dgs:DGS10"]. No tick volume.

Findings (none a fail):
- Lines 111-112: a bar with 1+B<=0 or 1+E<=0 is skipped (not on the card); unreachable on real inputs.
- Lines 99-105: NaN / non-positive close resets the state (card names only the 5-day gap and yield).
- After a missing / stale yield, the next bar is also a reset (follows from the formula, not spelled out).
- "7 days old" measured from release time (age_ms), not the as-of date: ~8 calendar days from as-of.
- Friday signals (~21% of synthetic signals) rely on the engine's pre-weekend block, as carded.

Notes for the gatekeeper:
- Signals depend on where the warm-up history starts (band state carries forward; starting a quarter later changed 8-16 of ~50 signals per seed after first_ms). Causal, not a leak, but screen, tune and walk-forward jobs must receive the same first bar to be comparable; the card does not state the start.
- Early-close days / US holidays: engine.sessions has no holidays; a 16:00 NY bar on an early-close day would be a decision bar on a stale price (only real bars can tell).
- Bond-market holidays with equities open: B is carry only that day, next change covers two days; consistent with the card.

VERDICT: PASS
