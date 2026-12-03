"""IDEA-0004: a US cash-session equity shock carried into USDJPY's Tokyo and London hours
(card ideas/cards/IDEA-0004-us-close-shock-usdjpy.md, v1).

h1 bars of USDJPY (traded); context US500, USTEC (DESIGN A14.1): ctx["context"][SYM] = {"open_ms", "close_ms", "age_ms", "o",
"h", "l", "c"}, the last context bar closed at or before each traded bar's close. A context close is used only when that context
bar closes exactly at the traded bar's close (close_ms equal), so a missing or stale bar gives no value.
Clocks: New York (America/New_York) for the US session and the exit, Tokyo (Asia/Tokyo, no daylight saving) for the entry;
daylight saving via engine.timeutil. The cash session comes from the dated table in engine.sessions (US500 / USTEC: 09:30-16:00
New York), never hard-coded.

US session move of index X on New York day D (Monday-Friday):
  r_X(D) = c_X(bar closing at the cash close, 16:00) / c_X(bar closing at the last whole hour at or before the cash open,
  09:00) - 1. On h1 bars the cash open (09:30) is not a bar close; the bar closing 09:00 New York is the last price before it,
  so the move includes the half hour before the open. Both closes must exist (context bar closes at the traded bar's close).
  z_X(D) = r_X(D) / SD(the previous 60 valid r_X; population SD); s(D) = (z_US500(D) + z_USTEC(D)) / 2.
Decision bar: the h1 bar whose close is 10:00 Tokyo (after the 09:55 Tokyo fix), open_ms >= first_ms, at most 12 hours after the
latest session close D (so Tokyo Monday after a US Friday, US holidays without a 16:00 bar and gaps give nothing); each session
is used once. Side = sign(s) when |s| >= k (equities up -> long USDJPY).
Stop = M x ATR(14) of completed New York days (Wilder, engine.dailybars); no target.
Exit: at the close of the first h1 bar whose close is 08:00 New York after the entry (exit_long / exit_short on every such
bar), before the 08:30 New York releases and the 09:30 cash open; class A's 22:45 Amsterdam flat applies anyway.
Closed bars only: every value at bar i uses bars <= i.
params: k (1.0; grid 0.75, 1.0, 1.25). Fixed: M = 0.75, ATR 14 days, 60-session window, 12-hour freshness.
"""
import numpy as np

from engine import dailybars
from engine import sessions as SS
from engine.timeutil import local_ms

DEFAULTS = {"k": 1.0}
M_STOP = 0.75
ATR_N = 14
WINDOW = 60
FRESH_MS = 12 * 3_600_000
CONTEXT = ("US500", "USTEC")
ENTRY_MIN_TOKYO = 10 * 60
EXIT_MIN_NY = 8 * 60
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
    if ctx["symbol"] != "USDJPY":
        raise ValueError(f"IDEA-0004 trades USDJPY, not {ctx['symbol']}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-0004 is an h1 strategy")
    if not k >= 0:
        raise ValueError("IDEA-0004: k >= 0")

    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(cms)
    out = _empty(n)
    if n == 0:
        return out

    cx = {}
    for s in CONTEXT:
        g = ctx["context"][s]
        cc = np.asarray(g["c"], float)
        use = np.isfinite(cc) & (cc > 0) & (np.asarray(g["close_ms"], np.int64) == cms)
        cx[s] = np.where(use, cc, np.nan)

    x = SS.local("US500", cms)                         # New York clock and the dated cash-session table
    ny_day, ny_min, ny_wd = np.asarray(x["day"]), np.asarray(x["minute"]), np.asarray(x["weekday"])
    open_ref = (np.asarray(x["open_min"]) // 60) * 60  # last whole hour at or before the cash open (09:00)
    close_min = np.asarray(x["close_min"])
    is_ref = (ny_wd < 5) & (ny_min == open_ref)
    is_close = (ny_wd < 5) & (ny_min == close_min)
    exit_bar = ny_min == EXIT_MIN_NY
    out["exit_long"] = exit_bar.copy()
    out["exit_short"] = exit_bar.copy()

    tk = local_ms(cms, "Asia/Tokyo")
    tk_min = (tk % DAY) // MIN
    is_entry = tk_min == ENTRY_MIN_TOKYO

    dl = dailybars.daily(bars)
    al = dailybars.aligned(bars)
    atr_d = _wilder_atr(np.asarray(dl["h"], float), np.asarray(dl["l"], float), np.asarray(dl["c"], float), ATR_N)
    d_idx = np.asarray(al["d_index"], np.int64)

    first_ms = ctx["first_ms"]
    ref = {s: (None, np.nan) for s in CONTEXT}         # (New York day, close at 09:00) of the current day
    hist = {s: [] for s in CONTEXT}                    # valid session moves, in order
    last = None                                        # (close_ms of the session close, s) of the latest valid session
    used_close = None
    for i in range(n):
        if is_ref[i]:
            for s in CONTEXT:
                ref[s] = (int(ny_day[i]), float(cx[s][i]))
        if is_close[i]:
            zs = []
            for s in CONTEXT:
                dref, cref = ref[s]
                cnow = float(cx[s][i])
                if dref == int(ny_day[i]) and np.isfinite(cref) and np.isfinite(cnow) and cref > 0:
                    r = cnow / cref - 1.0
                    h = np.asarray(hist[s][-WINDOW:], float)
                    if len(h) == WINDOW:
                        sd = float(np.sqrt(np.mean((h - h.mean()) ** 2)))
                        zs.append(r / sd if sd > 0 else np.nan)
                    else:
                        zs.append(np.nan)
                    hist[s].append(r)
                else:
                    zs.append(np.nan)
            last = (int(cms[i]), float(np.mean(zs)) if len(zs) == 2 else np.nan)
        if not is_entry[i] or oms[i] < first_ms or last is None:
            continue
        t_close, sv = last
        if used_close == t_close or not (0 < cms[i] - t_close <= FRESH_MS):
            continue
        used_close = t_close
        if not np.isfinite(sv) or abs(sv) < k or sv == 0:
            continue
        j = int(d_idx[i])
        if j < 0 or not np.isfinite(atr_d[j]) or atr_d[j] <= 0:
            continue
        out["side"][i] = 1 if sv > 0 else -1
        out["sl_dist"][i] = M_STOP * float(atr_d[j])
    return out
