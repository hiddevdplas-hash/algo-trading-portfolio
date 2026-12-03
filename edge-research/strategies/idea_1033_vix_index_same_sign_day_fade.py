"""IDEA-1033: VIX / index same-sign day, faded to the next cash close (open slot)
(card ideas/cards/IDEA-1033-vix-index-same-sign-day-fade.md, v1; F2 module fix 2026-11-18).

m30 bars, New York clock (America/New_York, daylight saving via engine.timeutil).
Outside series: vix:VIX:close. ctx["series"]["vix:VIX:close"] = {"value", "release_ms", "age_ms"}: the latest value released
strictly before bar i's close (CBOE close, released 16:15 New York on its day).
Per New York date t with an m30 bar closing 16:00 New York: C_t = that bar's close; r_t = ln C_t - ln C_t' (t' = the previous
such date). Decision bar = the m30 bar closing 16:30 New York on t, Monday to Thursday, needing the 16:00 bar of t at index i - 1.
At the decision bar the latest VIX release must be on New York date t (V_t) and the previous recorded release on date t'
(V_t'); then v_t = ln V_t - ln V_t'. Dates with both r and v go into the record.
  A_r, A_v = mean |r|, |v| over the previous 20 records (t excluded); needs 20.
  same sign, |r_t| >= ki * A_r, |v_t| >= kv * A_v -> side = -sign(r_t).
  Stop D = mean over the last 20 dates with a 16:00 bar (t included) of max(h) - min(l) of the 48 bars ending at that bar.
  No target; time exit 23.5 h after the fill; class B by the engine.
Closed bars only: every value at bar i uses bars <= i and series values released before bar i's close.
params: kv (1.0; grid 0.5, 1.0, 1.5), ki (0.5; grid 0.25, 0.5, 1.0).
"""
import numpy as np

from engine.timeutil import local_ms

DEFAULTS = {"kv": 1.0, "ki": 0.5}
SYMBOLS = ("US500", "USTEC")
SERIES = "vix:VIX:close"
ZONE = "America/New_York"
CASH_CLOSE = 16 * 60
DECISION = 16 * 60 + 30
LOOKBACK = 20
HOLD = int(23.5 * 3_600_000)
MIN = 60_000
DAY = 86_400_000


def _empty(n):
    return {"side": np.zeros(n, np.int64), "otype": np.zeros(n, np.int64), "price": np.full(n, np.nan),
            "sl_dist": np.full(n, np.nan), "tp_dist": np.full(n, np.nan), "expiry_ms": np.full(n, np.nan),
            "hold_ms": np.full(n, np.nan)}


def intents(bars, params, ctx):
    p = {**DEFAULTS, **params}
    kv, ki = float(p["kv"]), float(p["ki"])
    sym = ctx["symbol"]
    if sym not in SYMBOLS:
        raise ValueError(f"IDEA-1033 trades {SYMBOLS}, not {sym}")
    if ctx.get("timeframe") not in (None, "m30"):
        raise ValueError("IDEA-1033 is an m30 strategy")
    if kv < 0 or ki < 0:
        raise ValueError("IDEA-1033: kv, ki >= 0")
    s = ctx["series"][SERIES]
    val = np.asarray(s["value"], float)
    rel = np.asarray(s["release_ms"], np.int64)

    c = np.asarray(bars["c"], float)
    h = np.asarray(bars["h"], float)
    lo = np.asarray(bars["l"], float)
    oms = np.asarray(bars["open_ms"], np.int64)
    cms = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    out = _empty(n)
    if n == 0:
        return out
    lc = local_ms(cms, ZONE)
    cday, cmin = lc // DAY, (lc % DAY) // MIN
    wday = (cday + 3) % 7                              # 1970-01-01 was a Thursday: 0 = Monday
    first_ms = ctx["first_ms"]

    vix_day = {}                                       # New York date of a release -> value (latest seen per date)
    rel_days = []                                      # New York dates of recorded releases, in order (distinct)
    last_rel = -1
    prev_cash = None                                   # (date, close) of the previous 16:00 bar
    cur_cash = None                                    # (date, close) of the latest 16:00 bar
    ranges = []
    rec_r, rec_v = [], []
    today = None                                       # (date, r, v, previous 20 |r|, previous 20 |v|) of the latest record
    for i in range(n):
        if rel[i] >= 0 and rel[i] != last_rel and np.isfinite(val[i]):
            last_rel = int(rel[i])
            rd = int(local_ms(np.array([last_rel], np.int64), ZONE)[0] // DAY)
            vix_day[rd] = float(val[i])
            if not rel_days or rel_days[-1] != rd:
                rel_days.append(rd)
            # F2 (look-ahead review b61fd6f): a date enters the record when its release arrives, whether or not a 16:30 bar follows
            if (cur_cash is not None and prev_cash is not None and rd == cur_cash[0] and len(rel_days) >= 2
                    and rel_days[-2] == prev_cash[0] and cur_cash[1] > 0 and prev_cash[1] > 0):
                vt, vp = vix_day[rd], vix_day[prev_cash[0]]
                if vt > 0 and vp > 0:
                    r = float(np.log(cur_cash[1]) - np.log(prev_cash[1]))
                    v = float(np.log(vt) - np.log(vp))
                    today = (rd, r, v, rec_r[-LOOKBACK:], rec_v[-LOOKBACK:])
                    rec_r.append(abs(r))
                    rec_v.append(abs(v))
        if int(cmin[i]) == CASH_CLOSE:
            if i >= 47:
                ranges.append(float(np.max(h[i - 47:i + 1]) - np.min(lo[i - 47:i + 1])))
            prev_cash, cur_cash = cur_cash, (int(cday[i]), float(c[i]))
            continue
        if int(cmin[i]) != DECISION or i < 1 or int(cmin[i - 1]) != CASH_CLOSE or int(cday[i - 1]) != int(cday[i]):
            continue
        t = int(cday[i])
        if today is None or today[0] != t:
            continue                                   # t has r_t and v_t (V_t released on t, the previous release on t')
        _, r, v, hist_r, hist_v = today
        if len(hist_r) < LOOKBACK or len(ranges) < LOOKBACK or int(wday[i]) > 3 or oms[i] < first_ms:
            continue
        Ar, Av = float(np.mean(hist_r)), float(np.mean(hist_v))
        if not (Ar > 0 and Av > 0) or r == 0 or np.sign(r) != np.sign(v):
            continue
        if abs(r) < ki * Ar or abs(v) < kv * Av:
            continue
        D = float(np.mean(ranges[-LOOKBACK:]))
        if not np.isfinite(D) or D <= 0:
            continue
        out["side"][i] = -int(np.sign(r))
        out["sl_dist"][i] = D
        out["hold_ms"][i] = HOLD
    return out
