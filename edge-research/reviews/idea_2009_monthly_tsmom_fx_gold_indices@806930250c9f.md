VERDICT: FAIL

# Look-ahead review: IDEA-2009 monthly TSMOM (FX, gold, indices)

- Module: `strategies/idea_2009_monthly_tsmom_fx_gold_indices.py` (commit 8069302, unchanged at HEAD 73bd17c, which descends from 6de3acc)
- Card: `ideas/cards/IDEA-2009-monthly-tsmom-fx-gold-indices.md` (v1, status inbox)
- Interface: `engine/STRATEGY-API.md`
- Ledger / queue: no IDEA-2009 rows found, so no results exist yet and none are voided.

There are no future-data leaks. The FAIL is a card mismatch on which bar is the monthly decision bar.

## Blocking finding

**F1: card match. In months that start on a Saturday or Sunday, the decision and entry bars land on the Sunday-evening open (lines 59-60 and 65).**
`late` checks only that the bar closes at or after 11:00 UTC by time of day. All the FX pairs and index CFDs open on Sunday at about 22:00 UTC
(store `meta.json` market hours). So in a month whose day 1 is a Saturday or Sunday, the first bar of the month that counts as "late" is
the Sunday 22:00-23:00 bar. That makes it the decision bar, and the entry bar is 23:00-00:00. In winter the order fires at 00:00 UTC Monday.
That breaks two things on the card:
- The card's entry-bar rule says "the next h1 bar (**close ≥ 12:00 UTC**)". This entry bar closes at 00:00 UTC.
- The card's stated intent is "normally the first trading day; liquid for Europe, FX and the US futures session", and Prop fit says
  "Entry at ≈ 12:00–13:00 UTC on the first trading day of the month". A Sunday entry at the thin re-open, with the weekend spread, is not that.

It is also inconsistent across symbols. XAUUSD opens at 23:02, so its first Sunday bar closes at 00:00, which has time of day 0 and doesn't
count as late. Gold therefore decides on Monday at 11:00, while FX and the indices decide on Sunday night.

Size: 34 of the 122 months from 2014-11 to 2024-12 start on a Saturday or Sunday (about 28%). In those months both the signal's
numerator and its reference price (`pos`, line 72) and the fill come from Sunday-open bars. The module's docstring ("UTC time of day")
shows the literal reading was chosen on purpose, but the card contradicts it.

**Smallest fix:** require the decision bar to be on a UTC weekday. On line 60, add
`& (((open_ms // _DAY) + 3) % 7 < 5)` (1970-01-01 was a Thursday; this gives Monday = 0, checked). The decision bar then becomes
Monday 10:00-11:00 UTC, the entry fires at 12:00 UTC, and that matches the card's "close ≥ 12:00" rule and its Prop fit text. Before the
first run, reword the card's decision-bar rule to say so, e.g. "the first h1 bar on a Monday–Friday UTC day whose close is at or after
11:00 UTC". This is allowed because no result exists yet. The other option is for the card owner to state the Sunday-open reading
explicitly and drop the "close ≥ 12:00" and "12:00–13:00 UTC" wording. Either way the card and the module must agree before any run.

## Non-blocking notes (fix the card wording or accept them; neither is a leak)

- **N1, line 25 / card "each UTC day": partial Sunday days in the daily series.** Each Sunday-evening open adds a 1-2 bar "day" for FX
  and the indices, so there are about 6 daily returns a week instead of 5. The weekly variance is spread over 6 observations, so σ_daily
  comes out about 9% low (√(5/6)) and the √21 stop is about 9% tighter than "21 trading days" implies. The code follows the card's
  literal rule. Merging Sunday bars into Monday, which the weekday fix makes easy, would make the stop match its stated meaning. Your call.
- **N2, lines 33-37: demeaned EWMA.** The card says "EWMA of squared daily log returns ... as the 2012 paper". The code subtracts an EWMA
  mean, which is what the paper's formula does, but the card doesn't say it. The effect on variance is about 0.1%. Add "demeaned" to the
  card for completeness.
- **N3, lines 19, 30, 33-34, 38: warm-up constants not on the card.** `_MIN_DAYS = 60` (σ is NaN and trades are skipped before 60
  returns), variance starting at 0, and the mean starting at r[0]. These only matter if a symbol's bars start less than about 6 months
  before the first decision. At 60 days the zero start still holds δ^60 ≈ 37% of the weight, so the stop would be about 20% tight. The
  store keeps bars from the first exported bar, before 2014-11, so they very likely never bind. With lookback = 12 they can't bind at all.
  State them on the card as fixed warm-up rules.

## Per area
1. **Bar timing: clean.** The exit is at the decision bar's close and the entry at the next bar's close (`side` is set at `e = dec + 1`). The
   signal `c[e] / c[ref]` uses only the entry bar's own close and a bar from an earlier month. The month label comes from `open_ms`, and
   the `month[dec+1] == month[dec]` check looks only at the entry bar itself. There is no shift(-k), no centred window and no `.iloc[-1]`.
2. **Full-period statistics: clean.** σ is a causal EWMA. `sig[j+1]` is written only after the return that ends on day j+1 (lines 33-39).
   The lookup uses `searchsorted(dids, open_ms[e] // _DAY) - 1`, which is the last UTC day strictly before the entry bar's day (line 83),
   as the card requires. There is no normalisation over the whole sample.
3. **Higher timeframes: clean.** The daily closes are the last h1 close of each finished UTC day. The `(close_ms - 1) // _DAY` label is right
   (a bar ending at 00:00 belongs to the day before). Only days before the entry bar's day are used. Months are UTC calendar months.
4. **Calendar and news: clean.** There is no news or calendar access. `datetime64` is used only to turn the clock into months.
5. **Data range: clean.** Numpy only, no file, network or path access, only the bars passed in, and entries are gated on
   `open_ms >= ctx["first_ms"]` (line 75).
6. **Card match: FAIL (F1).** Otherwise it matches: parameters `lookback` 12 and `k` 2.0 with the defaults on the card; r = 0 means no
   trade; a month with no entry bar as reference is skipped; the stop is k·√21·σ·price; the backstop is 35 days; there is no target and
   both sides trade. The grid lives in the job, so it can't be checked in the module.
7. **Prop rules: clean.** Every entry has `sl_dist` (a NaN σ means no entry), there is at most one entry per symbol a month, and the
   monthly exit comes an hour before the re-entry, so the one-position rule doesn't drop it. There is no grid and no martingale. Entries
   fire at 12:00 UTC on weekdays, and in the Sunday case at 23:00 or 00:00 UTC (01:00-02:00 Amsterdam). None of these falls in the
   22:45-00:15 Amsterdam entry block, so there are no planted dropped signals.
