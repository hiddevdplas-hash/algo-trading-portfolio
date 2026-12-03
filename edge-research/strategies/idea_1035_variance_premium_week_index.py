"""IDEA-1035: variance-risk-premium tails, held for the week (open slot)
(card ideas/cards/IDEA-1035-variance-premium-week-index.md, v1).

m30 bars, New York clock (America/New_York via engine.timeutil). Outside series: vix:VIX:close
(ctx["series"]["vix:VIX:close"] = {"value", "release_ms", "age_ms"}: the latest value released strictly before bar i's close).
  RV_i = 252/22 * sum of r_k^2 over bars i-1011 .. i (r_k = ln c_k - ln c_{k-1}; left out across a market break, i.e.
         open_ms[k] != close_ms[k-1]); at least 900 returns, else no value.
  IV = (VIX/100)^2; premium P = IV - RV_i.
Decision bar: the m30 bar closing 16:30 New York on a Monday whose VIX release in force is dated that Monday (New York date).
  p = share of the previous W records of P below P (current excluded; needs W records).
  p >= 1 - q -> buy; p <= q -> sell. Market order at the decision bar's close.
Stop 2.0 x D, D = mean over the last 20 dates with a 16:00 New York bar (t included) of max(h) - min(l) of the 48 bars ending at it.
Time exit 96 h after the fill; no target. Class B and news modes are the engine's.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params: q (0.3; grid 0.2, 0.3, 0.4), W (104; grid 52, 104, 156).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"q": 0.3, "W": 104}
SYMBOLS = ("US500", "USTEC")
SERIES = "vix:VIX:close"
ZONE = "America/New_York"
CASH_CLOSE = 16 * 60
DECISION = 16 * 60 + 30
RV_BARS = 1012
RV_MIN = 900
ANNUAL = 252.0 / 22.0
RANGE_DAYS = 20
STOP_D = 2.0
HOLD = 96 * 3_600_000
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def _rsum(x, w):
    cs = np.concatenate([[0.0], np.cumsum(x)])
    out = np.full(len(x), np.nan)
    if len(x) >= w:
        out[w - 1:] = cs[w:] - cs[:len(x) - w + 1]
    return out


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    q, W = float(p["q"]), int(p["W"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-1035 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "m30"):
        raise ValueError("IDEA-1035 is an m30 strategy")
    if not (0 < q < 0.5) or W < 1:
        raise ValueError("IDEA-1035: 0 < q < 0.5, W >= 1")
    s = ctx["series"][SERIES]
    val = np.asarray(s["value"], float)
    rel = np.asarray(s["release_ms"], np.int64)

    c = np.asarray(bars["c"], float)
    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out

    r = np.zeros(n)
    okr = np.zeros(n, bool)
    if n > 1:
        okr[1:] = (oms[1:] == cms[:-1]) & (c[1:] > 0) & (c[:-1] > 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            r[1:] = np.where(okr[1:], np.log(np.where(okr[1:], c[1:], 1.0)) - np.log(np.where(okr[1:], c[:-1], 1.0)), 0.0)
    rv_sum = _rsum(r * r, RV_BARS)
    rv_cnt = _rsum(okr.astype(float), RV_BARS)
    rv = np.where(rv_cnt >= RV_MIN, ANNUAL * rv_sum, np.nan)

    lc = local_ms(cms, ZONE)
    cday, cmin = lc // DAY, (lc % DAY) // MIN
    wday = (cday + 3) % 7                              # 1970-01-01 was a Thursday: 0 = Monday
    rday = np.where(rel >= 0, local_ms(np.maximum(rel, 0), ZONE) // DAY, -1)
    first_ms = ctx["first_ms"]

    ranges = []
    record = []
    for i in range(n):
        m = int(cmin[i])
        if m == CASH_CLOSE:
            if i >= 47:
                ranges.append(float(np.max(h[i - 47:i + 1]) - np.min(lo[i - 47:i + 1])))
            continue
        if m != DECISION or int(wday[i]) != 0:
            continue
        if rel[i] < 0 or int(rday[i]) != int(cday[i]) or not (np.isfinite(val[i]) and val[i] > 0):
            continue                                   # the VIX in force must be Monday's close
        if not np.isfinite(rv[i]):
            continue
        P = (val[i] / 100.0) ** 2 - float(rv[i])
        hist = record[-W:]
        record.append(P)
        if len(hist) < W or oms[i] < first_ms or len(ranges) < RANGE_DAYS:
            continue
        pct = float(np.mean(np.asarray(hist) < P))
        if pct >= 1.0 - q:
            sd = 1
        elif pct <= q:
            sd = -1
        else:
            continue
        D = float(np.mean(ranges[-RANGE_DAYS:]))
        if not np.isfinite(D) or D <= 0:
            continue
        out["side"][i] = sd
        out["sl_dist"][i] = STOP_D * D
        out["hold_ms"][i] = HOLD
    return out
