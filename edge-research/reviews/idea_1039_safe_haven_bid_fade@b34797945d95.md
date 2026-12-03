# Look-ahead review: IDEA-1039 safe-haven bid fade

**PASS.** No future data, no repaint, no tick volume, and the code matches the card v1 rule for rule. Four notes for the gatekeeper below; none is a leak.

- Module: `strategies/idea_1039_safe_haven_bid_fade.py` (last commit b347979)
- Card: `ideas/cards/IDEA-1039-safe-haven-bid-fade.md` (v1, last commit 513b391)
- Probe script (synthetic bars only, outside the repo): `/private/tmp/edge-screen-20261118-1415/1039/probe.py`

**Anchored average (8a) classification:** not an anchored average. The module uses close-to-close log returns between successive US cash-close bars and a trailing 250-observation SD of those returns. There is no mean, median, EMA or regression of prices since any anchor, and no fade toward an average, so there is nothing to hold for A17.6.

## What was run (synthetic h1 random walks, hand-built context arrays)
- **Independent rebuild:** a from-the-card reimplementation matched the module exactly on `side`, `sl_dist` and `hold_ms` — 6 seeds × 2 symbols × 3 parameter points, 1,280 intents.
- **Prefix invariance:** output on bars `[:cut]` equals the full run's first `cut` rows at 25 random cuts.
- **Future perturbation:** rescaling all traded and context closes and scrambling `age_ms` after the cut changes nothing before it.
- **Clock:** every intent sits on a bar closing at 16:00 New York, Monday–Thursday, at 20:00 UTC in summer and 21:00 UTC in winter.
- **NaN and stale context:** five cases on the decision bar (NaN with `age_ms` -1, `age_ms` one hour, `age_ms` -1 alone, NaN close with `age_ms` 0, NaN traded close) all gave no intent on that bar.
- **Fields read:** `bars` → `c`, `open_ms`, `close_ms` only; `ctx` → `symbol`, `timeframe`, `first_ms`, `context`; context → `US500` only, fields `c` and `age_ms` only.

## Findings per area
1. **Bar timing: clean.** Signal, stop (`2 × sh × c[i]`, line 87) and hold use only closes at or before bar i. The SDs (lines 76–77) are taken before the current day's returns are appended (lines 89–90), so they are "the previous 250". It is a market order with no price level.
2. **Full-period statistics: clean.** Trailing lists only, `[-250:]`, at least 200 before any signal.
3. **Higher timeframes: clean.** The "daily" return is built from h1 bars at their own close, with no resampling.
4. **Calendar and news: clean.** No calendar read.
5. **Data range: clean.** No file, loader or path access; the only import is `engine.sessions`, a static table.
6. **Card match: clean.** Every value is on the card: `k` 1.5 and `H` 48 with the 3 × 3 grid; haven floor 0.5 SD, window 250 with 200 to start, stop 2 SD; 4-day chain limit, Monday–Thursday entries, Fridays in the history; `age_ms == 0` and finite, haven sign per symbol, both entry sides. Guards not on the card are all benign: prices > 0, SD > 0, symbol and timeframe checks, and `open_ms >= first_ms` (required by the API).
7. **Prop rules: clean.** Every intent carries a finite positive stop, at most one intent a day per symbol, no grid or martingale. 16:00 New York is 22:00 Amsterdam (21:00 in the DST-gap weeks), outside the 22:45–00:15 block.
8. **Tick volume: clean.** `bars["vol"]` is never read (confirmed with a spy dict).
9. **Context symbols (A14): clean.** Only `ctx["context"]["US500"]`, by constant name; never an order price, stop, target, parameter or grid axis. Index i and the previous decision index only; the day is labelled by the traded bar's close, but only where `age_ms == 0`. Staleness and NaN: `age_ms == 0` and finite, exactly as the card says. Outside series: none declared, none read.
10. **Currency indices: clean.** None declared, none read.

## Notes for the gatekeeper (not fails)
- **N1, multi-day return after a skipped day (lines 66–74):** when a decision bar is skipped, the next day's R_e and R_h span 2–4 days but are divided by the daily SD, so the trigger is easier to hit. In the probe, blanking 43 signal bars produced 18 intents elsewhere. This follows the card's text ("previous decision bar", "a hole or stale bar skips the day"). The multi-day returns also enter the SD history.
- **N2, US holidays (card line 25, needs real bars, unanswered):** the card says a US holiday's 16:00 CFD bar "is used as it is". If the US500 CFD is already shut at 16:00 New York on holidays or early closes, `age_ms` is not 0, the day is skipped, and N1 applies to the next day. Card and code agree on the rule; only the card's description of what happens on holidays may be wrong.
- **N3, 4-day limit is 96 hours, not 4 calendar days (line 29, line 69):** Friday → Tuesday across the November clock change is 97 hours, so the chain restarts there. Smallest alignment would compare `x["day"]` differences (≤ 4); not recommended now.
- **N4, pre-close block (needs real trading hours, unanswered):** an entry at 16:00 New York falls in the engine's pre-close block on days when XAUUSD or USDCHF close early; those intents are dropped by the engine and counted as dropped signals.

VERDICT: PASS
