VERDICT: PASS

# Look-ahead review: IDEA-2004 (Tokyo-fix gotobi, USDJPY)

- Module: `strategies/idea_2004_tokyo_fix_gotobi_usdjpy.py` (last change c3069e9; HEAD 73bd17c, which descends from 6de3acc; tree clean)
- Card: `ideas/cards/IDEA-2004-tokyo-fix-gotobi-usdjpy.md` (v1)
- Interface: `engine/STRATEGY-API.md`, kernel event order in `engine/kernel.py` docstring
- Method: I read the code. I also ran two checks on synthetic data only, with no data store or ledger reads and no backtest:
  (a) settlement-day output for Jan to Mar 2016; (b) a truncation test showing `_h1_atr_at` on bars[:k] equals the full-array value at k-1 (0 mismatches over 49 cuts, with data gaps inserted).

## Findings by area
1. **Bar timing: clean.**
   - Long entry is at the close of the bar where `cmin == 55 - lead` (e.g. 00:40 for lead 15). Long exit flag is at the 00:55 close. Short entry is at the 00:55 close and its exit flag at the 01:10 close.
   - Every value is known at the decision bar's close. There is no `shift(-k)`, no centred window, and no `.iloc[-1]`.
   - The h1 ATR uses only UTC hours whose end `(h+1)*HOUR <= close_ms` (line 79). So the hour that contains the entry bar is never used. The truncation test confirms this.
   - The long exit and the short entry share the 00:55 tick. The kernel allows this: an exit then a new entry on the same tick, the stop-and-reverse case in the kernel docstring.
2. **Full-period statistics: clean.**
   - The ATR is Wilder-recursive from the start of history, with an SMA seed on the first 14 hours. It is trailing only.
   - `cday.min()/max()` (lines 102-103) only sets the date range for building the calendar set. Whether a day is a settlement day depends on its date alone.
3. **Higher timeframes: clean.**
   - h1 bars are built from m5 bars grouped by UTC hour of `open_ms`, and an hour is used only once it has fully closed.
   - High, low and close come from that hour's own m5 bars. Hours missing from the data are simply absent, which is consistent.
4. **Calendar and news: clean.**
   - No news calendar is read.
   - The gotobi and month-end calendar is pure date arithmetic (stdlib `datetime.date`), computable from the date alone, as the card requires.
   - Checked on 2016 dates:
     - Jan 10 (Sun) moves to Jan 8.
     - Jan 30 (Sat) and month-end Jan 31 (Sun) both move to Jan 29.
     - Feb 20 (Sat) moves to Feb 19.
     - Feb 30 does not exist and is skipped; Feb 29 is the month-end.
   - The UTC date at 00:25-00:55 is the Tokyo date, since JST = UTC+9 with no DST.
   - Japanese public holidays are not modelled. This is the card's own stated approximation, noted in the module docstring.
5. **Data range: clean.** No file, network or path access; no `~/cAlgo/Exports`; no hard-coded dates. Only the bars passed in are used.
6. **Card match: clean.**
   - Parameters: `lead` (default 15), `short_leg` (off) and `fridays` (off) match the card. The grid {5,15,30} x {off,on} x {off,on} is handled.
   - Hidden constants match the card's "Fixed" line:
     - `_FIX_MIN = 55` (the fix at 00:55 GMT);
     - `_SHORT_END_MIN = 70` (short leg 15 min);
     - `_ATR_N = 14` and `_STOP_ATR = 1.0` (stop 1 x h1 ATR(14)).
   - Rules on the card that are implemented:
     - settlement days: 5/10/15/20/25/30, rolled back to the preceding weekday, plus the last weekday of the month, plus Fridays if `fridays = on`;
     - m5 decision bars; time exits with no target;
     - a stop on each leg.
   - Nothing extra is in the code, and nothing on the card is missing.
7. **Prop rules: clean.**
   - Every entry has `sl_dist = ATR > 0`; bars where ATR is still NaN are skipped.
   - At most one position at a time: the long ends on the tick where the short starts. No grid and no martingale.
   - Entries fall at 00:25-00:55 UTC (01:25-01:55 Amsterdam in winter, 02:25-02:55 in summer). That is outside the 22:45-00:15 Amsterdam block and nowhere near a pre-close block. No entry relies on the engine to drop it.
   - Entries are gated on `open_ms >= ctx["first_ms"]` (line 106).

## Notes (not failures; no fix needed for PASS)
- Lines 112-113 and 118 rely on a bar with that exact close time existing. If the m5 bar ending 00:55 (or 01:10) is missing from the export, that leg has no time exit: it runs to its stop or the class-A flat at 22:45 Amsterdam. That would be a big outlier against a 15-minute design. USDJPY has ticks at that hour, so this is unlikely. A sturdier option, for a future card version only, would be `hold_ms = lead * 60_000` (and 15 min for the short) next to the exit flags. That needs nothing new from the engine. Don't change v1 if any result already exists.
- The short leg enters at 00:55 even when the long leg was blocked or dropped. The card does not make the short depend on the long, so this matches the card.
- The card says the holiday gap "is flagged". The module flags it in its docstring only and has no per-trade flag. This is acceptable as the card's known approximation. Dec 31 (month-end) and early-January gotobi days fall on Tokyo bank holidays and will be traded.
