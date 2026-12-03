VERDICT: PASS

# Look-ahead review: IDEA-3000 price-level novelty breakout

- Module: `strategies/idea_3000_price_level_novelty_breakout.py` (last changed in 08c89c6; HEAD 73bd17c contains 6de3acc)
- Card: `ideas/cards/IDEA-3000-price-level-novelty-breakout.md` (v1)
- Interface: `engine/STRATEGY-API.md`
- Method: code reading, plus a truncation test on synthetic random-walk h1 bars (n = 4000; intents recomputed on prefixes of length
  800, 937, ... and compared with the full-series output over every returned array, for N = 240/q = 10 and N = 480/q = 5). Result:
  0 mismatches (116 and 63 entries), so no output at bar i changes when later bars are added. No backtest run; no results read.

## Findings
None blocking. Two notes, no fix required:

1. **Entries in engine-blocked windows (note, area 7).** `:70-75`: triggers fire at any hour, including inside the 2-h pre-close entry
   block and the class B pre-break window. The engine drops these and counts them. STRATEGY-API.md says never to code class rules or
   entry blocks into the strategy, so this is correct. Keep it in mind when reading the dropped-signal count: it includes triggers in
   blocked windows as well as triggers that arrive while a position is open.
2. **Tie on direction (note, area 6).** `:72`: `close == mean mid` goes short. This matches the card's "long if close(i) > mean ..., else
   short".

## Per area
1. **Bar timing: clean.** Occupancy at `:51-52` compares close(i) with low/high of bars i-j for j = 1..N (bars i-N .. i-1 only). The
   mean mid at `:57` is `cs[i]-cs[i-N]`, i.e. bars i-N .. i-1. Wilder ATR at `:18-26` is causal (uses bars <= i). `prev` at `:69` is
   pct[i-1], with a NaN pad at the front. Exit flags at `:76-78` use P(i) at bar i's close. There is no shift(-k), centred window,
   `.iloc[-1]`, forward fill or same-bar fill. The truncation test agrees.
2. **Full-period statistics: clean.** The percentile is a trailing rank against O(i-500) .. O(i-1) (`:62-65`). Warm-up is masked:
   `occ[:N]` and `pct[:N+500]` are NaN, so the first possible trigger is at bar N+501. Nothing is normalised over the whole sample.
3. **Higher timeframes: clean.** No resampling or HTF data.
4. **Calendar / news: clean.** No calendar access. News modes are left to the engine.
5. **Data range: clean.** The only import is numpy. There is no file, network or path access, and only the passed bars are read.
   Decisions are gated to `open_ms >= ctx["first_ms"]` (`:71`).
6. **Card match: clean.** The defaults are N = 480, q = 5, k = 2.0 (`:30-32`), as on the card. The grid values are supplied by the job,
   not the module. Every fixed constant is on the card's "Fixed (not tuned)" line: percentile history 500 (`:12`), exit P >= 50
   (`:13`), ATR 14 (`:14`), time exit 72 h (`:15`). The rules match the card: occupancy is the share of bars whose [l, h] contains
   close(i); ties count half (`:65`); entry is the first bar with P <= q after P > q; direction comes from the location against the
   mean (h+l)/2; market order (default otype 0); stop k x ATR(14) as a distance from the fill; exit when P >= 50; time exit 72 h. The
   card has no rule the module leaves out. Weekend flattening is left to the engine, as the card says.
7. **Prop rules: clean.** Every entry has a finite `sl_dist`, because the trigger requires a finite ATR (`:70`, `:74`). The module
   never opens a second position on its own; overlaps are dropped by the engine. There is no grid or martingale. Blocked-window entries
   are covered in note 1.

**Repainting (public-script origin): clean.** The module uses no pivots, swing levels or zigzag, and no level that is confirmed only by
later bars. Occupancy and the percentile depend only on bars <= i. The card says the TradingView source repaints within the bar. That
does not apply here, because decisions are taken on closed bars only.
