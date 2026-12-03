"""IDEA-1044: band-breach rebalancing pressure on US indices
(card ideas/cards/IDEA-1044-band-breach-rebalancing-pressure-us-index.md, v1).

h1 bars. Cash-session clock from engine.sessions (never hard-coded). Outside series: dgs:DGS10 (percent);
ctx["series"]["dgs:DGS10"] = {"value", "release_ms", "age_ms"}: the latest value released strictly before bar i's close.

Decision bar = the h1 bar whose close is the index's cash close (16:00 New York), Monday to Friday.
At each decision bar d (in time order), from the previous decision bar p:
  E = c[d] / c[p] - 1                                   the index's own close-to-close return
  y, y_p = the 10-year yield visible at d and at p      (at 16:00 New York the visible value is two business days old)
  B = -D(y_p) * (y - y_p) / 100 + y_p / 100 / 252       10-year par-bond return proxy, D = modified duration at y_p
  for every band b (percentage points): a simulated 60 / 40 equity-bond portfolio
      w_b <- w_b (1 + E) / (w_b (1 + E) + (1 - w_b) (1 + B));   breach when |w_b - 0.60| >= b / 100, then w_b <- 0.60.
  A band's first breach only activates it (its start at 60 % is arbitrary); later breaches count.
  net = sum of the signs of the counted breaches at d.  net > 0 (equities overweight): SELL.  net < 0: BUY.
State is reset (all bands back to 60 %, inactive, volatility window cleared) when the previous decision bar is more than
5 days back or the yield is missing or older than 7 days.
Stop = 2 * s20 * c[d], s20 = sample standard deviation of the last 20 values of E (d included). No target.
Time exit H * 24 h - 1 h after the fill (15:00 New York on day H); class B rules and entry blocks are the engine's.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params: H (2; grid 1, 2, 4), band_min (1.0; grid 0.75, 1.0, 1.5). Bands = band_min, band_min + 0.5, ... up to 2.5.
"""
import numpy as np

from engine import sessions as SS

DEFAULTS = {"H": 2, "band_min": 1.0}
SYMBOLS = ("US500", "US30")
SERIES = "dgs:DGS10"
TARGET = 0.60
BAND_STEP = 0.5
BAND_MAX = 2.5
VOL_DAYS = 20
STOP_MULT = 2.0
MAX_GAP = 5 * 86_400_000
MAX_AGE = 7 * 86_400_000
HOUR = 3_600_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def _duration(y):
    """Modified duration of a 10-year semi-annual par bond at yield y (percent)."""
    if y <= 0.01:
        return 10.0
    r = y / 100.0
    return (1.0 - (1.0 + r / 2.0) ** -20) / r


def _bands(band_min):
    out, b = [], float(band_min)
    while b <= BAND_MAX + 1e-9:
        out.append(b / 100.0)
        b += BAND_STEP
    return out


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    H, band_min = int(p["H"]), float(p["band_min"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-1044 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "h1"):
        raise ValueError("IDEA-1044 is an h1 strategy")
    if H < 1 or not 0.0 < band_min <= BAND_MAX:
        raise ValueError("IDEA-1044: H >= 1 and 0 < band_min <= 2.5")
    s = ctx["series"][SERIES]
    val = np.asarray(s["value"], float)
    age = np.asarray(s["age_ms"], np.int64)

    c = np.asarray(bars["c"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(cms)
    out = _empty(n)
    if n == 0:
        return out
    x = SS.local(sym, cms)
    decision = (x["minute"] == x["close_min"]) & (x["weekday"] < 5)
    first_ms = ctx["first_ms"]
    bands = _bands(band_min)
    nb = len(bands)
    hold = H * 24 * HOUR - HOUR

    w = [TARGET] * nb
    active = [False] * nb
    rets = []
    prev_i = None
    prev_y = None
    for i in np.flatnonzero(decision):
        i = int(i)
        y = float(val[i])
        y_ok = bool(np.isfinite(y)) and 0 <= int(age[i]) <= MAX_AGE
        px_ok = bool(np.isfinite(c[i])) and c[i] > 0
        if (prev_i is None or prev_y is None or not y_ok or not px_ok
                or int(cms[i] - cms[prev_i]) > MAX_GAP):
            w = [TARGET] * nb                          # state unknown: start again, nothing counts until a band re-breaches
            active = [False] * nb
            rets = []
            prev_i = i if px_ok else None
            prev_y = y if y_ok else None
            continue
        e = float(c[i] / c[prev_i] - 1.0)
        b = -_duration(prev_y) * (y - prev_y) / 100.0 + prev_y / 100.0 / 252.0
        prev_i, prev_y = i, y
        if 1.0 + b <= 0.0 or 1.0 + e <= 0.0:
            continue
        rets.append(e)
        net = 0
        for k in range(nb):
            eq = w[k] * (1.0 + e)
            w[k] = eq / (eq + (1.0 - w[k]) * (1.0 + b))
            dev = w[k] - TARGET
            if abs(dev) >= bands[k]:
                if active[k]:
                    net += 1 if dev > 0 else -1
                active[k] = True
                w[k] = TARGET
        if net == 0 or oms[i] < first_ms or len(rets) < VOL_DAYS:
            continue
        sd = float(np.std(rets[-VOL_DAYS:], ddof=1))
        dist = STOP_MULT * sd * float(c[i])
        if not np.isfinite(dist) or dist <= 0:
            continue
        out["side"][i] = -1 if net > 0 else 1         # equities overweight -> rebalancers sell -> short
        out["sl_dist"][i] = dist
        out["hold_ms"][i] = hold
    return out
