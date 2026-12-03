"""DESIGN A18 for real ideas (engine/ideas.py) and the null ledger split (engine/runner.py, 2026-11-19).

- An exit-variation route runs end to end through the real runner on a temporary ledger: base screen -> amber-V1 with X1 -> tune
  grid with the same override -> route_g1 with item 5 (g1_exit with the luck bar at k, the G2 tests stored per mode).
- Refusals: an override on the base route, a tune row without the route's override, class C X1 without hold_h, symbols that differ
  from the drift limit's coverage.
- Null-lane rows go to ledger/null/<day>-pNN.jsonl (new part from NULL_PART_BYTES), test ids stay one sequence, real-row readers
  see ledger/*.jsonl only, the null calibration's reader sees both.
"""
import json
import os
import time

import numpy as np
import pytest

from engine import ideas as I, nullcheck as NC, pipeline as P, runner as R

CARD = ("| data-mined | no |\n| seen family | no |\n| source overlap | no |\n| source overlap, why | test card |\n| grid size | 3 |\n")
AXES = [("stop_mult", [0.75, 1.0, 1.33])]
BASE = {"seed": 515151, "freq": 150.0, "stop_atr": 1.5, "target_r": 0.0, "hold_h": 24.0, "exit_mult": 1.0, "entry_variant": 0.0}
X1 = {"item": "X1", "symbols": ["XTIUSD"]}


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    runs = os.path.join(R.REPO, "runs", "_e2e", f"a18-{time.strftime('%Y%m%d%H%M%S')}-{os.getpid()}-{time.time_ns()}")
    os.makedirs(runs, exist_ok=True)
    monkeypatch.setattr(R, "LEDGER", str(tmp_path / "ledger"))
    monkeypatch.setattr(R, "QUEUE", str(tmp_path / "queue"))
    monkeypatch.setattr(R, "RUNS", runs)
    cards = os.path.join(R.REPO, "runs", "_test_cards")
    os.makedirs(cards, exist_ok=True)
    open(os.path.join(cards, "e2e-a18.md"), "w").write(CARD)
    return tmp_path


def _queue(jobs, tag):
    os.makedirs(os.path.join(R.QUEUE, "pending"), exist_ok=True)
    for k, j in enumerate(jobs):
        j = R.validate(j, require_committed=False)
        j["job_id"] = f"JA18{tag}{k:04d}"
        json.dump(j, open(os.path.join(R.QUEUE, "pending", j["job_id"] + ".json"), "w"))


def _job(stage, params, route=None, cls="B", **kw):
    j = {"idea_id": "IDEA-A18", "card": "runs/_test_cards/e2e-a18.md", "lane": "market logic", "stage": stage,
         "strategy": "strategies/null_random.py:intents", "symbols": ["XTIUSD"], "timeframe": "h4", "period": ["2014-11", "2024-12"],
         "class": cls, "params": params, **kw}
    if route:
        j["route"] = route
    return j


def test_exit_route_end_to_end(sandbox):
    with pytest.raises(ValueError):                                     # an override belongs to V1-V3, never the base route
        R.validate(_job("screen", BASE, exit_override=X1), require_committed=False)
    _queue([dict(_job("screen", dict(BASE, stop_mult=1.0)), modes=["M0"]),
            dict(_job("amber-V1", dict(BASE, stop_mult=1.0), exit_override=X1), modes=["M0"])], "S")
    assert R.run_batch(workers=4, log=lambda s: None) == 2
    rows = P.read_ledger(R.LEDGER)
    v1 = next(r for r in rows if r["stage"] == "amber-V1")
    assert v1["route"] == "V1" and v1["exit_override"]["item"] == "X1" and v1["exit_override"]["symbols"] == ["XTIUSD"]
    assert v1["exit_override"]["dropped_entries"]["M0"] > 0                # x3 hold blocks later entries
    assert I.exit_coverage("IDEA-A18", rows)[0] == ["XTIUSD"]               # oil: never under the drift limit
    z = I.screen_result(v1, rows=rows)
    assert z["route"] == "V1" and z["a18"]["item"] == "X1" and "drift_share" in z["a18"] and z["zone"] in ("green", "amber", "red")
    # tune grid of the route, with the same override; one extra row without it is refused by route_g1
    _queue([_job("tune", dict(BASE, stop_mult=v), route="V1", exit_override=X1) for v in AXES[0][1]], "T")
    assert R.run_batch(workers=4, log=lambda s: None) == 3
    rows = P.read_ledger(R.LEDGER)
    res = I.route_g1("IDEA-A18", "V1", AXES, rows=rows)
    assert res["exit_override"] == {"item": "X1", "symbols": ["XTIUSD"]} and set(res["a18_g2_tests"]) == set(R.rules.MODES)
    for m, g in res["g1"].items():
        assert g["luck"]["k"] == res["k"]["k"] and "sharpe" in g["luck"] and g["a18"]["vr"] == g["luck"]["vr"]
        assert ("luck" in g["failed"]) == (g["a18"]["sharpe_luck"] is None or g["a18"]["sharpe_luck"] < g["luck"]["bar"])
        assert set(res["a18_g2_tests"][m]) == {"side_share_65", "side_min_30"}
    assert len(res["dropped_entries"]) == 3
    with pytest.raises(ValueError):                                     # class C X1 needs the hold for its NW lag
        I.route_g1("IDEA-A18", "V1", AXES, rows=[dict(r, **{"class": "C"}) for r in rows])
    bad = [r for r in rows if r["stage"] == "tune"]
    bad = rows[:-1] + [dict(bad[-1], exit_override=None)]
    with pytest.raises(ValueError):                                     # a tune row without the route's override
        I.route_g1("IDEA-A18", "V1", AXES, rows=bad)
    wrong = [dict(r, symbols=["XTIUSD"], exit_override=dict(r["exit_override"], symbols=["XAUUSD"])) if r.get("exit_override") else r
             for r in rows]
    with pytest.raises(ValueError):                                     # symbols other than the drift limit's coverage
        I.check_exit_override(next(r for r in wrong if r["stage"] == "amber-V1"), wrong)


def test_g1_exit_luck_bar():
    rng = np.random.default_rng(4)
    n = 900
    e = np.sort(rng.integers(P.month_ms("2016-11"), P.month_ms("2024-11"), n)).astype(np.int64)
    lg = {"entry_t": e, "exit_t": e + 3_600_000 * 5, "side": rng.choice([-1, 1], n), "symbol": np.array(["EURUSD"] * n, dtype=object),
          "r_net_ftmo": rng.normal(0.0, 1.0, n), "entry_px": np.full(n, 1.1), "risk": np.full(n, 0.001)}
    g = P.g1_exit(lg, "A", "X2", None, k=76)
    assert g["luck"]["k"] == 76 and g["luck"]["sharpe"] == g["a18"]["sharpe_luck"]
    assert "luck" in g["failed"] and not g["pass"] and not g["near_miss"]   # zero edge: under the bar, a safety bar
    assert "luck" not in P.g1_exit(lg, "A", "X2", None)["failed"]          # k None: left to the caller (the null)


def test_null_rows_to_their_own_rotated_files(sandbox, monkeypatch):
    jobs = [{"idea_id": "REF-R1", "card": "runlists/REFEREES.md", "lane": "referee", "stage": "referee",
             "strategy": "strategies/referee.py:intents", "params": {"ref": "R1"}, "symbols": ["EURUSD"], "timeframe": "m15",
             "period": ["2024-01", "2024-01"], "class": "C", "modes": ["M0"], "venue": "ic"},
            {"idea_id": "N-TEST", "card": "null/PLAN.json", "lane": "null", "stage": "null-screen",
             "strategy": "strategies/null_random.py:intents", "params": {"seed": 3, "freq": 300, "stop_atr": 1.5, "target_r": 1.0,
                                                                          "hold_h": 0}, "symbols": ["EURUSD"], "timeframe": "h1",
             "period": ["2024-01", "2024-01"], "class": "A", "modes": ["M0"]}]
    monkeypatch.setattr(R, "NULL_PART_BYTES", 1)                        # every null row after the first opens a new part
    _queue([jobs[0], jobs[1], dict(jobs[1]), jobs[0]], "L")
    assert R.run_batch(workers=2, log=lambda s: None) == 4
    root = sorted(f for f in os.listdir(R.LEDGER) if f.endswith(".jsonl"))
    nul = sorted(os.listdir(os.path.join(R.LEDGER, "null")))
    assert len(root) == 1 and len(nul) == 2 and nul[0].endswith("-p01.jsonl") and nul[1].endswith("-p02.jsonl")
    real = P.read_ledger(R.LEDGER)
    assert [r["lane"] for r in real] == ["referee", "referee"]           # real-row readers: ledger/*.jsonl only
    allr = NC.ledger_by_job()
    assert len(allr) == 4 and sorted(r["lane"] for r in allr.values()) == ["null", "null", "referee", "referee"]
    ids = sorted(int(r["test_id"].split("-")[1]) for r in allr.values())
    assert ids == [1, 2, 3, 4]                                           # one test-id sequence over both
    assert R.status()["ledger_tests"] == 4
