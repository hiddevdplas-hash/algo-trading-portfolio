"""IDEA-2002: month-end London 4 pm fix, equity-hedge rebalancing flow (card v5, ideas/cards/IDEA-2002-month-end-fix-equity-hedge-flow.md).

Rules rebuilt from the card (Melvin & Prins, ECB FX workshop draft Nov 2013 / JFM 2015); no code copied.
Traded: EURUSD, GBPUSD (m15). Context symbols (DESIGN A14.1): US500, STOXX50, UK100 (home index: EURUSD -> STOXX50, GBPUSD -> UK100).
- Last trading day L = the last Monday-Friday of the calendar month, London date (pure date arithmetic, known in advance).
- Index closes: a context bar whose close_ms is that index's cash close (engine.sessions: minute == close_min, Mon-Fri, price finite).
  start close = the last cash close with exchange-local date in the previous calendar month;
  end close   = the last cash close with exchange-local date before L and in L's month.
  Each must be at most 5 calendar days older than its anchor (start: the 1st of L's month; end: L), else no trade (stale or missing).
- R = ln(US500 end / start) - ln(home end / start). Entry at the close of the m15 bar ending `lead` minutes before 16:00 London on L,
  if |R| >= r and R != 0: R > 0 -> buy the pair (sell USD); R < 0 -> sell the pair (buy USD).
- Stop: k x Wilder ATR(14) of h1 bars (UTC hours) built from the m15 bars closed at the entry bar's close. No target.
- Exit: exit flags at the close of the m15 bar ending 16:00 London on L; hold_ms = lead minutes as a backstop.
params (card defaults): lead = 60, r = 0.0, k = 1.5.
Closed bars only: every value at bar i uses traded bars <= i and context bars closed at or before bar i's close.
Class A flat times, entry blocks, news modes and caps are applied by the engine, not here.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np

from engine import sessions as SS

_TZ = "Europe/London"
_FIX = 16 * 60
_ATR_N = 14
_HOUR = 3_600_000
_DAY = 86_400_000
_MAX_AGE_D = 5
US = "US500"
HOME = {"EURUSD": "STOXX50", "GBPUSD": "UK100"}


def _local_ms(ms, tzname):
    tz = ZoneInfo(tzname)
    hours = ms // _HOUR
    uh, inv = np.unique(hours, return_inverse=True)
    off = np.array([int(datetime.fromtimestamp(int(h) * 3600, timezone.utc).astimezone(tz).utcoffset().total_seconds() * 1000)
                    for h in uh], dtype=np.int64)
    return ms + off[inv]


def _h1_atr_at(bars):
    om = bars["open_ms"].astype(np.int64)
    cm = bars["close_ms"].astype(np.int64)
    uh, start = np.unique(om // _HOUR, return_index=True)
    end = np.r_[start[1:], len(om)]
    H = np.array([bars["h"][a:b].max() for a, b in zip(start, end)])
    L = np.array([bars["l"][a:b].min() for a, b in zip(start, end)])
    C = np.array([bars["c"][b - 1] for b in end])
    pc = np.r_[C[0], C[:-1]]
    tr = np.maximum(H - L, np.maximum(np.abs(H - pc), np.abs(L - pc)))
    atr = np.full(len(C), np.nan)
    if len(C) >= _ATR_N:
        atr[_ATR_N - 1] = tr[:_ATR_N].mean()
        for j in range(_ATR_N, len(C)):
            atr[j] = atr[j - 1] + (tr[j] - atr[j - 1]) / _ATR_N
    j = np.searchsorted((uh + 1) * _HOUR, cm, side="right") - 1
    out = np.full(len(om), np.nan)
    ok = j >= 0
    out[ok] = atr[j[ok]]
    return out


def _ymd(day):
    d = datetime.fromtimestamp(int(day) * 86400, timezone.utc)
    return d.year, d.month, d.day


def _cash_closes(sym, cx):
    """Unique cash-close bars of a context symbol seen in the aligned arrays: (close_ms, local day, close price), time order."""
    cm = np.asarray(cx["close_ms"], np.int64)
    c = np.asarray(cx["c"], float)
    ok = (cm >= 0) & np.isfinite(c)
    if not ok.any():
        return np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0)
    cm_ok, idx = np.unique(cm[ok], return_index=True)
    c_ok = c[ok][idx]
    x = SS.local(sym, cm_ok)
    is_close = (x["minute"] == x["close_min"]) & (x["weekday"] < 5)
    return cm_ok[is_close], x["day"][is_close], c_ok[is_close]


def _close_on_or_before(ms, day, px, i_ms, last_day, min_day):
    """Price of the last cash close with close_ms <= i_ms and local day <= last_day and >= min_day, else NaN."""
    m = (ms <= i_ms) & (day <= last_day)
    if not m.any():
        return np.nan
    j = np.nonzero(m)[0][-1]
    return px[j] if day[j] >= min_day else np.nan


def intents(bars, params, ctx):
    lead = int(params.get("lead", 60))
    r = float(params.get("r", 0.0))
    k = float(params.get("k", 1.5))
    sym = ctx["symbol"]
    if sym not in HOME:
        raise ValueError(f"IDEA-2002 trades EURUSD, GBPUSD only, not {sym}")
    n = len(bars["c"])
    side = np.zeros(n, np.int64)
    sl = np.full(n, np.nan)
    hold = np.full(n, np.nan)
    exl = np.zeros(n, bool)
    exs = np.zeros(n, bool)
    out = {"side": side, "sl_dist": sl, "hold_ms": hold, "exit_long": exl, "exit_short": exs}
    if n == 0:
        return out
    cm = bars["close_ms"].astype(np.int64)
    loc = _local_ms(cm, _TZ)
    lday = loc // _DAY
    mod = (loc % _DAY) // 60_000
    wd = (lday + 3) % 7
    # last Mon-Fri of the month: no later weekday in the same month
    is_last = np.zeros(n, bool)
    for d in np.unique(lday[wd < 5]):
        y, mo, _ = _ymd(d)
        nxt = d + (3 if (d + 3) % 7 == 4 else 1)          # next weekday (Fri -> Mon)
        if _ymd(nxt)[1] != mo:
            is_last |= lday == d
    exl[is_last & (mod == _FIX)] = True
    exs[is_last & (mod == _FIX)] = True
    entry = is_last & (mod == _FIX - lead) & (bars["open_ms"] >= ctx["first_ms"])
    if not entry.any():
        return out
    cxs = ctx["context"]
    cl_us = _cash_closes(US, cxs[US])
    cl_hm = _cash_closes(HOME[sym], cxs[HOME[sym]])
    atr = _h1_atr_at(bars)
    for i in np.nonzero(entry)[0]:
        L = int(lday[i])
        y, mo, _ = _ymd(L)
        first = int((datetime(y, mo, 1, tzinfo=timezone.utc).timestamp()) // 86400)
        rets = []
        for ms, day, px in (cl_us, cl_hm):
            p0 = _close_on_or_before(ms, day, px, cm[i], first - 1, first - _MAX_AGE_D)
            p1 = _close_on_or_before(ms, day, px, cm[i], L - 1, max(first, L - _MAX_AGE_D))
            rets.append(np.log(p1 / p0) if (p0 > 0 and p1 > 0) else np.nan)
        R = rets[0] - rets[1]
        if not np.isfinite(R) or R == 0 or abs(R) < r or not np.isfinite(atr[i]):
            continue
        side[i] = 1 if R > 0 else -1
        sl[i] = k * atr[i]
        hold[i] = lead * 60_000
    return out
