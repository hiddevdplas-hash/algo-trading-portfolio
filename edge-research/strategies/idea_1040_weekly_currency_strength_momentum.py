"""IDEA-1040: weekly cross-sectional currency momentum, strongest vs weakest cross (open slot)
(card ideas/cards/IDEA-1040-weekly-currency-strength-momentum.md, v2).

h1 bars, the 28 FX pairs of the 8 currencies; currency indices `all` (DESIGN A16): ctx["fx_index"][CCY] =
{"level", "segment_start", ...}. A "day" is 24 h1 bars (the store has no weekend bars). Lookback stated on the card: 1,440 bars.
Decision bar i: the Monday h1 bar closing at 10:00 London.
  For each currency c: m_c = level[i] - level[i - 24 L];
  s_c = SD of the 60 one-day changes level[i - 24 j] - level[i - 24 (j + 1)], j = 0..59;
  score_c = m_c / (s_c * sqrt(L)). Every level used must be finite and i - 1440 >= segment_start[i] for every currency, else no entry.
  S = the currency with the highest score, W = the lowest; trade only if score_S - score_W >= d.
  The pair whose two currencies are exactly S and W trades: long if its base is S, short if its base is W. Every other pair: nothing.
  A "day" is 24 bars of the traded pair's own h1 grid (the indices are aligned to each pair's own bars), so each pair ranks on its own
  grid: in rare weeks two pairs, or none, can enter; both are then held (A16 §1.5 measure covers it). s is the population SD (/ 60).
  Stop 1.5 * A, A = mean of the pair's 24-bar ranges (max h - min l) over the last 20 days. No target.
  Exit at the close of the Friday bar closing 12:00 New York (exit_long / exit_short); hold_ms 5 days as a backstop; class B.
params: L (10 days; grid 5, 10, 20), d (2.5; grid 0.0, 2.5, 3.5).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"L": 10, "d": 2.5}
CCYS = ("USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD")
DB = 24
SD_DAYS = 60
LOOKBACK = DB * SD_DAYS
ATR_DAYS = 20
STOP_A = 1.5
HOUR = 3_600_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan), "exit_long": np.zeros(n, bool), "exit_short": np.zeros(n, bool)}


def _wd_min(t, zone):
    loc = local_ms(t, zone)
    day = loc // DAY
    return (day + 3) % 7, (loc % DAY) // 60_000


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    L, dmin = int(p["L"]), float(p["d"])
    sym = ctx["symbol"]
    base, quote = sym[:3], sym[3:]
    if len(sym) != 6 or base not in CCYS or quote not in CCYS:
        raise ValueError(f"IDEA-1040 trades the 28 FX pairs of {CCYS}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1040 is an h1 strategy")
    if L < 1 or DB * L > LOOKBACK:
        raise ValueError("IDEA-1040: 1 <= L <= 60")
    fx = ctx["fx_index"]
    lev = {cc: np.asarray(fx[cc]["level"], float) for cc in CCYS}
    seg = {cc: np.asarray(fx[cc]["segment_start"], np.int64) for cc in CCYS}
    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(cms)
    out = _empty(n)
    if n == 0:
        return out
    first_ms = ctx["first_ms"]
    wl, ml = _wd_min(cms, "Europe/London")
    wn, mn = _wd_min(cms, "America/New_York")
    fri = (wn == 4) & (mn == 12 * 60)
    out["exit_long"][fri] = True
    out["exit_short"][fri] = True
    dec = np.flatnonzero((wl == 0) & (ml == 10 * 60))
    for i in dec:
        if oms[i] < first_ms or i < LOOKBACK:
            continue
        sc = {}
        ok = True
        for cc in CCYS:
            if i - LOOKBACK < seg[cc][i]:
                ok = False
                break
            pts = lev[cc][i - DB * np.arange(SD_DAYS + 1)]       # level[i], level[i-24], ..., level[i-1440]
            if not np.all(np.isfinite(pts)):
                ok = False
                break
            dchg = pts[:-1] - pts[1:]
            s = float(np.std(dchg))
            if not (s > 0):
                ok = False
                break
            sc[cc] = float(pts[0] - pts[L]) / (s * np.sqrt(L))
        if not ok:
            continue
        S = max(sc, key=sc.get)
        W = min(sc, key=sc.get)
        if sc[S] - sc[W] < dmin or {S, W} != {base, quote}:
            continue
        rng = [float(np.max(h[i - DB * (j + 1) + 1:i - DB * j + 1]) - np.min(lo[i - DB * (j + 1) + 1:i - DB * j + 1]))
               for j in range(ATR_DAYS)]
        A = float(np.mean(rng))
        if not (A > 0) or not np.isfinite(A):
            continue
        out["side"][i] = 1 if base == S else -1
        out["sl_dist"][i] = STOP_A * A
        out["hold_ms"][i] = 5 * DAY
    return out
