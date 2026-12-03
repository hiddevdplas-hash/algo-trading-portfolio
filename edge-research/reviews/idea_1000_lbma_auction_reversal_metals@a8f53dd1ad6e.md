VERDICT: PASS

# Look-ahead review: IDEA-1000 LBMA auction reversal (metals)

- Module: `strategies/idea_1000_lbma_auction_reversal_metals.py` (last commit a8f53dd; reviewed at HEAD 73bd17c, which descends from 6de3acc)
- Card: `ideas/cards/IDEA-1000-lbma-auction-reversal-metals.md` (v1)
- Interface: `engine/STRATEGY-API.md`, `engine/kernel.py` (hold_ms, entry blocks), `engine/data.py:90` (close_ms = open_ms + tf)

No blocking findings. Three notes below (none is a leak or a card mismatch).

## Areas
1. **Bar timing: clean.** Bars are keyed by their London close minute (`:43-46`). The decision bar `i0` is the m15 bar closing at t0, which
   holds the auction start (10:30-10:45 gold, 12:00-12:15 silver). `r` uses `c[i0]` and `c[iL]`, both closed at or before t0 on the same day
   (`:58`). The stop uses `c[i0]` (`:64`). The intent sits on `i0` and goes live on the next tick. No shift(-k), negative indexing on
   full arrays, centred windows or ffill. The full-period `idx` dict is only looked up for same-day bars at or before t0.
2. **Full-period statistics: clean.** `D` is the mean of the last 20 entries of `hist` (`:57`). Today's |60-min move| is appended only after
   today's decision (`:66`), so D uses strictly previous trading days. The warm-up before `first_ms` only feeds `hist`. Entries are gated
   on `oms[i0] >= ctx["first_ms"]` (`:56`).
3. **Higher timeframes: clean.** None used. m15 bars come from the engine (open_ms label, close_ms = open_ms + 15 min).
4. **Calendar / news: clean.** No news calendar is read. UK bank holidays come from published rules computed in code (`:128-138`), which is a
   no-trade block, not an entry trigger. I checked the output for 2014-2024 against the known England and Wales dates: correct, including
   2020-05-08, 2022-06-02/03, 2022-09-19, 2023-05-08 and the Christmas/New Year substitutes. The weekday test `(d+3)%7 >= 5` is correct
   (day 0 = Thursday).
5. **Data range: clean.** Nothing is read except `bars` and `ctx`. No file or network access and no `~/cAlgo/Exports` path. `datetime`
   and `engine.timeutil` are used only for clock and holiday arithmetic. `_holiday_days` builds holiday dates for max year + 1 (2025) from
   rules. That is arithmetic, not data, and those dates are never matched to bars past the period.
6. **Card match: clean.** Symbols XAUUSD/XAGUSD. t0 is 10:45 / 12:15 London. `r` is over `L`. `D` is 20 days x a fixed 60-min window. The
   trade fires if |r| >= k*D, as a market order against r, one per symbol per day. The stop is s*D*price and there is no target. Gold
   exits at 12:45 London. Silver exits at min(13:15 London, 08:25 NY), computed from the NY clock at the decision bar
   (normal weeks: 60 min; DST-gap weeks: 10 min, so the exit is at 08:25 NY). UK holidays and weekends are skipped and Fridays are allowed.
   Defaults are L=60, k=1.0, s=1.5. Every L grid value (30/60/90) is a multiple of 15 and lands on an existing bar. The constants
   (`D_DAYS`=20, `D_WIN`=60, the clock times) are all listed on the card as fixed values. Nothing on the card is missing from the code.
7. **Prop rules: clean.** Every intent has a stop. There is at most one intent per symbol per day, with no grid or martingale. The entry
   times (11:45 / 13:15 Amsterdam) are outside the nightly and pre-close entry blocks.

## Notes (non-blocking)
- **N1 `:104-122` dead code.** `_us_closed`, `_us_early` and `_obs` are defined but never called (`intents` passes only `_uk_closed`).
  They hold a hard-coded date (2018-12-05) and could be mistaken for a US-holiday filter that the card does not state. They are harmless
  as they stand. Smallest fix: delete them in the next version of the module (a module change needs a new commit before any job).
- **N2 silver in DST-gap weeks vs the engine's news windows (A6: T-6 to T+6).** The engine opens the 08:30 NY window at 08:24 NY, one
  minute before the card's 08:25 NY exit. In the news modes that flatten, those silver trades close one minute early, at the window
  start. In the same weeks, silver's entry (12:15 London = 08:15 NY) falls exactly on ADP's 08:15 ET release (`US_ADP` is in
  `engine/news_far.json`). On a gap-week ADP Wednesday, that entry is inside a news window and the engine drops it. That happens about
  0-2 times a year, so the dropped-signal count barely moves. This is not a strategy bug (news handling belongs to the engine), but the
  gatekeeper should know. If an exact "clear of 08:30" exit was intended, the cap would be 08:23 NY. That is a card change for a future
  version, not this run.
- **N3 hold_ms runs from the fill tick** (`kernel.py:192`), not from the bar close as the module docstring says. In London hours that is
  seconds of difference, so it does not matter.
