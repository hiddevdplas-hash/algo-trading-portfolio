"""IDEA-1029: UK100 translation lag after a sterling-specific London-morning move
(card ideas/cards/IDEA-1029-uk100-gbp-translation-lag.md, v1).

m30 bars of UK100 (traded); context EURGBP, GBPUSD (DESIGN A14.1): ctx["context"][SYM] = {"open_ms", "close_ms", "age_ms", "o", "h",
"l", "c"} aligned to the traded bars (last context bar closed at or before UK100 bar i's close; NaN in holes / before history).
Clock: London (Europe/London, daylight saving via engine.timeutil), weekdays.
A context value at a UK100 bar is used only when it is present and not stale: finite and its close_ms equals the UK100 bar's close_ms.
Per London date d with UK100 bars closing 08:00 (index a) and 11:00 (index b):
  g_E = ln EURGBP[b] - ln EURGBP[a]; g_U = ln GBPUSD[b] - ln GBPUSD[a]; G = (g_E - g_U) / 2 (positive = sterling weaker).
  G exists when all four values are usable; G is valid when also sign(g_E) == -sign(g_U) != 0.
  A = mean |G| over the previous 20 weekdays with a G (agreement not required; d excluded); needs 20.
  R20 = mean over the previous 20 weekdays (d excluded) of max(h) - min(l) of the UK100 bars inside 08:00-16:30 London
        (open >= 08:00, close <= 16:30).
Entry at the close of bar b (open_ms >= first_ms) if G valid and |G| >= k * A: buy if G > 0, sell if G < 0; market order.
Stop = 0.5 * R20. No target; time exit at X London: hold_ms = X - 11:00. Class A by the engine. One trade a day at most.
Closed bars only: every value at bar i uses bars <= i and aligned closed context bars.
params: k (2.0; grid 1.5, 2.0, 2.5), X (16:30; grid 13:00, 14:30, 16:30; given as "HH:MM" or minutes after midnight).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"k": 2.0, "X": "16:30"}
CONTEXT = ("EURGBP", "GBPUSD")
ZONE = "Europe/London"
START, DECIDE, SESSION_END = 8 * 60, 11 * 60, 16 * 60 + 30
LOOKBACK = 20
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def _minutes(x):
    if isinstance(x, str):
        hh, mm = x.split(":")
        return int(hh) * 60 + int(mm)
    return int(x)


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    k, X = float(p["k"]), _minutes(p["X"])
    if ctx["symbol"] != "UK100":
        raise ValueError(f"IDEA-1029 trades UK100, not {ctx['symbol']}")
    if ctx.get("timeframe") not in (None, "m30"):
        raise ValueError("IDEA-1029 is an m30 strategy")
    if k <= 0 or not DECIDE < X <= SESSION_END:
        raise ValueError("IDEA-1029: k > 0 and 11:00 < X <= 16:30")
    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(cms)
    out = _empty(n)
    if n == 0:
        return out
    cx = {}
    for s in CONTEXT:
        g = ctx["context"][s]
        cc = np.asarray(g["c"], float)
        use = np.isfinite(cc) & (cc > 0) & (np.asarray(g["close_ms"], np.int64) == cms)
        cx[s] = np.where(use, cc, np.nan)

    lc = local_ms(cms, ZONE)
    lo_ = local_ms(oms, ZONE)
    cday, cmin = lc // DAY, (lc % DAY) // MIN
    omin = (lo_ % DAY) // MIN
    oday = lo_ // DAY
    wday = (cday + 3) % 7                              # 0 = Monday
    first_ms = ctx["first_ms"]
    hold = (X - DECIDE) * MIN

    absG = []                                          # |G| of earlier weekdays with a G
    sess_ranges = []                                   # 08:00-16:30 range of earlier weekdays
    day = None
    a_idx = None
    s_hi, s_lo = -np.inf, np.inf

    def close_day():
        if day is not None and np.isfinite(s_hi) and np.isfinite(s_lo):
            sess_ranges.append(s_hi - s_lo)

    for i in range(n):
        d = int(cday[i])
        if d != day:
            close_day()
            day, a_idx, s_hi, s_lo = d, None, -np.inf, np.inf
        if int(wday[i]) > 4:
            continue
        if int(oday[i]) == d and int(omin[i]) >= START and int(cmin[i]) <= SESSION_END:
            s_hi, s_lo = max(s_hi, h[i]), min(s_lo, lo[i])
        if int(cmin[i]) == START:
            a_idx = i
            continue
        if int(cmin[i]) != DECIDE or a_idx is None:
            continue
        b = i
        eg = [cx["EURGBP"][a_idx], cx["EURGBP"][b], cx["GBPUSD"][a_idx], cx["GBPUSD"][b]]
        if not all(np.isfinite(eg)):
            continue
        gE = float(np.log(eg[1]) - np.log(eg[0]))
        gU = float(np.log(eg[3]) - np.log(eg[2]))
        G = (gE - gU) / 2.0
        prevA = absG[-LOOKBACK:]
        absG.append(abs(G))
        prevR = sess_ranges[-LOOKBACK:]
        if len(prevA) < LOOKBACK or len(prevR) < LOOKBACK or oms[i] < first_ms:
            continue
        if not (np.sign(gE) != 0 and np.sign(gE) == -np.sign(gU)):
            continue
        A = float(np.mean(prevA))
        if not A > 0 or abs(G) < k * A:
            continue
        R20 = float(np.mean(prevR))
        if not np.isfinite(R20) or R20 <= 0:
            continue
        out["side"][i] = 1 if G > 0 else -1
        out["sl_dist"][i] = 0.5 * R20
        out["hold_ms"][i] = hold
    return out
