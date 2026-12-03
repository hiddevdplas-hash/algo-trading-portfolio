"""DESIGN A18 item 4-5 judging functions (engine/pipeline.py), on synthetic logs: drift limit, drift term and switch, the 65% and
30-per-side G2 tests, the class C Newey-West lag, the weekend share. Applied only to exit-variation routes."""
import math

import numpy as np
import pytest

from engine import metrics as M, pipeline as P

H = 3_600_000
DAY = 86_400_000


@pytest.fixture
def mu(monkeypatch):
    """Synthetic training-window drifts: every symbol +1e-5 log return per hour, except 2e-5 in the first window."""
    ts = np.array([w[1] for w in P.wf_windows()], np.int64)
    m = np.full(len(ts), 1e-5)
    m[0] = 2e-5
    monkeypatch.setattr(P, "_MU", {s: (ts, m) for s in ("US500", "XAUUSD", "EURUSD", "DE40")})
    return ts


def log_of(n, seed=0, sym="US500", long_share=0.5, hold_h=24.0, r_mean=0.0, start="2016-11", end="2024-11"):
    rng = np.random.default_rng(seed)
    a, b = P.month_ms(start), P.month_ms(end)
    e = np.sort(rng.integers(a, b, n)).astype(np.int64)
    side = np.where(rng.random(n) < long_share, 1, -1)
    return {"entry_t": e, "exit_t": e + int(hold_h * H), "side": side, "symbol": np.array([sym] * n, dtype=object),
            "r_net_ftmo": rng.normal(r_mean, 1.0, n), "r_mid": rng.normal(r_mean, 1.0, n), "entry_px": np.full(n, 4000.0),
            "risk": np.full(n, 40.0)}


def test_drift_limit_index_and_metal_only():
    lg = P.concat([log_of(100, 1, "US500", 0.8), log_of(100, 2, "XAUUSD", 0.55), log_of(100, 3, "EURUSD", 0.95)])
    cov, ls = P.drift_limit(lg, ["EURUSD", "US500", "XAUUSD"])
    assert cov == ["EURUSD", "XAUUSD"] and ls["US500"] > 0.65              # an index over 65% keeps its exit; FX is never limited
    lg = log_of(100, 4, "US500", 0.1)                                     # short side counts too
    assert P.drift_limit(lg, ["US500"])[0] == []


def test_drift_terms_use_the_trades_own_training_window(mu):
    lg = log_of(3, 0)
    lg["entry_t"] = np.array([P.month_ms("2015-03"), P.month_ms("2017-01"), P.month_ms("2020-06")], np.int64)   # before first test
    lg["exit_t"] = lg["entry_t"] + 10 * H
    lg["side"] = np.array([1, -1, 1])
    d = P.drift_terms(lg)
    assert d[0] == pytest.approx(2e-5 * 10 * 4000 / 40)                    # first training window's mu
    assert d[1] == pytest.approx(-2e-5 * 10 * 4000 / 40)                   # 2017-01 lies in the first test window
    assert d[2] == pytest.approx(1e-5 * 10 * 4000 / 40)


def test_drift_switch_and_green_test(mu):
    lg = log_of(400, 5, long_share=1.0, hold_h=72, r_mean=0.12)           # drift term = 1e-5 * 72 * 100 = 0.072 R per trade
    adj, share, sw = P.drift_switch(lg)
    assert 0.072 <= P.drift_terms(lg).mean() <= 0.144                     # 0.144 in the first window (2e-5)
    assert sw and share == pytest.approx(P.drift_terms(lg).mean() / lg["r_net_ftmo"].mean(), abs=1e-4)
    assert np.allclose(adj["r_net_ftmo"], lg["r_net_ftmo"] - P.drift_terms(lg))
    lg2 = log_of(400, 5, long_share=0.5, hold_h=72, r_mean=0.12)          # balanced sides: the terms cancel, no switch
    assert not P.drift_switch(lg2)[2]
    lg3 = log_of(400, 5, long_share=1.0, hold_h=72)                       # mean net R not above 0: no share, no switch
    lg3["r_net_ftmo"] = lg3["r_net_ftmo"] - lg3["r_net_ftmo"].mean() - 0.01
    assert P.drift_switch(lg3)[1:] == (None, False)
    # green on net R, not green after the drift is taken out
    g = log_of(2000, 7, long_share=1.0, hold_h=72, r_mean=0.0)
    g["r_net_ftmo"] = np.random.default_rng(1).normal(0.08, 0.3, 2000)
    assert P.is_green(g["r_net_ftmo"])
    res = P.exit_screen_green(g)
    assert res["drift_switched"] and not res["green"] and res["t_judged"] < res["t_net"]


def test_g2_exit_tests():
    lg = P.concat([log_of(200, 1, "US500", 0.75), log_of(200, 2, "EURUSD", 0.9)])
    t = P.g2_exit_tests(lg, covered=["US500", "EURUSD"])
    assert not t["side_share_65"]["pass"] and t["side_share_65"]["value"] > 0.65
    t = P.g2_exit_tests(lg, covered=["EURUSD"])                           # US500 kept on its exit: not tested; FX never tested
    assert t["side_share_65"]["pass"] and t["side_share_65"]["value"] is None
    assert P.g2_exit_tests(lg, covered=["US500"], side_share=False).keys() == {"side_min_30"}
    one_sided = log_of(300, 3, "USDJPY" if False else "EURUSD", 1.0)
    t = P.g2_exit_tests(one_sided, covered=["EURUSD"])
    assert not t["side_min_30"]["pass"] and t["side_min_30"]["value"] == 0
    pooled = P.concat([log_of(40, 4, "EURUSD", 1.0), log_of(40, 5, "US500", 0.0)])   # 40 long + 40 short over two symbols
    assert P.g2_exit_tests(pooled, covered=["EURUSD"])["side_min_30"]["pass"]
    late = P.month_ms("2023-01")                                          # from a regime date: only the trades after it count
    assert not P.g2_exit_tests(pooled, covered=["EURUSD"], from_ms=late)["side_min_30"]["pass"]


def test_exit_tests_are_safety_bars():
    g1r = {"failed": [], "near_miss": False}
    g2r = {"tests": {"cost": {"pass": True, "near": True, "value": 1.2}}, "failed": [], "pass": True}
    out = P.g2_with_exit(g2r, {"side_min_30": {"pass": False, "near": False, "value": 12}})
    assert out["failed"] == ["side_min_30"] and not out["pass"] and P.verdict(g1r, out) == "fail"
    assert {"side_share_65", "side_min_30"} <= P.SAFETY


def test_nw_lag_param_default_identical_and_class_c_lag(mu):
    x = np.random.default_rng(3).normal(0, 1, 2000)
    assert M.nw_variance_ratio(x) == M.nw_variance_ratio(x, M.nw_lag(len(x)))
    lg = log_of(900, 9, "EURUSD", 0.5, hold_h=240)
    g = P.g1_exit(lg, "C", "X1", hold_h=240)
    a = g["a18"]
    assert a["lag_days"] == max(M.nw_lag(len(P.unseen_daily(lg))), math.ceil(3 * 240 / 24)) == 30
    assert a["vr"] == pytest.approx(max(a["vr_default"], a["vr_lag"]))
    for cls, item in (("B", "X1"), ("C", "X2")):                          # only class C X1 takes the long lag
        b = P.g1_exit(lg, cls, item, hold_h=240)["a18"]
        assert b["lag_days"] is None and b["vr"] == b["vr_default"]
    assert set(a["long_share"]) == {"EURUSD"} and 0 <= a["weekend_share"] <= 1


def test_weekend_share():
    fri = P.month_ms("2024-03") + 0 * DAY                                  # 2024-03-01 is a Friday
    lg = {"entry_t": np.array([fri + 20 * H, fri + 3 * DAY, fri - 2 * DAY], np.int64),
          "exit_t": np.array([fri + 3 * DAY + H, fri + 4 * DAY, fri - 1 * DAY], np.int64)}
    assert P.weekend_share(lg) == pytest.approx(1 / 3)                     # Fri 20:00 -> Mon 01:00 only
