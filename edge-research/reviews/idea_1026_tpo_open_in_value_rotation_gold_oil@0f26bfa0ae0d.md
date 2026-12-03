VERDICT: PASS

Reviewed `<repo>/strategies/idea_1026_tpo_open_in_value_rotation_gold_oil.py` (as on main) against `<repo>/ideas/cards/IDEA-1026-tpo-open-in-value-rotation-gold-oil.md` and `<repo>/engine/STRATEGY-API.md`. I found no blocking findings. There are two minor notes at the end. Neither leaks future data and neither breaks a card rule on normal days.

Per area:
1. **Bar timing:** clean.
   - Every order at bar i uses only c[i], plus a running session high and low that include bar i (l.174-175, 181). The profile used for that order (`level`) comes from a session that has already finished.
   - No `shift`, no negative indexing and no full-array `.iloc[-1]`.
   - Limit orders rest at VAH or VAL with expiry NaN, so each lives until the next bar's close, as the card says.
   - Bar timestamps come from `close_ms = open_ms + timeframe`, not from the last tick.
2. **Full-period statistics:** clean. R20 is a trailing mean of the 20 previous counted sessions. The current session's range is appended only after its profile is computed (l.122-130). The trim at l.131-132 keeps the last 20 ranges.
3. **Higher timeframes and TPO closed bars:** clean.
   - The profile is built only from session bars of one New York date (`cur_idx`); the pre-open bar is excluded by the `continue` at l.165.
   - It is computed in `finish()` only at the close of the session's last bar (l.185-186), and only for a counted session (first bar opens at the session open, last bar closes at the session close, l.118).
   - It is first used at the next date's pre-open bar (l.158).
   - Bins are R20/40, anchored at the session low, and each bar marks every bin its [low, high] covers.
   - The POC tie-break (nearest the mid-range, then the lower), the 70% value area with "ties: add both", the VAH/VAL outer edges and the W < 0.25 × R20 guard all match the card.
   - Clock: America/New_York via `local_ms`, so daylight saving follows the zone.
4. **Calendar and news:** clean. No calendar is read, and news modes are left to the engine.
5. **Data range:** clean. No file or network access, only the bars passed in. It decides only on `oms >= first_ms`. There are no dates in the code.
6. **Card match:** clean.
   - Parameters: s = 0.4 and t = 1.0, with the 3×3 grid (grid size 9) declared on the card.
   - Every fixed constant is on the card as a fixed value: 70% value area, bin = R20/40, 20-session lookback, W/R20 minimum 0.25, last decision 60 minutes before the close, and the sessions 08:30–13:30 for XAUUSD and 09:00–14:30 for XTIUSD.
   - The rules match: open strictly inside (VAL, VAH); decision bars are the bar ending at the open plus each session bar closing at least 60 minutes before the close; the session goes dead once an edge is touched (bar i included); close above the POC gives a sell limit at VAH, below gives a buy limit at VAL, at the POC nothing; stop = s × W; target = t × |edge − POC centre|; exit flags on the last bar.
   - Nothing on the card is missing from the code.
7. **Prop rules:** clean.
   - Every order carries a stop.
   - At most one fill per symbol per day: once an edge is touched the session is dead, so no new orders follow a fill, and no dropped-signal counts come from that.
   - No grid or martingale.
   - Entries come only from New York session times (14:30–19:30 Amsterdam), well inside class A, so nothing relies on the engine dropping it.
8. **Tick volume:** clean. `bars["vol"]` is never read. The profile is TPO (price × time) only, which the card states.

Minor notes (no rerun required; fix at the next card version if wanted):
- **l.149-150 (`hold_ms`):** the API counts `hold_ms` from the fill, but the code measures it from the order bar's close to the session close. If the fill comes later than that bar, the backstop exit lands after the session close by the gap between the order bar's close and the fill. This only matters when the session's last bar is missing, so no exit flag fires. The class A flat at 22:45 Amsterdam still caps it. The card states the time exit only as "at the close of the session's last bar". Smallest fix: accept it as a loose backstop, or say so on the card. An exact backstop needs a generic absolute-time exit from the engine owner (e.g. the optional `flat_ms`).
- **l.153-165 (date with a pre-open bar but no session bars):** the code takes the prior profile at any bar ending at the session open. The card says session d + 1 is "the next New York date with session bars". On a date where the 08:00/08:30 bar exists but no session bar follows (a data gap, or the market closing between the pre-open bar and the session open), the code would:
  - quote an order at that pre-open bar, live until 09:00/09:30 outside any session;
  - use up the profile, so the next real session gets no trade.

  This should be very rare for XAUUSD and XTIUSD. Smallest fix: keep the profile until the first session bar of that date confirms the session, and only then use it for the next day's open.