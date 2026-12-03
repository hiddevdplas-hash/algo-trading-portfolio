"""Every test writes its G1 / G2 judgements to a temporary results folder: route_g1 records each judgement itself (DESIGN A20), and
no test may touch results/g1.jsonl or results/g2.jsonl."""
import pytest

from engine import ideas as I, pipeline as P


@pytest.fixture(autouse=True)
def _tmp_results(tmp_path_factory, monkeypatch):
    d = tmp_path_factory.mktemp("results")                         # its own folder: some tests list their tmp_path
    monkeypatch.setattr(P, "G1_FILE", str(d / "g1.jsonl"))
    monkeypatch.setattr(I, "G1_FILE", str(d / "g1.jsonl"))
    monkeypatch.setattr(I, "G2_FILE", str(d / "g2.jsonl"))
    return d
