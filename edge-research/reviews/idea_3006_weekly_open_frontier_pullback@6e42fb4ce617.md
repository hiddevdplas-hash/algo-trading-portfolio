VERDICT: PASS

# Look-ahead review: IDEA-3006 weekly-open frontier pullback

- Module: `<repo>/strategies/idea_3006_weekly_open_frontier_pullback.py`. Last changed in 6e42fb4 and unchanged at HEAD 22c1a3f.
- Card: `<repo>/ideas/cards/IDEA-3006-weekly-open-frontier-pullback.md` (v1). Since 6e42fb4 its only change is 5a10ae8, which added the `source overlap` / `source overlap, why` rows (A11.3). No rule, parameter or grid changed.
- Interface: `engine/STRATEGY-API.md`. I also read `engine/timeutil.py` and the trail handling in `engine/kernel.py`.
- I reviewed the code only. No backtests run, no results read, no data read.

## Areas
1. **Bar timing:** clean.
   - **Week index (L44-46):** comes from the NY wall clock shifted by +7 h, so the week starts at Sunday 17:00 NY. Epoch day 0 is a Thursday, so `(sday-4)//7` starts weeks on the shifted Monday. `wday` 1-2 is exactly Mon 17:00 to Wed 16:59 NY. DST is handled by `local_ms`, which converts clocks only and reads no data.
   - **WO (L71):** the open of the week's first bar.
   - **h1 ATR (L50-56):** a trailing 24-bar mean ending at bar i. The true range at i uses c[i-1]. No centred window.
   - **Weekly true ranges (L65-69):** a week's true range is appended only when the next week's first bar arrives. It uses that week's high and low against the close of the week before (`prev_wclose`), which is then set to c[i-1]. So A at bar i uses only completed weeks.
   - **Frontier (L81-84):** `Fp`/`Fpp` are saved before F is updated, so the entry test (L95/L99) uses F(i-1) and F(i-2). The bar-i inputs are only h[i], l[i] and c[i], all known at the close.
   - **Trail (L85-86):** uses F(i), which includes c(i) and is known at the close. The kernel applies a trail only to a position filled before that bar's close (kernel.py L37), so the signal bar's own trail value never touches the new trade.
   - No shift, no negative indexing, no `.iloc[-1]`, no forward fill.
2. **Full-period statistics:** clean. The only statistics are the trailing 24-bar ATR and the mean of the last 4 completed weekly true ranges (`wtr[-4:]` on a list that only grows with completed weeks).
3. **Higher timeframes:** clean. The "weekly bar" is built causally inside the loop from h1 bars. A week's values enter A only after it closes; there is no resampling and no `security()`-style lookup. The developing week contributes only WO (known at its first bar) and the causal Frontier.
4. **Calendar and news:** clean. The module never reads the calendar.
5. **Data range:** clean. No file, network or path access, and no reads under `~/cAlgo/Exports/`. Decisions are skipped when `open_ms < first_ms` (L92). The module has no dates of its own; the period is the job's.
   - **`bars["vol"]`:** not used anywhere in the module. A grep for "vol" finds nothing. The card also drops the volume-based "trapped traders" profile (change 4).
6. **Card match:** clean.
   - **Defaults:** they match the card. In the code: z=0.2, v=0.25, t=0.5 (L27-29, docstring L11). On the card's parameter table: 0.2 / 0.25 / 0.5. All grid values ({0.1,0.2,0.3} x {0.1,0.25,0.5} x {0.25,0.5,1.0} = 27) work with the code, and the grid size row says 27.
   - **Hidden constants:** all are listed on the card under "Fixed":
     - `_SHIFT`: week start at Sunday 17:00 NY
     - `_N_WEEKS`=4: the 4-week scale
     - `_ATR_N`=24: the 24-bar ATR
     - `_STOP_ATR`=0.5: the initial stop 0.5 ATR past the signal bar
     - `_MAX_SIGNALS`=2: at most 2 signals a week
     - the entry window (wday 1-2)
   - **Rules:** each card rule is in the code.
     - No trade before 4 completed weeks exist (L90).
     - Zone WO +- zA (L95/L99).
     - Rising/falling Frontier with both values in this week (L75 resets Fp/Fpp at the week start).
     - l(i) <= F(i-1) < c(i), mirrored for shorts.
     - Market entry at the close.
     - Stop distance c - (l - 0.5 ATR) / (h + 0.5 ATR) - c (L97/L101).
     - Trail F(i) -+ t ATR on every bar.
     - No target and no time exit.
     - Signals count whether or not they fill (L98/L102, as the card's change 5 says).
   - Nothing on the card is missing from the code, and the code has no rule the card lacks.
7. **Prop rules:** clean.
   - Every entry has `sl_dist > 0`: c > F(i-1) >= l gives c - l > 0, plus 0.5 ATR >= 0; the short side is the mirror.
   - At most 2 intents per symbol per week. The engine holds one position per symbol.
   - No grid and no martingale.
   - The class-B Friday flat and the news handling are left to the engine. Entries stop at Wed 17:00 NY, so no entry depends on the engine dropping it at the Friday flat.

## Notes (not leaks, no fix required for a PASS)
- **L74/L81 (Frontier start):** at the week's first bar the code treats WO as F(i-1) and steps F(i0) towards c(i0). It does not set F(i0) = WO. The card text ("at the week's first bar F starts at WO; on each bar i of the week F(i) = F(i-1) + ...") supports this reading. It cannot affect entries, because the entry window opens about 24 bars after the week starts.
- **L82-89 (ATR warm-up):** while the ATR is NaN (the first 23 bars of the data), F does not move. This is only warm-up, before any week can have 4 completed predecessors.
- **Warm-up length:** the first trade needs 5 weekly boundaries in the bars passed in, because the first, possibly partial, week only supplies a prior close. With less than about 5-6 weeks of history before `first_ms`, the first weeks of the period just produce no signals. This is not a leak.
- **Holiday or short weeks:** they enter the 4-week mean as they are, which the card allows.
- **ATR across the weekend:** the 24-bar ATR window runs across the weekend gap. The true range of the first bar after the weekend includes the gap from Friday's close. That matches the card's "last 24 h1 bars".
- **No timeframe guard:** the module does not check `ctx["timeframe"] == "h1"`. The card fixes h1, so the job must declare `"timeframe": "h1"`.
- **Trail values outside trades:** trail candidates are also written on warm-up bars and bars with no position. They have no effect.