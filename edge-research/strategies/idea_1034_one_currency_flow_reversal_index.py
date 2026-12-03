"""IDEA-1034: one-currency flow reversal (fade the single currency whose strength index jumped while the dollar stayed quiet)
(card ideas/cards/IDEA-1034-one-currency-flow-reversal-index.md, v1).

h1 bars, New York clock (America/New_York via engine.timeutil). Currency indices: all (DESIGN A16;
ctx["fx_index"][CCY] = {"level", "close_ms", "age_ms", "n_fresh", "segment_start"}, aligned to the traded bars).
For each of the 8 currencies c at bar i:
  m_c = level_c[i] - level_c[i-L]
  s_c = sqrt(mean_{d=1..20} (level_c[i-24d] - level_c[i-24d-L])^2)      (all 20 must exist; s_c > 0)
  z_c = m_c / s_c
  lookback = 480 + L bars: i - 480 - L >= segment_start[i] for every currency; every level used finite, else no signal at i.
Card signal at i: X = argmax |z_c|; |z_X| >= k, X != USD, |z_USD| < 1.0, bar closes 03:00-12:00 New York, Monday-Friday.
Entry on X's dollar pair at bar i's close if no card signal at bars i-4 .. i-1 (conflict rule): fade X (z_X > 0 -> sell X).
Stop 1.5 x ATR(24) (simple mean of h1 true ranges, bars <= i). Exit: z of the pair's currency crossed zero (exit flags),
else time exit 4 h after the fill. Class rules, news modes and caps are the engine's.
Closed bars only: every value at bar i uses index levels and bars <= i.
params: k (2.0; grid 1.5, 2.0, 2.5), L (4; grid 2, 4, 8).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"k": 2.0, "L": 4}
CCYS = ("USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD")
PAIRS = {"EURUSD": ("EUR", 1), "GBPUSD": ("GBP", 1), "AUDUSD": ("AUD", 1), "NZDUSD": ("NZD", 1),
         "USDJPY": ("JPY", -1), "USDCHF": ("CHF", -1), "USDCAD": ("CAD", -1)}   # (currency X, +1 if X is the base)
ZONE = "America/New_York"
DAYS = 20
STEP = 24
USD_QUIET = 1.0
BLOCK = 4
HOLD = 4 * 3_600_000
STOP_ATR = 1.5
ATR_N = 24
WIN_LO, WIN_HI = 3 * 60, 12 * 60
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan), "exit_long": np.zeros(n, bool), "exit_short": np.zeros(n, bool)}


def _lag(a, j):
    """a[i - j] at i (NaN where i - j < 0)."""
    out = np.full(len(a), np.nan)
    if j < len(a):
        out[j:] = a[:len(a) - j]
    return out


def _zscores(fx, n, L):
    """z (8 x n) and validity (n) per the card; NaN where any input is missing."""
    look = DAYS * STEP + L
    idx = np.arange(n)
    z = np.full((len(CCYS), n), np.nan)
    ok = idx >= look
    for r, ccy in enumerate(CCYS):
        lev = np.asarray(fx[ccy]["level"], float)
        seg = np.asarray(fx[ccy]["segment_start"], np.int64)
        ok &= (idx - look) >= seg
        m = lev - _lag(lev, L)
        acc = np.zeros(n)
        for d in range(1, DAYS + 1):
            dd = _lag(lev, STEP * d) - _lag(lev, STEP * d + L)
            acc = acc + dd * dd                         # NaN propagates: no nan-skipping
        s = np.sqrt(acc / DAYS)
        with np.errstate(divide="ignore", invalid="ignore"):
            zc = m / s
        ok &= np.isfinite(zc) & (s > 0)
        z[r] = zc
    z[:, ~ok] = np.nan
    return z, ok


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    k, L = float(p["k"]), int(p["L"])
    sym = ctx["symbol"]
    if sym not in PAIRS:
        raise ValueError(f"IDEA-1034 trades {tuple(PAIRS)}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1034 is an h1 strategy")
    if k <= 0 or L < 1:
        raise ValueError("IDEA-1034: k > 0, L >= 1")
    X, orient = PAIRS[sym]
    fx = ctx["fx_index"]

    c = np.asarray(bars["c"], float)
    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out

    z, ok = _zscores(fx, n, L)
    az = np.where(ok, np.abs(z), -1.0)
    top = np.argmax(az, axis=0)                          # index of the largest |z| (ties: first in CCYS order)
    ztop = z[top, np.arange(n)]
    usd = CCYS.index("USD")

    lc = local_ms(cms, ZONE)
    cday, cmin = lc // DAY, (lc % DAY) // MIN
    wday = (cday + 3) % 7                               # 1970-01-01 was a Thursday: 0 = Monday
    window = (cmin >= WIN_LO) & (cmin <= WIN_HI) & (wday <= 4)

    with np.errstate(invalid="ignore"):
        sig = ok & window & (top != usd) & (np.abs(ztop) >= k) & (np.abs(z[usd]) < USD_QUIET)
    blocked = np.zeros(n, bool)
    for j in range(1, BLOCK + 1):
        blocked[j:] |= sig[:n - j]

    prev_c = np.concatenate([[np.nan], c[:-1]])
    tr = np.maximum(h - lo, np.maximum(np.abs(h - prev_c), np.abs(lo - prev_c)))
    tr[0] = h[0] - lo[0]
    cs = np.concatenate([[0.0], np.cumsum(tr)])
    atr = np.full(n, np.nan)
    if n >= ATR_N:
        atr[ATR_N - 1:] = (cs[ATR_N:] - cs[:n - ATR_N + 1]) / ATR_N

    rx = CCYS.index(X)
    mine = sig & ~blocked & (top == rx) & (oms >= ctx["first_ms"]) & np.isfinite(atr) & (atr > 0)
    side = -np.sign(ztop) * orient
    out["side"] = np.where(mine, side, 0).astype(np.int64)
    out["sl_dist"] = np.where(mine, STOP_ATR * atr, np.nan)
    out["hold_ms"] = np.where(mine, float(HOLD), np.nan)

    zx = z[rx]
    with np.errstate(invalid="ignore"):
        if orient > 0:                                   # long the pair = long X (bought after X fell): out when z_X >= 0
            out["exit_long"] = ok & (zx >= 0)
            out["exit_short"] = ok & (zx <= 0)
        else:                                            # long USDX = short X (sold after X rose): out when z_X <= 0
            out["exit_long"] = ok & (zx <= 0)
            out["exit_short"] = ok & (zx >= 0)
    return out
