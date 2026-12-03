"""The basket combiner and its bars (DESIGN A22 items 6, 7, 9, 11; A23 item 5). One code path for real, null and planted baskets.

Every member is run alone by the kernel first; this module works on the members' trade logs, AFTER the run (item 7).

Firm rules (combine):
  - no opposite positions on the same symbol (crosses included);
  - one direction per bloc (engine.context.bloc): equities = every index, metals, oil, each by the trade's side; usd = every FX pair
    with USD, by the USD side (long EURUSD = short USD, long USDJPY = long USD); a cross without USD has no bloc;
  - first in wins by fill time (entry_t). At an equal timestamp an exit comes before an entry; equal entries go in card order
    (the member's place in the list), then in the member's own log order;
  - a skipped entry is a shadow position: no trade, no P&L, it blocks nothing. Its member stays "in" it until the trade's own exit:
    that is what the member's stand-alone run already did, so the member's later entries are the stand-alone run's, unchanged.
    READING (gatekeeper, 2026-11-25): item 7's "takes no new entry meanwhile" is per symbol. A member with a shadow on one symbol
    still enters its other symbols, as it did stand-alone: a skip never changes a later entry [S4 7], and the cBot does the same;
  - the rules look at every open basket position, the entering member's own positions on other symbols included;
  - same symbol and same side, or same bloc and same direction, stack; there is no open-risk cap in the run.
  A trade with exit_t == entry_t is checked at its entry and never holds a slot.

Streams (item 8, engine.daily), in R x weight per Amsterdam weekday:
  actual           the taken trades' daily values ('net' for a judged run; 'mid' with seeded signs for the luck check; + a planted
                   R per trade on its exit day);
  drift-adjusted   actual - the drift terms of the taken trades of members that are one-sided on an index or metal symbol
                   (over 65% of the member's TAKEN trades there on one side; pinned from the full run for the re-runs below).

Bars (item 9), on the actual stream and again on the drift-adjusted one; no near miss:
  trades           >= 200 entries taken
  years            the stream's sum > 0 in >= 6 of the calendar years 2015-2024 (Amsterdam date)
  best member      still > 0 without its best member (the largest total on the actual stream; best 2 for 13-20 members, A23 item 5),
                   the firm rules re-applied without it. Best 2 = the two largest totals of the full run, both removed together
                   in ONE re-run (gatekeeper, 2026-11-25), not two re-runs
  best year        still > 0 without the stream's own best calendar year (those days cut; the 2014 months count as a year)
  gap              no more than 21 days between consecutive taken entries in 2023-2024, the window's start and end included
                   (the strict reading, gatekeeper 2026-11-25; the report also gives the longest gap between entries alone)
  hold             at most 10% of the taken trades held under 2 minutes
  luck             daily Sharpe (all weekdays, sqrt 252) >= the basket luck bar (item 11):
                   max(sigma0 x max(1, sqrt VR) x Phi^-1(0.95^(1/k_b)), the empirical floor), sigma0 = max(0.331, measured)
Reported, no bar: skip rate; effective member count = (sum v_i)^2 / sum v_i^2 over the members' daily variances v_i on the actual
stream; fit risk per firm (fit_risk).

Sealing (item 10): judge() returns (report, private). The report holds basket totals and pass / fail only. `private` (taken masks,
one-sided flags, the best members) is for the caller's own computation inside the job and for engine.seal; it is never printed,
logged or written outside runs/sealed/.
"""
import math
from datetime import datetime
from statistics import NormalDist
from zoneinfo import ZoneInfo

import numpy as np
from numba import njit

from engine import daily as DL
from engine import metrics as M
from engine import pipeline as P
from engine.context import bloc

A22 = P.TH["a22"]
A24 = P.TH["a24"]
MENU_FIRST_MS = P.month_ms(A24["menu_period"][0])        # a menu basket's period starts here (A24 item 7); it ends at END_MS
DAY = 86_400_000
FIRST_MS, END_MS = P.month_ms(A22["period"][0]), P.month_ms(A22["period"][1], 1)
BLOCS = ("equities", "metals", "oil", "usd")
BAR_NAMES = ("trades", "years", "best_member", "best_year", "gap", "hold", "luck")
_AMS = ZoneInfo("Europe/Amsterdam")


# ------------------------------------------------------------------ weights, blocs
def weights(trades_per_year):
    """Item 6: w_i proportional to 1 / sqrt(the card's expected trades a year), scaled to a mean of 1."""
    n = np.asarray(trades_per_year, float)
    if not len(n) or not (n > 0).all():
        raise ValueError("basket weights: every member needs expected trades a year > 0")
    w = 1.0 / np.sqrt(n)
    return w / w.mean()


def bloc_dir(symbol):
    """(bloc index in BLOCS or -1, the sign that turns a trade's side into the bloc's direction)."""
    b = bloc(symbol)
    if b == "none":
        return -1, 0
    if b != "usd":
        return BLOCS.index(b), 1
    if symbol.startswith("USD"):
        return BLOCS.index(b), 1
    if symbol.endswith("USD"):
        return BLOCS.index(b), -1
    raise ValueError(f"{symbol}: USD is neither the base nor the quote currency")


def drop_best_default(n_members):
    """Item 9: without the best member; A23 item 5: without the best 2 for 13-20 members."""
    return A22["drop_best_members"]["max_12" if n_members <= 12 else "13_to_20"]


# ------------------------------------------------------------------ members
def prepare(log, weight=1.0, first_ms=FIRST_MS, end_ms=END_MS, bars=None, costs=None):
    """One member, ready for the combiner: its log's columns, its daily values (engine.daily.build) and each trade's entry and
    exit day on the calendar. The log is one member's full trade log, every symbol, inside the period."""
    if not P.n_of(log):                                    # a member without a trade (an empty trade file lacks most columns)
        days = DL.weekdays(first_ms, end_ms)
        z, zf = np.zeros(0, np.int64), np.zeros(0)
        return {"td": {"days": days, "n": 0, "trade": z, "day": z, "net": zf, "mid": zf, "drift": zf}, "weight": float(weight),
                "n": 0, "entry_t": z, "exit_t": z, "side": z, "symbol": np.zeros(0, str), "d_in": z, "d_out": z}
    td = DL.build(log, first_ms, end_ms, weight=weight, bars=bars, costs=costs)
    et, xt = np.asarray(log["entry_t"], np.int64), np.asarray(log["exit_t"], np.int64)
    if (xt < et).any():
        raise ValueError("basket member: a trade exits before it enters")
    days = td["days"]
    return {"td": td, "weight": float(weight), "n": len(et), "entry_t": et, "exit_t": xt,
            "side": np.asarray(log["side"], np.int64), "symbol": np.asarray(log["symbol"]).astype(str),
            "d_in": np.searchsorted(days, DL.ams_day(et)), "d_out": np.searchsorted(days, DL.ams_day(xt))}


def _check(members):
    if not members:
        raise ValueError("basket: no members")
    d0 = members[0]["td"]["days"]
    for m in members[1:]:
        if len(m["td"]["days"]) != len(d0) or (m["td"]["days"] != d0).any():
            raise ValueError("basket: members are on different calendars")
    return d0


def _sign(signs, i, m):
    if signs is None or signs[i] is None:
        return None
    s = np.asarray(signs[i], np.int64)
    if len(s) != m["n"] or not (np.abs(s) == 1).all():
        raise ValueError("basket: a sign array must hold +1 / -1 per trade")
    return s


# ------------------------------------------------------------------ the firm rules
@njit(cache=True)
def _combine(eorder, xorder, entry_t, exit_t, side, sym, blc, bsign, w, n_sym, taken, open_after):
    longs, shorts = np.zeros(n_sym, np.int64), np.zeros(n_sym, np.int64)
    bpos, bneg = np.zeros(4, np.int64), np.zeros(4, np.int64)
    is_open = np.zeros(entry_t.shape[0], np.bool_)
    p, nx, cur = 0, xorder.shape[0], 0.0
    for a in range(eorder.shape[0]):
        i = eorder[a]
        t = entry_t[i]
        while p < nx and exit_t[xorder[p]] <= t:              # exits first, at an equal timestamp too
            j = xorder[p]
            p += 1
            if is_open[j]:
                is_open[j] = False
                cur -= w[j]
                if side[j] > 0:
                    longs[sym[j]] -= 1
                else:
                    shorts[sym[j]] -= 1
                if blc[j] >= 0:
                    if side[j] * bsign[j] > 0:
                        bpos[blc[j]] -= 1
                    else:
                        bneg[blc[j]] -= 1
        s = side[i]
        if (s > 0 and shorts[sym[i]] > 0) or (s < 0 and longs[sym[i]] > 0):
            continue                                          # opposite position on the same symbol: a shadow position
        b = blc[i]
        d = s * bsign[i]
        if b >= 0 and ((d > 0 and bneg[b] > 0) or (d < 0 and bpos[b] > 0)):
            continue                                          # the bloc is held the other way: a shadow position
        taken[i] = True
        open_after[i] = cur + w[i]
        if exit_t[i] > t:
            is_open[i] = True
            cur += w[i]
            if s > 0:
                longs[sym[i]] += 1
            else:
                shorts[sym[i]] += 1
            if b >= 0:
                if d > 0:
                    bpos[b] += 1
                else:
                    bneg[b] += 1


def combine(members, signs=None, active=None):
    """Apply item 7's rules to the members' logs (card order = list order). signs: per member, +1 / -1 per trade or None: the
    trade's side is flipped BEFORE the rules run (the luck check's centring). active: per member, False leaves it out (its blocks
    disappear). Returns (taken, open_after): per member, a mask of the entries actually taken, and for each taken entry the sum of
    the weights of the basket's open positions right after it (in weighted R)."""
    _check(members)
    on = [True] * len(members) if active is None else [bool(a) for a in active]
    ns = [m["n"] for m in members]
    off = np.concatenate([[0], np.cumsum(ns)]).astype(np.int64)
    n = int(off[-1])
    cat = lambda k, dt: np.concatenate([np.asarray(m[k]) for m in members]).astype(dt) if n else np.zeros(0, dt)   # noqa: E731
    et, xt = cat("entry_t", np.int64), cat("exit_t", np.int64)
    side = cat("side", np.int64)
    if signs is not None:
        side = side * np.concatenate([np.ones(m["n"], np.int64) if _sign(signs, i, m) is None else _sign(signs, i, m)
                                      for i, m in enumerate(members)])
    if n and not (np.abs(side) == 1).all():
        raise ValueError("basket: a trade's side must be +1 or -1")
    names, sym = np.unique(cat("symbol", str), return_inverse=True) if n else (np.zeros(0, str), np.zeros(0, np.int64))
    bd = [bloc_dir(str(s)) for s in names]
    blc = np.array([b[0] for b in bd], np.int64)[sym] if n else np.zeros(0, np.int64)
    bsign = np.array([b[1] for b in bd], np.int64)[sym] if n else np.zeros(0, np.int64)
    member = np.repeat(np.arange(len(members)), ns)
    w = np.repeat([m["weight"] for m in members], ns).astype(float)
    idx = np.arange(n) - off[member]
    eorder = np.lexsort((idx, member, et))                    # fill time, then card order, then the member's log order
    eorder = eorder[np.array(on, bool)[member[eorder]]] if n else eorder
    xorder = np.argsort(xt, kind="stable")
    taken, open_after = np.zeros(n, np.bool_), np.zeros(n)
    if n:
        _combine(eorder.astype(np.int64), xorder.astype(np.int64), et, xt, side, sym.astype(np.int64), blc, bsign, w, len(names),
                 taken, open_after)
    cut = lambda a: [a[off[i]:off[i + 1]] for i in range(len(members))]   # noqa: E731
    return cut(taken), cut(open_after)


# ------------------------------------------------------------------ streams
def member_stream(m, taken, col="net", sign=None, extra=None):
    """One member's daily stream of its taken trades. extra: R per trade (before the weight) booked on the trade's exit day."""
    s = DL.series(m["td"], col, keep=taken, sign=sign)
    if extra is not None:
        k = np.asarray(taken, bool)
        s = s + np.bincount(m["d_out"][k], weights=np.asarray(extra, float)[k] * m["weight"], minlength=len(s))
    return s


def side_flags(m, taken, sign=None):
    """{symbol: one-sided?} of a member's taken trades with their signed sides (item 8)."""
    k = np.asarray(taken, bool)
    side = m["side"] if sign is None else m["side"] * sign
    return DL.one_sided(m["symbol"][k], side[k])


def member_drift(m, taken, flags, sign=None):
    """The member's daily drift terms on the symbols flagged one-sided (taken trades only)."""
    return DL.drift_series(m["td"], {"symbol": m["symbol"], "side": m["side"]}, keep=taken, sign=sign, flags=flags)


def open_risk_daily(members, taken, open_after):
    """Each weekday's largest open risk in weighted R: the larger of what is carried into the day and the highest sum of open
    weights right after an entry that day."""
    n_days = len(_check(members))
    carried, peak = np.zeros(n_days + 2), np.zeros(n_days)
    for m, k, oa in zip(members, taken, open_after):
        k = np.asarray(k, bool)
        np.add.at(carried, m["d_in"][k] + 1, m["weight"])
        np.add.at(carried, m["d_out"][k] + 1, -m["weight"])
        np.maximum.at(peak, m["d_in"][k], oa[k])
    return np.maximum(np.maximum(np.cumsum(carried)[:n_days], 0.0), peak)


# ------------------------------------------------------------------ bars
def sharpe(s):
    """Annualised Sharpe of a daily stream over all its weekdays (zero days included); None for a flat stream."""
    s = np.asarray(s, float)
    sd = s.std(ddof=1) if len(s) > 1 else 0.0
    return float(s.mean() / sd * math.sqrt(252)) if sd > 0 else None


def luck_bar(k_b, vr=1.0, sigma0=None, floor=None, menu=False):
    """Item 11: sigma0 x max(1, sqrt VR) x Phi^-1(0.95^(1/k_b)), sigma0 = the larger of 0.331 and the measured one; never below
    the empirical floor (the null baskets' quantile at the same tail). menu: a basket with a menu (A24 item 9): 0.369 in place
    of 0.331 (the shorter period); the measured sigma0 handed in is then the larger of the mirrored and the default spread."""
    L = dict(A22["luck"], sigma0_min=A24["sigma0_min"]) if menu else A22["luck"]
    if k_b is None or not k_b >= 1:
        raise ValueError(f"basket luck bar: k_b must be >= 1, not {k_b}")
    if vr is None or not np.isfinite(vr):
        raise ValueError(f"basket luck bar: variance ratio {vr}")
    sd = max(L["sigma0_min"], sigma0 or 0.0) * max(1.0, math.sqrt(vr))
    bar = sd * NormalDist().inv_cdf(L["quantile"] ** (1.0 / k_b))
    return {"k_b": int(k_b), "sigma": sd, "vr": float(vr), "formula": bar, "floor": floor,
            "bar": bar if floor is None else max(bar, float(floor))}


def year_of_day(days):
    return np.asarray(days).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970


def _ams_ms(year):
    return int(datetime(year, 1, 1, tzinfo=_AMS).timestamp() * 1000)


def max_gap_days(entry_t, edges=True):
    """The longest stretch without a taken entry inside the gap window (2023-2024, Amsterdam), in days; the window's start and
    end count as ends of a stretch (the bar). edges=False: between consecutive entries only (reported, to show the edges' cost;
    the whole window when it holds fewer than 2 entries)."""
    y0, y1 = A22["gap_years"]
    lo, hi = _ams_ms(y0), min(_ams_ms(y1 + 1), END_MS)
    t = np.sort(np.asarray(entry_t, np.int64))
    t = t[(t >= lo) & (t < hi)]
    if not edges and len(t) >= 2:
        return float(np.diff(t).max() / DAY)
    return float(np.diff(np.concatenate([[lo], t, [hi]])).max() / DAY)


def stream_bars(s, days, s_without_best, n_trades, gap_days, short_share, k_b=1, sigma0=None, floor=None, menu=False):
    """The item-9 bars of one stream (actual or drift-adjusted). menu (A24 item 8): positive in >= 5 of the 8 years 2017-2024
    and the 0.369 floor under sigma0; the other bars are unchanged."""
    yr = year_of_day(days)
    by_year = {int(y): float(s[yr == y].sum()) for y in np.unique(yr)}
    (y0, y1), need = (A24["years"], A24["years_positive_min"]) if menu else (A22["years"], A22["years_positive_min"])
    pos = sum(by_year.get(y, 0.0) > 0 for y in range(y0, y1 + 1))
    total = float(s.sum())
    sh, vr = sharpe(s), float(M.nw_variance_ratio(s))
    lb = luck_bar(k_b, vr, sigma0, floor, menu)
    w = P.TH["walk_forward"]
    bars = {"trades": n_trades >= A22["min_trades"], "years": pos >= need,
            "best_member": float(np.sum(s_without_best)) > 0, "best_year": total - max(by_year.values()) > 0,
            "gap": gap_days <= A22["gap_max_days"], "hold": short_share <= w["hold_short_max_share"],
            "luck": sh is not None and sh >= lb["bar"]}
    return {"net_r": total, "sharpe": sh, "vr": vr, "luck_bar": lb, "years_positive": int(pos), "bars": bars,
            "failed": [b for b in BAR_NAMES if not bars[b]], "pass": all(bars.values())}


def judge(members, col="net", signs=None, extra=None, k_b=1, sigma0=None, floor=None, drop_best=None, menu=False):
    """One basket in one news mode: the firm rules, both streams, every item-9 bar. members: prepare() results in card order.
    col / signs / extra: 'net' for a judged run; 'mid' with per-trade signs (and a planted R per trade) for the luck check and the
    planted power. Returns (report, private); see the module text on sealing."""
    days = _check(members)
    nm = len(members)
    drop = drop_best_default(nm) if drop_best is None else int(drop_best)
    if not 0 <= drop < nm:
        raise ValueError(f"basket: cannot judge {nm} members without its best {drop}")
    sg = [_sign(signs, i, m) for i, m in enumerate(members)]
    ex = [None if extra is None else extra[i] for i in range(nm)]

    def streams(taken, flags):
        act = [member_stream(m, taken[i], col, sg[i], ex[i]) for i, m in enumerate(members)]
        drf = [member_drift(m, taken[i], flags[i], sg[i]) for i, m in enumerate(members)]
        return act, drf

    taken, open_after = combine(members, sg)
    flags = [side_flags(m, taken[i], sg[i]) for i, m in enumerate(members)]
    act, drf = streams(taken, flags)
    actual = np.sum(act, axis=0)
    adjusted = actual - np.sum(drf, axis=0)
    totals = np.array([a.sum() for a in act])
    best = [int(i) for i in np.argsort(-totals, kind="stable")[:drop]]
    if drop:
        t2, _ = combine(members, sg, active=[i not in best for i in range(nm)])
        a2, d2 = streams(t2, flags)                          # the flags stay those of the full run
        actual2 = np.sum(a2, axis=0)
        adjusted2 = actual2 - np.sum(d2, axis=0)
    else:
        actual2, adjusted2 = actual, adjusted
    n_all = int(sum(m["n"] for m in members))
    n_taken = int(sum(int(k.sum()) for k in taken))
    et = np.concatenate([m["entry_t"][k] for m, k in zip(members, taken)])
    hold = np.concatenate([(m["exit_t"] - m["entry_t"])[k] for m, k in zip(members, taken)]) / 60_000
    short = float((hold < P.TH["walk_forward"]["hold_short_minutes"]).mean()) if n_taken else 0.0
    gap = max_gap_days(et)
    var = np.array([a.var() for a in act])
    out = {name: stream_bars(s, days, s2, n_taken, gap, short, k_b, sigma0, floor, menu)
           for name, s, s2 in (("actual", actual, actual2), ("drift_adjusted", adjusted, adjusted2))}
    report = {"members": nm, "menu": bool(menu), "without_best": drop, "entries": n_all, "trades": n_taken, "skipped": n_all - n_taken,
              "skip_rate": (n_all - n_taken) / n_all if n_all else 0.0,
              "effective_members": float(var.sum() ** 2 / (var ** 2).sum()) if (var > 0).any() else 0.0,
              "max_gap_days": gap, "max_gap_days_between_entries": max_gap_days(et, edges=False), "short_hold_share": short, "one_sided_any": any(any(f.values()) for f in flags),
              "actual": out["actual"], "drift_adjusted": out["drift_adjusted"],
              "pass": out["actual"]["pass"] and out["drift_adjusted"]["pass"]}
    private = {"taken": taken, "open_after": open_after, "flags": flags, "best": best, "actual": actual, "adjusted": adjusted,
               "open_risk": open_risk_daily(members, taken, open_after)}
    return report, private


# ------------------------------------------------------------------ fit risk (item 9; reported, no bar)
def bootstrap_dd(s, seed=None):
    """The 95th-percentile max drawdown (R) over 10,000 one-year paths (252 weekdays) built from 20-day blocks of the daily stream,
    each block starting on a uniformly drawn day with a whole block after it."""
    F = A22["fit_risk"]
    s = np.asarray(s, float)
    L, T = F["block_days"], F["path_days"]
    if len(s) < L:
        raise ValueError("fit risk: the stream is shorter than one block")
    rng = np.random.default_rng(F["seed"] if seed is None else seed)
    nb = -(-T // L)
    start = rng.integers(0, len(s) - L + 1, size=(F["paths"], nb))
    path = s[(start[:, :, None] + np.arange(L)[None, None, :]).reshape(F["paths"], nb * L)[:, :T]]
    eq = np.cumsum(path, axis=1)
    peak = np.maximum(np.maximum.accumulate(eq, axis=1), 0.0)
    return float(np.percentile((peak - eq).max(axis=1), F["dd_percentile"]))


def fit_risk(actual, open_risk, firms=None, seed=None):
    """Per firm: the risk per weighted R (% of the account) at which the bootstrap's 95th-percentile one-year drawdown is 70% of
    the firm's max loss, capped so the 99th percentile over the run's weekdays of the day's largest open risk stays inside the
    firm's open-risk cap; and the return a year at that risk. Actual R only (item 8)."""
    F = A22["fit_risk"]
    firms = A22["firms"] if firms is None else firms
    actual = np.asarray(actual, float)
    dd = bootstrap_dd(actual, seed)
    p99 = float(np.percentile(open_risk, F["open_risk_percentile"]))
    year_r = float(actual.mean() * 252)
    out = {"dd95_1y_r": dd, "open_risk_p99_r": p99, "net_r_per_year": year_r, "firms": {}}
    for name, f in firms.items():
        by_dd = f["max_loss_pct"] * F["dd_share"] / dd if dd > 0 else None
        by_cap = f["open_risk_cap_pct"] / p99 if p99 > 0 else None
        opts = [x for x in (by_dd, by_cap) if x is not None]
        risk = min(opts) if opts else None
        out["firms"][name] = {"fit_risk_pct": risk, "by_drawdown_pct": by_dd, "by_open_risk_pct": by_cap,
                              "bound": None if risk is None else ("open risk" if by_cap is not None and risk == by_cap and
                                                                  (by_dd is None or by_cap < by_dd) else "drawdown"),
                              "return_year_pct": None if risk is None else risk * year_r}
    return out
