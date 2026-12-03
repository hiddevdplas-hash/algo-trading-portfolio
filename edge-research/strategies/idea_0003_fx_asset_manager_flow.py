"""IDEA-0003: follow real-money currency flows, CFTC TFF asset managers' 4-week position change
(card ideas/cards/IDEA-0003-fx-asset-manager-flow.md, v1).

h1 bars. Clocks: London (Europe/London) for the entry, New York (America/New_York) for the exit; daylight saving via
engine.timeutil. Days for the ATR: New York trading days (17:00 -> 17:00 New York) from engine.dailybars, completed days only.
Outside series (declared on the card; every job carries all fifteen): CFTC Traders in Financial Futures, futures only, current
vintage: Asset_Mgr_Positions_Long_All, Asset_Mgr_Positions_Short_All and Open_Interest_All of the traded pair's currency future.
ctx["series"][name] = {"value", "release_ms", "age_ms"}: the latest as-of value released strictly before bar i's close.

Reports: scanning bars in time order, a new report is recorded when the three series all have finite values with the same
release_ms and that release_ms differs from the last recorded one. A = (long - short) / open interest of that report.
D4 = A(report j) - A(report j - 4). For the latest recorded report j: z = D4_j / SD(D4 of reports j-104 .. j-1; population SD).
Decision bar: the h1 bar whose close is 08:00 London on a Monday (London weekday 0), open_ms >= first_ms. At it:
  - the report in force at bar i is the latest recorded one (its release_ms equals the series' release_ms at i);
  - it was released at most 4 days before bar i's close, and 4-10 days after the report before it (skips catch-up weeks);
  - 104 D4 values before it, all finite, SD > 0;
  - side = sign(D4) x ORIENT[symbol] when |z| >= k (ORIENT -1 where the USD is the base currency: USDJPY, USDCAD);
  - stop = M x ATR(14) of completed New York days (Wilder), at the bar's close; no target;
  - exit: at the close of the h1 bar whose close is 11:00 New York on the Friday of the same week (exit_long / exit_short on
    every such bar; the engine's class-B weekend flat applies anyway).
Closed bars only: values at bar i use bars <= i and series released before bar i's close.
params: k (0.75; grid 0.5, 0.75, 1.0). Fixed: M = 2.0, ATR 14 days, 104-report window, 4-report change.
"""
import numpy as np

from engine import dailybars
from engine.timeutil import local_ms

DEFAULTS = {"k": 0.75}
M_STOP = 2.0
ATR_N = 14
WINDOW = 104
LAG = 4
MARKETS = {"EURUSD": ("099741", 1), "GBPUSD": ("096742", 1), "AUDUSD": ("232741", 1),
           "USDJPY": ("097741", -1), "USDCAD": ("090741", -1)}
LONG = "cot:tff:{}:Asset_Mgr_Positions_Long_All"
SHORT = "cot:tff:{}:Asset_Mgr_Positions_Short_All"
OI = "cot:tff:{}:Open_Interest_All"
ENTRY_MIN = 8 * 60            # 08:00 London
EXIT_MIN = 11 * 60            # 11:00 New York
MAX_AGE = 4 * 86_400_000
GAP_MIN, GAP_MAX = 4 * 86_400_000, 10 * 86_400_000
DAY = 86_400_000
MIN = 60_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan), "exit_long": np.zeros(n, bool), "exit_short": np.zeros(n, bool)}


def _wilder_atr(h, l, c, n):
    """Wilder ATR per day, using days 0..t only (NaN until n true ranges exist)."""
    m = len(c)
    out = np.full(m, np.nan)
    if m == 0:
        return out
    tr = np.empty(m)
    tr[0] = h[0] - l[0]
    if m > 1:
        pc = c[:-1]
        tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - pc), np.abs(l[1:] - pc)))
    if m >= n:
        a = float(np.mean(tr[:n]))
        out[n - 1] = a
        for t in range(n, m):
            a = (a * (n - 1) + tr[t]) / n
            out[t] = a
    return out


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    k = float(p["k"])
    sym = ctx["symbol"]
    if sym not in MARKETS:
        raise ValueError(f"IDEA-0003 trades {tuple(MARKETS)}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-0003 is an h1 strategy")
    if not k >= 0:
        raise ValueError("IDEA-0003: k >= 0")
    code, orient = MARKETS[sym]
    ser = [ctx["series"][f.format(code)] for f in (LONG, SHORT, OI)]
    val = [np.asarray(s["value"], float) for s in ser]
    rel = [np.asarray(s["release_ms"], np.int64) for s in ser]

    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(cms)
    out = _empty(n)
    if n == 0:
        return out

    lon = local_ms(cms, "Europe/London")
    lon_day, lon_min = lon // DAY, (lon % DAY) // MIN
    lon_wd = (lon_day + 3) % 7                         # 1970-01-01 was a Thursday: 0 = Monday
    ny = local_ms(cms, "America/New_York")
    ny_day, ny_min = ny // DAY, (ny % DAY) // MIN
    ny_wd = (ny_day + 3) % 7
    exit_bar = (ny_wd == 4) & (ny_min == EXIT_MIN)
    out["exit_long"] = exit_bar.copy()
    out["exit_short"] = exit_bar.copy()

    dl = dailybars.daily(bars)
    al = dailybars.aligned(bars)
    atr_d = _wilder_atr(np.asarray(dl["h"], float), np.asarray(dl["l"], float), np.asarray(dl["c"], float), ATR_N)
    d_idx = np.asarray(al["d_index"], np.int64)

    first_ms = ctx["first_ms"]
    shares, rels, d4 = [], [], []                      # per recorded report; d4[j] is NaN for the first LAG reports
    last_rel = -1
    for i in range(n):
        r0 = int(rel[0][i])
        if (r0 >= 0 and r0 != last_rel and r0 == int(rel[1][i]) == int(rel[2][i])
                and np.isfinite(val[0][i]) and np.isfinite(val[1][i]) and np.isfinite(val[2][i])):
            oi = float(val[2][i])
            a = (float(val[0][i]) - float(val[1][i])) / oi if oi > 0 else np.nan
            shares.append(a)
            rels.append(r0)
            d4.append(a - shares[-1 - LAG] if len(shares) > LAG else np.nan)
            last_rel = r0
        if not (int(lon_wd[i]) == 0 and int(lon_min[i]) == ENTRY_MIN) or oms[i] < first_ms:
            continue
        if len(d4) < WINDOW + 1 or int(rel[0][i]) != last_rel:
            continue
        if cms[i] - rels[-1] > MAX_AGE or not (GAP_MIN <= rels[-1] - rels[-2] <= GAP_MAX):
            continue
        cur = d4[-1]
        hist = np.asarray(d4[-1 - WINDOW:-1], float)
        if not np.isfinite(cur) or not np.all(np.isfinite(hist)):
            continue
        sd = float(np.sqrt(np.mean((hist - hist.mean()) ** 2)))
        if not sd > 0 or abs(cur / sd) < k or cur == 0:
            continue
        j = int(d_idx[i])
        if j < 0 or not np.isfinite(atr_d[j]) or atr_d[j] <= 0:
            continue
        out["side"][i] = int(np.sign(cur)) * orient
        out["sl_dist"][i] = M_STOP * float(atr_d[j])
    return out
