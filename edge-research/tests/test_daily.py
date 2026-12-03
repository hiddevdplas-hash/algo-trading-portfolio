"""Unit tests of the daily mark-to-market series and drift control (engine/daily.py; DESIGN A22 item 8). Synthetic m15 bars and
synthetic trade logs only: nothing here reads the store or a run folder.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_daily.py -q
"""
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from engine import costs as C, daily as DL
from engine.tradelog import WEEKDAY, rollovers

AMS, UTC = ZoneInfo("Europe/Amsterdam"), ZoneInfo("UTC")
M15, HOUR = 900_000, 3_600_000
COSTS = C.load()


def ams(y, mo, d, h=0, mi=0):
    return int(datetime(y, mo, d, h, mi, tzinfo=AMS).timestamp() * 1000)


FIRST, END = ams(2024, 11, 1, 1), int(datetime(2025, 1, 1, tzinfo=UTC).timestamp() * 1000)   # the period: [first, end)


def make_bars(seed=1, holiday=(2024, 12, 25), drift=0.0, start=100.0):
    """m15 bars from Sun 2024-10-27 to the end of 2024: weekends shut from Friday 23:00 to Sunday 23:00 Amsterdam, one holiday
    without bars. The price is a seeded random walk (+ drift per bar)."""
    o = np.arange(ams(2024, 10, 27, 23), ams(2024, 12, 31, 23), M15, dtype=np.int64)       # the store's last bar closes 22:00 UTC
    loc = [datetime.fromtimestamp(t / 1000, AMS) for t in o]
    keep = np.array([not ((x.weekday() == 4 and x.hour >= 23) or x.weekday() == 5 or (x.weekday() == 6 and x.hour < 23)
                          or (x.year, x.month, x.day) == holiday) for x in loc])
    o = o[keep]
    c = start + np.cumsum(np.random.default_rng(seed).normal(drift, 0.05, len(o)))
    return {"open_ms": o, "close_ms": o + M15, "c": c}


def make_log(symbol, rows, edge=0.0):
    """rows: (entry_t, exit_t, side, entry_px, exit_px, risk). Costs are made up but consistent with the trade-log rules:
    r_gross = the fills' R (+ a synthetic edge), swap on the real rollover count, r_net = r_gross + comm + swap + slip."""
    et, xt, side, ein, eout, risk = (np.array(x) for x in zip(*rows))
    n = len(et)
    px_r = (eout - ein) * side / risk
    nights, _ = rollovers(et, xt, WEEKDAY[COSTS["symbols"][symbol].get("swap_3day", "Wednesday")])
    rng = np.random.default_rng(7)
    slip_in, slip_out = rng.random(n) < 0.4, rng.random(n) < 0.4
    log = {"entry_t": et.astype(np.int64), "exit_t": xt.astype(np.int64), "side": side.astype(np.int64), "entry_px": ein.astype(float),
           "exit_px": eout.astype(float), "risk": risk.astype(float), "symbol": np.array([symbol] * n),
           "r_mid": px_r + rng.uniform(0.01, 0.03, n), "r_gross": px_r + edge, "r_comm_ftmo": -rng.uniform(0.01, 0.02, n),
           "r_swap_ftmo": -0.004 * nights, "r_slip_ftmo": -0.02 * (slip_in | slip_out), "swap_nights": nights,
           "slip_entry": slip_in, "slip_exit": slip_out}
    log["r_net_ftmo"] = log["r_gross"] + log["r_comm_ftmo"] + log["r_swap_ftmo"] + log["r_slip_ftmo"]
    return log


def cat(*logs):
    return {k: np.concatenate([l[k] for l in logs]) for k in logs[0]}


ROWS = [  # same day; overnight; across a weekend; three weeks, across the holiday; a Sunday-evening entry
    (ams(2024, 11, 5, 10), ams(2024, 11, 5, 15, 30), 1, 100.2, 100.9, 0.8),
    (ams(2024, 11, 6, 21), ams(2024, 11, 7, 9, 7), -1, 101.0, 100.4, 1.1),
    (ams(2024, 11, 8, 16), ams(2024, 11, 12, 11), 1, 99.5, 100.1, 1.5),
    (ams(2024, 12, 9, 14), ams(2024, 12, 30, 17), -1, 100.0, 98.0, 2.0),
    (ams(2024, 11, 17, 23, 20), ams(2024, 11, 19, 2), 1, 100.0, 100.3, 0.5),
]


def per_trade(td, col):
    return np.bincount(td["trade"], weights=td[col], minlength=td["n"])


# ------------------------------------------------------------------ a trade's daily values sum to its net R x weight
@pytest.mark.parametrize("weight,edge", [(1.0, 0.0), (0.577, 0.0), (1.3, 0.07)])
def test_a_trades_daily_values_sum_to_its_net_r_times_weight(weight, edge):
    eur, us = make_log("EURUSD", ROWS, edge), make_log("US500", ROWS[:4], edge)
    log = cat(eur, us)
    td = DL.build(log, FIRST, END, weight, bars={"EURUSD": make_bars(1), "US500": make_bars(2)})
    assert td["n"] == 9 and (log["swap_nights"] > 0).sum() >= 6
    np.testing.assert_allclose(per_trade(td, "net"), log["r_net_ftmo"] * weight, atol=1e-12)
    np.testing.assert_allclose(per_trade(td, "mid"), log["r_mid"] * weight, atol=1e-12)
    np.testing.assert_allclose(DL.series(td, "net").sum(), log["r_net_ftmo"].sum() * weight, atol=1e-11)
    assert len(DL.series(td, "net")) == len(td["days"])


def test_mark_to_market_per_day_and_where_the_cost_legs_land():
    bars = make_bars(3)
    days = DL.weekdays(FIRST, END)
    px, ct = DL.closes(bars, days)
    d = lambda y, mo, dd: int(np.searchsorted(days, DL.ams_day([ams(y, mo, dd, 12)])[0]))   # noqa: E731
    wed, thu, fri, mon = d(2024, 11, 13), d(2024, 11, 14), d(2024, 11, 15), d(2024, 11, 18)
    row = (ams(2024, 11, 13, 10), ams(2024, 11, 18, 11), 1, 100.0, 101.0, 2.0)            # Wed -> Mon: 3 rollovers, Wed counts 3
    log = make_log("EURUSD", [row])
    log.update(r_comm_ftmo=np.array([-0.04]), r_slip_ftmo=np.array([-0.03]), slip_entry=np.array([True]), slip_exit=np.array([False]))
    log["r_net_ftmo"] = log["r_gross"] + log["r_comm_ftmo"] + log["r_swap_ftmo"] + log["r_slip_ftmo"]
    assert log["swap_nights"][0] == 5 and COSTS["symbols"]["EURUSD"].get("swap_3day", "Wednesday") == "Wednesday"
    td = DL.build(log, FIRST, END, 1.0, bars={"EURUSD": bars})
    assert td["day"].tolist() == [wed, thu, fri, mon]
    night = log["r_swap_ftmo"][0] / 5
    want = [(px[wed] - 100.0) / 2 - 0.02 - 0.03 + 3 * night,          # entry day: fill -> close, half the commission, entry slippage
            (px[thu] - px[wed]) / 2 + night,                           # close -> close
            (px[fri] - px[thu]) / 2 + night,                           # the Friday rollover is held over the weekend
            (101.0 - px[fri]) / 2 - 0.02]                              # exit day: previous close -> exit, half the commission
    np.testing.assert_allclose(td["net"], want, atol=1e-12)
    half = (log["r_mid"][0] - 0.5) / 2                                 # the spread paid, half on each end
    np.testing.assert_allclose(td["mid"], [(px[wed] - 100.0) / 2 + half, (px[thu] - px[wed]) / 2, (px[fri] - px[thu]) / 2,
                                           (101.0 - px[fri]) / 2 + half], atol=1e-12)
    short = make_log("EURUSD", [row[:2] + (-1,) + row[3:]])
    ts = DL.build(short, FIRST, END, 1.0, bars={"EURUSD": bars})
    np.testing.assert_allclose(ts["mid"] - (short["r_mid"][0] + 0.5) / 2 * np.array([1, 0, 0, 1]),
                               -(td["mid"] - half * np.array([1, 0, 0, 1])), atol=1e-12)   # the price legs mirror


def test_weekend_time_counts_on_monday_and_a_holiday_books_nothing():
    bars = make_bars(4)
    days = DL.weekdays(FIRST, END)
    px, ct = DL.closes(bars, days)
    assert ((days + 3) % 7 < 5).all()
    assert DL.ams_day([ams(2024, 11, 16, 12), ams(2024, 11, 17, 23, 20)]).tolist() == [DL.ams_day([ams(2024, 11, 18, 9)])[0]] * 2
    xmas = int(np.searchsorted(days, DL.ams_day([ams(2024, 12, 25, 12)])[0]))
    assert px[xmas] == px[xmas - 1] and ct[xmas] == ct[xmas - 1]         # the holiday carries the previous close
    log = make_log("EURUSD", ROWS[3:5])
    td = DL.build(log, FIRST, END, 1.0, bars={"EURUSD": bars})
    hol = (td["trade"] == 0) & (td["day"] == xmas)
    assert hol.sum() == 1 and td["mid"][hol][0] == 0.0 and td["drift"][hol][0] == 0.0     # no price move, no open hours
    assert td["net"][hol][0] == pytest.approx(log["r_swap_ftmo"][0] / log["swap_nights"][0] * 3)   # only that Wednesday's 3 swap nights
    sun = td["day"][td["trade"] == 1]
    assert sun.tolist() == [int(np.searchsorted(days, DL.ams_day([ams(2024, 11, 18, 9)])[0])) + i for i in (0, 1)]   # Mon, Tue


# ------------------------------------------------------------------ the same code builds real and null series
def test_the_same_code_builds_real_and_null_series_and_a_flip_is_exact():
    bars = {"EURUSD": make_bars(5), "US500": make_bars(6)}
    log = cat(make_log("EURUSD", ROWS), make_log("US500", ROWS[:4]))
    td = DL.build(log, FIRST, END, 0.8, bars=bars)
    sign = np.array([1, -1, -1, 1, -1, 1, 1, -1, -1])
    flipped = dict(log, side=log["side"] * sign, r_mid=log["r_mid"] * sign)        # a null trade with the other side, at mid
    tf = DL.build(flipped, FIRST, END, 0.8, bars=bars)
    np.testing.assert_allclose(tf["mid"], td["mid"] * sign[td["trade"]], atol=1e-12)
    np.testing.assert_allclose(DL.series(tf, "mid"), DL.series(td, "mid", sign=sign), atol=1e-12)
    np.testing.assert_allclose(tf["drift"], td["drift"] * sign[td["trade"]], atol=1e-15)
    keep = np.array([1, 1, 0, 1, 0, 1, 0, 1, 1], bool)                             # entries skipped by the firm rules
    np.testing.assert_allclose(DL.series(td, "net", keep=keep).sum(), (log["r_net_ftmo"] * keep).sum() * 0.8, atol=1e-11)
    with pytest.raises(ValueError, match="lacks"):
        DL.build({k: v for k, v in log.items() if k != "exit_px"}, FIRST, END, bars=bars)


# ------------------------------------------------------------------ the end-of-data rule
def test_a_trade_open_at_the_end_of_data_closes_on_the_last_day():
    bars = make_bars(8)
    days = DL.weekdays(FIRST, END)
    last_close = int(bars["close_ms"][-1])
    day_name = lambda i: datetime.fromtimestamp(int(days[i]) * 86_400, UTC).strftime("%Y-%m-%d")   # noqa: E731
    assert (day_name(-2), day_name(-1)) == ("2024-12-31", "2025-01-01")                         # metrics.daily_series' calendar
    from engine.metrics import daily_series
    assert len(daily_series(np.zeros(1), np.array([FIRST]), FIRST, END)) == len(days)
    row = (ams(2024, 12, 23, 10), last_close - 1000, 1, 100.0, float(bars["c"][-1]), 1.0)       # the kernel's exit: the last tick
    log = make_log("EURUSD", [row])
    td = DL.build(log, FIRST, END, 1.0, bars={"EURUSD": bars})
    assert td["day"][-1] == len(days) - 2 and td["day"][0] == len(days) - 8 and DL.series(td, "net")[-1] == 0.0
    np.testing.assert_allclose(td["net"].sum(), log["r_net_ftmo"][0], atol=1e-12)
    px, _ = DL.closes(bars, days)
    np.testing.assert_allclose(td["mid"][-1] - (log["r_mid"][0] - (row[4] - 100.0)) / 2, row[4] - px[-3], atol=1e-12)
    late = make_log("EURUSD", [(ams(2024, 12, 23, 10), END + 26 * HOUR, 1, 100.0, 101.0, 1.0)])
    with pytest.raises(ValueError, match="outside the period"):
        DL.build(late, FIRST, END, bars={"EURUSD": bars})


# ------------------------------------------------------------------ drift: pro rata on the entry and exit days
def test_drift_is_pro_rata_on_the_entry_and_exit_days():
    bars = make_bars(9, drift=0.002)
    days = DL.weekdays(FIRST, END)
    _, ct = DL.closes(bars, days)
    m = DL.mean_change_per_hour(bars, FIRST, END)
    k = np.flatnonzero((bars["open_ms"] >= FIRST) & (bars["close_ms"] <= END))
    assert m == pytest.approx((bars["c"][k[-1]] - bars["c"][k[0]]) / ((bars["close_ms"][k[-1]] - bars["close_ms"][k[0]]) / HOUR)) and m > 0
    et, xt = ams(2024, 11, 13, 10), ams(2024, 11, 18, 11)
    log = make_log("US500", [(et, xt, 1, 100.0, 101.0, 2.0)])
    td = DL.build(log, FIRST, END, 0.7, bars={"US500": bars})
    d0 = int(td["day"][0])
    hours = np.array([ct[d0] - et, ct[d0 + 1] - ct[d0], ct[d0 + 2] - ct[d0 + 1], xt - ct[d0 + 2]]) / HOUR
    assert hours[0] == pytest.approx(14.0) and hours[1] == pytest.approx(24.0) and hours[3] == pytest.approx(60.0)   # weekend on Monday
    assert hours.sum() == pytest.approx((xt - et) / HOUR)                # the days' hours sum to the hold (A18 definition 3)
    np.testing.assert_allclose(td["drift"], 1 * m * hours / 2.0 * 0.7, rtol=1e-12)
    dr = DL.drift_series(td, log)                                         # 100% long on an index: one-sided
    np.testing.assert_allclose(dr[d0:d0 + 4], td["drift"], rtol=1e-12)
    np.testing.assert_allclose(DL.series(td, "net") - dr, np.bincount(td["day"], td["net"] - td["drift"], len(days)), atol=1e-12)
    short = make_log("US500", [(et, xt, -1, 100.0, 101.0, 2.0)])
    np.testing.assert_allclose(DL.build(short, FIRST, END, 0.7, bars={"US500": bars})["drift"], -td["drift"], rtol=1e-12)


def test_only_one_sided_index_and_metal_members_get_a_drift_term():
    bars = {s: make_bars(10 + i, drift=0.002) for i, s in enumerate(("US500", "XAUUSD", "EURUSD"))}

    def member(symbol, n_long, n_short):
        rows = [(ams(2024, 11, 4 + j, 10), ams(2024, 11, 4 + j, 18), 1 if i < n_long else -1, 100.0, 100.5, 1.0)
                for i, j in enumerate([0, 1, 2, 3, 4, 7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 21, 22, 23, 24, 25][:n_long + n_short])]
        return make_log(symbol, rows)

    assert DL.one_sided(*[member("US500", 13, 7)[k] for k in ("symbol", "side")]) == {"US500": False}    # exactly 65%: not over
    assert DL.one_sided(*[member("US500", 14, 6)[k] for k in ("symbol", "side")]) == {"US500": True}
    assert DL.one_sided(*[member("XAUUSD", 3, 17)[k] for k in ("symbol", "side")]) == {"XAUUSD": True}   # short-biased counts too
    assert DL.one_sided(*[member("EURUSD", 20, 0)[k] for k in ("symbol", "side")]) == {}                 # FX: never
    for sym, nl, on in (("US500", 14, True), ("US500", 13, False), ("EURUSD", 20, False)):
        log = member(sym, nl, 20 - nl)
        td = DL.build(log, FIRST, END, 1.0, bars=bars)
        assert bool(np.abs(DL.drift_series(td, log)).sum() > 0) == on
    log = member("US500", 14, 6)                                         # a flip changes the sides: one-sidedness is recomputed
    td = DL.build(log, FIRST, END, 1.0, bars=bars)
    sign = np.where(np.arange(20) < 7, -1, 1)                            # 7 long -> short: now 7 long, 13 short = 65%: not over
    assert np.abs(DL.drift_series(td, log, sign=sign)).sum() == 0
    np.testing.assert_allclose(DL.drift_series(td, log, sign=sign, flags={"US500": True}), DL.series(td, "drift", sign=sign), atol=1e-15)
    keep = np.arange(20) < 14                                            # only the 14 longs taken: 100% long
    np.testing.assert_allclose(DL.drift_series(td, log, keep=keep), DL.series(td, "drift", keep=keep), atol=1e-15)
