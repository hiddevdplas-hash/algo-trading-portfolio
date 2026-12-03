# Look-ahead review: IDEA-3012 (strategies/idea_3012_hour_open_deviation_fade_fx.py @ 46bfa18, card b2a4630)

VERDICT: PASS. No future-data leak, no repaint; every rule, default and fixed constant in the code is on the card. Truncation check on a
synthetic random walk (3% of bars removed, two parameter sets, four cut points): 0 mismatches. Every intent carries a stop; intents only
on bars opening at :00, :15, :30. No market data read.

Notes (no fail):
1. No expiry_ms returned: a pending order lives to the next bar's close in the array; if an intraday m15 bar is missing, an order from a
   :30 bar outlives its hour (card: "no order outlives its hour"). Optional fix: expiry_ms = 900_000 (identical where bars are contiguous).
2. Target tp_dist = k*D from the fill, not from the limit level; equals the anchor up to fill improvement (gaps). Buy limits from bid bars
   fill on the ask (engine convention). Optional card wording line.
3. Module quotes three times an hour around the clock and while a position is open; the engine drops / blocks these (correct per API);
   expect large dropped / blocked counts.
4. Small guards not on the card: d <= 0 or non-finite D -> no decision; close equal to the limit level skipped; first bar's TR = h - l.

Per area: bar timing, full-period stats, higher timeframes, calendar/news, data range, card match, prop rules, tick volume (not read),
context symbols / series / currency indices (none): clean.
