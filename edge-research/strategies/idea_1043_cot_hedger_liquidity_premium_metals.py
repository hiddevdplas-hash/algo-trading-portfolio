"""IDEA-1043: hedgers' liquidity premium in metals (card ideas/cards/IDEA-1043-cot-hedger-liquidity-premium-metals.md, v1).

h1 bars, New York clock (America/New_York, daylight saving via engine.timeutil).
Outside series (declared on the card, all six carried by every job): CFTC Legacy, futures only, commercial long / short and open
interest of the traded symbol's market (current vintage). ctx["series"][name] = {"value", "release_ms", "age_ms"}: the latest value
released strictly before bar i's close.
Reports: scanning bars in time order, a new report is recorded when the three series all have finite values with the same
release_ms and that release_ms differs from the last recorded one. Net = long - short; Q = (Net - Net_prev) / OI (current report).
Decision bar = the first h1 bar of the New York calendar week whose close is 10:00 New York, on Monday or Tuesday only.
At a decision bar i (open_ms >= first_ms):
  the latest recorded report is the one in force at bar i (its release_ms equals the series' release_ms at i), released <= 4 days
  before bar i's close, and released 6-8 days after the report before it;
  z = Q_latest / SD(the previous 52 Q values, current excluded; population SD); needs 53 Q values and SD > 0.
  long if z >= k, short if z <= -k, nothing otherwise.
  Stop = 2 * D, D = mean over the last 20 weekday 10:00 bars (current included) of max(h) - min(l) of the 24 bars ending at each.
  No target; time exit H hours after the fill; class B weekend flat by the engine.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params: k (1.0; grid 0.5, 1.0, 1.5), H (76; grid 52, 76, 100).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"k": 1.0, "H": 76}
MARKETS = {"XAUUSD": "088691", "XAGUSD": "084691"}
LONG = "cot:legacy:{}:Commercial Positions-Long (All)"
SHORT = "cot:legacy:{}:Commercial Positions-Short (All)"
OI = "cot:legacy:{}:Open Interest (All)"
ZONE = "America/New_York"
DECISION = 10 * 60
WINDOW = 52
MAX_AGE = 4 * 86_400_000
GAP_MIN, GAP_MAX = 6 * 86_400_000, 8 * 86_400_000
RANGE_DAYS = 20
HOUR = 3_600_000
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    k, H = float(p["k"]), float(p["H"])
    sym = ctx["symbol"]
    if sym not in MARKETS:
        raise ValueError(f"IDEA-1043 trades {tuple(MARKETS)}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1043 is an h1 strategy")
    if k < 0 or H <= 0:
        raise ValueError("IDEA-1043: k >= 0 and H > 0")
    code = MARKETS[sym]
    ser = [ctx["series"][f.format(code)] for f in (LONG, SHORT, OI)]
    val = [np.asarray(s["value"], float) for s in ser]
    rel = [np.asarray(s["release_ms"], np.int64) for s in ser]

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

    nets, rels, qs = [], [], []                        # per recorded report; qs[j] belongs to report j + 1
    last_rel = -1
    ranges = []
    done_week = None
    for i in range(n):
        r0 = int(rel[0][i])
        if (r0 >= 0 and r0 != last_rel and r0 == int(rel[1][i]) == int(rel[2][i])
                and np.isfinite(val[0][i]) and np.isfinite(val[1][i]) and np.isfinite(val[2][i])):
            net = float(val[0][i]) - float(val[1][i])
            oi = float(val[2][i])
            if nets and oi > 0:
                qs.append((net - nets[-1]) / oi)
            elif nets:
                qs.append(np.nan)
            nets.append(net)
            rels.append(r0)
            last_rel = r0
        if int(cmin[i]) != DECISION or int(wday[i]) > 4:
            continue
        if i >= 23:
            ranges.append(float(np.max(h[i - 23:i + 1]) - np.min(lo[i - 23:i + 1])))
        if done_week == int(week[i]):
            continue
        done_week = int(week[i])                       # the week's first 10:00 bar, whether it trades or not
        if int(wday[i]) > 1 or oms[i] < first_ms:
            continue
        if len(qs) < WINDOW + 1 or len(ranges) < RANGE_DAYS or int(rel[0][i]) != last_rel:
            continue
        if cms[i] - rels[-1] > MAX_AGE or not (GAP_MIN <= rels[-1] - rels[-2] <= GAP_MAX):
            continue
        q = qs[-1]
        hist = np.asarray(qs[-1 - WINDOW:-1], float)
        if not np.isfinite(q) or not np.all(np.isfinite(hist)):
            continue
        sd = float(np.sqrt(np.mean((hist - hist.mean()) ** 2)))
        if not sd > 0:
            continue
        z = q / sd
        if z >= k:
            side = 1
        elif z <= -k:
            side = -1
        else:
            continue
        D = float(np.mean(ranges[-RANGE_DAYS:]))
        if not np.isfinite(D) or D <= 0:
            continue
        out["side"][i] = side
        out["sl_dist"][i] = 2.0 * D
        out["hold_ms"][i] = H * HOUR
    return out
