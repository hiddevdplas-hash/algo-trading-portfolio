"""IDEA-1038: TPO value migration continuation, metals
(card ideas/cards/IDEA-1038-tpo-value-migration-metals.md, v2).

m30 bars, XAUUSD and XAGUSD. Session d = the bars whose close falls in (16:00 New York of day d-1, 16:00 New York of day d].
A session is final at the close of its 16:00 New York bar (closed bars only); it counts as complete with >= 30 bars.
Price x time profile (TPO) of a complete session:
  A   = mean (session high - session low) over the 20 complete sessions before it (no profile before 20 exist);
  w   = 0.1 * A (bin width); bin b = floor(price / w); every bar marks each bin from floor(l / w) to floor(h / w) once;
  POC = bin with the most marks (tie: the one nearest the middle of the session's bins, then the lower);
  value area = POC grown one bin at a time toward the side whose next bin has more marks (tie: up) until >= 70% of all marks;
  VAH = top edge of the value area's highest bin, VAL = bottom edge of its lowest bin, POC price = its bin's centre.
Decision at the 16:00 New York bar i that ends a complete session d, d a Monday-Thursday (New York), the last N + 1 sessions
all complete and each the next weekday after the one before (Friday -> Monday; v2): a weekday with no 16:00 New York bar (holiday,
early close) or with < 30 bars breaks the chain:
  up-migration:   POC_s > VAH_{s-1} for each of the last N sessions s, and c[i] > POC_d  -> buy
  down-migration: POC_s < VAL_{s-1} for each of the last N sessions s, and c[i] < POC_d  -> sell
  Stop: buy (c[i] - VAL_d) + 0.1 * A, sell (VAH_d - c[i]) + 0.1 * A; at least 0.25 * A; no entry if above 1.5 * A.
  No target; time exit H hours after the fill; class B by the engine.
params: N (2; grid 1, 2, 3), H (22 h; grid 6, 12, 22).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"N": 2, "H": 22}
SYMBOLS = ("XAUUSD", "XAGUSD")
ZONE = "America/New_York"
HOUR = 3_600_000
DAY = 86_400_000
END = 16 * HOUR
MIN_BARS = 30
ATR_SESS = 20
BIN = 0.1
VA = 0.70
STOP_PAD, STOP_MIN, STOP_MAX = 0.1, 0.25, 1.5


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def _profile(h, l, w):
    """POC price, VAH, VAL of one session's bars (TPO marks per bin of width w)."""
    lo_b = np.floor(l / w).astype(np.int64)
    hi_b = np.floor(h / w).astype(np.int64)
    b0, b1 = int(lo_b.min()), int(hi_b.max())
    cnt = np.zeros(b1 - b0 + 1, np.int64)
    for a, b in zip(lo_b - b0, hi_b - b0):
        cnt[a:b + 1] += 1
    m = cnt.max()
    cand = np.flatnonzero(cnt == m)
    mid = (len(cnt) - 1) / 2.0
    poc = int(cand[np.argmin(np.abs(cand - mid))])        # argmin takes the lower on a tie
    total = cnt.sum()
    lo_i = hi_i = poc
    acc = cnt[poc]
    while acc < VA * total:
        up = cnt[hi_i + 1] if hi_i + 1 < len(cnt) else -1
        dn = cnt[lo_i - 1] if lo_i - 1 >= 0 else -1
        if up >= dn:
            hi_i += 1
            acc += up
        else:
            lo_i -= 1
            acc += dn
    poc_p = (b0 + poc + 0.5) * w
    vah = (b0 + hi_i + 1) * w
    val = (b0 + lo_i) * w
    return poc_p, vah, val


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    N, H = int(p["N"]), float(p["H"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-1038 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "m30"):
        raise ValueError("IDEA-1038 is an m30 strategy")
    if N < 1 or H <= 0:
        raise ValueError("IDEA-1038: N >= 1, H > 0")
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
    L = local_ms(cms, ZONE).astype(np.int64)
    x = L - END
    sess = -((-x) // DAY)                                  # ceil: a bar closing at 16:00 NY ends session d
    is_end = (x % DAY) == 0
    # sessions as runs of equal sess id (bars are time-ordered)
    brk = np.flatnonzero(np.diff(sess) != 0) + 1
    starts = np.concatenate([[0], brk])
    ends = np.concatenate([brk, [n]])                      # exclusive
    S = []                                                 # complete sessions: dict(day, rng, poc, vah, val)
    ranges = []                                            # ranges of complete sessions, in order
    for a, e in zip(starts, ends):
        last = e - 1
        if not is_end[last]:
            continue                                       # session not final (cut off, or data ends mid-session)
        nb = e - a
        complete = nb >= MIN_BARS
        rng = float(h[a:e].max() - lo[a:e].min())
        rec = {"day": int(sess[last]), "complete": complete, "i": last}
        if complete and len(ranges) >= ATR_SESS:
            A = float(np.mean(ranges[-ATR_SESS:]))
            if A > 0:
                rec["A"] = A
                rec["poc"], rec["vah"], rec["val"] = _profile(h[a:e], lo[a:e], BIN * A)
        if complete:
            ranges.append(rng)
        S.append(rec)
        k = len(S) - 1
        if k < N or "poc" not in rec:
            continue
        i = last
        if oms[i] < first_ms:
            continue
        wd = int(((sess[last] + 3) % 7))                   # 1970-01-01 was a Thursday: 0 = Monday
        if wd > 3:
            continue                                       # Monday-Thursday sessions only
        chain = S[k - N:k + 1]
        if not all(s.get("complete") and "poc" in s for s in chain):
            continue
        if any(chain[j + 1]["day"] - chain[j]["day"] != (3 if (chain[j]["day"] + 3) % 7 == 4 else 1)
               for j in range(N)):
            continue                                       # v2: each next session must be the next weekday (Fri -> Mon)
        upm = all(chain[j + 1]["poc"] > chain[j]["vah"] for j in range(N))
        dnm = all(chain[j + 1]["poc"] < chain[j]["val"] for j in range(N))
        A = rec["A"]
        if upm and c[i] > rec["poc"]:
            d = (c[i] - rec["val"]) + STOP_PAD * A
            side = 1
        elif dnm and c[i] < rec["poc"]:
            d = (rec["vah"] - c[i]) + STOP_PAD * A
            side = -1
        else:
            continue
        d = max(d, STOP_MIN * A)
        if d > STOP_MAX * A:
            continue
        out["side"][i] = side
        out["sl_dist"][i] = d
        out["hold_ms"][i] = H * HOUR
    return out
