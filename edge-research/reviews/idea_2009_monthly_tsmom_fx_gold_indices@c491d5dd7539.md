VERDICT: PASS

# Look-ahead re-review: IDEA-2009 monthly TSMOM (FX, gold, indices)

- Module: `<repo>/strategies/idea_2009_monthly_tsmom_fx_gold_indices.py` (commit c491d5d, unchanged at HEAD 22c1a3f).
- Card: `<repo>/ideas/cards/IDEA-2009-monthly-tsmom-fx-gold-indices.md` (v2). Since c491d5d the card has changed only in its header flag rows: d164dba and 5a10ae8 added the seen-family, data-mined, source-overlap and grid-size rows. No rule text changed.
- Interface: `<repo>/engine/STRATEGY-API.md`
- Previous review: `<repo>/reviews/idea_2009_monthly_tsmom_fx_gold_indices@806930250c9f.md` (FAIL on F1).
- I reviewed the code only. I ran no backtests and read no data or results. No IDEA-2009 rows are in the ledger or the queue.

## The earlier finding (F1: Sunday-open decision bar) is fixed
Line 60 adds `wkday = ((open_ms // _DAY) + 3) % 7 < 5`. 1970-01-01 was a Thursday, so this gives Monday = 0 to Friday = 4, which is correct. Line 61 ANDs it into `late`. The Sunday-evening bars of FX, the indices and gold can no longer be the decision bar, so a month that starts on a weekend now decides on its first weekday's 10:00–11:00 UTC bar and enters at 12:00 UTC. The card's v2 decision-bar rule says the same thing. The two notes from the last review are also done on the card: N2 (the EWMA is "demeaned") and N3 (the warm-up rules: mean starts at the first return, variance at 0, σ used only after 60 returns). Note N1, the Sunday stub days in the daily series, is now stated as a kept literal rule.

## Areas
1. **Bar timing: clean.** The exit flag is on the decision bar. Entry is set at `e = dec + 1`, and the signal uses `c[e] / c[ref]`, where `ref` is the entry bar of an earlier month. Line 68 checks only that the entry bar is in the same month. There is no shift(-k), no centred window and no `.iloc[-1]`.
2. **Full-period statistics: clean.** σ is a causal EWMA. `sig[j+1]` holds only returns up to day j+1. Line 84 (`searchsorted(dids, entry day) - 1`) picks the last UTC day strictly before the entry bar's day.
3. **Higher timeframes: clean.** Daily closes are the last h1 close of each UTC day, labelled by `(close_ms - 1) // _DAY`, which is correct for a bar ending at 00:00. Only completed days are used. Months are UTC calendar months taken from `open_ms`.
4. **Calendar and news: clean.** The module never reads the news calendar.
5. **Data range: clean.** It uses numpy only, has no file, path or network access, reads only the bars passed in, and gates entries on `open_ms >= ctx["first_ms"]` (line 76).
6. **Card match: clean.**
   - Defaults match the card: `lookback` = 12 and `k` = 2.0 (lines 44–45). Every point in the card's grid {1, 3, 12} × {1.5, 2.0, 3.0} works with the code.
   - Every fixed constant is on the card: 11:00 UTC decision time, δ = 60/61, the 60-return warm-up, √21, the 35-day backstop, the demeaned EWMA, and the mean/variance start values.
   - The trade rules match: no trade when r = 0, a month is skipped if its reference month has no entry bar, the stop is k·√21·σ·price, there is no target, and both sides trade.
   - Nothing on the card is missing from the code.
7. **Prop rules: clean.** Every entry has `sl_dist > 0`; a NaN or zero σ means no entry. There is at most one entry per symbol a month, and the monthly exit fills an hour before the re-entry, so the engine does not drop it. There is no grid and no martingale. Normal entries fire at about 12:00 UTC on weekdays, outside the 22:45–00:15 Amsterdam block.

## Notes (not leaks; no fix needed for this PASS)
- **Lines 61 and 66–68, holiday months:** if a symbol has no bar on the first weekday that closes at or after 11:00 UTC but does have an evening bar, that evening bar becomes the decision bar. This could happen on an index holiday such as 1 January with an evening-only session. The entry bar would then close in the evening, against the card's "(close ≥ 12:00 UTC)" wording. In rare cases it could also fall in the 22:45–00:15 Amsterdam entry block, which would plant an engine-dropped signal. This only affects a few holiday months per index symbol, and I did not check it against the data. Optional hardening: also require `tod[ent] >= 12h` and that the entry bar is on the same UTC day as the decision bar. Otherwise, state on the card that the bracket is descriptive.
- **Lines 35–39, warm-up count:** σ first appears once the variance has had 60 updates, which is 61 returns in total (r[0] only seeds the mean). This is one return off the card's "after 60 daily returns" under a strict reading. It can't bind with any history before 2014-11.
- **Lines 69–70:** exit flags are also set on warm-up decision bars before `first_ms`. They do nothing because no position is open then.