"""IDEA-3018: Gold on real-yield and dollar pressure, weekly
(card ideas/cards/IDEA-3018-gold-real-yield-dollar-pressure-weekly.md, v1).

h1 bars, XAUUSD only, New York clock (America/New_York via engine.timeutil).
Outside series fred:DFII10 and fred:DTWEXBGS: ctx["series"][name] = {"value", "release_ms", "age_ms"}, the latest value released
strictly before bar i's close.
Weekly sample at the h1 bar closing 10:00 New York on Tuesday (one per New York week): r = DFII10, d = DTWEXBGS, if both finite,
d > 0, DFII10 age <= 5 days, DTWEXBGS age <= 9 days; else no sample that week.
Score at week t (samples at t and t - L weeks): dr = r_t - r_(t-L); dd = ln(d_t / d_(t-L)); sigma_r, sigma_d = std of the 1-week
changes (consecutive-week samples only) over the last 104 weeks up to t, >= 52 changes, times sqrt(L).
S = -0.5 * (dr / sigma_r + dd / sigma_d). S >= z_in -> buy; S <= -z_in -> sell; market order at the bar's close.
Stop 2 * D, D = mean over the last 20 weekday 10:00 New York bars (current included) of max(h) - min(l) of the 24 bars ending at
each (>= 20 needed). No target; time exit 72 h after the fill. Class B weekend flat and news modes are the engine's.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params: L (4; grid 2, 4, 8), z_in (0.5; grid 0.25, 0.5, 1.0).
"""
import math

import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"L": 4, "z_in": 0.5}
SYMBOLS = ("XAUUSD",)
S_RY = "fred:DFII10"
S_USD = "fred:DTWEXBGS"
ZONE = "America/New_York"
DECISION = 10 * 60          # minute of the New York day at which the decision bar closes
TUESDAY = 1                 # 0 = Monday
MAX_AGE_RY = 5 * 86_400_000
MAX_AGE_USD = 9 * 86_400_000
SIGMA_WEEKS = 104
SIGMA_MIN = 52
RANGE_DAYS = 20
STOP_RANGES = 2.0
HOLD = 72 * 3_600_000
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def _sigma(samples, week, key):
    """std of 1-week changes of samples[key] over weeks in (week - SIGMA_WEEKS, week], consecutive weeks only."""
    ch = []
    for w in range(week - SIGMA_WEEKS + 1, week + 1):
        a, b = samples.get(w - 1), samples.get(w)
        if a is not None and b is not None:
            ch.append(b[key] - a[key])
    if len(ch) < SIGMA_MIN:
        return float("nan")
    return float(np.std(np.asarray(ch), ddof=1))


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    L, z_in = int(p["L"]), float(p["z_in"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-3018 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-3018 is an h1 strategy")
    if L < 1 or z_in < 0:
        raise ValueError("IDEA-3018: L >= 1 and z_in >= 0")

    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(cms)
    out = _empty(n)
    if n == 0:
        return out

    sr, su = ctx["series"][S_RY], ctx["series"][S_USD]
    rv = np.asarray(sr["value"], float)
    ra = np.asarray(sr["age_ms"], np.int64)
    uv = np.asarray(su["value"], float)
    ua = np.asarray(su["age_ms"], np.int64)

    lc = local_ms(cms, ZONE)
    cday, cmin = lc // DAY, (lc % DAY) // MIN
    wday = (cday + 3) % 7                              # 1970-01-01 was a Thursday: 0 = Monday
    week = (cday - wday) // 7                          # New York week number (Monday-based)
    first_ms = ctx["first_ms"]

    samples = {}                                       # week -> {"r": DFII10, "d": ln(DTWEXBGS)}
    ranges = []
    for i in range(n):
        if int(cmin[i]) != DECISION or int(wday[i]) > 4:
            continue
        if i >= 23:
            ranges.append(float(np.max(h[i - 23:i + 1]) - np.min(lo[i - 23:i + 1])))
        if int(wday[i]) != TUESDAY:
            continue
        w = int(week[i])
        if w in samples:
            continue
        ok = (np.isfinite(rv[i]) and np.isfinite(uv[i]) and uv[i] > 0
              and 0 <= ra[i] <= MAX_AGE_RY and 0 <= ua[i] <= MAX_AGE_USD)
        if not ok:
            continue
        samples[w] = {"r": float(rv[i]), "d": math.log(float(uv[i]))}

        if oms[i] < first_ms:
            continue
        past = samples.get(w - L)
        if past is None or len(ranges) < RANGE_DAYS:
            continue
        sig_r, sig_d = _sigma(samples, w, "r"), _sigma(samples, w, "d")
        if not (np.isfinite(sig_r) and np.isfinite(sig_d) and sig_r > 0 and sig_d > 0):
            continue
        scale = math.sqrt(L)
        dr = samples[w]["r"] - past["r"]
        dd = samples[w]["d"] - past["d"]
        S = -0.5 * (dr / (sig_r * scale) + dd / (sig_d * scale))
        if S >= z_in:
            side = 1
        elif S <= -z_in:
            side = -1
        else:
            continue
        D = float(np.mean(ranges[-RANGE_DAYS:]))
        if not np.isfinite(D) or D <= 0:
            continue
        out["side"][i] = side
        out["sl_dist"][i] = STOP_RANGES * D
        out["hold_ms"][i] = HOLD
    return out
