"""IDEA-1039: safe-haven bid fade after an extreme US equity day
(card ideas/cards/IDEA-1039-safe-haven-bid-fade.md, v1).

h1 bars, XAUUSD and USDCHF; context symbol US500 (DESIGN A14.1): ctx["context"]["US500"] = aligned closed bars.
Decision bars: traded bars whose close is the US500 cash close (engine.sessions: minute == close_min, New York), Monday-Thursday,
with the aligned US500 bar fresh (age_ms == 0) and finite.
  R_e = log(US500 close at this decision / at the previous decision bar), R_h = log(c[i] / c at the previous decision bar);
  the previous decision bar must be at most 4 days earlier (else the day is recorded as missing and not traded).
  z_e = R_e / SD of the previous 250 recorded R_e, z_h = R_h / SD of the previous 250 recorded R_h (>= 200 needed).
  g = +1 for XAUUSD (haven = gold up), -1 for USDCHF (haven = franc up = USDCHF down).
  z_e <= -k and g * z_h >= +0.5 (haven bid on a crash day)       -> side = -g (fade the bid)
  z_e >= +k and g * z_h <= -0.5 (haven sold on a risk-on day)     -> side = +g (buy the haven back)
  Stop 2 * SD_h * c[i] (two daily haven moves). No target; time exit H hours after the fill; class B by the engine.
Closed bars only: every value at bar i uses bars <= i (traded and aligned context bars).
params: k (1.5; grid 1.0, 1.5, 2.0), H (48 h; grid 24, 48, 72).
"""
import numpy as np

from engine import sessions as SS

DEFAULTS = {"k": 1.5, "H": 48}
HAVEN = {"XAUUSD": 1, "USDCHF": -1}
CTX = "US500"
HOUR = 3_600_000
DAY = 86_400_000
WIN, WIN_MIN = 250, 200
ZH = 0.5
STOP_SD = 2.0
MAX_GAP = 4 * DAY


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    k, H = float(p["k"]), float(p["H"])
    sym = ctx["symbol"]
    if sym not in HAVEN:
        raise ValueError(f"IDEA-1039 trades {tuple(HAVEN)}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1039 is an h1 strategy")
    if k <= 0 or H <= 0:
        raise ValueError("IDEA-1039: k > 0, H > 0")
    g = HAVEN[sym]
    cx = ctx["context"][CTX]
    ce = np.asarray(cx["c"], float)
    cage = np.asarray(cx["age_ms"], np.int64)
    c = np.asarray(bars["c"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out
    first_ms = ctx["first_ms"]
    x = SS.local(CTX, cms)
    dec = (np.asarray(x["minute"]) == np.asarray(x["close_min"])) & (np.asarray(x["weekday"]) <= 4)
    wkd = np.asarray(x["weekday"])
    re_hist, rh_hist = [], []
    prev = -1
    for i in np.flatnonzero(dec):
        ok = cage[i] == 0 and np.isfinite(ce[i]) and np.isfinite(c[i]) and c[i] > 0 and ce[i] > 0
        if not ok:
            continue
        if prev < 0 or cms[i] - cms[prev] > MAX_GAP:
            prev = i
            continue
        Re = float(np.log(ce[i] / ce[prev]))
        Rh = float(np.log(c[i] / c[prev]))
        prev = i
        if len(re_hist) >= WIN_MIN:
            se = float(np.std(re_hist[-WIN:]))
            sh = float(np.std(rh_hist[-WIN:]))
            if se > 0 and sh > 0 and oms[i] >= first_ms and wkd[i] <= 3:
                ze, zh = Re / se, Rh / sh
                side = 0
                if ze <= -k and g * zh >= ZH:
                    side = -g
                elif ze >= k and g * zh <= -ZH:
                    side = g
                if side:
                    out["side"][i] = side
                    out["sl_dist"][i] = STOP_SD * sh * c[i]
                    out["hold_ms"][i] = H * HOUR
        re_hist.append(Re)
        rh_hist.append(Rh)
    return out
