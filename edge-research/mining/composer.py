"""DESIGN A15 mining sweep 1: the composer. Every drawn rule (mining/SPEC.md, mining/rules-sweep1.jsonl) compiles to this one
`intents(bars, params, ctx)` (engine/STRATEGY-API.md); `params` IS the rule's definition.

Structure (SPEC §2), for the look-ahead reviewer:
  - each family is ONE function `_long_<FAMILY>(P, X, blk, ctx)` returning (cond, defined): the LONG condition at every bar and where
    it is defined (all inputs it reads finite). P = traded prices (o, h, l, c); X = the family's extra inputs (context prices, COT
    signed net), or None;
  - the SHORT condition is the same function on mirrored inputs: P -> (-o, -l, -h, -c), context prices likewise, COT net -> -net
    (`_mirror`); nothing else is side-specific, and no parameter names a side;
  - mode `fade` (BRK, TOD, MAX, BAND, COT) and relation `opposite` (CTX) swap long and short;
  - events (all families but COT): true at i, and defined and false at i - 1 (`_event`); COT is a state (SPEC §3.8);
  - stop = stop_atr x ATR(14) at the decision bar; exit = target r x stop, time b bars, or none (exit on the opposite signal);
  - filters (session / vol / regime) are applied by the engine from the job, never here. Class rules, news modes, entry blocks,
    caps and costs are the engine's too.
Never read: bars["vol"] (A13), the news calendar, files, the network, random numbers.
"""
import numpy as np

from engine.timeutil import ams_offset_ms

TF_MS = {"m15": 900_000, "h1": 3_600_000, "h4": 14_400_000}
HOUR = 3_600_000

# SPEC §6.4: Legacy futures-only contract per traded symbol and the sign of a long future in that symbol
COT = {"EURUSD": ("099741", 1), "GBPUSD": ("096742", 1), "AUDUSD": ("232741", 1), "NZDUSD": ("112741", 1),
       "USDJPY": ("097741", -1), "USDCHF": ("092741", -1), "USDCAD": ("090741", -1), "XAUUSD": ("088691", 1),
       "XAGUSD": ("084691", 1), "XTIUSD": ("067651", 1), "US500": ("13874A", 1), "USTEC": ("209742", 1), "US30": ("124603", 1)}
COT_LONG = "Noncommercial Positions-Long (All)"
COT_SHORT = "Noncommercial Positions-Short (All)"


def cot_series(symbol):
    code = COT[symbol][0]
    return [f"cot:legacy:{code}:{COT_LONG}", f"cot:legacy:{code}:{COT_SHORT}"]


# ------------------------------------------------------------------ indicators (closed bars only; NaN during warm-up)
def atr(h, l, c, n=14):
    """Wilder ATR, seeded with the mean true range of the first n bars (as strategies/null_random.py)."""
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    out = np.full(len(c), np.nan)
    if len(c) >= n:
        out[n - 1] = tr[:n].mean()
        a = 1.0 / n
        for i in range(n, len(c)):
            out[i] = out[i - 1] + a * (tr[i] - out[i - 1])
    return out


def sma(x, n):
    """Trailing mean of the last n values (bar i included); NaN before n values exist."""
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        cs = np.cumsum(np.r_[0.0, x])
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def ema(x, n):
    """alpha = 2 / (n + 1), seeded with SMA(n) at bar n - 1."""
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        a = 2.0 / (n + 1)
        out[n - 1] = x[:n].mean()
        for i in range(n, len(x)):
            out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def rsi(c, n):
    """Wilder RSI, seeded with the mean gain / loss of the first n changes; defined from bar n."""
    out = np.full(len(c), np.nan)
    if len(c) <= n:
        return out
    d = np.diff(c)
    g, s = np.maximum(d, 0.0), np.maximum(-d, 0.0)
    ag, al = g[:n].mean(), s[:n].mean()

    def val(ag, al):
        return 100.0 if al == 0 and ag > 0 else 50.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    out[n] = val(ag, al)
    for i in range(n + 1, len(c)):
        ag = (ag * (n - 1) + g[i - 1]) / n
        al = (al * (n - 1) + s[i - 1]) / n
        out[i] = val(ag, al)
    return out


def prev_max(x, n):
    """HH(n)[i] = max of x over bars i - n ... i - 1 (bar i excluded); NaN if fewer bars or any NaN in the window."""
    out = np.full(len(x), np.nan)
    if len(x) > n:
        out[n:] = np.lib.stride_tricks.sliding_window_view(x, n)[:-1].max(axis=1)
    return out


def prev_min(x, n):
    """min of x over bars i - n ... i - 1 (bar i excluded)."""
    return -prev_max(-x, n)


def _fin(*a):
    m = np.ones(len(a[0]), bool)
    for x in a:
        m &= np.isfinite(x)
    return m


# ------------------------------------------------------------------ the eight families: LONG condition only (SPEC §3)
def _long_BRK(P, X, blk, ctx):
    o, h, l, c = P
    hh = prev_max(h, blk["n"])
    return c > hh, _fin(c, hh)


def _long_PULL(P, X, blk, ctx):
    o, h, l, c = P
    s = sma(c, blk["t"])
    lo = prev_min(c, blk["p"] - 1)                        # lowest of the previous p - 1 closes; ties count as lowest (<=)
    return (c > s) & (c <= lo), _fin(c, s, lo)


def _long_TOD(P, X, blk, ctx):
    o, h, l, c = P
    m = blk["m"]
    move = np.full(len(c), np.nan)
    move[m:] = c[m:] - c[:-m]
    return X["at_hour"] & (move > 0), _fin(move)


def _long_MAX(P, X, blk, ctx):
    o, h, l, c = P
    f, s = ema(c, blk["fast"]), ema(c, blk["slow"])
    return f > s, _fin(f, s)


def _long_OSC(P, X, blk, ctx):
    o, h, l, c = P
    r = rsi(c, blk["n"])
    T = blk["T"]
    return (r <= T) if blk["mode"] == "revert" else (r >= 100 - T), _fin(r)


def _long_BAND(P, X, blk, ctx):
    o, h, l, c = P
    s = sma(c, blk["t"])
    up = s + blk["w"] * X["atr"]
    return c > up, _fin(c, up)


def _long_CTX(P, X, blk, ctx):
    xo, xh, xl, xc = X["ctx"]
    hh = prev_max(xh, blk["n"])
    fresh = X["age_ms"] == 0                              # X's bar closed at the traded bar's close
    return (xc > hh) & fresh, _fin(xc, hh)


def _long_COT(P, X, blk, ctx):
    p = p52(X["net"], X["release_ms"])
    return p >= blk["T"], _fin(p)


LONG = {"BRK": _long_BRK, "PULL": _long_PULL, "TOD": _long_TOD, "MAX": _long_MAX, "OSC": _long_OSC, "BAND": _long_BAND,
        "CTX": _long_CTX, "COT": _long_COT}
SWAP_IF = {"BRK": ("mode", "fade"), "TOD": ("mode", "fade"), "MAX": ("mode", "fade"), "BAND": ("mode", "fade"),
           "COT": ("mode", "fade"), "CTX": ("relation", "opposite")}
STATE = {"COT"}


def p52(x, release_ms, w=52):
    """SPEC §3.8: 100 x share of the last w distinct releases visible at bar i (current included) whose value is <= the current
    one. Distinct releases = distinct release_ms in the aligned array, at the first bar each appears. NaN with fewer than w."""
    n = len(x)
    out = np.full(n, np.nan)
    rel = np.asarray(release_ms, np.int64)
    new = (rel >= 0) & np.r_[True, rel[1:] != rel[:-1]]
    idx = np.flatnonzero(new)
    if len(idx) < w:
        return out
    v = np.asarray(x, float)[idx]
    pk = np.full(len(idx), np.nan)
    for k in range(w - 1, len(idx)):
        win = v[k - w + 1:k + 1]
        if np.isfinite(win).all():
            pk[k] = 100.0 * np.mean(win <= v[k])
    # each bar takes the percentile of the latest release that has appeared at or before it
    k_at = np.searchsorted(idx, np.arange(n), side="right") - 1
    ok = (k_at >= 0) & (rel >= 0)
    out[ok] = pk[k_at[ok]]
    return out


# ------------------------------------------------------------------ inputs and their mirror
def _inputs(fam, d, bars, ctx, a):
    if fam == "TOD":
        loc = np.asarray(bars["close_ms"], np.int64) + ams_offset_ms(bars["close_ms"])
        return {"at_hour": (loc % HOUR == 0) & ((loc // HOUR) % 24 == d["block"]["H"])}
    if fam == "BAND":
        return {"atr": a}
    if fam == "CTX":
        x = ctx["context"][d["context"][0]]
        return {"ctx": tuple(np.asarray(x[k], float) for k in ("o", "h", "l", "c")), "age_ms": np.asarray(x["age_ms"])}
    if fam == "COT":
        code_sign = COT[ctx["symbol"]]
        lo_name, sh_name = cot_series(ctx["symbol"])
        lo, sh = ctx["series"][lo_name], ctx["series"][sh_name]
        if not np.array_equal(lo["release_ms"], sh["release_ms"]):
            raise ValueError(f"COT {code_sign[0]}: long and short columns have different release times")
        return {"net": code_sign[1] * (np.asarray(lo["value"], float) - np.asarray(sh["value"], float)),
                "release_ms": lo["release_ms"]}
    return None


def _mirror_prices(P):
    o, h, l, c = P
    return (-o, -l, -h, -c)


def _mirror(fam, X):
    if X is None or fam in ("TOD", "BAND"):               # hour flag and ATR are unchanged by the mirror
        return X
    if fam == "CTX":
        return dict(X, ctx=_mirror_prices(X["ctx"]))
    if fam == "COT":
        return dict(X, net=-X["net"])
    raise ValueError(fam)


def _event(cond, defined):
    """True at i, and defined and false at i - 1 (SPEC §2: nothing fires as a fresh cross after warm-up or a hole)."""
    c = cond & defined
    prev_ok = np.r_[False, defined[:-1]]
    prev_c = np.r_[False, c[:-1]]
    return c & prev_ok & ~prev_c


def signals(d, bars, ctx):
    """(long, short) entry signals of the rule at every bar, before the decision window and the stop check."""
    fam, blk = d["family"], d["block"]
    P = tuple(np.asarray(bars[k], float) for k in ("o", "h", "l", "c"))
    a = atr(P[1], P[2], P[3])
    X = _inputs(fam, d, bars, ctx, a)
    lc, ld = LONG[fam](P, X, blk, ctx)
    sc, sd = LONG[fam](_mirror_prices(P), _mirror(fam, X), blk, ctx)
    if fam in STATE:
        lo, sh = lc & ld, sc & sd
    else:
        lo, sh = _event(lc, ld), _event(sc, sd)
    if fam in SWAP_IF and blk[SWAP_IF[fam][0]] == SWAP_IF[fam][1]:
        lo, sh = sh, lo
    both = lo & sh                                        # never both (exclusive conditions); guard keeps the mirror exact
    return lo & ~both, sh & ~both, a


def intents(bars, params, ctx):
    d = params
    lo, sh, a = signals(d, bars, ctx)
    n = len(bars["c"])
    om = np.asarray(bars["open_ms"], np.int64)
    sl = float(d["stop_atr"]) * a
    live = (om >= ctx["first_ms"]) & (om < ctx["end_ms"]) & np.isfinite(sl) & (sl > 0)
    side = np.where(live & lo, 1, np.where(live & sh, -1, 0)).astype(np.int64)
    ex = d["exit"]
    tp = np.full(n, np.nan)
    hold = np.full(n, np.nan)
    exit_long = np.zeros(n, bool)
    exit_short = np.zeros(n, bool)
    if ex["type"] == "tp":
        tp = float(ex["r"]) * sl
    elif ex["type"] == "time":
        hold = np.full(n, float(ex["b"] * TF_MS[ctx["timeframe"]]))
    elif ex["type"] == "none":
        exit_long, exit_short = sh.copy(), lo.copy()
    else:
        raise ValueError(f"exit type {ex['type']!r}")
    return {"side": side, "otype": np.zeros(n, np.int64), "sl_dist": sl, "tp_dist": tp, "hold_ms": hold,
            "exit_long": exit_long, "exit_short": exit_short}
