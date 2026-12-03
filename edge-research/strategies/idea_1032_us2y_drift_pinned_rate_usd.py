"""IDEA-1032: US 2-year yield drift in pinned-rate USD pairs (card ideas/cards/IDEA-1032-us2y-drift-pinned-rate-usd.md, v1).

h1 bars, New York clock (America/New_York, daylight saving via engine.timeutil).
Outside series: dgs:DGS2 (percent). ctx["series"]["dgs:DGS2"] = {"value", "release_ms", "age_ms"}: the latest value released
strictly before bar i's close. Scanning bars in time order, a release is recorded when release_ms is new and the value is finite.
Decision bar = the first h1 bar of the New York calendar week whose close is 10:00 New York, on Monday or Tuesday only.
At a decision bar i (open_ms >= first_ms):
  needs >= L + 1 recorded releases and the latest one's age_ms <= 5 days.
  delta = v[-1] - v[-1 - L]; long USD if delta > 0 and delta >= d / 100; short USD if delta < 0 and delta <= -d / 100.
  Pair side = USD side for USDJPY / USDCHF, the opposite for EURUSD.
  Stop = 2 * D, D = mean over the last 20 weekday 10:00 bars (current included) of max(h) - min(l) of the 24 bars ending at each.
  No target; time exit 100 h after the fill; class B weekend flat by the engine.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params: L (20; grid 10, 20, 40), d (10 bp; grid 0, 10, 20).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"L": 20, "d": 10}
USD_SIDE = {"USDJPY": 1, "USDCHF": 1, "EURUSD": -1}
SERIES = "dgs:DGS2"
ZONE = "America/New_York"
DECISION = 10 * 60
MAX_AGE = 5 * 86_400_000
RANGE_DAYS = 20
HOLD = 100 * 3_600_000
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    L, d = int(p["L"]), float(p["d"])
    sym = ctx["symbol"]
    if sym not in USD_SIDE:
        raise ValueError(f"IDEA-1032 trades {tuple(USD_SIDE)}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1032 is an h1 strategy")
    if L < 1 or d < 0:
        raise ValueError("IDEA-1032: L >= 1 and d >= 0")
    s = ctx["series"][SERIES]
    val = np.asarray(s["value"], float)
    rel = np.asarray(s["release_ms"], np.int64)
    age = np.asarray(s["age_ms"], np.int64)

    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(cms)
    out = _empty(n)
    if n == 0:
        return out
    lc = local_ms(cms, ZONE)
    cday, cmin = lc // DAY, (lc % DAY) // MIN
    wday = (cday + 3) % 7                              # 1970-01-01 was a Thursday: 0 = Monday
    week = cday - wday                                 # the Monday of the New York week
    first_ms = ctx["first_ms"]
    usd = USD_SIDE[sym]

    vals = []
    last_rel = -1
    ranges = []
    done_week = None
    for i in range(n):
        if rel[i] >= 0 and rel[i] != last_rel and np.isfinite(val[i]):
            vals.append(float(val[i]))
            last_rel = int(rel[i])
        if int(cmin[i]) != DECISION or int(wday[i]) > 4:
            continue
        if i >= 23:
            ranges.append(float(np.max(h[i - 23:i + 1]) - np.min(lo[i - 23:i + 1])))
        if done_week == int(week[i]):
            continue
        done_week = int(week[i])                       # the week's first 10:00 bar, whether it trades or not
        if int(wday[i]) > 1 or oms[i] < first_ms:
            continue
        if len(vals) < L + 1 or len(ranges) < RANGE_DAYS or rel[i] != last_rel or age[i] < 0 or age[i] > MAX_AGE:
            continue
        delta = vals[-1] - vals[-1 - L]
        band = d / 100.0
        if delta > 0 and delta >= band:
            side_usd = 1
        elif delta < 0 and delta <= -band:
            side_usd = -1
        else:
            continue
        D = float(np.mean(ranges[-RANGE_DAYS:]))
        if not np.isfinite(D) or D <= 0:
            continue
        out["side"][i] = usd * side_usd
        out["sl_dist"][i] = 2.0 * D
        out["hold_ms"][i] = HOLD
    return out
