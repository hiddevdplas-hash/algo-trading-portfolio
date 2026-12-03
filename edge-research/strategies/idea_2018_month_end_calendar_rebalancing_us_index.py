"""IDEA-2018: month-end Calendar rebalancing signal (stock-vs-bond drift of a 60 / 40 mix) in the month's last week,
equity leg on US index CFDs (card ideas/cards/IDEA-2018-month-end-calendar-rebalancing-us-index.md, v1).

Rule rebuilt from the card (Harvey, Mazzoleni & Melone, NBER WP 33554, 2025 rev. 2026, Section 1.2, Appendix B,
Tables 1-3, Section 4); no code copied (the paper shows none).

h1 bars, US500 and US30. Cash-session clock from engine.sessions (never hard-coded).
Outside series dgs:DGS10 (percent): ctx["series"]["dgs:DGS10"] = {"value", "release_ms", "age_ms"}, the latest value
released strictly before bar i's close (at a 16:00 New York decision the visible value is two business days old).

Decision bar d = the h1 bar whose local close minute is the session's close minute (16:00 New York), Monday-Friday,
on an NYSE business day (Mon-Fri minus the fixed-rule NYSE holidays; one-off closures are not in the rules).
At each decision bar d, from the previous decision bar p:
  E = c[d] / c[p] - 1                                     the index's own close-to-close return
  B = -D(y_p) * (y - y_p) / 100 + y_p / 100 / 252         10-year par-bond return proxy from the visible yields y (at d), y_p (at p)
  w <- w (1 + E) / (w (1 + E) + (1 - w) (1 + B))          equity weight of a 60 / 40 mix; w = 0.60 at the start of each month
  Cal = w - 0.60                                          the month-to-date drift (the paper's Calendar signal, B.2)
The mix is reset to 0.60 after the month's last decision bar (the first decision bar of a new month starts from 0.60).
Entry on the last N NYSE business days of the month (T-N+1 ... T, T = the month's last NYSE business day):
  Cal > 0 (stocks overweight against bonds): SELL;  Cal < 0: BUY;  Cal == 0: nothing.
A month counts only if its state is complete: the mix must have started at a month boundary seen in the data, with no
gap of more than 5 days between decision bars and a yield no older than 7 days at every decision bar; otherwise no
entry until the next month starts.
Stop = 1.0 x Wilder ATR(14) of daily bars built from h1 bars (17:00 -> 17:00 New York, the cost table's d1), using only
days complete before the decision bar. No target. Time exit H * 24 h - 1 h after the fill.
Class B rules, entry blocks (Friday / pre-holiday 16:00 entries), news modes and caps are the engine's, not coded here.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params (card defaults): N = 5 (grid 5, 4), H = 1 (grid 1, 2).
"""
from datetime import date, timedelta

import numpy as np

from engine import sessions as SS

DEFAULTS = {"N": 5, "H": 1}
SYMBOLS = ("US500", "US30")
SERIES = "dgs:DGS10"
TARGET = 0.60
ATR_N = 14
MAX_GAP = 5 * 86_400_000
MAX_AGE = 7 * 86_400_000
HOUR = 3_600_000
DAY = 86_400_000
_NY_DAY_END = 17 * 60          # the cost table's d1 day ends 17:00 New York


def _easter(y):
    """Gregorian Easter Sunday (anonymous Gregorian algorithm)."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month = (h + l_ - 7 * m + 114) // 31
    day = (h + l_ - 7 * m + 114) % 31 + 1
    return date(y, month, day)


def _nth_weekday(y, m, wd, nth):
    """nth (1-based) weekday wd (Mon=0) of month m; nth = -1 for the last."""
    if nth > 0:
        d = date(y, m, 1)
        d += timedelta(days=(wd - d.weekday()) % 7)
        return d + timedelta(weeks=nth - 1)
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - wd) % 7)


def _observed(d):
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def _nyse_holidays(y):
    hs = set()
    nyd = date(y, 1, 1)
    if nyd.weekday() == 6:
        hs.add(nyd + timedelta(days=1))
    elif nyd.weekday() < 5:
        hs.add(nyd)
    hs.update({_nth_weekday(y, 1, 0, 3), _nth_weekday(y, 2, 0, 3), _easter(y) - timedelta(days=2),
               _nth_weekday(y, 5, 0, -1), _observed(date(y, 7, 4)), _nth_weekday(y, 9, 0, 1),
               _nth_weekday(y, 11, 3, 4), _observed(date(y, 12, 25))})
    if y >= 2022:
        hs.add(_observed(date(y, 6, 19)))
    return hs


def _last_n_business_days(y, m, n, cache):
    """The last n NYSE business days of month (y, m), as a set of dates."""
    key = (y, m, n)
    if key not in cache:
        hol = _nyse_holidays(y)
        d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
        out = []
        while len(out) < n:
            if d.weekday() < 5 and d not in hol:
                out.append(d)
            d -= timedelta(days=1)
        cache[key] = set(out)
    return cache[key]


def _duration(y):
    """Modified duration of a 10-year semi-annual par bond at yield y (percent)."""
    if y <= 0.01:
        return 10.0
    r = y / 100.0
    return (1.0 - (1.0 + r / 2.0) ** -20) / r


def _daily_atr(cms, h, l, c, sym):
    """Per bar: Wilder ATR(14) of 17:00 -> 17:00 New York days complete at or before the bar's close; NaN before 15 days."""
    ny = SS.local(sym, cms)                                  # local New York wall clock (US500 / US30 sessions are New York)
    loc_min = ny["day"].astype(np.int64) * 1440 + ny["minute"].astype(np.int64)
    tday = (loc_min - _NY_DAY_END - 1) // 1440 + 1           # a bar closing at or before 17:00 belongs to that day
    n = len(c)
    atr_at = np.full(n, np.nan)
    if n == 0:
        return atr_at
    ends = np.flatnonzero(np.r_[tday[1:] != tday[:-1], True])
    starts = np.r_[0, ends[:-1] + 1]
    dh = np.array([h[s:e + 1].max() for s, e in zip(starts, ends)])
    dl = np.array([l[s:e + 1].min() for s, e in zip(starts, ends)])
    dc = c[ends]
    atr = np.full(len(ends), np.nan)                         # ATR known once that day is complete
    trs = []
    a = np.nan
    for j in range(1, len(ends)):
        tr = max(dh[j] - dl[j], abs(dh[j] - dc[j - 1]), abs(dl[j] - dc[j - 1]))
        trs.append(tr)
        if len(trs) == ATR_N:
            a = float(np.mean(trs))
        elif len(trs) > ATR_N:
            a = (a * (ATR_N - 1) + tr) / ATR_N
        if len(trs) >= ATR_N:
            atr[j] = a
    # At bar i a day counts as complete only if a bar of a later day has already closed (its last bar index < i), or
    # bar i itself closes at the day's 17:00 end. Never "no more bars will come today": that would look ahead.
    day_end_min = tday * 1440 + _NY_DAY_END
    k = -1                                                    # index of the last complete day at bar i
    for i in range(n):
        while k + 1 < len(ends) and (ends[k + 1] < i or (ends[k + 1] == i and loc_min[i] >= day_end_min[i])):
            k += 1
        if k >= 0:
            atr_at[i] = atr[k]
    return atr_at


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    N, H = int(p["N"]), int(p["H"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-2018 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-2018 is an h1 strategy")
    if not 1 <= N <= 10 or H < 1:
        raise ValueError("IDEA-2018: 1 <= N <= 10 and H >= 1")
    s = ctx["series"][SERIES]
    val = np.asarray(s["value"], float)
    age = np.asarray(s["age_ms"], np.int64)

    c = np.asarray(bars["c"], float)
    h = np.asarray(bars["h"], float)
    l = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(cms)
    out = {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
           "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
           "hold_ms": np.full(n, np.nan)}
    if n == 0:
        return out
    x = SS.local(sym, cms)
    days = x["day"].astype(np.int64)                     # local New York date as days since 1970-01-01
    dec = (x["minute"] == x["close_min"]) & (x["weekday"] < 5)
    atr_at = _daily_atr(cms, h, l, c, sym)
    first_ms = ctx["first_ms"]
    hold = H * 24 * HOUR - HOUR
    epoch = date(1970, 1, 1)
    hol_cache, win_cache = {}, {}

    w = TARGET
    valid = False                 # the month's mix started at a month boundary and has no hole so far
    prev_i = None
    prev_y = None
    prev_month = None
    for i in np.flatnonzero(dec):
        i = int(i)
        dd = epoch + timedelta(days=int(days[i]))
        if dd.year not in hol_cache:
            hol_cache[dd.year] = _nyse_holidays(dd.year)
        if dd in hol_cache[dd.year]:
            continue                                      # not an NYSE business day: no decision bar
        month = (dd.year, dd.month)
        y = float(val[i])
        y_ok = bool(np.isfinite(y)) and 0 <= int(age[i]) <= MAX_AGE
        px_ok = bool(np.isfinite(c[i])) and c[i] > 0
        new_month = prev_month is not None and month != prev_month
        if new_month:
            w = TARGET                                    # the mix was reset after the previous month's last decision bar
            valid = prev_i is not None                    # a boundary seen with a usable previous bar
        if (prev_i is None or prev_y is None or not y_ok or not px_ok
                or int(cms[i] - cms[prev_i]) > MAX_GAP):
            valid = False                                 # state unknown for the rest of this month
            prev_i = i if px_ok else None
            prev_y = y if y_ok else None
            prev_month = month
            continue
        e = float(c[i] / c[prev_i] - 1.0)
        b = -_duration(prev_y) * (y - prev_y) / 100.0 + prev_y / 100.0 / 252.0
        prev_i, prev_y, prev_month = i, y, month
        if 1.0 + e <= 0.0 or 1.0 + b <= 0.0:
            valid = False
            continue
        eq = w * (1.0 + e)
        w = eq / (eq + (1.0 - w) * (1.0 + b))
        cal = w - TARGET
        if not valid or cal == 0.0 or oms[i] < first_ms:
            continue
        if dd not in _last_n_business_days(dd.year, dd.month, N, win_cache):
            continue
        dist = float(atr_at[i])
        if not np.isfinite(dist) or dist <= 0:
            continue
        out["side"][i] = -1 if cal > 0 else 1             # stocks overweight -> month-end rebalancers sell -> short
        out["sl_dist"][i] = dist
        out["hold_ms"][i] = hold
    return out
