"""IDEA-3017: VIX curve inversion -> index rebound
(card ideas/cards/IDEA-3017-vix-curve-inversion-index-rebound.md, v1).

h1 bars. Outside series vix:VIX:close and vix:VIX3M:close (ctx["series"][name] = {"value", "release_ms", "age_ms"}: the latest
value released strictly before bar i's close).
Decision bar: a weekday (exchange local, engine.sessions) h1 bar whose span contains the cash open (bar open minute <= open_min <
bar close minute, same local day). Never hard-coded.
  V = VIX close, V3 = VIX3M close; same release time, age <= 100 h, both finite and > 0; else no trade.
  R = V / V3. R >= ratio_in -> buy, market order at the decision bar's close (long only).
Stop 2.0 * c * (V / 100) * sqrt(hold_days / 365). No target. Time exit hold_days * 24 h after the fill.
An intent on every qualifying decision bar; the engine drops it while a trade is open. Class C and news modes are the engine's.
Closed bars only: every value at bar i uses bar i's own open / close times and series values released before bar i's close.
params: ratio_in (1.00; grid 0.90, 0.95, 1.00), hold_days (7; grid 3, 7, 14).
Amber V1 (card, 2026-11-19): contango_exit = "on" adds the source's exit ("exits when the spread rises above 3"): exit_long at the
close of every bar whose fresh V / V3 pair (same release, age <= 100 h, both finite and > 0) has V3 - V > 3.0 index points; no entry
on such a bar. The time exit and stop are unchanged (whichever comes first). Absent or "off": byte-identical to the base rule.
"""
import numpy as np

from engine import sessions as SS

DEFAULTS = {"ratio_in": 1.00, "hold_days": 7}
SYMBOLS = ("US500", "USTEC")
S_VIX = "vix:VIX:close"
S_VIX3M = "vix:VIX3M:close"
STOP_SIGMA = 2.0
MAX_AGE = 100 * 3_600_000
CONTANGO_EXIT = 3.0          # the source's exit level: VIX3M - VIX > 3 index points
HOUR = 3_600_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    ratio_in = float(p["ratio_in"])
    hold_days = float(p["hold_days"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-3017 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-3017 is an h1 strategy")
    if not (ratio_in > 0) or not (hold_days > 0):
        raise ValueError("IDEA-3017: ratio_in > 0, hold_days > 0")
    cx = str(p.get("contango_exit", "off")).strip().lower()
    if cx not in ("off", "on"):
        raise ValueError(f"IDEA-3017: contango_exit must be 'off' or 'on', not {cx!r}")

    c = np.asarray(bars["c"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out

    sv, s3 = ctx["series"][S_VIX], ctx["series"][S_VIX3M]
    v = np.asarray(sv["value"], float)
    v3 = np.asarray(s3["value"], float)
    rel = np.asarray(sv["release_ms"], np.int64)
    rel3 = np.asarray(s3["release_ms"], np.int64)
    age = np.asarray(sv["age_ms"], np.int64)

    xo = SS.local(sym, oms)
    xc = SS.local(sym, cms)
    same_day = xo["day"] == xc["day"]
    weekday = xo["weekday"] < 5
    has_open = (xo["minute"] <= xo["open_min"]) & (xo["open_min"] < xc["minute"])
    decision = same_day & weekday & has_open & (oms >= ctx["first_ms"])

    fresh = (rel >= 0) & (rel == rel3) & (age >= 0) & (age <= MAX_AGE)
    with np.errstate(divide="ignore", invalid="ignore"):
        ok_vals = np.isfinite(v) & np.isfinite(v3) & (v > 0) & (v3 > 0) & np.isfinite(c) & (c > 0)
        ratio = np.where(ok_vals, v / np.where(ok_vals, v3, 1.0), np.nan)
    enter = decision & fresh & ok_vals & (ratio >= ratio_in)
    if cx == "on":
        with np.errstate(invalid="ignore"):
            cexit = fresh & ok_vals & ((v3 - v) > CONTANGO_EXIT)
        enter &= ~cexit
        out["exit_long"] = cexit.copy()
        out["exit_short"] = np.zeros(n, bool)

    sl = STOP_SIGMA * c * (np.where(ok_vals, v, 0.0) / 100.0) * np.sqrt(hold_days / 365.0)
    enter &= np.isfinite(sl) & (sl > 0)

    idx = np.nonzero(enter)[0]
    out["side"][idx] = 1
    out["sl_dist"][idx] = sl[idx]
    out["hold_ms"][idx] = hold_days * 24 * HOUR
    return out
