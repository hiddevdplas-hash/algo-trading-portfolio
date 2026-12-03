"""Unit tests of the menu selection and stitching (engine/menu.py; pipeline.wf_select's menu arguments; engine/basket.py's
menu-period bars; DESIGN A24 part B). Synthetic logs only.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_menu.py -q
"""
import numpy as np
import pytest

from engine import basket as B, menu as MU, pipeline as P

DAY, HOUR = 86_400_000, 3_600_000
WINS = P.wf_windows()


def log(seed, mu=0.0, n=3000, symbol="EURUSD", hold_h=30.0):
    """A variant's trades on one symbol, one position at a time."""
    rng = np.random.default_rng(seed)
    t = np.sort(rng.integers(P.month_ms("2014-11"), P.month_ms("2024-12", 1) - 10 * DAY, n)).astype(np.int64)
    x = t + (rng.uniform(0.2, 2.0, n) * hold_h * HOUR).astype(np.int64)
    keep, busy = np.zeros(n, bool), -1
    for i in range(n):                                   # one position at a time: an entry while a kept trade is open is dropped
        if t[i] >= busy:
            keep[i], busy = True, x[i]
    t, x = t[keep], x[keep]
    r = rng.normal(mu, 1.0, len(t))
    return {"entry_t": t, "exit_t": x, "side": rng.choice(np.array([-1, 1]), len(t)), "symbol": np.array([symbol] * len(t)),
            "r_net_ftmo": r, "r_mid": r + 0.02}


def old_wf_select(grid_logs, shape, exclude=None, *, default):
    """pipeline.wf_select as it stood before A24 (copied from commit b8bc614): the reference for bit-identity."""
    modes = [m for m in P.TH["walk_forward"]["score_modes"] if m in grid_logs[0]]
    idx = np.arange(int(np.prod(shape))).reshape(shape)
    nb = []
    for flat in range(idx.size):
        pos = np.unravel_index(flat, shape)
        one = [flat]
        for ax in range(len(shape)):
            for d in (-1, 1):
                q = list(pos)
                q[ax] += d
                if 0 <= q[ax] < shape[ax]:
                    one.append(int(idx[tuple(q)]))
        nb.append(one)
    choices = []
    for a, b, _ in WINS:
        score = np.zeros(len(grid_logs))
        n_tr = 0
        for p, gl in enumerate(grid_logs):
            vals = []
            for m in modes:
                lg = gl[m]
                keep = (lg["entry_t"] >= a) & (lg["entry_t"] < b)
                if exclude is not None:
                    keep &= ~exclude(lg)
                vals.append(float(lg["r_net_ftmo"][keep].sum()))
                n_tr += int(keep.sum())
            score[p] = min(vals)
        if n_tr == 0:
            choices.append(int(default))
            continue
        choices.append(int(np.argmax(np.array([score[n].mean() for n in nb]))))
    return choices


def grid(n, seed=0, modes=("M0", "M2", "M3"), **kw):
    return [{m: log(seed + 10 * p + j, **kw) for j, m in enumerate(modes)} for p in range(n)]


def test_process_1_selection_is_unchanged_behind_the_defaults():
    for shape, seed in (([3, 3], 1), ([3, 3, 2], 2), ([5], 3), ([1, 1], 4)):
        g = grid(int(np.prod(shape)), seed)
        ex = lambda lg: (lg["entry_t"] // DAY) % 7 == 0                   # noqa: E731
        assert P.wf_select(g, shape, default=0) == old_wf_select(g, shape, default=0)
        assert P.wf_select(g, shape, ex, default=1 % len(g)) == old_wf_select(g, shape, ex, default=1 % len(g))
    assert P.grid_neighbours([3, 3]) == P.grid_neighbours([3, 3], [True, True])
    empty = [{m: P.take(log(1), np.zeros(0, int)) for m in ("M0",)} for _ in range(4)]
    assert set(P.wf_select(empty, [2, 2], default=3)) == {3}


def test_an_unordered_slot_is_never_averaged():
    nb = P.grid_neighbours([2, 3, 3], [False, True, True])
    assert all(all(n // 9 == flat // 9 for n in nb[flat]) for flat in range(18))               # never across the gate
    assert sorted(nb[4]) == [1, 3, 4, 5, 7] and sorted(nb[9 + 4]) == [10, 12, 13, 14, 16] and sorted(nb[0]) == [0, 1, 3]
    assert sorted(P.grid_neighbours([2, 3, 3])[4]) == [1, 3, 4, 5, 7, 13]                      # the old rule would cross it
    # gate-on is better everywhere: every pick is a gate-on variant, and inside that plane the stop / hold average still decides
    g = grid(18, 50, modes=("M0",), mu=0.0)
    for p in range(18):
        g[p]["M0"]["r_net_ftmo"] = g[p]["M0"]["r_net_ftmo"] * 0 + (1.0 if p >= 9 else -1.0) + (0.5 if p == 13 else 0.0)
    picks = MU.select(g, (2, 3, 3), (False, True, True), default=4, modes=["M0"])
    assert all(p >= 9 for p in picks)                    # the centre's bonus lifts its plane neighbours' averages too
    # with the gate averaged as an ordered axis, a gate-off point next to nothing good could never win either, but the scores
    # of the two planes would mix: the centre's average then includes its gate-off twin
    nb_old = P.grid_neighbours([2, 3, 3])
    assert 4 in nb_old[13] and 4 not in nb[13]


def test_selection_scores_the_named_modes_and_the_given_column():
    g = grid(2, 7, modes=("M0", "M2", "M3"))                             # an on / off slot: no averaging, so the scores decide
    g[1]["M0"]["r_net_ftmo"] = g[1]["M0"]["r_net_ftmo"] + 3.0            # 'on' is far better in M0 and M2 ...
    g[1]["M2"]["r_net_ftmo"] = g[1]["M2"]["r_net_ftmo"] + 3.0
    g[1]["M3"]["r_net_ftmo"] = g[1]["M3"]["r_net_ftmo"] - 5.0            # ... and terrible in M3
    sel = lambda **kw: MU.select(g, (2,), (False,), default=0, **kw)     # noqa: E731
    assert set(sel(modes=["M0", "M2", "M3"])) == {0}                     # the worst of all three modes
    assert set(sel(modes=["M0", "M2"])) == {1}                           # a class C basket: M3 is not a named mode
    assert set(sel(modes=["M0", "M2"], col="r_mid")) == {0, 1}           # r_mid was not changed above: noise picks either
    for lg in g[0].values():
        lg["r_mid"] = lg["r_mid"] + 9.0
    assert set(sel(modes=["M0", "M2"], col="r_mid")) == {0}              # the scored column decides


def test_menu_shape_limits():
    assert MU.check_shape((2, 3, 3), (False, True, True)) == 18 and MU.check_shape((3,), (True,)) == 3
    assert MU.check_shape((2,), (False,)) == 2
    for shape, ordered in (((3, 3, 3), (False, True, True)), ((2, 4), (False, True)), ((2, 2, 2, 2), (False,) * 4),
                           ((1, 3), (True, True)), ((2, 3), (True,)),
                           ((2,), (True,)), ((2, 3), (True, True)), ((3,), (False,))):          # an ordered slot has 3 options
        with pytest.raises(ValueError):
            MU.check_shape(shape, ordered)
    with pytest.raises(ValueError):
        MU.select(grid(8, 1, modes=("M0",)), (3, 3), (True, True), default=0, modes=["M0"])


def test_stitch_takes_each_windows_pick_and_applies_the_boundary_rule():
    g = grid(3, 20, modes=("M0",), hold_h=400.0)                         # long holds: many trades cross a window end
    same = [1] * len(WINS)
    lg, st = MU.stitch(g, same, "M0")
    src = g[1]["M0"]
    inside = (src["entry_t"] >= WINS[0][1]) & (src["entry_t"] < WINS[-1][2])
    assert st["dropped_at_boundary"] == 0 and st["pick_changes"] == 0 and st["open_across_a_pick_change"] == 0
    assert st["trades"] == int(inside.sum()) and (np.sort(lg["entry_t"]) == src["entry_t"][inside]).all()   # one pick: its own log
    alt = [k % 3 for k in range(len(WINS))]
    lg, st = MU.stitch(g, alt, "M0")
    assert st["pick_changes"] == len(WINS) - 1 and st["dropped_at_boundary"] > 0 and st["open_across_a_pick_change"] > 0
    o = np.argsort(lg["entry_t"])
    assert (lg["entry_t"][o][1:] >= lg["exit_t"][o][:-1]).all()           # never two positions of the member on the symbol
    naive = sum(int(((g[alt[k]]["M0"]["entry_t"] >= b) & (g[alt[k]]["M0"]["entry_t"] < e)).sum()) for k, (_, b, e) in enumerate(WINS))
    assert st["trades"] + st["dropped_at_boundary"] == naive
    for k, (_, b, e) in enumerate(WINS):                                 # every kept trade comes from its window's pick
        m = (lg["entry_t"] >= b) & (lg["entry_t"] < e)
        assert np.isin(lg["entry_t"][m], g[alt[k]]["M0"]["entry_t"]).all()
    two = [{"M0": P.concat([log(1, symbol="EURUSD", hold_h=400.0), log(2, symbol="XAUUSD", hold_h=400.0)])} for _ in range(2)]
    two[1] = {"M0": P.concat([log(3, symbol="EURUSD", hold_h=400.0), log(4, symbol="XAUUSD", hold_h=400.0)])}
    lg2, _ = MU.stitch(two, [k % 2 for k in range(len(WINS))], "M0")
    for s in ("EURUSD", "XAUUSD"):                                       # the rule is per symbol
        m = lg2["symbol"] == s
        o = np.argsort(lg2["entry_t"][m])
        assert (lg2["entry_t"][m][o][1:] >= lg2["exit_t"][m][o][:-1]).all()
    with pytest.raises(ValueError):
        MU.stitch(g, [0, 1], "M0")


def test_frozen_pick_is_the_last_training_window_and_the_hash_covers_all_members():
    g = grid(9, 30, modes=("M0", "M2"))
    last = (g[5]["M0"]["entry_t"] >= P.month_ms("2023-01")) & (g[5]["M0"]["entry_t"] < P.month_ms("2025-01"))
    for m in ("M0", "M2"):
        k = (g[5][m]["entry_t"] >= P.month_ms("2023-01")) & (g[5][m]["entry_t"] < P.month_ms("2025-01"))
        g[5][m]["r_net_ftmo"] = g[5][m]["r_net_ftmo"] + 9.0 * k          # point 5 is best in 2023-2024 only
    assert last.sum() > 20 and MU.frozen_pick(g, (3, 3), (True, True), 0, ["M0", "M2"]) in (5, 2, 4, 8)   # 5 or a neighbour it lifts
    two = [{m: g[p][m] for m in ("M0", "M2")} for p in (0, 5)]           # as an on / off slot there is no averaging: exactly it
    assert MU.frozen_pick(two, (2,), (False,), 0, ["M0", "M2"]) == 1
    quiet = MU.select(two, (2,), (False,), 0, ["M0", "M2"])
    assert quiet[:20].count(1) < 20                                      # the 2023-2024 bonus is not seen by the early windows
    salt = bytes(range(32))
    h = MU.picks_hash([[1, 2, 3, 5], [0, 0, 4, 4]], salt)
    assert len(h) == 64 and h == MU.picks_hash([[1, 2, 3, 5], [0, 0, 4, 4]], salt)
    assert h != MU.picks_hash([[0, 0, 4, 4], [1, 2, 3, 5]], salt) and h != MU.picks_hash([[1, 2, 3, 5], [0, 0, 4, 5]], salt)
    assert h != MU.picks_hash([[1, 2, 3, 5], [0, 0, 4, 4]], bytes(range(1, 33))) and h != MU.picks_hash([[1, 2, 3, 5, 0, 0, 4, 4]], salt)
    with pytest.raises(ValueError):
        MU.picks_hash([[1]], b"short")


def test_menu_period_bars():
    assert round(B.luck_bar(1, menu=True)["bar"], 2) == 0.61 and round(B.luck_bar(2, menu=True)["bar"], 2) == 0.72
    assert B.luck_bar(1, sigma0=0.35, menu=True)["sigma"] == 0.369 and B.luck_bar(1, sigma0=0.40, menu=True)["sigma"] == 0.40
    assert B.luck_bar(1)["sigma"] == 0.331                                # a basket without a menu is untouched
    from engine import daily as DL
    days = DL.weekdays(B.MENU_FIRST_MS, B.END_MS)
    yr = B.year_of_day(days)
    assert yr.min() == 2016 and B.MENU_FIRST_MS == P.month_ms("2016-11")
    s = np.where(np.isin(yr, (2017, 2018, 2019, 2020, 2021)), 0.01, -0.001)   # positive in 5 of the 8 years 2017-2024
    r = B.stream_bars(s, days, s, 500, 5.0, 0.0, menu=True)
    assert r["years_positive"] == 5 and r["bars"]["years"]
    s4 = np.where(np.isin(yr, (2016, 2017, 2018, 2019, 2020)), 0.01, -0.001)   # 2016 does not count: 4 of 8
    r4 = B.stream_bars(s4, days, s4, 500, 5.0, 0.0, menu=True)
    assert r4["years_positive"] == 4 and not r4["bars"]["years"]
    assert not B.stream_bars(s, days, s, 500, 5.0, 0.0)["bars"]["years"]       # the A22 rule needs 6 of 2015-2024
