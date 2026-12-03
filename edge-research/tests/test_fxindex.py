"""DESIGN A16 §1: currency-strength indices (engine/fxindex.py, runner)."""
import json
import os
import time

import numpy as np
import pytest

from engine import data, fxindex as FX, pipeline as P, runner as R

H1 = 3_600_000


def test_constituents_and_signs():
    for c in FX.CURRENCIES:
        cons = FX.constituents(c)
        assert len(cons) == 7 and all((p[:3] == c) == (sg > 0) for p, sg in cons)
    assert len(FX.PAIRS) == 28 and all(p[:3] in FX.CURRENCIES and p[3:] in FX.CURRENCIES for p in FX.PAIRS)


def test_level_is_the_mean_of_signed_log_closes_point_in_time():
    b = data.bars("EURUSD", "h1")
    t = b["close_ms"][(b["close_ms"] >= R.month_ms("2019-03")) & (b["close_ms"] < R.month_ms("2019-03") + 10 * 24 * H1)]
    end = R.month_ms("2024-12", end=True)
    out = FX.fx_index(["USD", "JPY"], "h1", t, end)
    assert set(out) == {"USD", "JPY"}
    for k in (5, 40, 100):
        for c in ("USD", "JPY"):
            vals, fresh = [], 0
            for p, sg in FX.constituents(c):
                pb = data.bars(p, "h1")
                j = np.searchsorted(pb["close_ms"], t[k], side="right") - 1
                assert pb["close_ms"][j] <= t[k] and (j + 1 == len(pb["close_ms"]) or pb["close_ms"][j + 1] > t[k])
                vals.append(sg * np.log(pb["c"][j]))
                fresh += pb["close_ms"][j] == t[k]
            lv = out[c]["level"][k]
            assert out[c]["n_fresh"][k] == fresh
            if fresh >= 5:
                assert abs(lv - np.mean(vals)) < 1e-12 and out[c]["close_ms"][k] == t[k]
            else:
                assert np.isnan(lv) and out[c]["close_ms"][k] == -1


def test_nan_rules_quarantine_history_and_freshness():
    end = R.month_ms("2024-12", end=True)
    b = data.bars("EURUSD", "h1")
    t = b["close_ms"][(b["close_ms"] >= R.month_ms("2015-04")) & (b["close_ms"] < R.month_ms("2015-10"))]
    o = FX.fx_index(["EUR"], "h1", t, end)["EUR"]
    q = (t >= R.month_ms("2015-05")) & (t < R.month_ms("2015-08"))
    assert np.isnan(o["level"][q]).all() and np.isfinite(o["level"][~q]).mean() > 0.9
    a = int(np.flatnonzero(q)[-1]) + 1
    assert (o["segment_start"][a:] == a).all() and (o["segment_start"][:a] == 0).all()    # lookbacks may not cross it
    early = FX.fx_index(["EUR"], "h1", np.array([R.month_ms("2010-01")], np.int64), end)["EUR"]
    assert np.isnan(early["level"]).all()                                               # before the history starts
    off = FX.fx_index(["EUR"], "h1", t[~q][:50] + 17 * 60_000, end)["EUR"]             # between bar closes: nothing fresh
    assert np.isnan(off["level"]).all() and (off["n_fresh"] == 0).all()


def test_card_row():
    assert FX.card_indices("| x | y |\n") is None
    assert FX.card_indices("| currency indices | none |\n") == []
    assert FX.card_indices("| currency indices | all |\n") == list(FX.CURRENCIES)
    assert FX.card_indices("| currency indices (A16) | JPY, usd |\n") == ["USD", "JPY"]
    with pytest.raises(ValueError):
        FX.card_indices("| currency indices | USD, SEK |\n")
    with pytest.raises(ValueError, match="twice"):
        FX.card_indices("| currency indices | USD |\n| currency indices | JPY |\n")


def test_fx_idea_with_indices():
    assert P.fx_idea(["US500"], [], ["JPY"]) == (True, True)
    assert P.fx_idea(["US500"], [], []) == (False, False)


CARD = ("| data-mined | no |\n| seen family | no |\n| source overlap | no |\n| source overlap, why | test |\n| grid size | 1 |\n"
        "| currency indices | EUR, USD |\n")


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    runs = os.path.join(R.REPO, "runs", "_fxi", f"{time.strftime('%Y%m%d%H%M%S')}-{os.getpid()}-{time.time_ns()}")
    os.makedirs(runs, exist_ok=True)
    monkeypatch.setattr(R, "LEDGER", str(tmp_path / "ledger"))
    monkeypatch.setattr(R, "QUEUE", str(tmp_path / "queue"))
    monkeypatch.setattr(R, "RUNS", runs)
    cards = os.path.join(R.REPO, "runs", "_test_cards")
    os.makedirs(cards, exist_ok=True)
    open(os.path.join(cards, "fxi.md"), "w").write(CARD)
    return tmp_path


def _job(**kw):
    j = {"idea_id": "IDEA-FXI", "card": "runs/_test_cards/fxi.md", "lane": "market logic", "stage": "screen",
         "strategy": "tests/fixtures/index_follow.py:intents", "symbols": ["EURUSD", "USDJPY"], "timeframe": "h1",
         "period": ["2019-01", "2019-03"], "class": "A", "params": {"declared": ["EUR", "USD"]}, "fx_index": ["USD", "EUR"],
         "modes": ["M0"]}
    j.update(kw)
    return j


def test_runner_with_indices(sandbox):
    with pytest.raises(ValueError, match="differ from the card"):
        R.validate(_job(fx_index=["USD"]), require_committed=False)
    with pytest.raises(ValueError, match="differ from the card"):
        R.validate(_job(fx_index=[]), require_committed=False)
    j = R.validate(_job(), require_committed=False)
    assert j["fx_index"] == ["USD", "EUR"]                                         # CURRENCIES order
    j["job_id"] = "JFXI1"
    os.makedirs(os.path.join(R.QUEUE, "pending"), exist_ok=True)
    json.dump(j, open(os.path.join(R.QUEUE, "pending", "JFXI1.json"), "w"))
    with pytest.raises(ValueError, match="one base screen row"):                  # a second screen job while one is queued
        R.validate(_job(), require_committed=False)
    assert R.run_batch(workers=2, log=lambda s: None) == 1
    row = P.read_ledger(R.LEDGER)[0]
    assert row["fx_index"] == ["USD", "EUR"] and row["metrics"]["M0"]["trades"] > 0
    assert row["data_hash"] == R.data_hash(sorted(set(["EURUSD", "USDJPY"] + list(FX.PAIRS))))
    with pytest.raises(ValueError, match="one base screen row"):                  # a second screen row for the idea
        R.validate(_job(), require_committed=False)
    R.validate(_job(stage="amber-V1"), require_committed=False)                     # its variations are fine
