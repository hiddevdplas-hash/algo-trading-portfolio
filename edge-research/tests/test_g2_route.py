"""Real-idea G2 (DESIGN §6.7, A4, A11.4, A14 item 7, A18 item 5): engine/ideas.py stress_jobs / route_g2 and pipeline.g2_route.

- End to end on the real runner and store, on a temporary ledger, with the random-entry module standing in for a real idea (no real
  idea is judged): screen -> tune -> route_g1 -> stress jobs from the stored G1 -> runner -> route_g2 -> results file.
- Refusals: a route not eligible in its stored G1, a stress row that differs from its tune row, a missing kind, a wrong stress.
- pipeline.g2_route on synthetic logs: a regime route is cut at its date (A20 item 3), an exit route gets A18's two safety bars.
  (A20's own tests: tests/test_a20.py.)
- The COT +-1% perturbation: seeded sign per value, the same for every call, COT series only; the runner refuses it without one.
(The null's 495 stored G2 route-modes and the A18 calibration's 514 re-score identically through g2_route: LOG 2026-11-19.)
"""
import json
import os
import time

import numpy as np
import pytest

from engine import ideas as I, pipeline as P, runner as R, series as SR

CARD = ("| data-mined | no |\n| seen family | no |\n| source overlap | no |\n| source overlap, why | test card |\n| grid size | 3 |\n")
AXES = [("stop_mult", [0.75, 1.0, 1.33])]
BASE = {"seed": 626262, "freq": 150.0, "stop_atr": 1.5, "target_r": 0.0, "hold_h": 24.0, "exit_mult": 1.0, "entry_variant": 0.0}


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    runs = os.path.join(R.REPO, "runs", "_e2e", f"g2-{time.strftime('%Y%m%d%H%M%S')}-{os.getpid()}-{time.time_ns()}")
    os.makedirs(runs, exist_ok=True)
    monkeypatch.setattr(R, "LEDGER", str(tmp_path / "ledger"))
    monkeypatch.setattr(R, "QUEUE", str(tmp_path / "queue"))
    monkeypatch.setattr(R, "RUNS", runs)
    cards = os.path.join(R.REPO, "runs", "_test_cards")
    os.makedirs(cards, exist_ok=True)
    open(os.path.join(cards, "e2e-g2.md"), "w").write(CARD)
    return tmp_path


def _queue(jobs, tag):
    os.makedirs(os.path.join(R.QUEUE, "pending"), exist_ok=True)
    for k, j in enumerate(jobs):
        j = R.validate(j, require_committed=False)
        j["job_id"] = f"JG2{tag}{k:04d}"
        json.dump(j, open(os.path.join(R.QUEUE, "pending", j["job_id"] + ".json"), "w"))


def _job(stage, params, route=None):
    j = {"idea_id": "IDEA-G2", "card": "runs/_test_cards/e2e-g2.md", "lane": "market logic", "stage": stage,
         "strategy": "strategies/null_random.py:intents", "symbols": ["XTIUSD"], "timeframe": "h4", "period": ["2014-11", "2024-12"],
         "class": "B", "params": params}
    if route:
        j["route"] = route
    return j


def test_route_g2_end_to_end(sandbox):
    _queue([dict(_job("screen", dict(BASE, stop_mult=1.0)), modes=["M0"])], "S")
    _queue([_job("tune", dict(BASE, stop_mult=v), route="base") for v in AXES[0][1]], "T")
    assert R.run_batch(workers=4, log=lambda s: None) == 4
    rows = P.read_ledger(R.LEDGER)
    g1 = I.route_g1("IDEA-G2", "base", AXES, rows=rows)                # recorded by route_g1 itself (A20)
    assert I.read_g1() == [json.loads(json.dumps(g1))] and g1["g1_id"] == P.g1_id(g1) and g1["ledger_seq"] == 4
    if not g1["eligible"]:
        with pytest.raises(ValueError):                                 # G2 only for a route eligible at a firm mode
            I.stress_jobs("IDEA-G2", "base", rows=rows)
        g1 = dict(g1, eligible=["M1", "M3"])                            # mechanics only: a random module rarely passes G1
        g1 = I.record(dict(g1, g1_id=P.g1_id(g1)))                      # (recorded as the route's latest judgement)
    jobs = I.stress_jobs("IDEA-G2", "base", rows=rows)
    assert {j["g1_id"] for j in jobs} == {g1["g1_id"]}
    assert sorted({j["stage"] for j in jobs}) == ["stress-cost", "stress-noise", "stress-swap0"] and len(jobs) == 9
    cost = [j for j in jobs if j["stage"] == "stress-cost"][0]
    assert cost["stress"] == {"spread_mult": 1.5, "swap_mult": 1.5} and cost["route"] == "base"
    assert [j for j in jobs if j["stage"] == "stress-noise"][0]["noise"] == I.NOISE
    with pytest.raises(ValueError):                                     # nothing run yet
        I.route_g2("IDEA-G2", "base", rows=rows)
    _queue(jobs, "X")
    assert R.run_batch(workers=4, log=lambda s: None) == 9
    rows = P.read_ledger(R.LEDGER)
    res = I.route_g2("IDEA-G2", "base", rows=rows)
    assert set(res["verdict"]) == set(g1["eligible"]) and not res["fx2015"] and res["g1_id"] == g1["g1_id"]
    for m, g in res["g2"].items():
        assert {"noise", "cost", "swap0", "neighbours", "without_best_year", "without_top5", "long", "short"} <= set(g["tests"])
        assert "fx2015" not in g["tests"] and "without_best_symbol" not in g["tests"] and g["labels"] == ["single symbol"]
        assert res["verdict"][m] == P.verdict(g1["g1"][m], g)
    assert {k: len(v) for k, v in res["stress_test_ids"].items()} == {"noise": 3, "cost": 3, "swap0": 3}
    path = str(sandbox / "g2.jsonl")
    I.record_g2(res, path)
    assert json.loads(open(path).read())["verdict"] == res["verdict"]
    with pytest.raises(ValueError):                                     # the first G2 judgement governs (A20 item 4b)
        I.record_g2(res, path)
    kc = P.count_k(rows, "IDEA-G2", g1_rows=I.read_g1())               # the 9 stress rows are out of k (A20 item 4)
    assert kc["stress_rows_out_of_k"] == 9 and P.k_rows(rows, I.read_g1())[1] == 9
    # refusals: a stress row off its tune row, a duplicate, a wrong stress
    st = [r for r in rows if r["stage"] == "stress-cost"]
    bad = [r for r in rows if r is not st[0]] + [dict(st[0], symbols=["XBRUSD"])]
    with pytest.raises(ValueError):
        I.route_g2("IDEA-G2", "base", rows=bad)
    with pytest.raises(ValueError):
        I.route_g2("IDEA-G2", "base", rows=rows + [dict(st[0], test_id="T-dup")])
    with pytest.raises(ValueError):
        I.route_g2("IDEA-G2", "base", rows=[r for r in rows if r is not st[0]] + [dict(st[0], stress=dict(st[0]["stress"], spread_mult=2.0))])
    with pytest.raises(ValueError):
        I.route_g2("IDEA-G2", "base", rows=[r for r in rows if r["stage"] != "stress-swap0"])
    with pytest.raises(ValueError):                                     # no new stress jobs once the route has stress rows
        I.stress_jobs("IDEA-G2", "base", rows=rows)


def test_stress_kinds():
    assert set(I.stress_kinds("A")) == {"noise", "cost"} and I.stress_kinds("A")["cost"] == [{"stress": {"spread_mult": 1.5, "swap_mult": 1.0}}]
    assert set(I.stress_kinds("C")) == {"noise", "cost", "swap0"} and I.stress_kinds("C")["noise"] == [{"noise": I.NOISE}]
    k = I.stress_kinds("B", ["cot:legacy:099741:Noncommercial Positions-Long (All)", "vix:VIX:close"])
    assert k["cot"] == [{"stress": {"cot_perturb": {"seed": s, "pct": 1.0}}} for s in (11, 12, 13, 14, 15)]   # A20 item 2


def _log(n, seed, sym="EURUSD", mean=0.05, start="2016-11", end="2024-11"):
    rng = np.random.default_rng(seed)
    e = np.sort(rng.integers(P.month_ms(start), P.month_ms(end), n)).astype(np.int64)
    return {"entry_t": e, "exit_t": e + 3_600_000, "side": rng.choice([-1, 1], n), "symbol": np.array([sym] * n, dtype=object),
            "r_net_ftmo": rng.normal(mean, 1.0, n), "r_mid": rng.normal(mean, 1.0, n), "entry_px": np.full(n, 1.1),
            "risk": np.full(n, 0.001)}


def test_g2_route_synthetic():
    shape = (3,)
    modes = ["M0", "M1"]
    gl = [{m: _log(900, 10 * p + 1) for m in modes} for p in range(3)]
    st = {"noise": [{m: _log(900, 10 * p + 2) for m in modes} for p in range(3)],
          "cost": [{m: _log(900, 10 * p + 3) for m in modes} for p in range(3)]}
    ch = P.wf_select(gl, shape, default=1)
    g1 = {m: P.g1(P.wf_stitch(gl, ch, m), k=None) for m in modes}
    a = P.g2_route(gl, st, ch, shape, 1, g1, ["M1"], "A", ["EURUSD"])
    assert "cot" not in a["M1"]["g2"]["tests"]
    frm = P.month_ms("2021-01")                                          # a regime route: judged from its date
    r = P.g2_route(gl, st, ch, shape, 1, {m: P.g1(P.wf_stitch(gl, ch, m), from_ms=frm, k=None) for m in modes}, ["M1"], "A",
                   ["EURUSD"], from_ms=frm)
    base = P.take(P.wf_stitch(gl, ch, "M1"), P.wf_stitch(gl, ch, "M1")["entry_t"] >= frm)
    assert r["M1"]["g2"]["tests"]["without_top5"]["value"] == round(float(base["r_net_ftmo"].sum() - np.sort(base["r_net_ftmo"])[::-1][:5].sum()), 3)
    x = P.g2_route(gl, st, ch, shape, 1, g1, ["M1"], "A", ["EURUSD"], exit_route={"item": "X2", "symbols": ["EURUSD"], "hold_h": None})
    assert {"side_share_65", "side_min_30"} <= set(x["M1"]["g2"]["tests"])


def test_cot_perturbation():
    v = np.arange(1, 201, dtype=float) * 1000
    a = SR.cot_perturbed("cot:legacy:099741:Noncommercial Positions-Long (All)", v, 11, 1.0)
    b = SR.cot_perturbed("cot:legacy:099741:Noncommercial Positions-Long (All)", v, 11, 1.0)
    c = SR.cot_perturbed("cot:legacy:099741:Noncommercial Positions-Short (All)", v, 11, 1.0)
    assert np.array_equal(a, b) and not np.array_equal(a, c)                # seeded by (seed, name): the same in every run
    assert np.allclose(np.abs(a / v - 1), 0.01) and 0.3 < (a > v).mean() < 0.7   # every value +-1%, signs mixed
    j = {"idea_id": "REF-R1", "card": "runlists/REFEREES.md", "lane": "referee", "stage": "referee", "strategy": "strategies/referee.py:intents",
         "params": {"ref": "R1"}, "symbols": ["EURUSD"], "timeframe": "m15", "period": ["2024-01", "2024-02"], "class": "C",
         "stress": {"cot_perturb": {"seed": 11, "pct": 1.0}}}
    with pytest.raises(ValueError):                                          # no COT series read: refused
        R.validate(j, require_committed=False)
    with pytest.raises(ValueError):
        R.validate(dict(j, stress={"cot_perturb": {"seed": 11}}), require_committed=False)


def test_outside_perturbs_cot_only(monkeypatch):
    rel = np.arange(1, 11, dtype=np.int64) * 86_400_000
    vals = np.arange(1, 11, dtype=float) * 100
    monkeypatch.setattr(SR, "series", lambda n, root=None: (rel, vals, np.arange(10)))
    close = rel + 3_600_000
    names = ["cot:legacy:099741:Noncommercial Positions-Long (All)", "vix:VIX:close"]
    plain = SR.outside(names, close)
    pert = SR.outside(names, close, cot_perturb={"seed": 11, "pct": 1.0})
    assert np.array_equal(plain["vix:VIX:close"]["value"], pert["vix:VIX:close"]["value"])        # non-COT series untouched
    assert np.allclose(np.abs(pert[names[0]]["value"] / plain[names[0]]["value"] - 1), 0.01)
