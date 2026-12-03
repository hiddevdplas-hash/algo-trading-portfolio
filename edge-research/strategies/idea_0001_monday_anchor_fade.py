"""IDEA-0001: Monday fade back to the week's time-weighted anchor (card v1, ideas/cards/IDEA-0001-weekly-vwap-monday-drift.md).

The user's own idea, from the closed VWAP project's weekly results (VWAP-derived, strict: the 14 clean symbols only). No tick volume.
- m15 bars. Week = bars opening from Saturday 00:00 Amsterdam on. Anchor A(i) = plain mean of (h + l + c) / 3 over the week's bars up to i.
- ADR20 = mean high - low of the previous 20 complete New York days (17:00 -> 17:00, >= 48 bars each); no trade before 20 exist.
- Window: bars closing on Monday (Amsterdam) after 02:00 and by 18:00, with >= 12 bars of the week so far.
- Entry: first bar in the window closing >= A + k x ADR20 -> sell at market; <= A - k x ADR20 -> buy. One trade per Monday.
- Target |close - A| (the anchor at the signal bar); stop st x k x ADR20. No exit of its own (class A flat by the engine).
params (card defaults): k = 0.375, st = 1.0.
"""
import numpy as np

from engine.timeutil import local_ms

_AMS = "Europe/Amsterdam"
_NY = "America/New_York"
_DAY = 86_400_000
_MIN = 60_000
_WIN_FROM = 2 * 60          # minutes after Amsterdam midnight: bar close strictly after
_WIN_TO = 18 * 60           # bar close at or before
_MIN_BARS = 12
_ADR_N = 20
_DAY_MIN_BARS = 48


def intents(bars, params, ctx):
    k = float(params.get("k", 0.375))
    st = float(params.get("st", 1.0))
    if ctx.get("timeframe") not in (None, "m15"):
        raise ValueError(f"IDEA-0001 is m15, not {ctx.get('timeframe')}")
    h = np.asarray(bars["h"], float)
    l = np.asarray(bars["l"], float)
    c = np.asarray(bars["c"], float)
    om = np.asarray(bars["open_ms"], np.int64)
    cm = np.asarray(bars["close_ms"], np.int64)
    n = len(c)
    side = np.zeros(n, np.int64)
    sl = np.full(n, np.nan)
    tp = np.full(n, np.nan)
    out = {"side": side, "sl_dist": sl, "tp_dist": tp}
    if n == 0:
        return out

    # week (Saturday 00:00 Amsterdam start) and the running time-weighted anchor
    oday = local_ms(om, _AMS) // _DAY                  # days since 1970-01-01 (a Thursday)
    week = (oday - 2) // 7                             # 1970-01-03 was a Saturday
    tpx = (h + l + c) / 3.0
    new_wk = np.r_[True, week[1:] != week[:-1]]
    grp = np.cumsum(new_wk) - 1
    starts = np.flatnonzero(new_wk)
    cs = np.cumsum(tpx)
    base = np.r_[0.0, cs][starts][grp]                 # cumulative sum before the week's first bar
    cnt = np.arange(n) - starts[grp] + 1               # bars of the week up to and including i
    anchor = (cs - base) / cnt

    # ADR20 from complete New York days (17:00 -> 17:00) strictly before bar i's day
    nyday = (local_ms(om, _NY) + 7 * 3_600_000) // _DAY
    days, d_first, d_cnt = np.unique(nyday, return_index=True, return_counts=True)
    rng = np.array([h[a:a + m].max() - l[a:a + m].min() for a, m in zip(d_first, d_cnt)])
    full = d_cnt >= _DAY_MIN_BARS
    adr_by_day = np.full(len(days), np.nan)            # ADR20 known at the start of day j (uses days < j)
    past = []
    for j in range(len(days)):
        if len(past) >= _ADR_N:
            adr_by_day[j] = float(np.mean(past[-_ADR_N:]))
        if full[j]:
            past.append(rng[j])
    adr = adr_by_day[np.searchsorted(days, nyday)]

    # Monday window on the bar's close (Amsterdam)
    lc = local_ms(cm, _AMS)
    cday = lc // _DAY
    cmin = (lc - cday * _DAY) // _MIN
    monday = ((cday + 3) % 7) == 0                     # Thursday + 3 = Monday
    win = monday & (cmin > _WIN_FROM) & (cmin <= _WIN_TO) & (cnt >= _MIN_BARS) & np.isfinite(adr) & (adr > 0)
    win &= om >= int(ctx["first_ms"])

    done = set()
    for i in np.flatnonzero(win):
        wk = int(week[i])
        if wk in done:
            continue
        band = k * adr[i]
        dev = c[i] - anchor[i]
        if dev >= band:
            side[i] = -1
        elif dev <= -band:
            side[i] = 1
        else:
            continue
        done.add(wk)
        sl[i] = st * band
        tp[i] = abs(dev)
    return out
