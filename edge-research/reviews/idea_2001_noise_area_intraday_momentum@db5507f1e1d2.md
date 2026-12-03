VERDICT: PASS

# Look-ahead review: IDEA-2001 noise-area intraday momentum

- Module: `strategies/idea_2001_noise_area_intraday_momentum.py` (last changed in db5507f; tree clean at HEAD 73bd17c, which is after 6de3acc)
- Card: `ideas/cards/IDEA-2001-noise-area-intraday-momentum.md` (v3)
- Interface: `engine/STRATEGY-API.md`; engine behaviour checked in `engine/kernel.py` header, `engine/rules.py` header, `cTrader-Bots/CONVENTIONS.md`
- Scope: code only. No backtests run, no results read, no data read.

## Verdict
PASS. I found no future-data leak, no repainting, no full-period statistic and no calendar or data access. Every rule on the card is implemented and the
code adds no tunable constant. Three minor notes follow. None of them makes results void. Notes 1 and 2 are things the card leaves unstated and
should be written down; note 3 is for information only.

## Per area
1. **Bar timing: clean.** At decision bar i (an m15 bar closing at t, 10:00 to 15:30 ET) the module uses only these values:
   - `c[i]`, the close of bar i;
   - `o[io]`, the open of the 09:30 bar, which is earlier the same day (`i < io` is skipped, line 73);
   - `prev_close`, the 16:00 close of an earlier day. It is only updated after the current day's decisions (lines 93-96);
   - `moves[t][-N:]`, past days only. Today's moves are appended after today's decisions (lines 89-92).
   There is no `shift(-k)`, no centred window, no `.iloc[-1]` on full arrays and no forward fill. `past[-N:]` (line 77) is a trailing slice of earlier days. The
   intent is applied at bar i's close and goes live from the next tick (kernel).
2. **Full-period statistics: clean.** σ(t) is a trailing mean over the last N days per time of day, with today excluded (lines 75-77). Nothing is normalised over
   the sample.
3. **Higher timeframes: clean.** There is no resampling. The 09:30 open, the decision closes and the 16:00 close all come from the job's m15 bars and are keyed by NY
   local day and minute. `_local_ms` (lines 27-34) looks up the UTC offset per UTC hour. US DST changes fall on whole UTC hours, so the conversion is exact.
   stdlib `datetime` / `zoneinfo` are used only for this clock conversion.
4. **Calendar and news: clean.** The news calendar is not read. The engine applies the news modes.
5. **Data range: clean.** The module reads no files, uses no network and has no date literals. It reads only the `bars` dict and `ctx["first_ms"]`, and decides only on bars with
   `open_ms >= first_ms` (line 76).
6. **Card match: clean, with notes 1 and 2.**
   - Decision grid 10:00-15:30 every 30 min (line 24); fixed on the card.
   - σ(t) formula.
   - Upper = max(Open, prior close)·(1+mσ) and Lower = min(Open, prior close)·(1−mσ) (lines 78-79).
   - Entries on close > Upper and close < Lower (lines 83-86).
   - Exit flags: long on close < Upper, short on close > Lower (lines 81-82).
   - Reversal: on a long whose bar closes below Lower, the exit flag and the sell intent are on the same bar. Stop-and-reverse is supported (kernel header line 42, CONVENTIONS line 25).
   - Stop `s·m·σ(t)·Open` (line 88).
   - Time exit on the bar ending 16:00 ET (lines 93-95).
   - Defaults N=14, m=1.0, s=1.0 match the card (lines 38-40).
   - The only hard-coded constants are 09:30, 16:00 and the 30-min grid. The card lists all three as fixed.
   - The short-side reversal (short with close > Upper gets `exit_short` and side = +1) is the symmetric case of the card's two-sided rule.
7. **Prop rules: clean, with note 3.** Every entry carries `sl_dist` (line 88). There is one position per symbol (the engine drops intents while busy). There is no grid and no martingale.

## Notes (minor, no fix required for PASS)
1. **Cash holidays and half days (the card does not cover them).** The card says "09:30 ET cash open", "prior cash close" and "previous N trading days". The module
   defines a day as any NY day that has an m15 bar opening at 09:30, or one closing at 16:00 (line 65). On US holidays where the CFD (futures) still trades a
   short morning session (MLK, Presidents', Memorial, Independence, Labor, Thanksgiving Day), the module does three things:
   - takes the 09:30 futures price as "Open";
   - trades the decision bars that exist;
   - adds those quiet holiday moves to σ(t) history. For the next N days this narrows the bands at the morning times.
   On half days (Black Friday, Christmas Eve, July 3) there is no 16:00 bar. So `prev_close` for the next session falls back to the last full day's 16:00
   close, not the 13:00 cash close (lines 93-96; the docstring says this, the card does not). Whether this affects any day depends on IC's holiday bars,
   which I did not read. Engine A8 flats the position 5 min before the session close, so there is no overnight carry.
   Smallest fix: add one line to the card that says "trading day = any day with a 09:30 ET m15 bar; prior close = the last 16:00 ET bar". That writes down the
   current behaviour and needs no code change. The alternative is to skip days with no 16:00 bar, which changes the code. Either choice must be committed before
   the first run, and the card is still `inbox`.
2. **σ history per time of day.** `moves[t]` (lines 89-92) skips any day that has no bar closing at t, so σ(t) is the mean over the last N days that have that
   bar. This is the same as the card's rule on complete data and differs only around data gaps or half days. Writing it on the card together with note 1 would be enough.
3. **Intents the engine drops.**
   - In winter (EST), on Fridays, the decision bars at 15:00 and 15:30 ET (20:00 and 20:30 UTC) fall after the FTMO 19:50 UTC block. Entries there are
     left for the engine to drop. The card states this (Prop fit) and STRATEGY-API forbids coding blocks into the module, so it is correct.
   - While a position is open, every further decision bar beyond the band emits a same-side intent, which lands in `dropped_busy`. This is by design, because
     the module cannot see its own position.
   - Read both counters (`blocked_entry`, `dropped_busy`) with this in mind. They are not evidence of a fault.
