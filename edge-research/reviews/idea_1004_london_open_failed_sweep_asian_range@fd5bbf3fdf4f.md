VERDICT: PASS

# Look-ahead review: IDEA-1004 London-open failed sweep of the Asian range (re-review after the fd5bbf3 fix)

- Module: `<repo>/strategies/idea_1004_london_open_failed_sweep_asian_range.py`. It was last changed in fd5bbf3 and is the same at HEAD 90d6df6.
- Card: `<repo>/ideas/cards/IDEA-1004-london-open-failed-sweep-asian-range.md` (v2).
  - Since fd5bbf3 only the A11.3 flag rows changed (5a10ae8): `seen family` no, `data-mined` no, `source overlap` yes, `grid size` 27. No rule, parameter or grid changed.
- Interface: `engine/STRATEGY-API.md`.
- Prior review: `reviews/idea_1004_london_open_failed_sweep_asian_range@a8f53dd1ad6e.md` (FAIL on the two-edge sweep wording).
- I reviewed the code only. I ran no backtests and read no results or data. I found no IDEA-1004 rows in `ledger/` or `queue/`.

## Status of the prior findings
- **Finding 1 (blocking, card match): resolved.**
  - Card v2 now reads "if both edges have been swept by bar `i` (on earlier bars or on bar `i` itself), no trade that day."
  - The code does exactly this at lines 75-79: it updates `hi`/`lo` with bar i, then sets `up, dn`, and `if up and dn: done = True` before any signal check.
- **Finding 2 (timeframe guard): resolved.** Lines 46-47 raise an error unless `ctx["timeframe"] == "m15"`, and the card v2 says so.
- **Finding 3 (time exit counted from the fill): informational, unchanged.** Line 83 sets `hold = (EXIT - m) * MIN`, so the exit lands at 12:00 London plus the bar-close-to-fill delay. This is not a leak.

## Areas
1. **Bar timing:** clean.
   - The Asian range comes from bars closing 00:15 → 07:00 London (lines 70-72) and is complete before the first decision bar, which closes at 07:15.
   - The sweep extreme uses bars closing 07:15 → i, including bar i's own high/low (line 75), all known at bar i's close.
   - Entry is a market order at bar i's close, live from the next tick.
   - ATR is a causal Wilder recursion over bars ≤ i (lines 28-38).
   - No shift(-k), no negative indexing, no centred window, no `.iloc[-1]`, no forward fill.
2. **Full-period statistics:** clean. Nothing is normalised, ranked or averaged over the whole sample.
3. **Higher timeframes:** clean. Only m15 is used (now enforced), with no resampling. `local_ms` is a zoneinfo offset on the bars' own `close_ms` and nothing else.
4. **Calendar and news:** clean. The module never reads the news calendar.
5. **Data range:** clean.
   - The module reads only `bars`, `params` and `ctx`, with no file, network or path access and no hard-coded dates.
   - Decisions are gated on `open_ms >= first_ms` (line 80). Daily state builds from warm-up bars.
6. **Card match:** clean.
   - Defaults are T 120, f 0.5, b 0.5 (line 13), the same as the card's parameter table.
   - The grid {60,120,180} × {0.5,0.75,1.0} × {0.25,0.5,1.0} = 27 matches the `grid size` row. Every T value gives a sweep end on a 15-minute boundary.
   - The rules match the card:
     - symbols EURUSD / GBPUSD;
     - London clock;
     - Asian range 00:15 → 07:00 by close;
     - sweep window 07:15 → 07:00 + T;
     - signal: extreme past the edge and close strictly inside the range;
     - v2 two-edge rule;
     - first qualifying bar only, at most one trade per symbol per day;
     - no trade if the close is at or past the target (that bar is skipped and a later bar may still qualify, consistent with "first bar that qualifies");
     - target = swept edge ∓ f × range;
     - stop = (extreme − close) + b × ATR(14) Wilder m15;
     - time exit at 12:00 London;
     - Monday–Friday by London date (`(d+3)%7 >= 5` drops Sat/Sun, since epoch day 0 is a Thursday), no holiday filter.
   - Hidden constants: ATR length 14, the 00:15 / 07:00 / 12:00 clocks and m15 are all listed as fixed on the card.
   - **`bars["vol"]`:** not used anywhere in the module.
7. **Prop rules:** clean.
   - Every intent has `sl_dist > 0`. For a short, hi > Asian high > close, plus b × ATR > 0; the long is the mirror.
   - Every intent also has `tp_dist > 0`.
   - There is at most one intent per symbol per day: no grid, no martingale, no stacking.
   - Entries fall at 07:15–10:00 London, outside the class-A flat and pre-close blocks, so no signal relies on the engine to drop it. News blocks are left to the engine, as the API requires.

## Notes (not leaks, no fix required)
- **No Asian-bar completeness check (L73):** if Asian bars are missing (a data gap), the range is built from fewer bars and comes out narrower. This is a data-quality edge case, not look-ahead.
- **Stop and target are distances:** the kernel applies them from the actual fill, so the real levels shift by the close-to-fill gap (and the spread for longs). This is the API's design and matches the card's "1 R = that distance".