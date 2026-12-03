"""IDEA-1037: intermarket non-confirmation fade (open slot)
(card ideas/cards/IDEA-1037-intermarket-non-confirmation-fade.md, v1).

h1 bars. Traded symbol -> its sibling, a context symbol (DESIGN A14.1): XAUUSD -> XAGUSD, US500 -> USTEC, EURUSD -> GBPUSD.
ctx["context"][SIB] = aligned closed sibling bars {"close_ms", "age_ms", "h", "l", "c", ...}; NaN in holes / before history.
At the close t of bar i (all windows by close time, bar i's own close included where stated):
  W  = bars j < i with close_ms[j] >= t - N days                         (the prior N days)
  K  = bars j <= i with close_ms[j] > t - 24 h                            (the last 24 hours)
  W' = bars j with t - (N + 1) days <= close_ms[j] <= t - 24 h            (the N days before those 24 hours)
  Upper break: c[i] > max h over W, and no close c[j] > its own prior-N-day high for j in K, j < i (a fresh break).
  Non-confirmation: sibling max h over K < sibling max h over W' (no new N-day sibling high in the last 24 h).
  -> sell. Lower break and sibling low mirrored -> buy.
  Sibling values must be fresh at bar i (age_ms == 0) and finite over K and W', else no signal.
  Stop: sell (max h over K) - c[i] + 0.5 * A; buy c[i] - (min l over K) + 0.5 * A; A = mean (h - l) over W.
  No target; time exit H hours after the fill; class B by the engine.
Closed bars only: every value at bar i uses bars <= i (traded and aligned sibling bars).
params: N (20 days; grid 10, 20, 40), H (48 h; grid 24, 48, 72).
"""
import numpy as np

DEFAULTS = {"N": 20, "H": 48}
SIBLING = {"XAUUSD": "XAGUSD", "US500": "USTEC", "EURUSD": "GBPUSD"}
DAY = 86_400_000
HOUR = 3_600_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    N, H = int(p["N"]), float(p["H"])
    sym = ctx["symbol"]
    if sym not in SIBLING:
        raise ValueError(f"IDEA-1037 trades {tuple(SIBLING)}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1037 is an h1 strategy")
    if N < 2 or H <= 0:
        raise ValueError("IDEA-1037: N >= 2, H > 0")
    sib = ctx["context"][SIBLING[sym]]
    sh = np.asarray(sib["h"], float)
    sl_ = np.asarray(sib["l"], float)
    sage = np.asarray(sib["age_ms"], np.int64)

    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    c = np.asarray(bars["c"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out
    first_ms = ctx["first_ms"]
    span = N * DAY
    # per-bar prior-N-day high / low of the traded symbol (W = j < i, close_ms[j] >= t - N days); NaN if W is short of N days
    ph = np.full(n, np.nan)
    pl = np.full(n, np.nan)
    start = np.searchsorted(cms, cms - span, side="left")
    for i in range(n):
        a = int(start[i])
        if a < i and cms[0] <= cms[i] - span:
            ph[i] = np.max(h[a:i])
            pl[i] = np.min(lo[a:i])
    up = c > ph                                         # NaN compares False
    dn = c < pl
    k_start = np.searchsorted(cms, cms - DAY, side="right")        # K: close_ms > t - 24 h
    w2_start = np.searchsorted(cms, cms - (N + 1) * DAY, side="left")
    for i in range(n):
        if oms[i] < first_ms or not (up[i] or dn[i]):
            continue
        ks = int(k_start[i])
        if ks > i:
            continue
        if up[i] and np.any(up[ks:i]):
            continue                                    # not a fresh upper break
        if dn[i] and np.any(dn[ks:i]):
            continue
        if sage[i] != 0:
            continue
        w2a = int(w2_start[i])
        if w2a >= ks or cms[0] > cms[i] - (N + 1) * DAY:
            continue
        sk_h, sk_l = sh[ks:i + 1], sl_[ks:i + 1]
        sw_h, sw_l = sh[w2a:ks], sl_[w2a:ks]
        if not (np.all(np.isfinite(sk_h)) and np.all(np.isfinite(sk_l)) and np.all(np.isfinite(sw_h))
                and np.all(np.isfinite(sw_l))):
            continue
        a = int(start[i])
        A = float(np.mean(h[a:i] - lo[a:i]))
        if not (A > 0):
            continue
        if up[i] and np.max(sk_h) < np.max(sw_h):
            out["side"][i] = -1
            out["sl_dist"][i] = float(np.max(h[ks:i + 1]) - c[i]) + 0.5 * A
        elif dn[i] and np.min(sk_l) > np.min(sw_l):
            out["side"][i] = 1
            out["sl_dist"][i] = float(c[i] - np.min(lo[ks:i + 1])) + 0.5 * A
        else:
            continue
        out["hold_ms"][i] = H * HOUR
    return out
