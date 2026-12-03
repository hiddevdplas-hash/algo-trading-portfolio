"""Unit tests of process 2's ledger and row rules (engine/portfolio.py; DESIGN A22 items 7, 10, 15c). Temporary folders only:
nothing here touches ledger-portfolio/ or ledger/.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_portfolio.py -q
"""
import json
import os

import pytest

from engine import pipeline as P, portfolio as PF, runner as R


def row(stage="basket", **kw):
    r = {"lane": "basket", "stage": stage, "basket_id": "BASKET-00", "card": "baskets/BASKET-00.md"}
    r.update(kw)
    return lambda test_id, count: dict(r, test_id=test_id, count_at_run=count)


def test_rows_get_their_own_ids_and_files(tmp_path):
    d = str(tmp_path / "ledger-portfolio")
    a = PF.append(row(), d)
    b = PF.append(row("g2-noise"), d)
    assert a["test_id"].startswith("P") and a["test_id"].endswith("-00001") and b["test_id"].endswith("-00002")
    assert a["count_at_run"] == {"rows": 1} and [r["test_id"] for r in PF.read(d)] == [a["test_id"], b["test_id"]]
    assert all(os.path.basename(f)[:4].isdigit() and f.endswith(".jsonl") for f in PF.files(d))


def test_only_basket_rows_with_a_known_stage_are_written(tmp_path):
    d = str(tmp_path / "ledger-portfolio")
    for bad in (row(lane="lit"), row(lane="null"), row(lane="mining"), row("screen"), row("locked"), row(basket_id=None)):
        with pytest.raises(ValueError):
            PF.append(bad, d)
    assert PF.read(d) == [] and PF.files(d) == []                      # refused before anything is written


def test_a_mechanics_row_cannot_hold_r(tmp_path):
    d = str(tmp_path / "ledger-portfolio")
    members = [{"member": 1, "idea_id": "IDEA-4001", "runs": True, "trades": {"M0": 212, "M2": 208}, "expected_trades": 203.4,
                "symbols_without_trades": []},
               {"member": 2, "idea_id": "IDEA-4002", "runs": False, "error": "KeyError: 'x'", "trades": None, "expected_trades": 120.0}]
    ok = PF.append(row("mechanics", members=members, period=["2014-11", "2024-12"], modes=["M0", "M2"]), d)
    assert ok["stage"] == "mechanics"
    for bad in (row("mechanics", members=members, metrics={"M0": {"net_r": 1.0}}), row("mechanics", members=members, net_r=3.2),
                row("mechanics", members=[dict(members[0], net_r=1.0)]), row("mechanics", members=[dict(members[0], sharpe=0.4)]),
                row("mechanics", members=[dict(members[0], trades={"M0": 212.5})]),
                row("mechanics", members=[dict(members[0], runs="yes")]), row("mechanics", members=members, run_path="runs/x")):
        with pytest.raises(ValueError):
            PF.append(bad, d)
    assert len(PF.read(d)) == 1
    assert not any("r_" in k or k in ("net_r", "metrics", "sharpe", "run_path") for k in PF.MECHANICS_ROW_KEYS | PF.MECHANICS_MEMBER_KEYS)


def test_the_real_test_count_never_sees_portfolio_rows(tmp_path, monkeypatch):
    led = tmp_path / "ledger"
    led.mkdir()
    (led / "2026-11-25.jsonl").write_text(json.dumps({"test_id": "T1", "lane": "lit", "stage": "screen", "idea_id": "IDEA-1"}) + "\n")
    PF.append(row(), str(tmp_path / "ledger-portfolio"))
    PF.append(row("mechanics", members=[]), str(tmp_path / "ledger-portfolio"))
    rows = P.read_ledger(str(led))
    assert len(rows) == 1 and sum(P.is_real(r) for r in rows) == 1
    assert not P.is_real(PF.read(str(tmp_path / "ledger-portfolio"))[0])     # and a basket row is not a real test wherever it is read


def test_superseded_rows_and_other_stages_do_not_stand(tmp_path):
    d = str(tmp_path / "ledger-portfolio")
    a = PF.append(row(), d)
    PF.append(row("mechanics", members=[]), d)
    PF.append(row("g2-cost"), d)
    b = PF.append(row(basket_id="BASKET-01"), d)
    c = PF.append(row(supersedes=a["test_id"]), d)
    rows = PF.read(d)
    assert [r["test_id"] for r in PF.basket_rows(rows)] == [b["test_id"], c["test_id"]]
    assert [r["test_id"] for r in PF.basket_rows(rows, "BASKET-00")] == [c["test_id"]]


def test_the_main_ledger_refuses_a_basket_row(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "LEDGER", str(tmp_path / "ledger"))
    with pytest.raises(ValueError, match="ledger-portfolio"):
        R.append_ledger(row())
    assert not [f for f in os.listdir(tmp_path / "ledger") if f.endswith(".jsonl")]
