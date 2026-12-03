"""IDEA-1028: silver overshoot against gold, faded intraday (card ideas/cards/IDEA-1028-silver-overshoot-vs-gold-fade.md, v1).

h1 bars of XAGUSD (traded); context XAUUSD (DESIGN A14.1): ctx["context"]["XAUUSD"] = {"open_ms", "close_ms", "age_ms", "o", "h",
"l", "c"} aligned to the traded bars (the last gold bar closed at or before silver bar i's close; NaN in holes / before history).
Clock: New York (America/New_York, daylight saving via engine.timeutil).
Returns (natural logs), bar j:
  r_s[j] = ln c_s[j] - ln c_s[j-1], only if open_ms[j] == close_ms[j-1] (no market break in silver);
  r_g[j] = ln c_g[j] - ln c_g[j-1], only if gold is fresh at j and j-1 (context close_ms == silver close_ms, prices finite) and
           gold's open_ms[j] == gold's close_ms[j-1] (no market break in gold).
  A pair (r_s[j], r_g[j]) is valid when both exist.
At bar i (gold fresh at i, else no signal):
  over the last 500 bars (j = i-499 .. i) with valid pairs (>= 400 needed):
    beta = sum(r_s r_g) / sum(r_g^2); u = r_s - beta r_g; sigma = population standard deviation of u over those pairs.
  e = sum of u over bars i-L+1 .. i with the current beta; all L pairs must be valid (else no signal). z = e / (sigma sqrt(L)).
Entry: bars closing 04:00 .. 12:00 New York (inclusive), Monday to Friday, open_ms >= first_ms: sell if z >= k, buy if z <= -k,
  market order. Stop = max(|e| * c_s[i], ATR24), ATR24 = mean true range of the 24 bars ending at i (true range uses the previous
  close). Exit: exit_long where z >= 0, exit_short where z <= 0 (any later bar with a signal value); time exit 8 h; class A by the
  engine. No target.
Closed bars only: every value at bar i uses bars <= i; gold values are the aligned closed context bars.
params: k (2.5; grid 2.0, 2.5, 3.0), L (4; grid 2, 4, 8).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"k": 2.5, "L": 4}
CONTEXT = "XAUUSD"
ZONE = "America/New_York"
WIN = 500
MIN_PAIRS = 400
ATR_N = 24
FIRST, LAST = 4 * 60, 12 * 60                          # entry bars closing 04:00 .. 12:00 New York
HOLD = 8 * 3_600_000
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan), "exit_long": np.zeros(n, bool), "exit_short": np.zeros(n, bool)}


def _rsum(x, w):
    """Trailing sums over w elements (fewer at the start): s[i] = sum x[max(0, i-w+1) .. i]."""
    cs = np.concatenate([[0.0], np.cumsum(x)])
    idx = np.arange(len(x))
    return cs[idx + 1] - cs[np.maximum(0, idx - w + 1)]


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    k, L = float(p["k"]), int(p["L"])
    if ctx["symbol"] != "XAGUSD":
        raise ValueError(f"IDEA-1028 trades XAGUSD, not {ctx['symbol']}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1028 is an h1 strategy")
    if L < 1 or L > WIN or k <= 0:
        raise ValueError("IDEA-1028: 1 <= L <= 500 and k > 0")
    g = ctx["context"][CONTEXT]
    gc = np.asarray(g["c"], float)
    gcl = np.asarray(g["close_ms"], np.int64)
    gop = np.asarray(g["open_ms"], np.int64)

    c = np.asarray(bars["c"], float)
    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n < 2:
        return out

    fresh = (gcl == cms) & np.isfinite(gc) & (gc > 0)
    rs = np.full(n, np.nan)
    rg = np.full(n, np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        rs[1:] = np.where(oms[1:] == cms[:-1], np.log(c[1:]) - np.log(c[:-1]), np.nan)
        okg = fresh[1:] & fresh[:-1] & (gop[1:] == gcl[:-1])
        rg[1:] = np.where(okg, np.log(np.where(fresh[1:], gc[1:], 1.0)) - np.log(np.where(fresh[:-1], gc[:-1], 1.0)), np.nan)
    valid = np.isfinite(rs) & np.isfinite(rg)
    a = np.where(valid, rs, 0.0)
    b = np.where(valid, rg, 0.0)
    cnt = _rsum(valid.astype(float), WIN)
    Sab, Sbb = _rsum(a * b, WIN), _rsum(b * b, WIN)
    Sa, Sb, Saa = _rsum(a, WIN), _rsum(b, WIN), _rsum(a * a, WIN)
    La, Lb, Lcnt = _rsum(a, L), _rsum(b, L), _rsum(valid.astype(float), L)

    with np.errstate(divide="ignore", invalid="ignore"):
        beta = Sab / Sbb
        su = Sa - beta * Sb
        suu = Saa - 2 * beta * Sab + beta * beta * Sbb
        var = suu / cnt - (su / cnt) ** 2
        sigma = np.sqrt(np.maximum(var, 0.0))
        e = La - beta * Lb
        z = e / (sigma * np.sqrt(L))
    idx = np.arange(n)
    ok = fresh & (cnt >= MIN_PAIRS) & (Sbb > 0) & (sigma > 0) & (Lcnt == L) & (idx >= L) & np.isfinite(z)
    z = np.where(ok, z, np.nan)

    prev_c = np.concatenate([[np.nan], c[:-1]])
    tr = np.maximum(h - lo, np.maximum(np.abs(h - prev_c), np.abs(lo - prev_c)))
    tr[0] = h[0] - lo[0]
    atr = _rsum(tr, ATR_N) / ATR_N
    atr[:ATR_N - 1] = np.nan

    lc = local_ms(cms, ZONE)
    cday, cmin = lc // DAY, (lc % DAY) // MIN
    wday = (cday + 3) % 7                              # 0 = Monday
    window = (cmin >= FIRST) & (cmin <= LAST) & (wday <= 4) & (oms >= ctx["first_ms"])

    out["exit_long"] = np.isfinite(z) & (z >= 0)
    out["exit_short"] = np.isfinite(z) & (z <= 0)
    for i in np.nonzero(window & np.isfinite(z) & (np.abs(np.nan_to_num(z)) >= k))[0]:
        stop = max(abs(e[i]) * c[i], atr[i]) if np.isfinite(atr[i]) else np.nan
        if not np.isfinite(stop) or stop <= 0:
            continue
        out["side"][i] = -1 if z[i] >= k else 1
        out["sl_dist"][i] = stop
        out["hold_ms"][i] = HOLD
    return out
