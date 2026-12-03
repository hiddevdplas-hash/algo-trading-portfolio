"""DESIGN A20 (2026-11-20), the engine owner's item 2 of its order of implementation:
- item 2: COT +-1% with seeds 11-15; a news mode passes if >= 3 of its 5 runs pass G1 outright; worst / median Sharpe reported;
  `cot` is a safety bar (no near miss);
- item 4: a stress row is out of k only when all its conditions hold, every other row counts; the runner refuses any other stress-*
  job; the idea freezes at its first stress row (no later screen, amber or tune job); G1 is fixed (no re-judging a route with stress
  rows; G2 refuses a G1 re-judged after its stress jobs were built); the first G2 judgement governs;
- item 7: the drift switch is on in a stressed log if it was on in the route's G1 (or is on in the stressed log);
- route_g1 records every judgement (g1_id, ledger_seq).
"""
import json
import os
import time

import numpy as np
import pytest

from engine import ideas as I, pipeline as P, runner as R

H = 3_600_000
CARD = ("| data-mined | yes |\n| seen family | no |\n| source overlap | no |\n| source overlap, why | test card |\n| grid size | 3 |\n")
VALS = [0.75, 1.0, 1.33]
BASE = {"seed": 626262, "freq": 150.0, "stop_atr": 1.5, "target_r": 0.0, "hold_h": 24.0, "exit_mult": 1.0, "entry_variant": 0.0}
IDEA = "IDEA-A20"


# ------------------------------------------------------------------ item 2: COT, 3 of 5 seeds per news mode
def _log(n, seed, mean, sym="EURUSD", start="2016-11", end="2024-11"):
    rng = np.random.default_rng(seed)
    e = np.sort(rng.integers(P.month_ms(start), P.month_ms(end), n)).astype(np.int64)
    return {"entry_t": e, "exit_t": e + H, "side": rng.choice([-1, 1], n), "symbol": np.array([sym] * n, dtype=object),
            "r_net_ftmo": rng.normal(mean, 1.0, n), "r_mid": rng.normal(mean, 1.0, n), "entry_px": np.full(n, 1.1),
            "risk": np.full(n, 0.001)}


def test_cot_three_of_five_per_news_mode():
    shape, modes = (3,), ["M1", "M2"]
    gl = [{m: _log(900, 10 * p + 1, 0.4) for m in modes} for p in range(3)]
    ch = P.wf_select(gl, shape, default=1)
    g1 = {m: P.g1(P.wf_stitch(gl, ch, m), k=None) for m in modes}
    assert all(g1[m]["pass"] for m in modes)
    # seed i: M1 passes G1 in runs 0-2 (3 of 5), M2 only in runs 0-1 (2 of 5)
    cot = [[{"M1": _log(900, 100 * i + p, 0.4 if i < 3 else -0.4), "M2": _log(900, 100 * i + p + 50, 0.4 if i < 2 else -0.4)}
            for p in range(3)] for i in range(5)]
    st = {"noise": gl, "cost": gl, "cot": cot}
    res = P.g2_route(gl, st, ch, shape, 1, g1, modes, "A", ["EURUSD"])
    c1, c2 = res["M1"]["g2"]["tests"]["cot"], res["M2"]["g2"]["tests"]["cot"]
    assert c1["pass"] and c1["value"] == 3 and c1["runs"] == 5 and c1["passed"] == 3
    assert not c2["pass"] and not c2["near"] and c2["value"] == 2                  # counted per mode, not pooled
    assert res["M1"]["verdict"] == "pass" and res["M2"]["verdict"] == "fail"       # a safety bar: its only failure, still a fail
    assert "cot" in P.SAFETY and res["M2"]["g2"]["failed"] == ["cot"]
    sh = [x for x in c1["sharpe"]]
    assert c1["sharpe_worst"] == round(min(sh), 4) and c1["sharpe_median"] == round(float(np.median(sh)), 4)
    assert len(c1["pnl_kept"]) == 5 and len(c1["profit_factor"]) == 5
    # the same run without a COT stress: no cot test (null and mining G2 never have one)
    assert "cot" not in P.g2_route(gl, {"noise": gl, "cost": gl}, ch, shape, 1, g1, modes, "A", ["EURUSD"])["M1"]["g2"]["tests"]


def test_cot_seeds_fixed():
    k = P.stress_kinds("A", ["cot:legacy:099741:Noncommercial Positions-Long (All)"])
    assert [f["stress"]["cot_perturb"]["seed"] for f in k["cot"]] == [11, 12, 13, 14, 15] and k["noise"][0]["noise"]["seed"] == 7
    assert P.TH["a20"]["cot_min_pass"] == 3


# ------------------------------------------------------------------ item 4: which stress rows are out of k
TUNE = {"lane": "market logic", "idea_id": "IDEA-K", "stage": "tune", "route": "base", "strategy": "strategies/x.py:intents",
        "strategy_commit": "abc", "strategy_deps": {}, "symbols": ["XTIUSD"], "timeframe": "h4", "period": ["2014-11", "2024-12"],
        "class": "B", "filters": {}, "venue": "ftmo", "series": ["cot:legacy:067651:Noncommercial Positions-Long (All)"],
        "stress": dict(R.DEFAULT_STRESS), "noise": None}


def _rows():
    scr = dict(TUNE, test_id="T20261120-000001", stage="screen", variant={"p": 1},
               card_flags={"data_mined": True, "seen_family": False, "source_overlap": False, "grid_size": 2})
    tune = [dict(TUNE, test_id=f"T20261120-00000{2 + i}", variant={"p": v}) for i, v in enumerate((1, 2))]
    g = {"idea_id": "IDEA-K", "route": "base", "axes": [["p", [1, 2]]], "tune_test_ids": [t["test_id"] for t in tune],
         "eligible": ["M1"], "ledger_seq": 3}
    g["g1_id"] = P.g1_id(g)
    return [scr] + tune, g


def _stress(tune, n, kind, g, **kw):
    spec = P.stress_kinds("B", TUNE["series"])[kind][kw.pop("i", 0)]
    r = dict(tune, test_id=f"T20261120-{n:06d}", stage=f"stress-{kind}", g1_id=g["g1_id"], noise=None, stress=dict(R.DEFAULT_STRESS))
    if "noise" in spec:
        r["noise"] = dict(spec["noise"])
    r["stress"].update(spec.get("stress", {}))
    return dict(r, **kw)


def test_matching_stress_rows_are_out_of_k():
    base, g = _rows()
    st = [_stress(t, 10 + 10 * i + j, kind, g, i=s) for i, t in enumerate(base[1:])
          for j, (kind, s) in enumerate([("noise", 0), ("cost", 0), ("swap0", 0)] + [("cot", s) for s in range(5)])]
    rows = base + st
    status = P.stress_status(rows, [g])
    assert all(v is None for v in status.values()) and len(status) == 16
    counted, out = P.k_rows(rows, [g])
    assert out == 16 and [r["test_id"] for r in counted] == [r["test_id"] for r in base]
    kc = P.count_k(rows, "IDEA-K", rho_fn=lambda g, n: None, g1_rows=[g])                    # a data-mined card: k = real rows, stress rows left out
    assert kc["real_rows"] == 3 and kc["stress_rows_out_of_k"] == 16
    assert P.count_k(rows, "IDEA-K", rho_fn=lambda g, n: None, g1_rows=[])["real_rows"] == 19   # without its recorded G1 every stress row counts


@pytest.mark.parametrize("change", ["symbols", "seed", "spec", "stage", "dup", "before_g1", "no_g1_id", "cot_seed", "other_route",
                                    "variant"])
def test_non_matching_stress_row_counts_in_k(change):
    base, g = _rows()
    t = base[1]
    good = _stress(t, 10, "noise", g)
    bad = {"symbols": lambda: _stress(t, 11, "noise", g, symbols=["XBRUSD"]),
           "seed": lambda: _stress(t, 11, "noise", g, noise=dict(P.NOISE, seed=8)),
           "spec": lambda: _stress(t, 11, "cost", g, stress=dict(R.DEFAULT_STRESS, spread_mult=2.0, swap_mult=1.5)),
           "stage": lambda: _stress(t, 11, "noise", g, stage="stress-x"),
           "dup": lambda: _stress(t, 11, "noise", g),
           "before_g1": lambda: _stress(t, 3, "swap0", g, test_id="T20261119-000003"),   # test number 3 <= the G1's ledger_seq
           "no_g1_id": lambda: _stress(t, 11, "swap0", g, g1_id=None),
           "cot_seed": lambda: _stress(t, 11, "cot", g, stress=dict(R.DEFAULT_STRESS, cot_perturb={"seed": 16, "pct": 1.0})),
           "other_route": lambda: _stress(t, 11, "swap0", g, route="V1"),
           "variant": lambda: _stress(t, 11, "swap0", g, variant={"p": 3})}[change]()
    rows = base + [good, bad]
    st = P.stress_status(rows, [g])
    assert st[good["test_id"]] is None and st[bad["test_id"]] is not None
    assert P.k_rows(rows, [g])[1] == 1


def test_stress_row_without_eligible_g1_counts():
    base, g = _rows()
    g0 = dict(g, eligible=[])
    g0["g1_id"] = P.g1_id(g0)
    r = _stress(base[1], 10, "noise", g0)
    assert P.stress_status(base + [r], [g0])[r["test_id"]] == f"G1 {g0['g1_id']} is eligible at no firm mode"
    assert P.k_rows(base + [r], [g0])[1] == 0


# ------------------------------------------------------------------ runner refusals and the freeze (real validate, temporary ledger)
@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "LEDGER", str(tmp_path / "ledger"))
    monkeypatch.setattr(R, "QUEUE", str(tmp_path / "queue"))
    os.makedirs(os.path.join(R.LEDGER), exist_ok=True)
    os.makedirs(os.path.join(R.QUEUE, "pending"), exist_ok=True)
    cards = os.path.join(R.REPO, "runs", "_test_cards")
    os.makedirs(cards, exist_ok=True)
    open(os.path.join(cards, "a20.md"), "w").write(CARD)
    return tmp_path


def _job(stage, params, route=None, **kw):
    j = {"idea_id": IDEA, "card": "runs/_test_cards/a20.md", "lane": "market logic", "stage": stage,
         "strategy": "strategies/null_random.py:intents", "symbols": ["XTIUSD"], "timeframe": "h4", "period": ["2014-11", "2024-12"],
         "class": "B", "params": params, **kw}
    if route:
        j["route"] = route
    return j


def _write_rows(rows):
    with open(os.path.join(R.LEDGER, "2026-11-20.jsonl"), "a") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _setup_route(eligible=("M1",)):
    """A screen row and a 3-point tune grid in the temporary ledger, rows built from validated jobs; a recorded G1 judgement."""
    scr = R.validate(_job("screen", dict(BASE, stop_mult=1.0)), require_committed=False)
    tune = [R.validate(_job("tune", dict(BASE, stop_mult=v), route="base"), require_committed=False) for v in VALS]
    rows = [dict(scr, test_id="T20261120-000001", variant=scr["params"])] + \
           [dict(t, test_id=f"T20261120-00000{2 + i}", variant=t["params"]) for i, t in enumerate(tune)]
    _write_rows(rows)
    g = {"idea_id": IDEA, "route": "base", "ts": "2026-11-20 12:00:00", "axes": [["stop_mult", VALS]], "default_index": 1,
         "choices": [1], "tune_test_ids": [r["test_id"] for r in rows[1:]], "eligible": list(eligible), "ledger_seq": 4, "g1": {}}
    g = I.record(dict(g, g1_id=P.g1_id(g)))
    return rows, g


def _stress_job(g, v=1.0, kind="noise", i=0, **kw):
    spec = json.loads(json.dumps(P.stress_kinds("B")[kind][i]))
    return dict(_job(f"stress-{kind}", dict(BASE, stop_mult=v), route="base", g1_id=g["g1_id"], **spec), **kw)


def _queue(job, name):
    j = R.validate(job, require_committed=False)
    j["job_id"] = name
    json.dump(j, open(os.path.join(R.QUEUE, "pending", name + ".json"), "w"))
    return j


def test_runner_accepts_only_a20_stress_jobs(sandbox):
    rows, g = _setup_route()
    for kind in ("noise", "cost", "swap0"):                        # the three fixed kinds of a class B route without COT
        R.validate(_stress_job(g, kind=kind), require_committed=False)
    bad = [_stress_job(g, noise=dict(P.NOISE, seed=8)),                                     # seed not in the fixed list
           _stress_job(g, kind="cost", stress={"spread_mult": 2.0, "swap_mult": 1.5}),     # not the kind's spec
           dict(_stress_job(g), stage="stress-x"),                                         # not a fixed kind
           _stress_job(g, symbols=["XBRUSD"]),                                              # not its tune row
           _stress_job(g, 0.5),                                                             # not a grid point
           _stress_job(g, g1_id="G1-000000000000"),                                         # no such G1
           dict(_stress_job(g), g1_id=None)]
    for j in bad:
        with pytest.raises(ValueError):
            R.validate(j, require_committed=False)
    g2 = dict(g, ts="2026-11-20 13:00:00")                        # a later judgement of the route: stress jobs name the latest
    g2 = I.record(dict(g2, g1_id=P.g1_id(g2)))
    with pytest.raises(ValueError, match="latest"):
        R.validate(_stress_job(g), require_committed=False)
    R.validate(_stress_job(g2), require_committed=False)
    # a duplicate (route, point, kind, seed): queued, then refused
    _queue(_stress_job(g2), "JA20S1")
    with pytest.raises(ValueError, match="already has"):
        R.validate(_stress_job(g2), require_committed=False)
    R.validate(_stress_job(g2, 0.75), require_committed=False)


def test_runner_refuses_stress_job_without_eligible_g1(sandbox):
    rows, g = _setup_route(eligible=())
    with pytest.raises(ValueError, match="eligible at no firm mode"):
        R.validate(_stress_job(g), require_committed=False)


def test_stress_jobs_wait_for_queued_tune_jobs(sandbox):
    rows, g = _setup_route()
    _queue(_job("amber-V1", dict(BASE, stop_mult=1.0)), "JA20A1")
    with pytest.raises(ValueError, match="still queued"):
        R.validate(_stress_job(g), require_committed=False)


@pytest.mark.parametrize("stage", ["screen", "amber-V1", "tune"])
def test_post_stress_jobs_refused(sandbox, stage):
    rows, g = _setup_route()
    j = _job(stage, dict(BASE, stop_mult=1.0), route="base" if stage == "tune" else None)
    R.validate(j, require_committed=False)                          # accepted before any stress row
    _queue(_stress_job(g), "JA20S1")                                # a queued stress job freezes the idea already
    with pytest.raises(ValueError, match="frozen"):
        R.validate(j, require_committed=False)
    os.rename(os.path.join(R.QUEUE, "pending", "JA20S1.json"), os.path.join(str(sandbox), "JA20S1.json"))
    R.validate(j, require_committed=False)
    st = R.validate(_stress_job(g), require_committed=False)
    _write_rows([dict(st, test_id="T20261120-000005", variant=st["params"])])   # ... and so does a stress row
    with pytest.raises(ValueError, match="frozen"):
        R.validate(j, require_committed=False)


# ------------------------------------------------------------------ item 4b: G1 fixed, the first G2 governs
def test_route_g1_refuses_a_route_with_stress_rows():
    base, g = _rows()
    rows = base + [_stress(base[1], 10, "noise", g)]
    with pytest.raises(ValueError, match="never re-judged"):
        I.route_g1("IDEA-K", "base", [("p", [1, 2])], rows=rows, load=lambda r, m: None)


def test_g2_refuses_a_rejudged_g1():
    base, g = _rows()
    rows = base + [_stress(base[1], 10, "noise", g)]
    later = dict(g, ts="later")
    later["g1_id"] = P.g1_id(later)
    with pytest.raises(ValueError, match="re-judged"):
        I.route_g2("IDEA-K", "base", rows=rows, g1_rows=[g, later], load=lambda r, m: None)
    g_other = dict(g, ts="other")
    g_other["g1_id"] = P.g1_id(g_other)
    rows2 = rows + [_stress(base[2], 11, "noise", g_other)]
    with pytest.raises(ValueError, match="2 G1 judgements"):
        I.route_g2("IDEA-K", "base", rows=rows2, g1_rows=[g, g_other], load=lambda r, m: None)


def test_first_g2_governs(tmp_path):
    p = str(tmp_path / "g2.jsonl")
    I.record_g2({"idea_id": "IDEA-K", "route": "base", "ts": "t1"}, p)
    I.record_g2({"idea_id": "IDEA-K", "route": "V1", "ts": "t1"}, p)
    with pytest.raises(ValueError, match="governs"):
        I.record_g2({"idea_id": "IDEA-K", "route": "base", "ts": "t2"}, p)


# ------------------------------------------------------------------ item 7: drift switch on stressed logs
@pytest.fixture
def mu(monkeypatch):
    ts = np.array([w[1] for w in P.wf_windows()], np.int64)
    monkeypatch.setattr(P, "_MU", {"US500": (ts, np.full(len(ts), 1e-7))})      # a tiny drift: share far below 1/3


def _ulog(n=600, seed=3, mean=0.3):
    lg = _log(n, seed, mean, sym="US500")
    return dict(lg, exit_t=lg["entry_t"] + 24 * H, entry_px=np.full(n, 4000.0), risk=np.full(n, 40.0))


def test_drift_switch_forced(mu):
    lg = _ulog()
    _, share, sw = P.drift_switch(lg)
    assert share is not None and share < 1 / 3 and not sw
    adj, share2, sw2 = P.drift_switch(lg, force=True)
    assert sw2 and share2 == share and not np.array_equal(adj["r_net_ftmo"], lg["r_net_ftmo"])
    g = P.g1_exit(lg, "B", "X2", None, k=5.0)
    gf = P.g1_exit(lg, "B", "X2", None, luck=g["luck"], force_switch=True)
    assert not g["a18"]["drift_switched"] and gf["a18"]["drift_switched"] and gf["a18"]["drift_switch_forced"]
    assert "drift_switch_forced" not in g["a18"]


def test_g2_route_forces_the_switch_when_g1_had_it(mu, monkeypatch):
    seen = []
    real = P.g1_exit
    monkeypatch.setattr(P, "g1_exit", lambda *a, **kw: seen.append(kw.get("force_switch")) or real(*a, **kw))
    shape = (3,)
    gl = [{m: _ulog(600, 10 + p) for m in ("M0", "M1", "M2", "M3")} for p in range(3)]
    ch = P.wf_select(gl, shape, default=1)
    base = P.wf_stitch(gl, ch, "M1")
    for on in (False, True):
        g1 = real(base, "B", "X2", None, k=5.0)
        g1["a18"]["drift_switched"] = on
        seen.clear()
        P.g2_route(gl, {"noise": gl, "cost": gl, "swap0": gl}, ch, shape, 1, {"M1": g1}, ["M1"], "B", ["US500"],
                   exit_route={"item": "X2", "symbols": ["US500"], "hold_h": None})
        assert seen == [on]                                         # the swap0 re-check


# ------------------------------------------------------------------ item 4, order of work: stress jobs wait for every green route's G1
def test_stress_jobs_wait_for_green_routes_without_g1():
    base, g = _rows()
    base = [dict(r, card="runs/_test_cards/a20.md", grid_id="G", grid_size=2) for r in base]
    v1 = dict(base[0], test_id="T20261120-000004", stage="amber-V1", route="V1")
    rows = base + [v1]
    zone = lambda z: (lambda r: z if r["stage"] == "amber-V1" else "green")
    with pytest.raises(ValueError, match=r"\['V1'\]"):                 # a green V1 without a G1: the freeze would lock it out
        I.stress_jobs("IDEA-K", "base", rows=rows, g1_rows=[g], zone_fn=zone("green"))
    assert len(I.stress_jobs("IDEA-K", "base", rows=rows, g1_rows=[g], zone_fn=zone("amber"))) == 16   # 2 points x (3 kinds + 5 COT)
    gv1 = dict(g, route="V1", eligible=[])
    gv1["g1_id"] = P.g1_id(gv1)
    assert len(I.stress_jobs("IDEA-K", "base", rows=rows, g1_rows=[g, gv1], zone_fn=zone("green"))) == 16   # any recorded G1 will do
    assert I.green_routes_without_g1("IDEA-K", rows, [g], zone("green")) == ["V1"]
