"""IDEA-1041: overnight dealer-inventory drift after an extreme US cash day, held to the European open
(card ideas/cards/IDEA-1041-overnight-inventory-drift-us-index.md, v1).

m30 bars, US500 and USTEC. Cash open / close from engine.sessions (New York; no holiday table).
Outside series: vix:VIX:close (ctx["series"]["vix:VIX:close"] = {"value", "release_ms", "age_ms"}: the latest value released
strictly before bar i's close; at the 16:00 bar that is the previous day's close).
Per New York date t with both the bar closing at the cash open (minute == open_min) and the bar closing at the cash close
(minute == close_min):
  R_t = ln(close of the close bar) - ln(close of the open bar)   (the cash session's move)
  z_t = R_t / population SD of the previous 250 recorded R (t excluded; >= 200 needed)
  V_t = the VIX value seen at the close bar; condition V_t >= median of the previous 250 recorded V (t excluded; >= 200 needed)
Decision at the close bar of t, t Monday-Thursday:
  z_t <= -k and VIX condition -> buy;  z_t >= +k and VIX condition -> sell.
  Stop 2 * SD_R * close. No target; time exit at X:00 New York the next morning
  (hold = 24 h - close minute + X h, i.e. 11 h for X = 3 after a 16:00 close). Class B by the engine.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params: k (1.0; grid 0.75, 1.0, 1.5), X (3; grid 3, 5, 9).
"""
import numpy as np

from engine import sessions as SS

DEFAULTS = {"k": 1.0, "X": 3}
SYMBOLS = ("US500", "USTEC")
SERIES = "vix:VIX:close"
MIN_MS = 60_000
HOUR = 3_600_000
WIN, WIN_MIN = 250, 200
STOP_SD = 2.0


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    k, X = float(p["k"]), float(p["X"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-1041 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "m30"):
        raise ValueError("IDEA-1041 is an m30 strategy")
    if k <= 0 or not (0 < X < 9.5):
        raise ValueError("IDEA-1041: k > 0, 0 < X < 9.5 (exit before the 09:30 cash open)")
    c = np.asarray(bars["c"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out
    vix = np.asarray(ctx["series"][SERIES]["value"], float)
    first_ms = ctx["first_ms"]
    x = SS.local(sym, cms)
    day = np.asarray(x["day"], np.int64)
    minute = np.asarray(x["minute"], np.int64)
    wkd = np.asarray(x["weekday"], np.int64)
    om = np.asarray(x["open_min"], np.int64)
    cm = np.asarray(x["close_min"], np.int64)
    is_open = (minute == om) & (wkd <= 4)
    is_close = (minute == cm) & (wkd <= 4)
    r_hist, v_hist = [], []
    open_day, open_px = -1, np.nan
    for i in np.flatnonzero(is_open | is_close):
        if is_open[i]:
            open_day, open_px = int(day[i]), c[i]
            continue
        # a close bar: needs the same date's open bar
        if open_day != int(day[i]) or not (np.isfinite(open_px) and open_px > 0 and np.isfinite(c[i]) and c[i] > 0):
            continue
        R = float(np.log(c[i] / open_px))
        V = float(vix[i])
        open_day = -1
        if len(r_hist) >= WIN_MIN and len(v_hist) >= WIN_MIN and np.isfinite(V):
            sd = float(np.std(r_hist[-WIN:]))
            vmed = float(np.median(v_hist[-WIN:]))
            if sd > 0 and oms[i] >= first_ms and wkd[i] <= 3 and V >= vmed:
                z = R / sd
                side = 1 if z <= -k else (-1 if z >= k else 0)
                if side:
                    out["side"][i] = side
                    out["sl_dist"][i] = STOP_SD * sd * c[i]
                    out["hold_ms"][i] = (24 * 60 - int(cm[i])) * MIN_MS + X * HOUR
        r_hist.append(R)
        if np.isfinite(V):
            v_hist.append(V)
    return out
