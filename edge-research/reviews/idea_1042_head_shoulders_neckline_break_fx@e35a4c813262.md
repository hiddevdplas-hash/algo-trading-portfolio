VERDICT: PASS

# Look-ahead review: IDEA-1042 head-and-shoulders neckline break (FX, h1)

- Module: `strategies/idea_1042_head_shoulders_neckline_break_fx.py` at e35a4c8 (unchanged on main a738f0e).
- Card: `ideas/cards/IDEA-1042-head-shoulders-neckline-break-fx.md` v1 (only the two source-overlap rows changed in 233c611).
- Synthetic bars only (t(4) random walks with 8 sub-steps per bar, hand-made patterns). No market data, engine loader or runner touched. No repo file edited.
- **Anchored average (A17.3): none.** The only average is a trailing 50-bar mean of the true range (ranges, not prices; rolling, not anchored). The neckline is a line through two confirmed pivots, not a regression or mean since a session / day / week anchor. No fade toward anything: the trade is a break away from the neckline. Nothing for the gatekeeper to hold under A17.6.

## Tests run (scripts in `/private/tmp/edge-screen-20261119-1415/rev-1042/`)
| test | result |
|---|---|
| Truncation: 8 walks x 30,000 h1 bars; about 140 cut points each (random, plus every entry bar and the bar after it); prefix output vs full output | identical on every prefix |
| Future perturbation: all o/h/l/c after bar m rescaled at random, 40 values of m per walk | output up to bar m identical |
| Reads of `vol`, `o`, `close_ms` (dict that raises on access) | never read |
| Hand-made top: pivots 83 / 96 / 124 / 150 / 162, H5 confirmed at bar 167 | entry at 174, the first close below the neckline (173: 1.10606 >= 1.10584; 174: 1.10566 < 1.10586); stop = P5 + 0.1 ATR (1.11056) and target = neckline - head (1.09486) both match an independent calculation; hold 24 h |
| Close above P5 after confirmation, then a break | no entry |
| One bar closing more than 1 ATR below the neckline | no entry, pattern dropped |
| Neckline tilt > 0.5 head; shoulders differing > 0.5 head | no entry (and an entry just inside the 0.5 tolerance) |
| Mirror (price -> K - price, h/l swapped) | same bars, sides flipped, equal stop distances |
| `first_ms` | no entry before it; a pattern that breaks in warm-up is consumed, not re-used |
| Wrong symbol, k <= 0, H <= 0 | ValueError |

## Per area
1. **Bar timing: clean.** ATR, zigzag state, pivot confirmation, neckline, gap, stop and target at bar i use bars <= i only; a pivot enters the list at its confirmation bar. Market order at bar i's close, so no bar-t high / low fill. No `shift(-k)`, negative indexing, centred window or `.iloc[-1]`.
2. **Full-period statistics: clean.** `np.cumsum` is used only to form the trailing 50-bar window.
3. **Higher timeframes: clean** (h1 only, no resampling).
4. **Calendar and news: clean** (never read).
5. **Data range: clean** (no file, path, date or engine import; numpy only).
6. **Card match: defaults, grid and fixed constants match** (k 3 with 2/3/4; H 24 with 12/24/48; ATR 50; tolerance 0.5 x head; 1 ATR gap; 0.1 ATR stop buffer; four symbols; h1). Findings F1-F5 below are wording gaps, none a leak.
7. **Prop rules: clean.** Every intent has a finite positive stop; one armed pattern at a time, one decision per pattern; no grid or martingale. The module codes no entry blocks (as STRATEGY-API requires), so entries in blocked windows are dropped by the engine and counted there.
8. **Tick volume: clean** (`bars["vol"]` never read). 8a: no anchored average (above).
9. **Context symbols / outside series: clean** (card says none; `ctx` is read only for `symbol`, `timeframe`, `first_ms`).
10. **Currency indices: clean** (none declared, none read).

## Findings (none blocks; F1-F3 are best settled by one card line before the first run)
- **F1, module lines 114 and 122 (zigzag turn).** At a turn the new swing's opposite extreme is set to the confirmation bar's own high / low only. The card says the next swing tracks "the highest high since the last low pivot". Highs between the new low extreme and the confirmation bar are therefore ignored when no new low follows. Measured against a literal-card reference: 0 of 12,676 pivots and 0 of 752 entries differ at k = 3; 0 at k = 4; 40 of 23,206 pivots and 2 of 1,417 entry bars at k = 2. Smallest fix: card wording ("after a turn, the opposite extreme is tracked from the confirmation bar on"); or in code, seed `opp` with the max high / min low over `opp_i+1 .. i`.
- **F2, lines 109 and 117.** "The lowest low after the high" includes the low of the high's own bar (needed when a pivot is made and confirmed on the same bar). Literal "strictly after" differs on 4 of 12,676 pivots at k = 3 (0 entries), 126 of 23,206 pivots and 5 of 1,417 entry bars at k = 2. Smallest fix: card wording ("from the high's own bar on").
- **F3, lines 135 and 139 (armed window).** Armed on bars i .. i + (t5 - t1) inclusive, i.e. width + 1 bars; the card's "for as many bars as the pattern is wide" reads as width bars. Verified on a hand-made case: an entry is taken at confirmation + width, none at + width + 1. No entry differed on the walks. Smallest fix: card wording ("through bar i + (t5 - t1)", as the module docstring already says).
- **F4, hidden choices not on the card (all in the "fewer trades" direction):** line 106, the zigzag always starts as an up swing at the first bar with an ATR, so pivots depend on where the warm-up history starts (determinism is unaffected); line 69, a pattern with t4 <= t2 is dropped; line 156, an entry whose target distance (head - gap) is <= 0 is dropped silently (never happened on the walks); line 152, a break inside warm-up consumes the pattern.
- **F5, line 49 (NaN handling).** A single non-finite h / l / c value makes the cumulative sum NaN, so the ATR is NaN for every later bar and the module emits nothing for the rest of the series (synthetic check: 14 entries after the bar on clean data, 0 with one NaN close). Fail-safe, not a leak, but it would silently cut a symbol's history short, and the runner's ZERO INTENTS guard only catches a symbol with no intent at all.

## Notes for the gatekeeper (not settled here: real bars would be needed)
- Whether the store's h1 bars of the four symbols contain any non-finite OHLC value (F5). If none, F5 is moot.
- How often F1-F3 bind on real h1 FX bars (gappier than a t(4) walk); on synthetic bars they are nil at the defaults and under 0.5 % of entries at k = 2.
- Trade count: this review's walks gave about 20 entries per symbol-year at the defaults (k = 2: 37; k = 4: 13), long share 0.50, against the card's 12-16; the difference is the walk's construction and says nothing about real bars.
- The stop distance is measured from the signal bar's close; the fill is on the next tick, so the stop level sits off P5 + 0.1 ATR by the close-to-fill difference (the engine's convention for market orders).
