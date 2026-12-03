VERDICT: PASS

# Look-ahead review: IDEA-3011 distant daily-shelf rejection

- Module: `<repo>/strategies/idea_3011_distant_daily_shelf_rejection.py` (commit c8d4126, unchanged at HEAD).
- Card: `<repo>/ideas/cards/IDEA-3011-distant-daily-shelf-rejection.md` (v1, unchanged since c8d4126).
- Interface: `engine/STRATEGY-API.md`.
- I reviewed the code only. I ran no backtests, read no results and read no data.

## Areas
1. **Bar timing:** clean.
   - **Day key (L59):** NY local time + 7 h, then floor to the day, so the trading day runs 17:00 → 17:00 NY.
   - **Daily ATR (L70-74):** `atr[g]` is the mean true range of days g-14 … g-1. Day g's own true range is never used for day g.
   - **Daily closes:** day g's daily close and its true range are computed, but they are only read once day g is complete (as k = g-1 in a later iteration).
   - **Same-day inputs:** only `dO[g]` (the open of the day's first bar) and, inside the bar loop (L136-167), `h[i]`, `l[i]` and `c[i]`.
   - **Intraday state:** the running high and low (`hi_so`, `lo_so`) include bar i but no later bar.
   - The module has no shift, no negative index, no centred window and no `.iloc[-1]`.
   - Truncation-safe: removing later bars cannot change a decision on day g.
   - **Pivots and their reactions (the repaint check):** clean.
     - At iteration g, the newest complete day is k = g-1. The only pivot tested is j = k-10 (L89).
     - The pivot window covers days j-3 … j+3, all ≤ k.
     - The reaction uses the lows (or highs) of days j+1 … j+10 = k. Its ATR is `atr[j+1]`, which uses the true ranges of days j-13 … j.
     - So a pivot enters the level list only after day j+10 is complete, and it is first used on day g = j+11.
     - Each j is tested exactly once, so no pivot is re-judged later.
   - **Crossing counts:** clean.
     - A new level gets its count from the closes of days j … k (L104-107).
     - Later iterations add only the pair (k-1, k) (L85-88).
     - The ordering (update the counts, then add the new levels) means no pair is counted twice and no pair is missed.
2. **Full-period statistics:** clean. The ATR is trailing (14 days). The crossing rate is expanding from day j. The zone count N is taken over the live level list. There is no percentile, z-score or full-sample normalisation.
3. **Higher timeframes:** clean.
   - Daily bars are built from the job's m15 bars with `reduceat` over contiguous day groups (bars are in time order, so `np.unique` + `return_index` is valid).
   - A daily bar is used only once its day is complete. The day's open is the open of its first bar.
   - `local_ms` only converts clocks (zoneinfo offsets); it reads no data.
4. **Calendar and news:** clean. The module never reads the calendar. The news modes are left to the engine, as the card says.
5. **Data range:** clean.
   - The module only reads `bars`, `params` and `ctx`. It has no file, network or path access and no hard-coded dates.
   - **`bars["vol"]`:** not used. The module reads only `o`, `h`, `l`, `c` and `open_ms`, so the tick-volume parking (DESIGN §5) does not apply.
   - Decisions are gated by `om[i] < first_ms` (L139). Bars before `first_ms` only update the day's touch and running-extreme state, which is correct: the first touch stays the first touch.
6. **Card match:** clean.
   - **Defaults:** M = 0.75, Nmin = 2 and T = 1.5 (L42-44) match the card's table. Every grid point ({0.5, 0.75, 1.0} × {1, 2, 3} × {1.0, 1.5, 2.0}) works with the code.
   - **Fixed constants:** all are on the card.
     - pivot legs 3, reaction window 10, reaction floor 1.0 ATR;
     - lookback 252 days, crossing-rate ceiling 0.10, tolerance 0.15 ATR, stop buffer 0.10 ATR;
     - arm window 8 bars (= 2 h on m15), time exit 6 h, warm-up 60 days, ATR length 14, 17:00 NY roll.
   - **Rules that match the card:**
     - Pivot high: highest of days j-3 … j+3 and strictly above days j-3 … j-1 (lows mirror).
     - Reaction ≥ 1.0 × ATRd(j+1).
     - Levels older than 252 days are dropped.
     - Highs and lows both count as levels.
     - N counts levels of any crossing rate.
     - Resistance is the lowest qualifying P with P - tol - open ≥ M·ATRd; support is the highest qualifying P with open - (P + tol) ≥ M·ATRd.
     - The zone is armed at the first touch.
     - The zone counts as broken once the day's high so far is above P + tol (low below P - tol for support).
     - The entry is the first bar that closes back outside the zone within 8 bars of the touch, the touch bar included (`i - touch < 8`).
     - Stop = P + tol + 0.1·ATRd - close (mirrored for a long). Target = T × stop. Hold = 6 h.
     - One trade a day (`traded_upto`).
     - No decision before 60 completed days (g < 60).
   - Nothing on the card is missing from the code, and the code has no rule the card lacks.
7. **Prop rules:** clean.
   - Every intent has `sl_dist > 0`. Since the close is below P - tol, the stop distance is at least 0.25 × ATRd. Every intent also has a target.
   - There is at most one entry per symbol per day. There is no grid, martingale or stacking.
   - Some entries can fall in blocked windows. This is a note, not a leak; see N1.

## Notes (not leaks, no fix required for a PASS)
- **N1, L136-167 (entries in blocked windows):** entries can fire at any hour of the trading day. Some intents will land where the engine drops them:
  - the bar that opens at 16:45 NY closes at 17:00 NY, inside the nightly block (22:45 → 00:15 Amsterdam);
  - the 2 h before the Friday close and before holiday closes;
  - the class-A flat at 22:45 Amsterdam, which also cuts short the 6-h hold of afternoon entries.

  The engine drops and counts these signals, which inflates the dropped-signal count. One further effect: once a rejection bar fires, `traded_upto = g` ends the day. If that intent is dropped by a block, the day has no trade even when a later bar would qualify.

  This matches the card ("first rejection", one trade a day), and the API forbids coding blocks into the module, so no fix is needed. Read the dropped count with this in mind.
- **N2, L86-88 / L106-107 (ties in the crossing count):** `np.sign` returns 0 when a daily close equals the level exactly.
  - The sequences +,0,- and +,0,+ each count as 2 crossings.
  - The card and docstring say "on the other side": +,0,- should count 1 and +,0,+ should count 0.
  - This is rare (a close exactly on an old high or low) and only makes the filter slightly stricter. It is not a leak.
  - Optional fix at the next revision: carry the last non-zero sign forward, or treat 0 as the previous side.
- **N3, L122-123 (N includes the level itself):** N always includes the level itself (|P - P| = 0 ≤ tol), so Nmin = 1 means "no cluster filter" and Nmin = 2 means at least one other level. This is consistent with the card's wording, but worth stating on the card if it is revised.
- **N4, L145-160 (both zones on one bar):** if the resistance and the support entry would both fire on the same bar, the short wins (`continue` at L156). This needs a day range of about 2 × M ATR inside one bar, so it is practically never reached.
- **N5 (no timeframe guard):** the 8-bar arm window equals 2 h only on m15, and the module never checks `ctx["timeframe"]`. Every IDEA-3011 job must declare `"timeframe": "m15"`.
- **N6 (warm-up and day definition):** the bar loader passes all bars from the first exported bar (`engine/data.py` `warmup=True`), so the 252-day level lookback is filled before the period starts. Short holiday sessions count as trading days in the ATR, the pivot legs and the 252-day count. That is behaviour, not a leak.