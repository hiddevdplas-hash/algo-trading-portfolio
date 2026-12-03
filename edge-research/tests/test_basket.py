"""Unit tests of the basket combiner, its bars, luck bar and fit risk (engine/basket.py; DESIGN A22 items 6, 7, 9, 11; A23 item 5).
Synthetic m15 bars and synthetic trade logs only: nothing here reads the store or a run folder.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_basket.py -q
"""
import json

import numpy as np
import pytest

from engine import basket as B, costs as C, daily as DL
from engine.tradelog import WEEKDAY, rollovers

M15, HOUR, DAY = 900_000, 3_600_000, 86_400_000
COSTS = C.load()
DAYS = DL.weekdays(B.FIRST_MS, B.END_MS)


# ------------------------------------------------------------------ light members: the combiner needs no daily values
def mem(rows, weight=1.0):
    """rows: (entry hour, exit hour, side, symbol), hours after the period's first Monday 09:00 UTC."""
    t0 = B.FIRST_MS + 2 * DAY + 9 * HOUR                                   # 2014-11-01 is a Saturday
    et = np.array([t0 + int(r[0] * HOUR) for r in rows], np.int64)
    xt = np.array([t0 + int(r[1] * HOUR) for r in rows], np.int64)
    return {"td": {"days": DAYS}, "weight": weight, "n": len(rows), "entry_t": et, "exit_t": xt,
            "side": np.array([r[2] for r in rows], np.int64), "symbol": np.array([r[3] for r in rows]),
            "d_in": np.searchsorted(DAYS, DL.ams_day(et)), "d_out": np.searchsorted(DAYS, DL.ams_day(xt))}


def took(*members, **kw):
    return [list(map(bool, k)) for k in B.combine(list(members), **kw)[0]]


def test_weights_are_one_over_root_trades_with_mean_one():
    w = B.weights([12, 48, 108])
    assert w.mean() == pytest.approx(1.0) and w[0] / w[1] == pytest.approx(2.0) and w[0] / w[2] == pytest.approx(3.0)
    with pytest.raises(ValueError):
        B.weights([12, 0])


def test_bloc_map_and_the_usd_sign():
    eq, me, oil, usd = (B.BLOCS.index(x) for x in ("equities", "metals", "oil", "usd"))
    assert B.bloc_dir("EURUSD") == (usd, -1) and B.bloc_dir("USDJPY") == (usd, 1)          # long EURUSD = short USD
    assert B.bloc_dir("XAUUSD") == (me, 1) and B.bloc_dir("XAGUSD") == (me, 1)             # metals are not in the USD bloc
    assert B.bloc_dir("XTIUSD") == (oil, 1) and B.bloc_dir("US500") == (eq, 1) and B.bloc_dir("DE40") == (eq, 1)
    assert B.bloc_dir("EURGBP") == (-1, 0) and B.bloc_dir("AUDJPY") == (-1, 0)             # a cross has no bloc


def test_no_opposite_positions_on_a_symbol_and_same_side_stacks():
    a = mem([(0, 10, 1, "EURGBP")])
    assert took(a, mem([(2, 5, -1, "EURGBP")])) == [[True], [False]]                      # crosses included
    assert took(a, mem([(2, 5, 1, "EURGBP")])) == [[True], [True]]
    assert took(a, mem([(2, 5, -1, "AUDJPY")])) == [[True], [True]]                       # another cross: no bloc, no conflict


def test_one_direction_per_bloc_with_the_usd_sign():
    long_eur = mem([(0, 10, 1, "EURUSD")])                                                # short USD
    assert took(long_eur, mem([(1, 5, 1, "USDJPY")])) == [[True], [False]]                # long USD: the other way
    assert took(long_eur, mem([(1, 5, -1, "USDJPY")])) == [[True], [True]]                # short USD: the same way
    assert took(long_eur, mem([(1, 5, -1, "GBPUSD")])) == [[True], [False]]
    assert took(long_eur, mem([(1, 5, 1, "AUDUSD")])) == [[True], [True]]
    assert took(mem([(0, 10, 1, "US500")]), mem([(1, 5, -1, "DE40")])) == [[True], [False]]     # every index is one bloc
    assert took(mem([(0, 10, 1, "XAUUSD")]), mem([(1, 5, -1, "XAGUSD")])) == [[True], [False]]
    assert took(mem([(0, 10, 1, "XTIUSD")]), mem([(1, 5, -1, "XBRUSD")])) == [[True], [False]]
    assert took(mem([(0, 10, 1, "XAUUSD")]), mem([(1, 5, 1, "USDJPY"), (1, 5, -1, "US500"), (2, 5, -1, "XTIUSD")])) \
        == [[True], [True, True, True]]                                                   # blocs do not see each other
    assert took(mem([(0, 10, 1, "US500"), (1, 5, -1, "USTEC")])) == [[True, False]]       # a member's own positions count


def test_first_in_wins_exit_before_entry_then_card_order():
    a, b = mem([(0, 10, 1, "EURUSD")]), mem([(10, 20, -1, "EURUSD")])
    assert took(a, b) == [[True], [True]]                                                 # the exit at hour 10 comes first
    assert took(mem([(0, 10.001, 1, "EURUSD")]), b) == [[True], [False]]
    x, y = mem([(3, 9, 1, "EURUSD")]), mem([(3, 9, -1, "EURUSD")])
    assert took(x, y) == [[True], [False]] and took(y, x) == [[True], [False]]            # an equal fill time: card order
    assert took(mem([(4, 9, 1, "EURUSD")]), y) == [[False], [True]]                       # fill time beats card order
    assert took(mem([(3, 9, 1, "US500"), (3, 9, -1, "DE40")])) == [[True, False]]         # same member, same time: log order


def test_a_shadow_position_blocks_nothing():
    a = mem([(0, 10, 1, "EURUSD")])
    b = mem([(5, 30, -1, "EURUSD")])                                                      # skipped: a shadow until hour 30
    c = mem([(12, 20, 1, "EURUSD")])                                                      # would be blocked by b if b were real
    assert took(a, b, c) == [[True], [False], [True]]
    assert took(b, c) == [[True], [False]]                                                # ... as it is when b is a real trade
    # the shadow's member keeps its stand-alone sequence: its next entry (after the shadow's own exit) is judged afresh
    b2 = mem([(5, 30, -1, "EURUSD"), (31, 40, -1, "EURUSD")])
    assert took(a, b2, c) == [[True], [False, True], [True]]


def test_rules_are_reapplied_without_a_member():
    a, b, c = mem([(0, 10, 1, "US500")]), mem([(5, 30, -1, "DE40")]), mem([(12, 20, 1, "USTEC")])
    assert took(a, b, c) == [[True], [False], [True]]
    assert took(a, b, c, active=[False, True, True]) == [[False], [True], [False]]        # a's block is gone; b now blocks c


def test_a_flip_changes_the_side_before_the_rules_run():
    a, b = mem([(0, 10, 1, "EURUSD")]), mem([(5, 30, -1, "EURUSD")])
    assert took(a, b, signs=[None, np.array([-1])]) == [[True], [True]]
    assert took(a, b, signs=[np.array([-1]), np.array([-1])]) == [[True], [False]]
    with pytest.raises(ValueError):
        B.combine([a, b], signs=[None, np.array([0])])


def test_a_trade_of_no_length_holds_no_slot():
    assert took(mem([(3, 3, 1, "EURUSD")]), mem([(3, 9, -1, "EURUSD")])) == [[True], [True]]
    assert took(mem([(0, 9, -1, "EURUSD")]), mem([(3, 3, 1, "EURUSD")])) == [[True], [False]]


def test_open_risk_is_the_days_largest_sum_of_open_weights():
    a = mem([(0, 30, 1, "EURGBP")], weight=0.5)                                           # Monday 09:00 -> Tuesday 15:00
    b = mem([(1, 2, 1, "AUDJPY"), (3, 4, 1, "AUDJPY"), (3.5, 26, 1, "EURCHF")], weight=2.0)
    taken, oa = B.combine([a, b])
    assert list(oa[0]) == [0.5] and list(oa[1]) == [2.5, 2.5, 4.5]
    r = B.open_risk_daily([a, b], taken, oa)
    d = int(a["d_in"][0])
    assert r[d] == 4.5 and r[d + 1] == 2.5 and r[d + 2] == 0.0 and r[:d].sum() == 0.0


# ------------------------------------------------------------------ full members on synthetic bars
SYMS = ("EURGBP", "AUDJPY", "EURCHF", "US500", "XAUUSD")


def make_bars(seed, drift=0.0, start=1000.0):
    """m15 bars on every UTC weekday from 2014-10-27 to the last research bar (close 2024-12-31 22:00 UTC)."""
    o = np.arange(B.FIRST_MS - 5 * DAY, B.END_MS - 2 * HOUR, M15, dtype=np.int64)
    o = o[((o // DAY + 3) % 7) < 5]
    return {"open_ms": o, "close_ms": o + M15, "c": start + np.cumsum(np.random.default_rng(seed).normal(drift, 0.05, len(o)))}


@pytest.fixture(scope="module")
def bars():
    return {s: make_bars(10 + i, drift=0.004 if s == "US500" else 0.0) for i, s in enumerate(SYMS)}


def make_log(bars, symbol, seed, per_year=60, hold_h=30.0, edge=0.0, long_share=0.5, t_from=None, t_to=None, risk=2.0):
    """A member's trades on one symbol: seeded entries on weekdays 08:00-18:00 UTC, fills at the last m15 close, costs made up
    but consistent with the trade-log rules (r_net = r_gross + commission + swap + slippage)."""
    rng = np.random.default_rng(seed)
    b = bars[symbol]
    lo, hi = t_from or B.FIRST_MS + 3 * DAY, t_to or B.END_MS - 2 * DAY
    n = int(per_year * (hi - lo) / (365.25 * DAY))
    d = np.arange(lo // DAY, hi // DAY)
    d = d[((d + 3) % 7) < 5]
    et = np.sort(rng.choice(d, n, replace=True) * DAY + rng.integers(8 * 3600, 18 * 3600, n) * 1000).astype(np.int64)
    xt = np.minimum(et + (rng.uniform(0.2, 2.0, n) * hold_h * HOUR).astype(np.int64), B.END_MS - 3 * HOUR)   # the last bar's close
    keep = np.concatenate([[True], et[1:] > np.maximum.accumulate(xt)[:-1]])              # one position at a time
    et, xt = et[keep], xt[keep]
    n = len(et)
    side = np.where(rng.random(n) < long_share, 1, -1)
    px = lambda t: b["c"][np.searchsorted(b["close_ms"], t, side="right") - 1]            # noqa: E731
    ein, eout = px(et), px(xt)
    px_r = (eout - ein) * side / risk
    nights, _ = rollovers(et, xt, WEEKDAY[COSTS["symbols"][symbol].get("swap_3day", "Wednesday")])
    slip = rng.random(n) < 0.3
    log = {"entry_t": et, "exit_t": xt, "side": side.astype(np.int64), "entry_px": ein, "exit_px": eout,
           "risk": np.full(n, risk), "symbol": np.array([symbol] * n), "r_mid": px_r + 0.01, "r_gross": px_r + edge,
           "r_comm_ftmo": np.full(n, -0.01), "r_swap_ftmo": -0.002 * nights, "r_slip_ftmo": -0.01 * slip, "swap_nights": nights,
           "slip_entry": slip, "slip_exit": np.zeros(n, bool)}
    log["r_net_ftmo"] = log["r_gross"] + log["r_comm_ftmo"] + log["r_swap_ftmo"] + log["r_slip_ftmo"]
    return log


def basket(bars, edge=0.15, **kw):
    """Five members on five symbols without a shared bloc, weights from their stated trades a year."""
    per_year = (60, 40, 30, 50, 25)
    w = B.weights(per_year)
    logs = [make_log(bars, s, 100 + i, per_year=per_year[i], edge=edge, **kw) for i, s in enumerate(SYMS)]
    return logs, [B.prepare(lg, w[i], bars=bars, costs=COSTS) for i, lg in enumerate(logs)]


@pytest.fixture(scope="module")
def good(bars):
    return basket(bars)


def test_the_actual_stream_is_the_taken_trades_net_r_times_weight(good):
    logs, members = good
    rep, prv = B.judge(members)
    want = sum(float(lg["r_net_ftmo"][k].sum()) * m["weight"] for lg, m, k in zip(logs, members, prv["taken"]))
    assert rep["actual"]["net_r"] == pytest.approx(want, abs=1e-8) and prv["actual"].sum() == pytest.approx(want, abs=1e-8)
    assert rep["trades"] == sum(int(k.sum()) for k in prv["taken"]) and rep["entries"] == rep["trades"] + rep["skipped"]
    assert rep["skipped"] == 0 and 1.0 < rep["effective_members"] <= 5.0                  # no shared symbol or bloc here


def test_a_planted_basket_passes_every_bar_and_the_report_holds_basket_totals_only(good):
    rep, prv = B.judge(good[1])
    assert rep["pass"] and rep["actual"]["failed"] == [] and rep["drift_adjusted"]["failed"] == []
    assert set(rep["actual"]["bars"]) == set(B.BAR_NAMES) and rep["without_best"] == 1
    text = json.dumps(rep)
    assert not any(s in text for s in SYMS) and "taken" not in text and "flags" not in text
    assert set(rep) == {"members", "menu", "without_best", "entries", "trades", "skipped", "skip_rate", "effective_members",
                        "max_gap_days", "max_gap_days_between_entries", "short_hold_share", "one_sided_any", "actual", "drift_adjusted", "pass"}
    assert set(prv) == {"taken", "open_after", "flags", "best", "actual", "adjusted", "open_risk"}


def test_a_zero_edge_basket_fails_the_luck_bar_at_least(bars):
    rep, _ = B.judge(basket(bars, edge=0.0)[1])
    assert not rep["pass"] and "luck" in rep["actual"]["failed"]


def test_each_bar_can_fail_on_its_own(good, bars):
    logs, members = good
    assert "luck" in B.judge(members, k_b=1, floor=50.0)[0]["actual"]["failed"]           # the empirical floor only raises
    assert B.judge(members, sigma0=0.1)[0]["actual"]["luck_bar"]["sigma"] == pytest.approx(0.331 * max(1.0, np.sqrt(
        B.judge(members)[0]["actual"]["vr"])))                                            # a smaller measured sigma0 never lowers it
    few = [B.prepare(make_log(bars, s, 5 + i, per_year=3, edge=0.6), 1.0, bars=bars, costs=COSTS) for i, s in enumerate(SYMS)]
    f = B.judge(few)[0]["actual"]["failed"]
    assert "trades" in f and "gap" in f
    cut = B.FIRST_MS + int(9.0 * 365.25 * DAY)                                            # nothing after late 2023
    early = [B.prepare(make_log(bars, s, 100 + i, edge=0.15, t_to=cut), 1.0, bars=bars, costs=COSTS) for i, s in enumerate(SYMS)]
    rep = B.judge(early)[0]
    assert rep["actual"]["failed"] == ["gap"] and rep["max_gap_days"] > 300 and rep["max_gap_days_between_entries"] <= 21   # an edge only
    quick = [B.prepare(make_log(bars, s, 100 + i, edge=0.15, hold_h=0.01), 1.0, bars=bars, costs=COSTS) for i, s in enumerate(SYMS)]
    rep = B.judge(quick)[0]
    assert rep["short_hold_share"] > 0.1 and "hold" in rep["actual"]["failed"]


def test_years_and_best_year_bars(bars):
    short = [B.prepare(make_log(bars, s, 100 + i, edge=0.4, per_year=150, t_from=B.FIRST_MS + int(5.5 * 365.25 * DAY)), 1.0,
                       bars=bars, costs=COSTS) for i, s in enumerate(SYMS)]                # trades from spring 2020 only
    rep = B.judge(short)[0]["actual"]
    assert rep["years_positive"] == 5 and "years" in rep["failed"] and rep["bars"]["best_year"]
    days = DL.weekdays(B.FIRST_MS, B.END_MS)
    s = np.where(B.year_of_day(days) == 2019, 1.0, -0.001)                                # one good year carries the stream
    r = B.stream_bars(s, days, s, 500, 5.0, 0.0)
    assert r["net_r"] > 0 and not r["bars"]["best_year"] and r["years_positive"] == 1


def test_without_the_best_member_reapplies_the_rules(bars):
    """Member 0 (long US500, a strong edge) blocks member 1's short DE40-style trades on the same bloc. Without member 0, member
    1's losing shorts are taken, so 'without the best member' is worse than the basket minus member 0's own stream."""
    a = make_log(bars, "US500", 1, per_year=40, hold_h=150.0, edge=0.8, long_share=1.0)
    b = make_log(bars, "US500", 2, per_year=40, hold_h=30.0, edge=-0.4, long_share=0.0)
    c = make_log(bars, "EURGBP", 3, per_year=60, edge=0.1)
    members = [B.prepare(x, 1.0, bars=bars, costs=COSTS) for x in (a, b, c)]
    rep, prv = B.judge(members)
    assert prv["best"] == [0] and rep["skipped"] > 20 and not prv["taken"][1].all()
    t2, _ = B.combine(members, active=[False, True, True])
    assert t2[1].all() and not t2[0].any()
    without = B.member_stream(members[1], t2[1]).sum() + B.member_stream(members[2], t2[2]).sum()
    naive = prv["actual"].sum() - B.member_stream(members[0], prv["taken"][0]).sum()
    assert without < naive and rep["actual"]["bars"]["best_member"] == (without > 0)
    rep2, prv2 = B.judge(members, drop_best=2)                                            # A23 item 5: the best 2 of a larger basket
    assert len(prv2["best"]) == 2 and rep2["without_best"] == 2
    assert B.drop_best_default(12) == 1 and B.drop_best_default(13) == 2 and B.drop_best_default(20) == 2
    with pytest.raises(ValueError):
        B.judge(members, drop_best=3)


def test_the_drift_adjusted_stream_takes_out_a_one_sided_members_drift(bars):
    one = make_log(bars, "US500", 7, per_year=40, hold_h=100.0, long_share=0.9)           # US500 drifts up in these bars
    two = make_log(bars, "EURGBP", 8, per_year=40, hold_h=100.0, long_share=0.9)          # FX: never drift-adjusted in research
    members = [B.prepare(x, 1.0, bars=bars, costs=COSTS) for x in (one, two)]
    rep, prv = B.judge(members)
    assert prv["flags"] == [{"US500": True}, {}] and rep["one_sided_any"]
    td, k = members[0]["td"], prv["taken"][0]
    want = DL.series(td, "drift", keep=k).sum()
    assert want > 0 and rep["actual"]["net_r"] - rep["drift_adjusted"]["net_r"] == pytest.approx(want, abs=1e-8)
    both = make_log(bars, "US500", 7, per_year=40, hold_h=100.0, long_share=0.5)
    rep, prv = B.judge([B.prepare(both, 1.0, bars=bars, costs=COSTS), members[1]])
    assert prv["flags"][0] == {"US500": False} and rep["actual"]["net_r"] == rep["drift_adjusted"]["net_r"]


def test_centred_mid_streams_flip_with_the_sign_and_a_planted_r_lands_on_the_exit_day(good):
    logs, members = good
    rng = np.random.default_rng(3)
    sg = [rng.choice([-1, 1], m["n"]) for m in members]
    rep, prv = B.judge(members, col="mid", signs=sg)
    want = sum(float((lg["r_mid"] * s)[k].sum()) * m["weight"] for lg, m, s, k in zip(logs, members, sg, prv["taken"]))
    assert prv["actual"].sum() == pytest.approx(want, abs=1e-8)
    x = [np.full(m["n"], 0.25) for m in members]
    rep2, prv2 = B.judge(members, col="mid", signs=sg, extra=x)
    add = prv2["actual"] - prv["actual"]
    days_out = np.concatenate([m["d_out"][k] for m, k in zip(members, prv["taken"])])
    assert add.sum() == pytest.approx(sum(0.25 * m["weight"] * k.sum() for m, k in zip(members, prv["taken"])))
    assert set(np.flatnonzero(np.abs(add) > 1e-12)) <= set(days_out) and rep2["actual"]["sharpe"] > rep["actual"]["sharpe"]


# ------------------------------------------------------------------ luck bar, fit risk
def test_the_luck_bar_is_item_11s():
    assert [round(B.luck_bar(k)["bar"], 2) for k in (1, 2, 5, 10)] == [0.54, 0.65, 0.77, 0.85]
    assert B.luck_bar(1, vr=4.0)["bar"] == pytest.approx(2 * B.luck_bar(1)["bar"]) and B.luck_bar(1, vr=0.5)["bar"] == B.luck_bar(1)["bar"]
    assert B.luck_bar(1, sigma0=0.4)["bar"] == pytest.approx(0.4 / 0.331 * B.luck_bar(1)["bar"])
    assert B.luck_bar(1, sigma0=0.2)["bar"] == B.luck_bar(1)["bar"]                         # the larger of 0.331 and the measured
    assert B.luck_bar(1, floor=0.6)["bar"] == 0.6 and B.luck_bar(1, floor=0.3)["bar"] == B.luck_bar(1)["bar"]
    with pytest.raises(ValueError):
        B.luck_bar(0)


def test_fit_risk_per_firm(good):
    rep, prv = B.judge(good[1])
    f = B.fit_risk(prv["actual"], prv["open_risk"])
    assert list(f["firms"]) == ["FTMO 2-step", "E8 Pro, 6% preset", "Instant Funding One-Phase Pro", "Aqua Flex 1-step", "Aqua funded"]
    assert f == B.fit_risk(prv["actual"], prv["open_risk"])                               # the committed seed
    assert f["dd95_1y_r"] > 0 and f["open_risk_p99_r"] > 0
    for name, cfg in B.A22["firms"].items():
        r = f["firms"][name]
        assert r["by_drawdown_pct"] == pytest.approx(cfg["max_loss_pct"] * 0.7 / f["dd95_1y_r"])
        assert r["by_open_risk_pct"] == pytest.approx(cfg["open_risk_cap_pct"] / f["open_risk_p99_r"])
        assert r["fit_risk_pct"] == min(r["by_drawdown_pct"], r["by_open_risk_pct"])
        assert r["bound"] == ("drawdown" if r["by_drawdown_pct"] <= r["by_open_risk_pct"] else "open risk")
        assert r["return_year_pct"] == pytest.approx(r["fit_risk_pct"] * prv["actual"].mean() * 252)
    g = B.fit_risk(2 * prv["actual"], prv["open_risk"])                                   # twice the R: half the risk, same return
    assert g["dd95_1y_r"] == pytest.approx(2 * f["dd95_1y_r"])
    assert g["firms"]["FTMO 2-step"]["by_drawdown_pct"] == pytest.approx(f["firms"]["FTMO 2-step"]["by_drawdown_pct"] / 2)
    h = B.fit_risk(prv["actual"], 100 * prv["open_risk"])                                 # heavy stacking: the open-risk cap binds
    assert all(r["bound"] == "open risk" for r in h["firms"].values())
    assert h["firms"]["Aqua funded"]["fit_risk_pct"] == pytest.approx(0.75 / (100 * f["open_risk_p99_r"]))


def test_the_bootstrap_draws_one_year_paths_of_whole_blocks():
    s = np.zeros(2600)
    s[1000:1020] = -1.0                                                                   # one 20-day losing run
    dd = B.bootstrap_dd(s)
    assert dd == pytest.approx(round(dd)) and 1 <= dd <= 13 * 20                           # whole days of -1 only
    assert B.bootstrap_dd(np.full(2600, 0.1)) == 0.0
    with pytest.raises(ValueError):
        B.bootstrap_dd(np.zeros(10))
