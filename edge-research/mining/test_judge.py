"""Unit tests of the mining judging driver (mining/judge_sweep1.py; sceptic's condition 2, 2026-11-23). Synthetic rows only:
nothing here reads ledger-mining/ or runs/mining/.

  ~/.venvs/fastbt/bin/python -m pytest mining/test_judge.py -q
"""
import gzip
import hashlib
import json
import os

import numpy as np
import pytest

from engine import hash as H, mining as MN, pipeline as P
from engine.metrics import DAY
from mining import judge_sweep1 as J

SYMS = ("EURUSD", "XAUUSD")
RULES = {"R-NOTGREEN": (-0.10, 0.40),     # M0 fails the screen; M1-M3 would pass every bar: must never be eligible
         "R-FINALIST": (0.40, 0.40),      # green on M0 and strong in M1-M3
         "R-GREENWEAK": (0.40, 0.00)}     # green on M0, no edge in M1-M3: judged, not eligible


def _log(mu, seed, n=1500):
    rng = np.random.default_rng(seed)
    t = np.sort(rng.integers(P.month_ms("2014-11"), P.month_ms("2024-12", 1) - 5 * DAY, n)).astype(np.int64)
    r = rng.normal(mu, 1.0, n)
    sym = np.arange(n) % 2
    return [{"entry_t": t[sym == i], "exit_t": t[sym == i] + 3_600_000, "side": np.where(rng.random(n) < 0.5, 1, -1)[sym == i],
             "r_mid": r[sym == i] + 0.02, "r_net_ftmo": r[sym == i]} for i in range(2)]


@pytest.fixture
def box(tmp_path):
    """A stand-in main folder: bound list of 3 rules, frozen k, null record, ledger rows, compact files, hashes, manifest."""
    main = str(tmp_path / "main")
    mdir, ldir = os.path.join(main, "mining"), os.path.join(main, "ledger-mining")
    os.makedirs(mdir), os.makedirs(ldir)
    eh = H.engine_hash()
    json.dump({"n_rules": 3, "engine_hash": eh}, open(os.path.join(mdir, "BOUND.json"), "w"))
    json.dump({"k": 50_094}, open(os.path.join(mdir, "K-FROZEN.json"), "w"))
    json.dump({"n_replicates": 60, "rules": 3, "engine_hash": eh, "zstar": 3.311}, open(os.path.join(mdir, "NULL-SWEEP1.json"), "w"))
    rows, man = [], []
    for i, (rid, (mu0, mu)) in enumerate(RULES.items()):
        tid = f"M20261117-{i + 1:07d}"
        d = os.path.join(main, "runs", "mining", "2026-11-17", tid)
        os.makedirs(d)
        MN.save_compact(os.path.join(d, "compact.npz"),
                        {m: _log(mu0 if m == "M0" else mu, 100 + 10 * i + j) for j, m in enumerate(("M0", "M1", "M2", "M3"))}, list(SYMS))
        rows.append({"test_id": tid, "rule_id": rid, "lane": "mining", "stage": "screen", "engine_hash": eh,
                     "run_path": os.path.relpath(d, MN.REPO), "zone": None})
        man.append(f"{tid} {J.file_sha(os.path.join(d, 'compact.npz'))}")
    open(os.path.join(ldir, "2026-11-17.jsonl"), "w").write("".join(json.dumps(r) + "\n" for r in rows))
    MN.ledger_hashes(ldir, os.path.join(mdir, "LEDGER-HASHES.md"))
    gzip.open(os.path.join(mdir, "COMPACT-MANIFEST-SWEEP1.txt.gz"), "wt").write("\n".join(man))
    return {"main": main, "rows": rows, "sha": hashlib.sha256("\n".join(sorted(man)).encode()).hexdigest(),
            "json": os.path.join(mdir, "JUDGE-SWEEP1.json"), "g1": os.path.join(main, "runs", "mining", "g1.jsonl")}


def _run(box, **kw):
    return J.run(box["main"], MN.REPO, workers=1, manifest_sha=box["sha"], **kw)


def test_a_rule_not_green_on_m0_is_never_eligible(box, monkeypatch):
    row = box["rows"][0]
    alone = MN.judge_row(row, 50_094, 3.311, data_repo=MN.REPO)
    assert alone["eligible"], "the stand-in must be a rule that judge_row alone WOULD pass (else the test shows nothing)"
    judged, real = [], MN.judge_row
    monkeypatch.setattr(MN, "judge_row", lambda r, *a, **k: (judged.append(r["rule_id"]), real(r, *a, **k))[1])
    rec = _run(box)
    assert "R-NOTGREEN" not in judged and sorted(judged) == ["R-FINALIST", "R-GREENWEAK"]      # never even judged
    c = rec["counts"]
    assert (c["rows"], c["green_m0"], c["not_green_m0"], c["finalists"]) == (3, 2, 1, 1)
    lines = [json.loads(x) for x in open(box["g1"])]
    assert sorted(x["rule_id"] for x in lines) == ["R-FINALIST", "R-GREENWEAK"]
    assert [x["rule_id"] for x in lines if x["eligible"]] == ["R-FINALIST"]
    one = J.judge_one(row, J.file_sha(os.path.join(MN.REPO, row["run_path"], "compact.npz")), 50_094, 3.311, MN.REPO)
    assert one["screen_green"] is False and one["eligible"] == [] and one["g1"] is None


def test_the_screen_is_the_nulls_gate():
    r = np.random.default_rng(1).normal(0.0, 1.0, 400)
    for x in (r, r + 0.3, r[:100] + 1.0):
        assert J.screen_green({"M0": {"r_net_ftmo": x}}) == bool(P.is_green(x))


def test_a_not_green_rule_is_no_null_statistic_either(box):
    logs = MN.load_compact(os.path.join(MN.REPO, box["rows"][0]["run_path"], "compact.npz"))
    assert not J.screen_green(logs) and MN.null_statistic(logs) is None
    logs = MN.load_compact(os.path.join(MN.REPO, box["rows"][1]["run_path"], "compact.npz"))
    assert J.screen_green(logs) and MN.null_statistic(logs) is not None


def test_counts_only_and_written_once(box):
    rec = _run(box)
    text = open(box["json"]).read()
    assert "R-" not in text and "M2026" not in text and "daily_sharpe" not in text      # no rule id, no test id, no metric
    assert rec["k_frozen"] == 50_094 and rec["z_used"] == rec["z_k"] > rec["zstar"]      # z = max(z_k, z*)
    assert rec["counts"]["per_mode"]["M1"]["pass_every_bar"] == rec["counts"]["finalists_per_mode"]["M1"] == 1
    with pytest.raises(ValueError, match="judged once"):
        _run(box)


def test_a_changed_compact_file_is_refused_before_it_is_read(box, monkeypatch):
    p = os.path.join(MN.REPO, box["rows"][2]["run_path"], "compact.npz")
    MN.save_compact(p, {m: _log(0.5, 900 + j) for j, m in enumerate(("M0", "M1", "M2", "M3"))}, list(SYMS))
    monkeypatch.setattr(MN, "load_compact", lambda *a, **k: (_ for _ in ()).throw(AssertionError("read before the hash check")))
    with pytest.raises(ValueError, match="manifest"):
        J.judge_one(box["rows"][2], "0" * 64, 50_094, 3.311, MN.REPO)
    monkeypatch.undo()
    with pytest.raises(ValueError, match="not the file in the manifest"):
        _run(box)
    assert not os.path.exists(box["json"]) and not os.path.exists(box["g1"])


def test_manifest_and_ledger_must_match_their_records(box):
    with pytest.raises(ValueError, match="manifest hash"):
        J.run(box["main"], MN.REPO, workers=1, manifest_sha="f" * 64)
    with open(os.path.join(box["main"], "ledger-mining", "2026-11-17.jsonl"), "a") as fh:
        fh.write(json.dumps(dict(box["rows"][0], test_id="M20261117-0000009")) + "\n")
    with pytest.raises(ValueError, match="not the recorded file"):
        _run(box)
    open(os.path.join(box["main"], "ledger-mining", "2026-11-18.jsonl"), "w").write("")
    with pytest.raises(ValueError, match="differ"):
        _run(box)


def test_only_the_bound_engine_with_a_frozen_k_judges(box):
    b = os.path.join(box["main"], "mining", "BOUND.json")
    json.dump({"n_rules": 3, "engine_hash": "000000000000"}, open(b, "w"))
    with pytest.raises(ValueError, match="not the bound engine"):
        _run(box)
    json.dump({"n_rules": 3, "engine_hash": H.engine_hash()}, open(b, "w"))
    os.rename(os.path.join(box["main"], "mining", "K-FROZEN.json"), os.path.join(box["main"], "mining", "K-FROZEN.json.away"))
    with pytest.raises(ValueError, match="not frozen"):
        _run(box)


def test_check_mode_reads_no_trade_array_and_writes_nothing(box, monkeypatch):
    monkeypatch.setattr(MN, "load_compact", lambda *a, **k: (_ for _ in ()).throw(AssertionError("check mode read a trade array")))
    rec = _run(box, check_only=True)
    assert rec["check_only"] and rec["compact_files_verified"] == 3 and "counts" not in rec
    assert not os.path.exists(box["json"]) and not os.path.exists(box["g1"])


def test_hash_record_after_new_rows_is_append_only_and_accepted(box):
    from mining import run_mining as RM
    ldir, md = os.path.join(box["main"], "ledger-mining"), os.path.join(box["main"], "mining", "LEDGER-HASHES.md")
    assert RM.record_hashes(box["main"]) == 1 and J.check_ledger_hashes(ldir, md) == 1
    g2 = dict(box["rows"][1], test_id="M20261124-0000004", stage="g2-noise")
    open(os.path.join(ldir, "2026-11-24.jsonl"), "w").write(json.dumps(g2) + "\n")      # a later G2 row: a new file
    with pytest.raises(ValueError, match="differ"):
        J.check_ledger_hashes(ldir, md)                                                  # unrecorded until the wrapper records it
    assert RM.record_hashes(box["main"]) == 2 and J.check_ledger_hashes(ldir, md) == 2
    assert len(J.screen_rows(ldir, {"n_rules": 3, "engine_hash": H.engine_hash()})) == 3   # G2 rows never count as screen rows
    rows = open(os.path.join(ldir, "2026-11-17.jsonl")).read().replace("R-FINALIST", "R-FINALISX")
    open(os.path.join(ldir, "2026-11-17.jsonl"), "w").write(rows)                        # an edited old row
    with pytest.raises(ValueError, match="no longer matches"):
        RM.record_hashes(box["main"])
