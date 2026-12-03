"""Daily mark-to-market series of a trade log and drift control (DESIGN A22 item 8). One code path for real and null logs.

Day: a weekday (Mon-Fri) by Amsterdam date. A time on an Amsterdam Saturday or Sunday (the Sunday-evening reopen) counts on the next
Monday, as in engine/metrics.py. The calendar is metrics.daily_series' own: every weekday from the Amsterdam day of first_ms to the
Amsterdam day of end_ms (2025-01-01 00:00 UTC is 01:00 in Amsterdam, so the research calendar ends with one zero day, 2025-01-01).
A day's close: the close of the last m15 bar (bid) that opens on that day; a weekday without bars (a holiday) carries the previous
close, so it books no price move and no open hours.

Per trade, one value per day it is open, in R x weight:
  price leg   entry day: the fill -> that day's close; days between: close -> close; exit day: the previous close -> the exit price;
              each x side / the trade's stop distance. The fills are the kernel's (FTMO bid / ask), so the price legs of a trade sum
              to (exit_px - entry_px) x side / risk = its R after FTMO's spread. An end-of-data trade (exit reason 6) was closed by
              the kernel at the last tick of 2024-12-31 and is booked like any other exit.
  net         price legs + cost legs: commission half on the entry day and half on the exit day; slippage on the day(s) flagged
              (slip_entry / slip_exit; half each when both); swap per night = r_swap_ftmo / swap_nights on the Amsterdam day of each
              17:00 New York rollover held (the 3-day weekday counts 3); what is left of r_gross (a synthetic edge, rounding) on the
              exit day. A trade's net values sum to r_net_ftmo x weight.
  mid         cost-neutral: price legs + the spread paid (r_mid minus the price legs' sum), half on the entry day and half on the
              exit day. A trade's mid values sum to r_mid x weight. Flipping a trade's side flips its mid values exactly.
  drift       side x m x h_d / stop distance x weight for EVERY trade-day; the caller keeps the ones of one-sided members
              (drift_series). m = the symbol's mean price change per hour over the period: (last m15 close - first m15 close) /
              the calendar hours between those two closes. h_d = the calendar hours the trade is open inside day d's
              mark-to-market interval (previous close, this close], so the entry and exit days count pro rata, weekend hours fall
              on Monday, and a trade's h_d sum to its hold (A18 definition 3: calendar hours on both sides).
One-sided (item 8): an index or metal symbol with over 65% of the member's trades on one side.

Reads: m15 bars of the research store only (engine.data.bars; nothing after 2024-12-31), or the bars handed in.
"""
import numpy as np

from engine import costs as C
from engine import data as D
from engine import pipeline as P
from engine.timeutil import ams_offset_ms, ny_offset_ms
from engine.tradelog import WEEKDAY

DAY, HOUR = 86_400_000, 3_600_000
NEED = ("entry_t", "exit_t", "side", "symbol", "entry_px", "exit_px", "risk", "r_mid", "r_gross", "r_net_ftmo", "r_comm_ftmo",
        "r_swap_ftmo", "r_slip_ftmo", "swap_nights", "slip_entry", "slip_exit")
TOL = 1e-9


# ------------------------------------------------------------------ calendar and closes
def ams_day(t_ms):
    """Amsterdam day number of each UTC time; Saturday and Sunday count as the next Monday."""
    t = np.asarray(t_ms, np.int64)
    d = (t + ams_offset_ms(t)) // DAY
    wd = (d + 3) % 7                                                   # 0 = Monday (day 0 of the epoch is a Thursday)
    return d + np.where(wd == 5, 2, np.where(wd == 6, 1, 0))


def weekdays(first_ms, end_ms):
    """Amsterdam day numbers of the period's weekdays: the calendar of metrics.daily_series (first day .. the day of end_ms)."""
    d0 = (first_ms + int(ams_offset_ms([first_ms])[0])) // DAY
    d1 = (end_ms + int(ams_offset_ms([end_ms])[0])) // DAY
    days = np.arange(d0, d1 + 1)
    return days[((days + 3) % 7) < 5]


def _index(days, d, what):
    i = np.searchsorted(days, d)
    if len(d) and not ((i < len(days)).all() and (days[np.minimum(i, len(days) - 1)] == d).all()):
        raise ValueError(f"{what}: a trade lies outside the period's weekdays")
    return i


def closes(bars, days):
    """Per calendar day: (close price, close time) of the last m15 bar opening on that day; a day without bars carries the
    previous day's. NaN / -1 before the first bar."""
    bd = ams_day(bars["open_ms"])
    i = np.searchsorted(days, bd)
    ok = (i < len(days)) & (days[np.minimum(i, len(days) - 1)] == bd)
    px, t = np.full(len(days), np.nan), np.full(len(days), -1, np.int64)
    px[i[ok]] = np.asarray(bars["c"], float)[ok]                       # bars are in time order: the day's last bar stays
    t[i[ok]] = np.asarray(bars["close_ms"], np.int64)[ok]
    last = np.maximum.accumulate(np.where(t >= 0, np.arange(len(days)), -1))
    have = last >= 0
    px[have], t[have] = px[last[have]], t[last[have]]
    return px, t


def mean_change_per_hour(bars, first_ms, end_ms):
    """m of item 8: (last m15 close - first m15 close) / the calendar hours between them, over the bars inside [first_ms, end_ms)."""
    k = np.flatnonzero((np.asarray(bars["open_ms"]) >= first_ms) & (np.asarray(bars["close_ms"]) <= end_ms))
    if len(k) < 2:
        return 0.0
    c, t = np.asarray(bars["c"], float), np.asarray(bars["close_ms"], np.int64)
    return float((c[k[-1]] - c[k[0]]) / ((t[k[-1]] - t[k[0]]) / HOUR))


def rollover_table(first_ms, end_ms, triple_wd):
    """Every weekday 17:00 New York rollover around the period (UTC ms) and its night count (3 on the 3-day weekday): the rule of
    engine.tradelog.rollovers."""
    d = np.arange(first_ms // DAY - 2, end_ms // DAY + 3)
    wd = (d + 3) % 7
    d, wd = d[wd < 5], wd[wd < 5]
    local = d * DAY + 17 * HOUR
    return local - ny_offset_ms(local), np.where(wd == triple_wd, 3.0, 1.0)


_CACHE = {}


def _symbol_data(symbol, first_ms, end_ms, bars):
    """(close px, close time, m) of a symbol on the period's calendar; cached for store bars (null runs call this per strategy)."""
    key = (symbol, first_ms, end_ms)
    if bars is None and key in _CACHE:
        return _CACHE[key]
    b = D.bars(symbol, "m15") if bars is None else bars
    out = closes(b, weekdays(first_ms, end_ms)) + (mean_change_per_hour(b, first_ms, end_ms),)
    if bars is None:
        _CACHE[key] = out
    return out


# ------------------------------------------------------------------ the per-trade daily values
def build(log, first_ms, end_ms, weight=1.0, bars=None, costs=None):
    """Daily values of every trade of a log (one member; any number of symbols). bars: {symbol: m15 bars} instead of the store
    (tests; the locked open's own loader). Returns a dict:
      days            the calendar (Amsterdam day numbers)
      n               trades in the log
      trade, day      per element: the trade's index in the log, the day's index in the calendar
      net, mid, drift per element, in R x weight (see the module text; drift is unmasked)."""
    miss = [k for k in NEED if k not in log]
    if miss:
        raise ValueError(f"daily series: the trade log lacks {miss} (full trade files only)")
    days = weekdays(first_ms, end_ms)
    n = P.n_of(log)
    costs = costs or C.load()
    sym = np.asarray(log["symbol"]).astype(str)
    parts = []
    for s in np.unique(sym):
        k = np.flatnonzero(sym == s)
        px, ct, m = _symbol_data(s, first_ms, end_ms, None if bars is None else bars[s])
        tri = WEEKDAY[costs["symbols"][s].get("swap_3day", "Wednesday")]
        parts.append(_one_symbol({c: np.asarray(log[c])[k] for c in NEED if c != "symbol"}, k, days, px, ct, m,
                                 rollover_table(first_ms, end_ms, tri), s))
    out = {"days": days, "n": n}
    for c, dt in (("trade", np.int64), ("day", np.int64), ("net", float), ("mid", float), ("drift", float)):
        out[c] = np.concatenate([p[c] for p in parts]).astype(dt) if parts else np.zeros(0, dt)
    for c in ("net", "mid", "drift"):
        out[c] = out[c] * weight
    return out


def _one_symbol(g, k, days, px, ct, m, roll, symbol):
    et, xt = g["entry_t"].astype(np.int64), g["exit_t"].astype(np.int64)
    side, risk = g["side"].astype(float), g["risk"].astype(float)
    ein, eout = g["entry_px"].astype(float), g["exit_px"].astype(float)
    n = len(et)
    d_in, d_out = _index(days, ams_day(et), symbol), _index(days, ams_day(xt), symbol)
    cnt = d_out - d_in + 1
    ptr = np.concatenate([[0], np.cumsum(cnt)])
    tr = np.repeat(np.arange(n), cnt)                                  # element -> trade (within this symbol)
    day = np.arange(ptr[-1]) - ptr[tr] + d_in[tr]
    first, last = day == d_in[tr], day == d_out[tr]
    prev = np.maximum(day - 1, 0)
    p_end, p_start = np.where(last, eout[tr], px[day]), np.where(first, ein[tr], px[prev])
    if not (np.isfinite(p_end).all() and np.isfinite(p_start).all()):
        raise ValueError(f"{symbol}: a trade is open on a day without an m15 close")
    leg = (p_end - p_start) * side[tr] / risk[tr]
    hours = (np.where(last, xt[tr], ct[day]) - np.where(first, et[tr], ct[prev])) / HOUR
    drift = side[tr] * m * hours / risk[tr]
    i0, i1 = ptr[:-1], ptr[1:] - 1                                     # each trade's entry-day and exit-day element
    px_r = (eout - ein) * side / risk
    net, mid = leg.copy(), leg.copy()
    spread = g["r_mid"] - px_r                                         # the spread paid, >= 0: back in for the cost-neutral series
    np.add.at(mid, i0, spread / 2)
    np.add.at(mid, i1, spread / 2)
    comm, slip = g["r_comm_ftmo"].astype(float), g["r_slip_ftmo"].astype(float)
    s_in, s_out = g["slip_entry"].astype(bool), g["slip_exit"].astype(bool)
    w_in = np.where(s_in & s_out, 0.5, np.where(s_in, 1.0, 0.0))
    if (np.abs(slip[~(s_in | s_out)]) > TOL).any():
        raise ValueError(f"{symbol}: slippage booked on a trade without a slippage flag")
    np.add.at(net, i0, comm / 2 + slip * w_in)
    np.add.at(net, i1, comm / 2 + slip * (1 - w_in) * (s_in | s_out) + (g["r_gross"] - px_r))
    # swap: per night, on the Amsterdam day of each rollover held (entry < rollover < exit)
    r_t, r_n = roll
    lo, hi = np.searchsorted(r_t, et, side="right"), np.searchsorted(r_t, xt, side="left")
    hi = np.maximum(hi, lo)
    rc = hi - lo
    rtr = np.repeat(np.arange(n), rc)
    ri = np.arange(rc.sum()) - np.repeat(np.cumsum(rc) - rc, rc) + lo[rtr]
    nights = np.bincount(rtr, weights=r_n[ri], minlength=n) if n else np.zeros(0)
    swap = g["r_swap_ftmo"].astype(float)
    if (np.abs(nights - g["swap_nights"]) > TOL).any() or (np.abs(swap[nights == 0]) > TOL).any():
        raise ValueError(f"{symbol}: the rollovers of a trade differ from its swap_nights")
    per_night = np.divide(swap, nights, out=np.zeros(n), where=nights > 0)
    np.add.at(net, ptr[rtr] + (_index(days, ams_day(r_t[ri]), symbol) - d_in[rtr]), per_night[rtr] * r_n[ri])
    return {"trade": k[tr], "day": day, "net": net, "mid": mid, "drift": drift}


# ------------------------------------------------------------------ series
def series(td, col="net", keep=None, sign=None):
    """Dense daily series (one value per calendar day) of a build() result. keep: per-trade mask (entries actually taken);
    sign: per-trade +1 / -1 (the luck check's centring; meant for 'mid' and 'drift', whose values flip with the side)."""
    w = td[col]
    if keep is not None:
        w = w * np.asarray(keep, float)[td["trade"]]
    if sign is not None:
        w = w * np.asarray(sign, float)[td["trade"]]
    return np.bincount(td["day"], weights=w, minlength=len(td["days"]))


def one_sided(symbol, side):
    """{symbol: True / False} for the index and metal symbols of a member: over 65% of its trades there on one side (item 8)."""
    symbol, side = np.asarray(symbol).astype(str), np.asarray(side)
    out = {}
    for s in np.unique(symbol):
        if P.drift_symbol(s):
            ls = float((side[symbol == s] > 0).mean())
            out[str(s)] = bool(max(ls, 1 - ls) > P.A18["side_share_max"])
    return out


def drift_series(td, log, keep=None, sign=None, flags=None):
    """The member's daily drift terms: the drift of every trade on a symbol where the member is one-sided. flags: the pinned
    {symbol: bool} (the locked open uses the research run's); default = one_sided() of the kept trades with their signed sides, so
    one-sidedness follows a flip. Drift-adjusted daily R = series(td, 'net' or 'mid', ...) - this."""
    sym = np.asarray(log["symbol"]).astype(str)
    side = np.asarray(log["side"], float) * (1.0 if sign is None else np.asarray(sign, float))
    on = np.ones(len(sym), bool) if keep is None else np.asarray(keep, bool)
    if flags is None:
        flags = one_sided(sym[on], side[on])
    hit = np.array([bool(flags.get(s, False)) for s in sym], bool) & on
    w = td["drift"] * hit[td["trade"]]
    if sign is not None:
        w = w * np.asarray(sign, float)[td["trade"]]
    return np.bincount(td["day"], weights=w, minlength=len(td["days"]))
