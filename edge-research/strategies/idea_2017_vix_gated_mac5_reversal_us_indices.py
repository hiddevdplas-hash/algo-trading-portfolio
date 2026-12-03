"""IDEA-2017: stress-gated MAC(5) multi-day reversal on US index CFDs (card v1,
ideas/cards/IDEA-2017-vix-gated-mac5-reversal-us-indices.md; rotation W01, design 1).

Rule rebuilt from the card (signal: Baltussen, van Bekkum & Da, JFE 2019, Eq. (2); gate, its lag and threshold: Nagel, RFS 2012,
Table 2); no code copied.
- h1 bars. Cash close of a day = close of the h1 bar whose local close minute equals the session table's close minute
  (engine.sessions, New York, Monday-Friday). A day counts if it has that bar. Day high / low = extremes of the h1 bars after the
  previous counted close up to and including this one.
- r_d = ln(C_d / C_(d-1)) over consecutive counted days. S_d = 4 r_d + 3 r_(d-1) + 2 r_(d-2) + r_(d-3).
  sigma_d = sample SD of the last 60 r (r_d included). z_d = S_d / (sigma_d * sqrt(30)). No signal before 64 counted days exist.
- Gate: W = ctx["series"]["vix:VIX:close"]["value"] read at the cash-close bar of counted day d-3 (= the VIX close of the trading
  day before it, V_(d-4): Nagel's five-day lag). Entry only if W >= theta. NaN, or a value older than 5 days at that bar, = no entry.
- z_d >= z_min: sell; z_d <= -z_min: buy; at market at the cash-close bar's close.
- Stop 1.5 x ATR(14) (Wilder, cash-day series). No target. Exit at the next counted cash close (exit flags on every counted close
  bar; a new signal may enter on the same bar). Backstop time exit 4 days.
params (card defaults): theta = 22, z_min = 0.5.
Class B rules, the Friday pre-close entry block, news modes and caps are applied by the engine, not here.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
"""
import numpy as np

from engine import sessions as SS

SYMBOLS = ("US500", "USTEC", "US30")
S_VIX = "vix:VIX:close"
_DAY = 86_400_000
_SIG_N = 60
_ATR_N = 14
_K_STOP = 1.5
_GATE_LAG = 3                                   # counted days back: W at day d-3 = V_(d-4)
_MAX_AGE = 5 * _DAY
_HOLD_MS = 4 * _DAY
_W = np.array([4.0, 3.0, 2.0, 1.0])             # weights on r_d, r_(d-1), r_(d-2), r_(d-3)


def _wilder(x, n, first):
    """Wilder average of x with the seed = mean of x[first:first+n]; NaN before."""
    out = np.full(len(x), np.nan)
    if len(x) < first + n:
        return out
    out[first + n - 1] = x[first:first + n].mean()
    for j in range(first + n, len(x)):
        out[j] = out[j - 1] + (x[j] - out[j - 1]) / n
    return out


def intents(bars, params, ctx):
    theta = float(params.get("theta", 22))
    z_min = float(params.get("z_min", 0.5))
    sym = str(ctx.get("symbol", ""))
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-2017 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-2017 is an h1 strategy")
    n = len(bars["c"])
    side = np.zeros(n, np.int64)
    sl = np.full(n, np.nan)
    hold = np.full(n, np.nan)
    exl = np.zeros(n, bool)
    exs = np.zeros(n, bool)
    out = {"side": side, "sl_dist": sl, "hold_ms": hold, "exit_long": exl, "exit_short": exs}
    if n == 0:
        return out

    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    xc = SS.local(sym, cms)
    xo = SS.local(sym, oms)
    mark = (xc["minute"] == xc["close_min"]) & (xc["weekday"] < 5) & (xo["day"] == xc["day"])
    cc = np.nonzero(mark)[0]
    m = len(cc)
    if m < 2:
        return out
    exl[cc] = True                              # every counted close ends the one-day hold
    exs[cc] = True

    c = np.asarray(bars["c"], float)
    C = c[cc]
    starts = np.r_[0, cc[:-1] + 1]
    H = np.maximum.reduceat(np.asarray(bars["h"], float)[: cc[-1] + 1], starts)
    L = np.minimum.reduceat(np.asarray(bars["l"], float)[: cc[-1] + 1], starts)
    pc = np.r_[np.nan, C[:-1]]
    tr = np.maximum(H - L, np.maximum(np.abs(H - pc), np.abs(L - pc)))
    atr = _wilder(tr, _ATR_N, 1)

    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.r_[np.nan, np.log(C[1:] / C[:-1])]
    S = np.full(m, np.nan)
    sig = np.full(m, np.nan)
    for j in range(_SIG_N + 3, m):              # counted day j + 1 >= 64; r[j-59..j] uses closes <= j only
        S[j] = _W @ r[j - 3:j + 1][::-1]
        sig[j] = np.std(r[j - _SIG_N + 1:j + 1], ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = S / (sig * np.sqrt(30.0))

    ser = ctx["series"][S_VIX]
    v = np.asarray(ser["value"], float)[cc]
    age = np.asarray(ser["age_ms"], np.int64)[cc]
    gate_ok = np.zeros(m, bool)
    gv = np.full(m, np.nan)
    gv[_GATE_LAG:] = v[:-_GATE_LAG]
    ga = np.full(m, -1, np.int64)
    ga[_GATE_LAG:] = age[:-_GATE_LAG]
    with np.errstate(invalid="ignore"):
        gate_ok = np.isfinite(gv) & (ga >= 0) & (ga <= _MAX_AGE) & (gv >= theta)

    live = oms[cc] >= ctx["first_ms"]
    ok = live & gate_ok & np.isfinite(z) & (sig > 0) & np.isfinite(atr) & (atr > 0)
    with np.errstate(invalid="ignore"):
        longs = ok & (z <= -z_min)
        shorts = ok & (z >= z_min)
    side[cc[longs]] = 1
    side[cc[shorts]] = -1
    ent = longs | shorts
    sl[cc[ent]] = _K_STOP * atr[ent]
    hold[cc[ent]] = _HOLD_MS
    return out
