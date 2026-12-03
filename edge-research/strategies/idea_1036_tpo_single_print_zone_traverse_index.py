"""IDEA-1036: TPO single-print zone traverse, next cash session (US500, USTEC, UK100)
(card ideas/cards/IDEA-1036-tpo-single-print-zone-traverse-index.md, v1).

m30 bars; cash sessions from engine.sessions (SS.local: exchange-local day, close minute, open_min, close_min; no hard-coded clocks).
Session bar = an m30 bar of a Monday-Friday local day with open minute >= open_min and close minute <= close_min.
A session counts if it has every bar from open_min to close_min ((close_min - open_min) / 30 bars, in order).
R20 = mean (high - low) of the previous 20 counted sessions (session d excluded). Needs 20.
Profile of counted session d (final at the close of its last bar): bin = R20 / 40, anchored at the session low; each session bar
marks every bin its [low, high] touches. Thin bin = marked by at most one bar. Zone = a maximal run of thin bins with a bin marked
by >= 2 bars directly below and directly above it. ZL = low + first * bin, ZH = low + (last + 1) * bin. Qualifies if ZH - ZL >=
z * R20; the longest qualifies (ties: the one nearer the session's last close).
Session d + 1 (the next session after d, any day): its first bar must open at open_min, else no trade. Open o1 = that bar's open.
o1 inside [ZL, ZH] -> no trade. o1 > ZH -> armed short; o1 < ZL -> armed long.
At the close of each session bar of d + 1 closing at least 60 min before close_min: armed short and ZL < close < ZH -> sell at
market, stop distance (ZH - close) + s * R20, target distance close - ZL; armed long mirrored. One trade per zone; a close beyond
the far edge (close <= ZL short, >= ZH long) without a trade disarms. Time exit at the cash close (hold_ms to close_min) and an
exit flag on the session's last bar. Class A flat by the engine.
Closed bars only: the profile of d is used only after its last bar has closed; R20 excludes d.
params: z (0.15; grid 0.10, 0.15, 0.25), s (0.10; grid 0.05, 0.10, 0.20).
"""
import numpy as np

from engine import sessions as SS

DEFAULTS = {"z": 0.15, "s": 0.10}
SYMBOLS = ("US500", "USTEC", "UK100")
BINS = 40
R_SESS = 20
LAST_ENTRY = 60          # minutes before the cash close: no entry after
MIN = 60_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan), "exit_long": np.zeros(n, bool), "exit_short": np.zeros(n, bool)}


def _zone(hs, ls, last_close, R):
    """(ZL, ZH) of the longest interior thin run of one session's profile, or None."""
    lo, hi = float(np.min(ls)), float(np.max(hs))
    b = R / BINS
    if not (b > 0) or hi <= lo:
        return None
    nb = int(np.floor((hi - lo) / b)) + 1
    cnt = np.zeros(nb, np.int64)
    for hh, ll in zip(hs, ls):
        a = int(np.floor((ll - lo) / b))
        e = min(int(np.floor((hh - lo) / b)), nb - 1)
        cnt[max(a, 0):e + 1] += 1
    best = None
    k = 0
    while k < nb:
        if cnt[k] <= 1:
            j = k
            while j + 1 < nb and cnt[j + 1] <= 1:
                j += 1
            if k > 0 and j < nb - 1 and cnt[k - 1] >= 2 and cnt[j + 1] >= 2:
                zl, zh = lo + k * b, lo + (j + 1) * b
                ln = j - k + 1
                dist = abs(0.5 * (zl + zh) - last_close)
                if best is None or ln > best[0] or (ln == best[0] and dist < best[1]):
                    best = (ln, dist, zl, zh)
            k = j + 1
        else:
            k += 1
    return None if best is None else (best[2], best[3])


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    z, s = float(p["z"]), float(p["s"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-1036 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "m30"):
        raise ValueError("IDEA-1036 is an m30 strategy")
    if z <= 0 or s < 0:
        raise ValueError("IDEA-1036: z > 0, s >= 0")
    o = np.asarray(bars["o"], float)
    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    c = np.asarray(bars["c"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out
    x = SS.local(sym, cms)
    day, minute, wd = x["day"], x["minute"], x["weekday"]
    opm, clm = x["open_min"], x["close_min"]
    first_ms = ctx["first_ms"]

    ranges = []              # ranges of counted sessions, in order
    cur_day, cur_idx, cur_ok = None, [], False
    pend = None              # (ZL, ZH, R20, day of d): zone waiting for the next session
    arm = None               # (side, ZL, ZH, R20) live in the current session
    for i in range(n):
        d, m = int(day[i]), int(minute[i])
        o_min, c_min = int(opm[i]), int(clm[i])
        if not (int(wd[i]) < 5 and m - 30 >= o_min and m <= c_min):
            continue
        if d != cur_day:                                 # first session bar of a new local day
            cur_day, cur_idx = d, []
            cur_ok = (m - 30 == o_min)
            arm = None
            if pend is not None and pend[3] != d:
                zl, zh, R, _ = pend
                pend = None
                if cur_ok:
                    o1 = float(o[i])
                    if o1 > zh:
                        arm = (-1, zl, zh, R)
                    elif o1 < zl:
                        arm = (1, zl, zh, R)
        else:
            cur_ok = cur_ok and (m - 30 == int(minute[cur_idx[-1]]))
        cur_idx.append(i)

        if arm is not None:
            side, zl, zh, R = arm
            ci = float(c[i])
            if m <= c_min - LAST_ENTRY and zl < ci < zh:
                if oms[i] >= first_ms:
                    if side < 0:
                        sl, tp = (zh - ci) + s * R, ci - zl
                    else:
                        sl, tp = (ci - zl) + s * R, zh - ci
                    if sl > 0 and tp > 0:
                        out["side"][i] = side
                        out["sl_dist"][i] = sl
                        out["tp_dist"][i] = tp
                        out["hold_ms"][i] = (c_min - m) * MIN
                arm = None
            elif (side < 0 and ci <= zl) or (side > 0 and ci >= zh):
                arm = None
        if m == c_min:                                   # last bar of the session
            out["exit_long"][i] = True
            out["exit_short"][i] = True
            arm = None
            if cur_ok and len(cur_idx) == (c_min - o_min) // 30:
                idx = np.asarray(cur_idx)
                hs, ls = h[idx], lo[idx]
                if len(ranges) >= R_SESS:
                    R = float(np.mean(ranges[-R_SESS:]))
                    zn = _zone(hs, ls, float(c[i]), R)
                    pend = None
                    if zn is not None and zn[1] - zn[0] >= z * R:
                        pend = (zn[0], zn[1], R, d)
                ranges.append(float(np.max(hs) - np.min(ls)))
    return out
