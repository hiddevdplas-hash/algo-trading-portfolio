"""Daily bars from intraday bars, for members that decide on a daily timeframe (the store has no d1; user's go 2026-11-25).

A day is the New York trading day: from 17:00 New York to the next 17:00 New York (the FX rollover; clock changes followed). On
h4 bars, which the store anchors at 17:00 New York, that is up to six bars: opens at 17:00, 21:00, 01:00, 05:00, 09:00 and 13:00.
A day is named by the date it ends on. Bars in a "day" that would end on a Saturday or Sunday (a Friday 17:00 bar, a Sunday bar
before 17:00) belong to the day that ends on Monday. A day holds whatever bars exist in it (indices and holidays give fewer);
`n_bars` says how many.

  daily(bars)     the days: day (date number of the end), open_ms (first bar's open), end_ms (17:00 New York of the end date, UTC),
                  o, h, l, c (bid), vol, n_bars
  aligned(bars)   per intraday bar i, the LAST COMPLETED day at bar i's close: d_o, d_h, d_l, d_c, d_vol, d_n_bars, d_end_ms,
                  d_index (row of daily(); -1 and NaN before the first completed day), and
                  bars_since_close: 0 on the first bar at whose close that day is complete, 1 on the next bar, ...

Look-ahead: a day counts as completed at bar i only when its end_ms <= bars["close_ms"][i]. Every bar of that day has closed by
then, so the values use closed bars only. The day in progress is never shown.

Entry timing (STRATEGY-API): an intent on the bar that completes a day (bars_since_close == 0; on h4 the 13:00-17:00 New York
bar) goes live at 17:00 New York = 23:00 Amsterdam, inside the 22:45 -> 00:15 Amsterdam entry block, and is dropped. A daily
member decides on the first bar that closes after the block or later: on h4 bars_since_close == 1 (the bar closing 21:00 New
York, about 03:00 Amsterdam); on h1 bars_since_close == 2 (closing 19:00 New York, about 01:00 Amsterdam; == 1 closes at 00:00
Amsterdam, still inside the block). The few bars after a Friday 17:00 or Sunday-afternoon bar can still fall in the block (about
0.5% of days on FX h4); the engine drops those intents and counts them, as for any strategy.
Works on any store timeframe from m5 to h4. A strategy module may import it; it reads nothing but the bars passed in.
"""
import numpy as np

from engine.timeutil import ny_offset_ms

DAY, HOUR = 86_400_000, 3_600_000
CLOSE_H = 17


def ny_day(open_ms):
    """The New York trading day (date number of its end) each bar belongs to; weekend ends count as Monday."""
    t = np.asarray(open_ms, np.int64)
    d = (t + ny_offset_ms(t) - CLOSE_H * HOUR) // DAY + 1
    wd = (d + 3) % 7                                                   # 0 = Monday
    return d + np.where(wd == 5, 2, np.where(wd == 6, 1, 0))


def day_end_ms(day):
    """17:00 New York on the day's end date, in UTC ms."""
    local = np.asarray(day, np.int64) * DAY + CLOSE_H * HOUR
    return local - ny_offset_ms(local)


def daily(bars):
    o = np.asarray(bars["open_ms"], np.int64)
    if len(o) > 1 and (np.diff(o) <= 0).any():
        raise ValueError("daily bars: the bars are not in time order")
    d = ny_day(o)
    days, first, n = np.unique(d, return_index=True, return_counts=True)
    last = first + n - 1
    f = lambda k: np.asarray(bars[k], float)                           # noqa: E731
    out = {"day": days, "open_ms": o[first], "end_ms": day_end_ms(days), "o": f("o")[first], "c": f("c")[last], "n_bars": n,
           "h": np.maximum.reduceat(f("h"), first) if len(o) else np.zeros(0),
           "l": np.minimum.reduceat(f("l"), first) if len(o) else np.zeros(0)}
    if "vol" in bars:
        out["vol"] = np.add.reduceat(f("vol"), first) if len(o) else np.zeros(0)
    return out


def aligned(bars):
    dl = daily(bars)
    close = np.asarray(bars["close_ms"], np.int64)
    idx = np.searchsorted(dl["end_ms"], close, side="right") - 1       # the last day that has ended at this bar's close
    idx = np.minimum(idx, np.searchsorted(dl["day"], ny_day(bars["open_ms"]), side="right") - 1)   # never past the bar's own day
    have = idx >= 0
    out = {"d_index": idx}
    for k in ("o", "h", "l", "c", "vol"):
        if k in dl:
            out["d_" + k] = np.where(have, dl[k][np.maximum(idx, 0)], np.nan)
    out["d_n_bars"] = np.where(have, dl["n_bars"][np.maximum(idx, 0)], 0)
    out["d_end_ms"] = np.where(have, dl["end_ms"][np.maximum(idx, 0)], -1)
    start = np.flatnonzero(np.concatenate([[True], idx[1:] != idx[:-1]])) if len(idx) else np.zeros(0, np.int64)
    run = np.repeat(start, np.diff(np.concatenate([start, [len(idx)]]))) if len(idx) else np.zeros(0, np.int64)
    out["bars_since_close"] = np.where(have, np.arange(len(idx)) - run, -1)
    return out
