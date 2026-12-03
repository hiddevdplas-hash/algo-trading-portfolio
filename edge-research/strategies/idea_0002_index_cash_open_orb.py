"""IDEA-0002: opening-range breakout at each index's own cash open (card v2, ideas/cards/IDEA-0002-index-cash-open-orb.md).

The user's own idea (your-ideas lane); no code from any source.
- m5 bars, each symbol on its exchange clock; cash open and close from the dated table engine.sessions (card v2: JP225 closes
  15:30 Tokyo from 2024-11-05); last-entry times are the card's own (_LAST). A day counts only if a bar opens exactly at the cash open and the opening range
  (bars opening in [open, open + R)) is complete. ORH / ORL = its high / low, W = ORH - ORL.
- Skip rule: no trade if W < 0.25 x the median W of the previous 20 counted days of the symbol (no trade before 20 such days).
- Entry: the first bar after the range whose close is above ORH (buy) or below ORL (sell), at market at its close, only on bars
  closing by the last-entry time. First break only: one trade per day, no re-entry, no reversal.
- Stop: long ORH - s x W, short ORL + s x W, as a distance from the signal close. No target.
- Exit flag at the close of every bar of that exchange day ending at or after the cash close (the first one closes the trade).
- Amber V1 (card, 2026-11-19; param gap_skip, default False = the base route unchanged): no trade on a day whose cash-open price
  (the open of the bar opening at the cash open) is above the previous counted day's cash-session high or below its low (bars opening
  in [cash open, cash close) of that day); no trade either if that day's session is not full (from the bar opening at the cash open
  to the bar closing at the cash close) or there is no previous counted day.
params (card defaults): R = 30, s = 1.0, gap_skip = False. Class A rules, news modes and caps are applied by the engine.
"""
import numpy as np

from engine import sessions as SS
from engine.timeutil import local_ms

# last entry (a bar closing by), minutes after local midnight on the exchange clock (the card's own times, not in the table)
_LAST = {
    "UK100": 11 * 60,
    "DE40": 12 * 60,
    "JP225": 11 * 60 + 30,
    "USTEC": 12 * 60,
    "US500": 12 * 60,
    "US30": 12 * 60,
}
_SKIP_FRAC = 0.25
_SKIP_N = 20
_DAY = 86_400_000
_MIN = 60_000


def intents(bars, params, ctx):
    R = int(params.get("R", 30))
    s = float(params.get("s", 1.0))
    gap_skip = bool(params.get("gap_skip", False))
    sym = ctx["symbol"]
    if sym not in _LAST:
        raise ValueError(f"IDEA-0002 has no session for {sym}")
    if ctx.get("timeframe") not in (None, "m5"):
        raise ValueError(f"IDEA-0002 is m5, not {ctx.get('timeframe')}")
    tz = SS.zone(sym)
    last_min = _LAST[sym]

    o = np.asarray(bars["o"], float)
    h = np.asarray(bars["h"], float)
    l = np.asarray(bars["l"], float)
    c = np.asarray(bars["c"], float)
    om = np.asarray(bars["open_ms"], np.int64)
    cm = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    side = np.zeros(n, np.int64)
    sl = np.full(n, np.nan)
    exl = np.zeros(n, bool)
    exs = np.zeros(n, bool)
    out = {"side": side, "sl_dist": sl, "exit_long": exl, "exit_short": exs}
    if n == 0:
        return out

    x = SS.local(sym, om)                              # per bar, on its open's local day: dated cash open / close
    lday = x["day"]
    lmin = x["minute"]
    omin = x["open_min"]
    cmin = x["close_min"]
    lc = local_ms(cm, tz)
    # close time in minutes of the bar's own (open) local day: a bar ending at midnight reads 1440, not 0
    lcmin = (lc - lday * _DAY) // _MIN

    after_close = (lmin >= omin) & (lcmin >= cmin)
    exl[after_close] = True
    exs[after_close] = True

    in_sess = (lmin >= omin) & (lmin < cmin)
    idx = np.flatnonzero(in_sess)
    if idx.size == 0:
        return out
    days, starts = np.unique(lday[idx], return_index=True)
    ends = np.r_[starts[1:], idx.size]
    first_ms = int(ctx["first_ms"])
    past_w = []          # W of earlier counted days (closed before today's open), oldest first
    prev = None          # V1: (high, low, full) of the previous counted day's cash session

    for a, b in zip(starts, ends):
        ii = idx[a:b]
        open_min = int(omin[ii[0]])
        if lmin[ii[0]] != open_min:
            continue
        or_end = open_min + R
        orb = ii[lmin[ii] < or_end]
        if orb.size == 0 or lcmin[orb[-1]] != or_end:
            continue
        orh = float(h[orb].max())
        orl = float(l[orb].min())
        w = orh - orl
        gap_ok = True
        if gap_skip:
            day_open = float(o[ii[0]])
            gap_ok = prev is not None and prev[2] and prev[1] <= day_open <= prev[0]
            # today's whole session, stored for tomorrow only (never used for today's decisions)
            prev = (float(h[ii].max()), float(l[ii].min()), bool(lcmin[ii[-1]] == cmin[ii[-1]]))
        ok = len(past_w) >= _SKIP_N and w >= _SKIP_FRAC * float(np.median(past_w[-_SKIP_N:]))
        past_w.append(w)
        if not ok or not gap_ok:
            continue
        post = ii[(lmin[ii] >= or_end) & (lcmin[ii] <= last_min)]
        for j in post:
            if c[j] > orh:
                if om[j] >= first_ms:
                    side[j] = 1
                    sl[j] = c[j] - orh + s * w
                break
            if c[j] < orl:
                if om[j] >= first_ms:
                    side[j] = -1
                    sl[j] = orl + s * w - c[j]
                break
    return out
