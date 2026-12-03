"""IDEA-1042: head-and-shoulders neckline break, FX majors (open slot)
(card ideas/cards/IDEA-1042-head-shoulders-neckline-break-fx.md, v1).

h1 bars, EURUSD, USDJPY, GBPUSD, AUDUSD. Class B by the engine (flat for the weekend); nothing about classes, news or caps is coded here.

ATR_i  = mean of the true range over the 50 bars ending at i (TR_i = max(h_i, c_{i-1}) - min(l_i, c_{i-1})); NaN before 50.
Zigzag (state updated at each bar's close, from the first bar with an ATR):
  up swing:   track the highest high since the last low pivot (ext) and the lowest low after ext (opp).
              A HIGH pivot at ext is confirmed at bar i when c_i <= ext - k * ATR_i; the swing turns down with opp as its extreme.
  down swing: mirror (LOW pivot at the lowest low confirmed when c_i >= ext + k * ATR_i).
  A pivot is known only from its confirmation bar on (never earlier).
Top (sell): when a HIGH pivot is confirmed at bar i and the last five pivots are H1 L2 H3 L4 H5 (prices P1..P5, bars t1..t5):
  head  = P3 - (P2 + P4) / 2
  P3 > P1, P3 > P5, min(P1, P5) > max(P2, P4), |P1 - P5| <= S * head, |P2 - P4| <= S * head   (S = 0.5, fixed)
  neckline N(j) = P2 + (P4 - P2) * (j - t2) / (t4 - t2)
  armed from bar i to bar i + (t5 - t1) (the pattern's own width); disarmed by a close above P5, by the next pivot, or by entry.
  Entry: the first armed bar j whose close is below N(j) -> sell at market, provided N(j) - c_j <= 1 ATR_j (else the pattern is
  dropped: the break is already spent). Stop P5 + 0.1 ATR_j; target N(j) - head (the measured move); time exit after H bars.
Bottom (buy): the exact mirror (L1 H2 L3 H4 L5, head = (P2 + P4) / 2 - P3, ...).
Closed bars only: every value at bar i uses bars <= i.
params: k (3.0; grid 2, 3, 4), H (24 h1 bars; grid 12, 24, 48).
"""
import numpy as np

DEFAULTS = {"k": 3.0, "H": 24}
SYMBOLS = ("EURUSD", "USDJPY", "GBPUSD", "AUDUSD")
ATR_N = 50
S_SYM = 0.5
MAX_GAP_ATR = 1.0
STOP_BUF_ATR = 0.1
BAR_MS = 3_600_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def _atr(h, l, c):
    n = len(c)
    tr = np.full(n, np.nan)
    if n == 0:
        return tr
    tr[0] = h[0] - l[0]
    if n > 1:
        tr[1:] = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])
    atr = np.full(n, np.nan)
    cs = np.cumsum(np.concatenate([[0.0], tr]))
    for i in range(ATR_N - 1, n):
        atr[i] = (cs[i + 1] - cs[i + 1 - ATR_N]) / ATR_N   # trailing window: bars i-49 .. i
    return atr


def _pattern(piv, top):
    """piv: last five pivots [(kind, price, bar)], kind +1 high / -1 low. Returns (head, t2, P2, t4, P4, P5, width) or None."""
    kinds = [p[0] for p in piv]
    want = [1, -1, 1, -1, 1] if top else [-1, 1, -1, 1, -1]
    if kinds != want:
        return None
    s = 1.0 if top else -1.0              # mirror a bottom into a top
    P = [s * p[1] for p in piv]
    t = [p[2] for p in piv]
    head = P[2] - (P[1] + P[3]) / 2.0
    if not (head > 0 and P[2] > P[0] and P[2] > P[4] and min(P[0], P[4]) > max(P[1], P[3])):
        return None
    if abs(P[0] - P[4]) > S_SYM * head or abs(P[1] - P[3]) > S_SYM * head:
        return None
    if t[3] <= t[1]:
        return None
    return head, t[1], P[1], t[3], P[3], P[4], t[4] - t[0]


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    k, H = float(p["k"]), int(p["H"])
    if ctx.get("symbol") not in SYMBOLS:
        raise ValueError(f"IDEA-1042 trades {SYMBOLS}, not {ctx.get('symbol')}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1042 is an h1 strategy")
    if k <= 0 or H <= 0:
        raise ValueError("IDEA-1042: k > 0, H > 0")
    h = np.asarray(bars["h"], float)
    l = np.asarray(bars["l"], float)
    c = np.asarray(bars["c"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out
    first_ms = ctx.get("first_ms", -np.inf)
    atr = _atr(h, l, c)

    pivots = []            # (kind, price, bar)
    d = 0                  # +1 up swing, -1 down swing, 0 not started
    ext = opp = np.nan
    ext_i = opp_i = -1
    armed = None           # dict for the live pattern

    for i in range(n):
        a = atr[i]
        if not np.isfinite(a) or not (np.isfinite(h[i]) and np.isfinite(l[i]) and np.isfinite(c[i])):
            continue
        new_pivot = None
        if d == 0:
            d, ext, ext_i, opp, opp_i = 1, h[i], i, l[i], i
        elif d == 1:
            if h[i] > ext:
                ext, ext_i, opp, opp_i = h[i], i, l[i], i
            elif l[i] < opp:
                opp, opp_i = l[i], i
            if c[i] <= ext - k * a:
                new_pivot = (1, ext, ext_i)
                d, ext, ext_i, opp, opp_i = -1, opp, opp_i, h[i], i
        else:
            if l[i] < ext:
                ext, ext_i, opp, opp_i = l[i], i, h[i], i
            elif h[i] > opp:
                opp, opp_i = h[i], i
            if c[i] >= ext + k * a:
                new_pivot = (-1, ext, ext_i)
                d, ext, ext_i, opp, opp_i = 1, opp, opp_i, l[i], i

        if new_pivot is not None:
            pivots.append(new_pivot)
            if len(pivots) > 5:
                pivots.pop(0)
            armed = None                       # any new pivot ends a live pattern
            if len(pivots) == 5:
                top = new_pivot[0] == 1
                pat = _pattern(pivots, top)
                if pat is not None:
                    head, t2, P2, t4, P4, P5, width = pat
                    armed = {"s": 1.0 if top else -1.0, "head": head, "t2": t2, "P2": P2, "t4": t4, "P4": P4,
                             "P5": P5, "until": i + width}

        if armed is None:
            continue
        if i > armed["until"]:
            armed = None
            continue
        s = armed["s"]
        x = s * c[i]                           # mirrored close (a bottom behaves as a top)
        if x > armed["P5"]:
            armed = None
            continue
        neck = armed["P2"] + (armed["P4"] - armed["P2"]) * (i - armed["t2"]) / (armed["t4"] - armed["t2"])
        if x >= neck:
            continue
        gap = neck - x
        armed_now, armed = armed, None         # one decision per pattern
        if gap > MAX_GAP_ATR * a or oms[i] < first_ms:
            continue
        sl = armed_now["P5"] + STOP_BUF_ATR * a - x
        tp = armed_now["head"] - gap
        if not (sl > 0 and tp > 0):
            continue
        out["side"][i] = -1 if s > 0 else 1
        out["sl_dist"][i] = sl
        out["tp_dist"][i] = tp
        out["hold_ms"][i] = float(H * BAR_MS)
    return out
