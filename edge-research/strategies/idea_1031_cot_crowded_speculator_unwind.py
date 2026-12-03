"""IDEA-1031: crowded-speculator unwind (card ideas/cards/IDEA-1031-cot-crowded-speculator-unwind.md, v1).

h1 bars, New York clock (America/New_York, daylight saving via engine.timeutil).
Outside series (declared on the card, all ten carried by every job): CFTC Legacy, futures only, non-commercial long / short of the
traded symbol's market (current vintage). ctx["series"][name] = {"value", "release_ms", "age_ms"}: the latest value released strictly
before bar i's close.
Reports: scanning bars in time order, a new report is recorded when the long and the short series both have a finite value with the
same release_ms and that release_ms differs from the last recorded one. x = (long - short) / (long + short), in the futures market's
terms (long = long the foreign currency / gold); for USDJPY the price is the inverse (sign -1).
Decision bar = the h1 bar whose close is 16:00 New York, Monday to Friday; its close is the day's close d. Entries Monday to Thursday.
At a decision bar i:
  P = share of the previous 52 recorded reports (the current one excluded) whose x is strictly below the current x; needs 52;
      no entry if the current report's age_ms > 14 days or a value is NaN.
  crowd = +1 if P >= 1 - q, -1 if P <= q, else none.
  f = sign * d (foreign-asset terms): break down if f_i < min of the previous N decision closes (in f terms), break up if > max.
  crowd +1 and break down -> trade -1 (foreign terms); crowd -1 and break up -> trade +1. Pair side = sign * trade.
  Stop D = mean over the last 20 decision bars (current included) of max(h) - min(l) of the 24 bars ending at each.
  No target; time exit 72 h after the fill; class B weekend flat by the engine.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params: q (0.20; grid 0.10, 0.20, 0.30), N (10; grid 5, 10, 20).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"q": 0.20, "N": 10}
MARKETS = {"EURUSD": ("099741", 1), "GBPUSD": ("096742", 1), "USDJPY": ("097741", -1), "AUDUSD": ("232741", 1),
           "XAUUSD": ("088691", 1)}
LONG = "cot:legacy:{}:Noncommercial Positions-Long (All)"
SHORT = "cot:legacy:{}:Noncommercial Positions-Short (All)"
ZONE = "America/New_York"
DECISION = 16 * 60
REPORTS = 52
MAX_AGE = 14 * 86_400_000
RANGE_DAYS = 20
HOLD = 72 * 3_600_000
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    q, N = float(p["q"]), int(p["N"])
    sym = ctx["symbol"]
    if sym not in MARKETS:
        raise ValueError(f"IDEA-1031 trades {tuple(MARKETS)}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1031 is an h1 strategy")
    if N < 1 or not 0.0 < q < 0.5:
        raise ValueError("IDEA-1031: N >= 1 and 0 < q < 0.5")
    code, sign = MARKETS[sym]
    ser = ctx["series"]
    sl_, ss_ = ser[LONG.format(code)], ser[SHORT.format(code)]
    vl, vs = np.asarray(sl_["value"], float), np.asarray(ss_["value"], float)
    rl, rs = np.asarray(sl_["release_ms"], np.int64), np.asarray(ss_["release_ms"], np.int64)
    al = np.asarray(sl_["age_ms"], np.int64)

    c = np.asarray(bars["c"], float)
    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out
    lc = local_ms(cms, ZONE)
    cday, cmin = lc // DAY, (lc % DAY) // MIN
    wday = (cday + 3) % 7                              # 1970-01-01 was a Thursday: 0 = Monday
    first_ms = ctx["first_ms"]

    xs = []                                            # x of recorded reports, in release order
    last_rel = -1
    closes = []                                        # decision closes d (foreign terms), in time order
    ranges = []
    for i in range(n):
        if rl[i] >= 0 and rl[i] == rs[i] and rl[i] != last_rel and np.isfinite(vl[i]) and np.isfinite(vs[i]) \
                and vl[i] + vs[i] > 0:
            xs.append((vl[i] - vs[i]) / (vl[i] + vs[i]))
            last_rel = int(rl[i])
        if int(cmin[i]) != DECISION or int(wday[i]) > 4:
            continue
        f = sign * c[i]
        prev_closes = closes[-N:]
        closes.append(f)
        if i >= 23:
            ranges.append(float(np.max(h[i - 23:i + 1]) - np.min(lo[i - 23:i + 1])))
        if int(wday[i]) > 3 or oms[i] < first_ms:
            continue                                   # Friday: recorded, no entry
        if len(prev_closes) < N or len(ranges) < RANGE_DAYS or len(xs) < REPORTS + 1:
            continue
        if not (np.isfinite(vl[i]) and np.isfinite(vs[i])) or rl[i] != last_rel or al[i] < 0 or al[i] > MAX_AGE:
            continue
        x = xs[-1]
        P = float(np.mean(np.asarray(xs[-REPORTS - 1:-1]) < x))
        if P >= 1.0 - q:
            crowd = 1
        elif P <= q:
            crowd = -1
        else:
            continue
        if crowd == 1 and f < min(prev_closes):
            trade = -1
        elif crowd == -1 and f > max(prev_closes):
            trade = 1
        else:
            continue
        D = float(np.mean(ranges[-RANGE_DAYS:]))
        if not np.isfinite(D) or D <= 0:
            continue
        out["side"][i] = sign * trade
        out["sl_dist"][i] = D
        out["hold_ms"][i] = HOLD
    return out
