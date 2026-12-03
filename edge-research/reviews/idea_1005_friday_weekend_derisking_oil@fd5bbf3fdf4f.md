VERDICT: PASS

# Look-ahead re-review: IDEA-1005 (Friday weekend de-risking, oil)

- **Module:** `<repo>/strategies/idea_1005_friday_weekend_derisking_oil.py`. Last changed in fd5bbf3. HEAD is 90d6df6 and the working tree is clean for this file.
- **Card:** `<repo>/ideas/cards/IDEA-1005-friday-weekend-derisking-oil.md`, v2 (2026-11-14). It is clean in the working tree.
- **Interface:** `engine/STRATEGY-API.md`.
- **Prior review:** `reviews/idea_1005_friday_weekend_derisking_oil@a8f53dd1ad6e.md`, which was a FAIL on findings F1, F2 and F3.
- **What I did:** I read the code only. I ran no backtests and read no data or results. No IDEA-1005 rows exist in `ledger/` or `queue/`.

## How the prior findings were resolved
- **F1, line 54 (fixed).** The line is now `if ip is not None:`. Only a missing `E` bar on the previous Friday blocks the trade, which is what card v2 says. The fd5bbf3 diff for the module is exactly this one line plus the docstring.
- **F2 (fixed on the card).** Card v2 now says: "US exchange closures and early-close days ... on every weekday are not counted in `D_d`, and a holiday or early-close Friday gives no `r_w` of its own". The code matches:
  - Line 49 `continue`s on every `hol` day before anything is appended to `dd_hist` or `rw_hist`.
  - A holiday or early-close Friday can still serve as the previous-Friday base, because line 53 looks up the bar directly. The card's v2 text allows this.
- **F3 (fixed).** The docstring at lines 4–7 now matches the code.

## Areas
1. **Bar timing: clean.**
   - The clock is `close_ms` converted through `engine.timeutil.local_ms`, which uses zoneinfo offsets only.
   - At the `E` bar the decision uses only:
     - `c[ie]`;
     - the previous Friday's `c[ip]`;
     - `rw_hist`, which holds only earlier Fridays (today's |r_w| is appended at line 64, after the decision);
     - `dd_hist`, which holds only earlier days (today's 16:00 move is appended at line 66, after the decision).
   - There is no use of h or l, no `shift(-k)`, no centred window and no full-array `[-1]`.
   - The weekday formula `(d + 3) % 7` is right: 1970-01-01 was a Thursday.
2. **Full-period statistics: clean.** `D_w` is the trailing mean of the last 26 valid |r_w|. `D_d` is the trailing mean of the last 20 counted days. Both are built in a forward loop.
3. **Higher timeframes: clean.** There is no resampling. The weekly return comes from two closed m15 `E` bars.
4. **Calendar and news: clean.** The news calendar is never read. The holiday and early-close sets come from published NYSE rules (lines 70–131, unchanged since the prior review checked them for 2014–2024), and they only block trades.
5. **Data range: clean.**
   - The module reads only `bars`, `params` and `ctx`. It has no file, network or path access.
   - The only hard-coded date is 2018-12-05.
   - Decisions are gated on `oms[ie] >= ctx["first_ms"]`.
   - **`bars["vol"]` is not used anywhere.**
6. **Card match: clean.**
   - Symbols XTIUSD and XBRUSD (enforced at line 33), New York clock, Fridays only.
   - Market order against r_w; trade if `|r_w| >= k*D_w`.
   - Stop `s*D_d*c[ie]`, no target.
   - Time exit at 16:00 NY through `hold_ms = (960 - E) min`, which gives 6.5, 5.0 and 3.5 h across the grid.
   - Fixed constants 26 Fridays, 20 days and 16:00 NY are all on the card.
   - The grid is 3 × 3 × 3 = 27, which matches `| grid size | 27 |`.
   - The `Dw > 0` and `Dd > 0` checks are safety guards, not parameters.
7. **Prop rules: clean.**
   - Every intent has `sl_dist > 0`.
   - There is at most one intent per symbol per Friday: no grid, no martingale.
   - Entries are at 09:30–12:30 NY on Fridays. Both symbols close about 17:00 NY, or 15:59 NY on some winter Fridays for Brent (engine owner's measurement), so every entry is more than 2 h before the close. None of them relies on the engine to drop it.

## Defaults and parameter keys the module expects
- `DEFAULTS = {"E": 660, "k": 1.0, "s": 1.5}`. These match the card's defaults: 11:00 NY, 1.0 and 1.5.
- **`E` must be passed as an int: minutes after midnight, New York, for the bar's close time.** The card's grid 09:30 / 11:00 / 12:30 becomes **570 / 660 / 750**.
  - A float such as 660.0 is accepted, because line 32 applies `int()`.
  - A string such as `"11:00"` raises a ValueError.
  - A value that is not on a 15-minute boundary silently never trades.
- **`k` and `s` are floats.** Their grids are k ∈ {0.5, 1.0, 1.5} and s ∈ {1.0, 1.5, 2.0}.
- No other keys are read. Extra keys are merged in but ignored.

## Notes (not failures, no fix required)
- **The encoding of `E` is not on the card.** The card writes clock times, and only the module docstring says "minutes after midnight". Jobs must use 570 / 660 / 750. Adding that line to the card is optional.
- **No timeframe guard** (carried over from the prior review). The module never checks `ctx["timeframe"]`, so every IDEA-1005 job must declare `"timeframe": "m15"`. Optional fix: `if ctx["timeframe"] != "m15": raise ValueError(...)`.
- **Brent winter Fridays with a 15:59 NY close.**
  - The engine's class-A flat at close − 5 min (rules.py lines 5 and 35) exits the trade at about 15:54 NY, before the 16:00 hold exit. It never carries over the weekend.
  - `D_d` on those days uses the close of the 15:45–16:00 bar, which is the 15:59 tick.
  - Both effects are causal and small. It would be worth stating on the card next to the existing Brent notes.
- **Lines 62 and 63.** The stop distance is computed from the bid close `c[ie]` rather than the fill price. The hold time runs from the fill, so the exit falls at 16:00 NY plus the fill delay. Both are causal and follow the API's design.
- **Missing bars.** Days without both an `E` bar and a 16:00 bar are silently left out of `D_d`. That is a reasonable reading of "trading days" and not a leak.