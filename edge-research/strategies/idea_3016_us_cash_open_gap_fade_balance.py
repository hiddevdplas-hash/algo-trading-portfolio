"""IDEA-3016: US cash-open gap fade in a balanced tape (card v1, ideas/cards/IDEA-3016-us-cash-open-gap-fade-balance.md).

Rebuilt from the card's description of the idea source (TradingView "Liquidity Geography Sweep and Gap Strategy (Swing)" by z411392,
gap module only); no code copied.
- Cash sessions from engine.sessions (never hard-coded). A session is complete if it has a bar ending exactly at its close minute.
  P = the close of that bar on the immediately preceding cash day (complete, at most 4 calendar days back), else no trade.
- From completed earlier sessions only: ATR = mean(cash high - cash low) of the last 20; ER = |P0 - P-10| / sum|dP| of the last 11 closes.
- G = open of the first cash bar - P; qualifies if g x ATR <= |G| <= 2 x ATR.
- Entry at the first cash bar's close if ER <= er_max, the bar did not reach P, and the bar moved against the gap
  (gap up and close < open -> short; gap down and close > open -> long).
- Stop beyond the first bar's extreme + 0.1 x ATR; target f x |close - P|; exit flag at the bar ending at the cash close.
params (card defaults): g = 0.5, er_max = 0.5, f = 0.5. Class A rules, news modes and caps are applied by the engine.
"""
import numpy as np

from engine import sessions as SS

_ATR_N = 20
_ER_N = 10
_CAP = 2.0
_BUF = 0.1
_MAX_GAP_DAYS = 4


def intents(bars, params, ctx):
    g = float(params.get("g", 0.5))
    er_max = float(params.get("er_max", 0.5))
    f = float(params.get("f", 0.5))
    sym = ctx["symbol"]
    o = np.asarray(bars["o"], float)
    h = np.asarray(bars["h"], float)
    l = np.asarray(bars["l"], float)
    c = np.asarray(bars["c"], float)
    om = np.asarray(bars["open_ms"], np.int64)
    cm = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    side = np.zeros(n, np.int64)
    sl = np.full(n, np.nan)
    tp = np.full(n, np.nan)
    exl = np.zeros(n, bool)
    exs = np.zeros(n, bool)
    out = {"side": side, "sl_dist": sl, "tp_dist": tp, "exit_long": exl, "exit_short": exs}
    if n == 0:
        return out

    xo = SS.local(sym, om)
    xc = SS.local(sym, cm)
    wk = xo["weekday"] < 5
    in_cash = wk & (xo["minute"] >= xo["open_min"]) & (xo["minute"] < xo["close_min"])
    at_close = in_cash & (xc["day"] == xo["day"]) & (xc["minute"] == xc["close_min"])
    exl[at_close] = True
    exs[at_close] = True

    cash_idx = np.flatnonzero(in_cash)
    if cash_idx.size == 0:
        return out
    days, starts = np.unique(xo["day"][cash_idx], return_index=True)
    ends = np.r_[starts[1:], cash_idx.size]
    first_ms = int(ctx["first_ms"])

    # per completed session: (day, close, high - low); built in time order, read only for earlier days
    hist_close, hist_rng = [], []
    prev_day = None
    prev_complete = False
    for d, a, b in zip(days, starts, ends):
        ii = cash_idx[a:b]
        j = ii[0]
        if (prev_day is not None and prev_complete and d - prev_day <= _MAX_GAP_DAYS
                and xo["minute"][j] == xo["open_min"][j]
                and len(hist_close) >= max(_ATR_N, _ER_N + 1) and om[j] >= first_ms):
            P = hist_close[-1]
            atr = float(np.mean(hist_rng[-_ATR_N:]))
            cl = np.asarray(hist_close[-(_ER_N + 1):], float)
            path = float(np.sum(np.abs(np.diff(cl))))
            er = abs(cl[-1] - cl[0]) / path if path > 0 else 1.0
            G = o[j] - P
            if atr > 0 and g * atr <= abs(G) <= _CAP * atr and er <= er_max:
                if G > 0 and l[j] > P and c[j] < o[j]:
                    side[j] = -1
                    sl[j] = (h[j] + _BUF * atr) - c[j]
                    tp[j] = f * (c[j] - P)
                elif G < 0 and h[j] < P and c[j] > o[j]:
                    side[j] = 1
                    sl[j] = c[j] - (l[j] - _BUF * atr)
                    tp[j] = f * (P - c[j])
                if side[j] != 0 and not (sl[j] > 0 and tp[j] > 0):
                    side[j] = 0
                    sl[j] = np.nan
                    tp[j] = np.nan
        closes = ii[at_close[ii]]
        prev_day = d
        prev_complete = closes.size > 0
        if prev_complete:
            k = closes[-1]
            hist_close.append(float(c[k]))
            hist_rng.append(float(h[ii[ii <= k]].max() - l[ii[ii <= k]].min()))
    return out
