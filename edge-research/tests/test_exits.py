"""DESIGN A18 items 3 and 6: the exit override X1 (hold x 3) and X2 (1 R trailing stop behind the best bar close).

Kernel level: X2 tightens only at bar closes after the fill, from the best close, never looser than the initial stop; targets, time
exits and exit flags behave as without it; off (None) is bit-identical. Override level (engine/exits.py): X1 triples finite holds
only, leaves stops / targets / flags alone, and is applied identically at every grid point; uncovered symbols keep their exit.
Runner level: the row names the override, its symbols and the dropped / gained entries; rows without it are unchanged.
"""
import json
import os

import numpy as np
import pytest

from engine import exits as EX, kernel as K, runner as R

MIN = 60_000
CLOSES = K.bar_closes(np.arange(10) * MIN, MIN)          # 1-minute bars: closes at 1, 2, ... 10 minutes


def ticks(rows):
    a = np.array(rows, dtype=float)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2]


def one(i=0, side=1, n=10, **kw):
    out = {"side": np.zeros(n, int)}
    out["side"][i] = side
    for k, v in kw.items():
        if k.startswith("exit"):
            a = np.zeros(n, bool)
            for b in v:
                a[b] = True
        else:
            a = np.full(n, np.nan)
            a[i] = v
        out[k] = a
    return out


def closes(**at):
    c = np.full(10, np.nan)
    for b, x in at.items():
        c[int(b[1:])] = x
    return c


# ------------------------------------------------------------------ kernel: X2
def test_x2_off_is_bit_identical():
    rng = np.random.default_rng(3)
    n_t = 4000
    t = np.sort(rng.integers(0, 10 * MIN, n_t)).astype(np.int64)
    mid = 1.0 + np.cumsum(rng.normal(0, 1e-4, n_t))
    bid, ask = mid - 5e-5, mid + 5e-5
    n = 10
    side = rng.choice([-1, 0, 1], n)
    I = {"side": side, "sl_dist": np.full(n, 0.0008), "tp_dist": np.full(n, 0.0015), "hold_ms": np.full(n, 3.0 * MIN),
         "trail_long": np.where(rng.random(n) < .3, 0.9995, np.nan), "trail_short": np.where(rng.random(n) < .3, 1.0005, np.nan)}
    a, ca = K.run(t, bid, ask, CLOSES, **I, min_step=1e-6)
    b, cb = K.run(t, bid, ask, CLOSES, **I, min_step=1e-6, trail_close=None)
    c, cc = K.run(t, bid, ask, CLOSES, **I, min_step=1e-6, trail_close=np.full(n, np.nan))   # on, but no close ever given
    for x in (b, c):
        assert all(np.array_equal(a[k], x[k]) for k in a)
    assert ca == cb == cc


def test_x2_trails_one_r_behind_best_close_at_bar_closes_only():
    # long filled at 1.0001 (ask at bar 0's close), 1 R = 0.0010, initial stop 0.9991
    t, b, a = ticks([(60_000, 1.0000, 1.0001),
                     (90_000, 1.0050, 1.0051),      # intrabar high: no effect (bar closes only)
                     (120_000, 1.0020, 1.0021),     # bar 1 closes at 1.0020 -> stop 1.0010
                     (150_000, 1.0011, 1.0012),     # above the stop
                     (180_000, 1.0015, 1.0016),     # bar 2 closes at 1.0015: lower close, stop stays 1.0010 (never looser)
                     (200_000, 1.0009, 1.0010)])    # stop hit (bid <= 1.0010) -> trailed stop
    tc = closes(c1=1.0020, c2=1.0015)
    tr, _ = K.run(t, b, a, CLOSES, **one(sl_dist=0.0010), trail_close=tc)
    assert tr["exit_reason"][0] == 7 and tr["exit_t"][0] == 200_000 and tr["sl_exit"][0] == pytest.approx(1.0010)
    assert tr["sl0"][0] == pytest.approx(0.9991) and tr["exit_px"][0] == 1.0009
    tr0, _ = K.run(t, b, a, CLOSES, **one(sl_dist=0.0010))        # without X2 the trade runs to the end of data
    assert tr0["exit_reason"][0] == 6


def test_x2_first_tightened_after_the_fill_never_on_the_fill_bar():
    t, b, a = ticks([(60_000, 1.0000, 1.0001), (100_000, 1.0003, 1.0004), (120_000, 1.0004, 1.0005), (130_000, 1.0003, 1.0004)])
    tc = closes(c0=1.0100, c1=1.0004)      # bar 0's close is the fill tick: never seen; bar 1 close 1.0004 -> stop 0.9994
    tr, _ = K.run(t, b, a, CLOSES, **one(sl_dist=0.0010), trail_close=tc)
    assert tr["exit_reason"][0] == 6 and tr["sl_exit"][0] == pytest.approx(1.0004 - 0.0010)


def test_x2_never_looser_than_the_initial_stop():
    t, b, a = ticks([(60_000, 1.0000, 1.0001), (120_000, 0.9995, 0.9996), (130_000, 0.9993, 0.9994)])
    tc = closes(c1=0.9995)                 # best close below entry: 0.9985 would loosen the 0.9991 stop -> ignored
    tr, _ = K.run(t, b, a, CLOSES, **one(sl_dist=0.0010), trail_close=tc)
    assert tr["exit_reason"][0] == 6 and tr["sl_exit"][0] == pytest.approx(0.9991)


def test_x2_short_mirrors():
    t, b, a = ticks([(60_000, 1.0000, 1.0001), (120_000, 0.9980, 0.9981), (130_000, 0.9989, 0.9990), (140_000, 0.9990, 0.9991)])
    tc = closes(c1=0.9980)                 # short filled at bid 1.0000; lowest close 0.9980 -> stop 0.9990 (on the ask)
    tr, _ = K.run(t, b, a, CLOSES, **one(side=-1, sl_dist=0.0010), trail_close=tc)
    assert tr["exit_reason"][0] == 7 and tr["exit_t"][0] == 130_000 and tr["sl_exit"][0] == pytest.approx(0.9990)


def test_x2_keeps_target_time_exit_and_flags():
    # target: same exit with and without X2 when the trail is not hit first
    t, b, a = ticks([(60_000, 1.0000, 1.0001), (120_000, 1.0006, 1.0007), (150_000, 1.0021, 1.0022), (200_000, 1.0030, 1.0031)])
    tc = closes(c1=1.0006, c2=1.0021)
    for kw in ({"tp_dist": 0.0020}, {"hold_ms": 80_000.0}, {"exit_long": [1]}):
        ref, _ = K.run(t, b, a, CLOSES, **one(sl_dist=0.0010, **kw))
        x2, _ = K.run(t, b, a, CLOSES, **one(sl_dist=0.0010, **kw), trail_close=tc)
        assert x2["exit_reason"][0] == ref["exit_reason"][0] and x2["exit_t"][0] == ref["exit_t"][0], kw
        assert x2["tp"][0] == ref["tp"][0] or (np.isnan(x2["tp"][0]) and np.isnan(ref["tp"][0]))


def test_x2_and_module_trail_take_the_tighter():
    t, b, a = ticks([(60_000, 1.0000, 1.0001), (120_000, 1.0020, 1.0021), (130_000, 1.0013, 1.0014)])
    I = one(sl_dist=0.0010)
    I["trail_long"] = np.full(10, np.nan)
    I["trail_long"][1] = 1.0014            # module trail at bar 1 tighter than X2's 1.0010
    tr, _ = K.run(t, b, a, CLOSES, **I, trail_close=closes(c1=1.0020))
    assert tr["exit_reason"][0] == 7 and tr["exit_t"][0] == 130_000 and tr["sl_exit"][0] == pytest.approx(1.0014)


# ------------------------------------------------------------------ override layer
def test_check_refuses():
    for ov in ({"item": "X3", "symbols": ["EURUSD"]}, {"item": "X1", "symbols": []}, {"item": "X1", "symbols": ["GBPUSD"]},
               {"item": "X1", "symbols": ["EURUSD", "EURUSD"]}, {"item": "X1", "symbols": ["EURUSD"], "mult": 4}, "X1"):
        with pytest.raises(ValueError):
            EX.check(ov, ["EURUSD", "US500"])
    assert EX.check({"item": "X2", "symbols": ["US500", "EURUSD"]}, ["EURUSD", "US500"]) == {"item": "X2", "symbols": ["EURUSD", "US500"]}
    assert EX.check(None, ["EURUSD"]) is None


def _bars(n=3000, seed=1):
    rng = np.random.default_rng(seed)
    c = 1.1 + np.cumsum(rng.normal(0, 5e-4, n))
    o = np.r_[c[0], c[:-1]]
    return {"open_ms": np.arange(n, dtype=np.int64) * 3_600_000, "o": o, "h": np.maximum(o, c) + 3e-4, "l": np.minimum(o, c) - 3e-4,
            "c": c}


def test_x1_and_x2_at_every_grid_point():
    from engine import nullcheck as NC
    from strategies import null_random as NR
    b = _bars()
    ctx = {"symbol": "EURUSD", "first_ms": 0, "end_ms": int(b["open_ms"][-1]) + 3_600_000}
    for base in ({"seed": 5, "freq": 400, "stop_atr": 1.5, "target_r": 0, "hold_h": 24},
                 {"seed": 6, "freq": 400, "stop_atr": 1.0, "target_r": 2.0, "hold_h": 0}):
        for pt in NC.grid_points([3, 3]):
            I = NR.intents(b, dict(base, **pt), ctx)
            x1, k1 = EX.apply(I, {"item": "X1", "symbols": ["EURUSD"]}, "EURUSD", b)
            assert k1 == {}
            h = I["hold_ms"]
            fin = np.isfinite(h) & (h > 0)
            assert np.array_equal(x1["hold_ms"][fin], h[fin] * 3) and np.isnan(x1["hold_ms"][~fin]).all()
            for key in ("side", "sl_dist", "tp_dist"):                       # stop, target, entries untouched
                assert np.array_equal(np.asarray(x1[key]), np.asarray(I[key]), equal_nan=True)
            assert np.array_equal(I["hold_ms"], h, equal_nan=True)          # the module's intents are not changed in place
            x2, k2 = EX.apply(I, {"item": "X2", "symbols": ["EURUSD"]}, "EURUSD", b)
            assert x2 is I and np.array_equal(k2["trail_close"], b["c"])
            same, kk = EX.apply(I, {"item": "X1", "symbols": ["US500"]}, "EURUSD", b)   # uncovered symbol: original exit
            assert same is I and kk == {}


def test_entry_change():
    assert EX.entry_change([1, 5, 9, 12], [1, 9, 14]) == (2, 1)


def test_null_random_side_bias():
    from strategies import null_random as NR
    b = _bars(20000, 2)
    ctx = {"symbol": "US500", "first_ms": 0, "end_ms": int(b["open_ms"][-1]) + 3_600_000}
    p = {"seed": 9, "freq": 2000, "stop_atr": 1.0, "target_r": 1.0, "hold_h": 0}
    base = NR.intents(b, p, ctx)
    half = NR.intents(b, dict(p, long_share=0.5), ctx)
    assert all(np.array_equal(base[k], half[k], equal_nan=True) for k in base)       # 0.5 = the original draw, bit-identical
    s65 = NR.intents(b, dict(p, long_share=0.65), ctx)["side"]
    assert np.array_equal(s65 != 0, base["side"] != 0)                               # same entry moments, only the side differs
    assert abs((s65 > 0).sum() / (s65 != 0).sum() - 0.65) < 0.05
    s100 = NR.intents(b, dict(p, long_share=1.0), ctx)["side"]
    assert (s100[s100 != 0] == 1).all()
    with pytest.raises(ValueError):
        NR.intents(b, dict(p, long_share=1.2), ctx)


# ------------------------------------------------------------------ runner
@pytest.fixture
def tmp_dirs(tmp_path, monkeypatch):
    for k in ("QUEUE", "LEDGER", "RUNS"):
        monkeypatch.setattr(R, k, str(tmp_path / k.lower()))
    return tmp_path


def _job(**kw):
    j = {"idea_id": "N-X", "card": "null/PLAN.json", "lane": "null", "stage": "null-screen", "strategy": "strategies/null_random.py:intents",
         "params": {"seed": 11, "freq": 300, "stop_atr": 1.5, "target_r": 0, "hold_h": 8}, "symbols": ["EURUSD"], "timeframe": "h1",
         "period": ["2024-01", "2024-03"], "class": "B", "modes": ["M0"]}
    j.update(kw)
    return j


def test_runner_override_rows(tmp_dirs):
    with pytest.raises(ValueError):
        R.validate(_job(lane="mining", exit_override={"item": "X1", "symbols": ["EURUSD"]}), require_committed=False)
    paths = []
    for k, ov in enumerate((None, {"item": "X1", "symbols": ["EURUSD"]}, {"item": "X2", "symbols": ["EURUSD"]})):
        p = tmp_dirs / f"j{k}.json"
        p.write_text(json.dumps(_job(job_id=f"J{k}", **({"exit_override": ov} if ov else {}))))
        paths.append(str(p))
    R.submit(paths, require_committed=False)
    assert R.run_batch(workers=3, log=lambda s: None) == 3
    rows = sorted((json.loads(l) for f in R.ledger_files() for l in open(f)), key=lambda r: r["job_id"])   # null rows: ledger/null/
    base, x1, x2 = rows
    assert "exit_override" not in base and "exit_override_dropped" not in base["metrics"]["M0"]["dropped"]
    assert x1["exit_override"]["item"] == "X1" and x1["exit_override"]["symbols"] == ["EURUSD"]
    n0, n1, n2 = (r["metrics"]["M0"]["trades"] for r in rows)
    assert n0 - n1 == x1["exit_override"]["dropped_entries"]["M0"] - x1["exit_override"]["gained_entries"]["M0"]
    assert x1["exit_override"]["dropped_entries"]["M0"] > 0 and n1 < n0          # 3x hold blocks later random entries
    assert n2 - n0 == x2["exit_override"]["gained_entries"]["M0"] - x2["exit_override"]["dropped_entries"]["M0"]
    lg = {k: np.load(os.path.join(R.REPO, r["run_path"], "EURUSD_M0.npz"), allow_pickle=True) for k, r in zip(("b", "x1", "x2"), rows)}
    held = {k: (v["exit_t"] - v["entry_t"])[v["exit_reason"] == 3] / 3_600_000 for k, v in lg.items()}
    assert 8 <= np.median(held["b"]) < 9 and 24 <= np.median(held["x1"]) < 25 and 8 <= np.median(held["x2"]) < 9
    assert len(held["x2"]) and (lg["x2"]["exit_reason"] == 7).sum() > 0                  # X2 trails some trades out early
