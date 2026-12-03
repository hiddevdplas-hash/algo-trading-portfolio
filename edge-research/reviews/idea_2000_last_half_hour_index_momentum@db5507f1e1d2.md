VERDICT: PASS

# Look-ahead review: IDEA-2000 last-half-hour index momentum

- Module: `strategies/idea_2000_last_half_hour_index_momentum.py` (last changed in db5507f; same at HEAD 73bd17c, which is a descendant of 6de3acc)
- Card: `ideas/cards/IDEA-2000-last-half-hour-index-momentum.md` (v3)
- Interface: `engine/STRATEGY-API.md`; kernel exit handling checked in `engine/kernel.py` (lines 267-293); entry blocks in `engine/rules.py`

## Areas

1. **Bar timing: clean.** The signal bar is the m15 bar whose `close_ms` is 15:30 local (US) or 17:00 local (EU50) (L61-66). S at L75 uses `c[i]`
   (the signal bar's own close, known at its close) and `prev_close` from the cash-close bar of an earlier day. `prev_close` is set at L90 only
   after day d's signal is computed, so the current day's close is never used. The order goes live from the first tick at or after the
   signal bar's close (API). The exit flag at the 16:00 / 17:30 bar (L87-89) closes at that bar's close in the kernel. There is no `shift(-k)`,
   no negative index into the future, no `.iloc[-1]` and no forward fill. The ATR (L37-46) is a trailing Wilder recursion that uses only
   bars at or before i.
2. **Full-period statistics: clean.** sigma = sample sd of the last 60 S values in `hist`, taken *before* today's S is appended (L76-77,
   L86): a trailing window that excludes today, as the card says. The `first_ms` gate is at L78. No whole-sample normalisation.
3. **Higher timeframes: clean.** Only the job's m15 bars are used. The day and minute-of-day keys come from `close_ms` turned into local
   time (L27-34). The offset is looked up per UTC hour, which is exact because US and EU clock changes fall on UTC hour boundaries.
   `datetime` / `zoneinfo` are used only to convert the bars' own timestamps.
4. **Calendar and news: clean.** No calendar access. News modes are left to the engine.
5. **Data range: clean.** No file, network or loader access, no paths and no dates. Only `bars`, `params` and `ctx` are read.
6. **Card match: clean.** The symbols and their cash closes (US500 / USTEC 16:00 New York, EU50 17:30 Frankfurt time) match the card, as do
   the ROD signal (prior cash close to the bar ending 30 min before the close), z = S / sd(60 previous trading days), the entry (long z >= q,
   short z <= -q, market), the stop (k x ATR(14) of m15 at the entry bar), the time exit at the cash-close bar with no target, and the
   defaults q = 0.5 and k = 1.5 (L50-51). Every hidden constant (`_SIGMA_DAYS` 60, `_ATR_N` 14, `_LEAD_MIN` 30) is a fixed value stated on
   the card. The grid lives in the job, not the module. No card rule is missing, and the module has no rule the card lacks.
7. **Prop rules: clean, with a note.** Every non-zero `side` gets a finite `sl_dist` (L84-85; `atr` is checked for NaN at L78, and k > 0 at
   every grid point). There is at most one entry per symbol per day, with no grid, no martingale and no extra positions. Class flats and
   blocks are left to the engine, as the API requires.

## Findings (none blocking)

- **N1 (prop rule 7, dropped-signal count). L80-85.** The module emits US entries at 15:30 ET on every day, including those inside the engine's
  2-h pre-close block (`engine/rules.py` `preclose_blocks`). That covers Friday entries before the weekend close (winter for certain;
  summer too if the engine finds the CFD's Friday close at or before 21:30 UTC) and days before holiday closures. The card says this
  ("Reported, not worked around") and the API forbids coding blocks into the strategy. The engine will drop these and count them, so the
  dropped-signal count for this idea is inflated by design and should be read that way. No code fix is needed or allowed.
- **N2 (card ambiguity, not a leak). L66-67, L74.** "Cash close" is taken from the CFD's bars at a fixed local clock time. On days when
  the underlying cash market is shut or closes early but the CFD still prints bars at 15:30/16:00 ET or 17:00/17:30 CET, the module treats
  those CFD bars as the cash session. Examples: EU50 on Eurex holidays such as 1 May or 24/31 Dec, if the CFD trades; US half-days, if the
  CFD trades past 13:00 ET. On days with no cash-close bar, `prev_close` carries over from the last day that had one, which matches the
  module docstring ("previous trading day that has one"). The card's wording ("previous trading day") is silent on holidays. If the
  lane wants it explicit, the smallest fix is one line on the card before the first run stating that sessions are defined by the CFD's
  bars at those clock times, with no exchange-holiday calendar. That is a wording issue, not a look-ahead issue.

No future data, no repainting and no rule that differs from the card.
