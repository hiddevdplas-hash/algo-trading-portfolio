"""Dated cash sessions of the index CFDs' home exchanges (gatekeeper 2026-11-17, user "Yes, all six"), so modules stop hard-coding
open and close times. A schedule change is a new row dated from its first day; nothing is ever edited in place.

  CASH[symbol] = ((first local day, zone, "HH:MM" open, "HH:MM" close), ...)   rows in date order, the first from 2000-01-01

  JP225: TSE cash close 15:00 Tokyo, 15:30 from 2024-11-05 (JPX trading-hours extension; found by IDEA-1024's citation check).
         The 11:30-12:30 lunch break is not in the table (open / close only).
  The other rows are SPEC §12.4's cash sessions (engine/mining.py CASH, left as it is for the pinned mining sweep).
Local days are the exchange's own (zone) calendar days. Weekends are outside the session; exchange holidays are NOT in the table
(a module that needs them has to say so on its card).
"""
import datetime as dt

import numpy as np

from engine.timeutil import local_ms

DAY_MS = 86_400_000
CASH = {
    "JP225": (("2000-01-01", "Asia/Tokyo", "09:00", "15:00"), ("2024-11-05", "Asia/Tokyo", "09:00", "15:30")),
    "US500": (("2000-01-01", "America/New_York", "09:30", "16:00"),),
    "USTEC": (("2000-01-01", "America/New_York", "09:30", "16:00"),),
    "US30": (("2000-01-01", "America/New_York", "09:30", "16:00"),),
    "DE40": (("2000-01-01", "Europe/Berlin", "09:00", "17:30"),),
    "STOXX50": (("2000-01-01", "Europe/Berlin", "09:00", "17:30"),),
    "UK100": (("2000-01-01", "Europe/London", "08:00", "16:30"),),
}


def _min(s):
    return int(s[:2]) * 60 + int(s[3:5])


def _rows(symbol):
    if symbol not in CASH:
        raise KeyError(f"{symbol}: no cash session in engine.sessions.CASH")
    rows = CASH[symbol]
    days = np.array([(dt.date.fromisoformat(r[0]) - dt.date(1970, 1, 1)).days for r in rows], np.int64)
    return rows[0][1], days, np.array([_min(r[2]) for r in rows], np.int64), np.array([_min(r[3]) for r in rows], np.int64)


def zone(symbol):
    return _rows(symbol)[0]


def session(symbol, day):
    """(zone, open minute, close minute) of the cash session on a local calendar day (datetime.date or "YYYY-MM-DD")."""
    z, days, op, cl = _rows(symbol)
    d = (dt.date.fromisoformat(day) if isinstance(day, str) else day) - dt.date(1970, 1, 1)
    i = int(np.searchsorted(days, d.days, side="right")) - 1
    if i < 0:
        raise ValueError(f"{symbol}: no cash session before {CASH[symbol][0][0]}")
    return z, int(op[i]), int(cl[i])


def local(symbol, t_ms):
    """Per UTC ms: {"day": local day number (days since 1970-01-01), "minute": local minute of the day, "weekday": 0 = Monday,
    "open_min", "close_min": that local day's cash open and close (minutes)}. Use it as `minute == close_min` instead of a
    hard-coded close."""
    z, days, op, cl = _rows(symbol)
    loc = local_ms(np.asarray(t_ms, np.int64), z)
    day = loc // DAY_MS
    i = np.searchsorted(days, day, side="right") - 1
    if (i < 0).any():
        raise ValueError(f"{symbol}: time before the first cash-session row")
    return {"day": day, "minute": (loc % DAY_MS) // 60_000, "weekday": (day + 3) % 7, "open_min": op[i], "close_min": cl[i]}


def in_cash(symbol, t_ms):
    """True on times inside that local day's cash session [open, close), Monday-Friday (exchange holidays not excluded)."""
    x = local(symbol, t_ms)
    return (x["minute"] >= x["open_min"]) & (x["minute"] < x["close_min"]) & (x["weekday"] < 5)
