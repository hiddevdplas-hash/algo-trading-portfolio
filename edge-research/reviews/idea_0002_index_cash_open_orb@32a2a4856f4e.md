# Look-ahead review: strategies/idea_0002_index_cash_open_orb.py @ 32a2a48 (card IDEA-0002 v2)

Reviewer: lookahead-reviewer (2026-11-17 23:15 screen run). Code read only; no data read, nothing run.

## Blocking finding

**`strategies/idea_0002_index_cash_open_orb.py:93-94`: unstated rule (check 6).**

```python
if not w > 0:
    continue
```

- A day with W = 0 is dropped before `past_w.append(w)` (line 96), so it is not a "counted day" and never enters the 20-day median.
- The card: a day counts when a bar opens exactly at the cash open and the range's last bar closes at open + `R`. No W > 0 condition,
  so a W = 0 day is counted and feeds the median of the next 20 days.
- Flat-quote opens (holidays, frozen feed) are exactly the degenerate days the skip rule is about; if they occur, the skip threshold on
  later days and which days trade differ from the card.
- **Smallest fix:** delete lines 93-94. Safe: a W = 0 day is counted and still does not trade (`0 >= 0.25 * median` is False when the
  median is positive); the stop distance stays strictly positive (`c - orh + s*w > 0` when `c > orh`; short symmetric).
- Alternative: keep the guard and add "a day with W = 0 is not counted" to the card as a dated line before the first run.

## Non-blocking findings
- Line 1: the docstring still says "card v1" (line 4 says v2). Change to v2 in the same commit.
- Line 59: `SS.local(sym, om)` on `open_ms` (the API example uses `close_ms`) is correct here; the close minute is computed against the
  same day (lines 64-66), so a bar ending at local midnight reads 1440. No change.
- Entries the engine drops (report only): on early-close days (e.g. US half days closing 13:00 NY), entries up to 12:00 can fall in the
  2-hour pre-close block (a handful of days a year). Normal-day entries are outside the 22:45 → 00:15 Amsterdam and Friday blocks.
  News windows left to the engine's modes.

## Clean, per area
1. Bar timing: ORH / ORL from range bars closed before any entry bar (line 99 `lmin >= or_end`); signal on `c[j]` at its own close; no
   negative shift / centred window; only bars with `open_ms >= first_ms` get intents.
2. Full-period statistics: median over `past_w[-20:]`, earlier days only; today's W appended after the comparison.
3. Higher timeframes: m5 only (raises otherwise); no resampling.
4. Calendar and news: not read.
5. Data range: no file / network / path access; only `bars`, `ctx`, `engine.sessions`.
6. Card match: clean apart from lines 93-94. Defaults `R` = 30, `s` = 1.0 match; 0.25 and 20 are the card's fixed skip rule; `_LAST`
   equals the card's table (UK100 11:00, DE40 12:00, JP225 11:30, US 12:00); cash open / close from `engine.sessions` for all six
   (JP225 15:30 from 2024-11-05); range bars in [open, open + R) with exact-open bar and last bar closing at open + R required; first
   close beyond ORH / ORL by the last-entry time, one trade a day; stop `c - ORH + s*W` / `ORL + s*W - c`; exit on every bar of the
   exchange day ending at or after the dated cash close; no target.
7. Prop rules: positive `sl_dist` on every intent; at most one entry per symbol per day; no grid / martingale.
8. Tick volume: `bars["vol"]` not read.
9. Context symbols / outside series: none, as the card says.
10. Currency-strength indices: none.

VERDICT: FAIL
