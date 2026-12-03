"""Basket and mechanics jobs through the runner (engine/portfolio.py, engine/runner.py; DESIGN A22 items 7, 10, 15c, 15e).
Null members (`strategies/null_random.py`) on two months of research ticks; temporary queue, ledgers, runs and sealed folders; a
throwaway key. No real member, no basket card.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_portfolio_runner.py -q
"""
import json
import os
import subprocess
import types

import numpy as np
import pytest

from engine import portfolio as PF, runner as R, seal as S

CARD = "tests/fixtures/basket/MEMBER.md"
NULL = "strategies/null_random.py:intents"


def member(k, symbols, cls="B", tf="h1", per_year=40, **params):
    p = {"seed": 1000 + k, "freq": 600.0, "stop_atr": 2.0, "target_r": 0.0, "hold_h": 24.0}
    p.update(params)
    return {"idea_id": f"IDEA-49{k:02d}", "card": CARD, "strategy": NULL, "params": p, "param_steps": {"hold_h": [12.0, 48.0]},
            "symbols": symbols, "timeframe": tf,
            "class": cls, "expected_trades_per_year": per_year,
            "null_profile": {"stop_atr": p["stop_atr"], "target_r": p["target_r"], "hold_h": p["hold_h"], "long_share": 0.5}}


def basket(members, cls="B", name="BASKET-T1"):
    return {"basket_id": name, "class": cls, "named_modes": PF.NAMED_MODES[cls], "members": members}


@pytest.fixture
def box(tmp_path, monkeypatch):
    """A stand-in project: queue, ledgers, runs and sealed folders, baskets/ and a two-month period."""
    from engine import gaps as UF
    none = (np.zeros(0, np.int64), np.zeros(0, np.int64))
    monkeypatch.setattr(UF, "gaps", lambda symbol: none)               # no ten-year gap scan in a two-month test
    for k in ("QUEUE", "LEDGER", "RUNS"):
        monkeypatch.setattr(R, k, str(tmp_path / k.lower()))
    monkeypatch.setattr(PF, "LEDGER_PORTFOLIO", str(tmp_path / "ledger-portfolio"))
    monkeypatch.setattr(PF, "REPO", str(tmp_path))
    monkeypatch.setattr(PF, "SIZE", (2, 20))
    monkeypatch.setattr(PF, "period", lambda: ["2024-01", "2024-02"])
    monkeypatch.setattr(S, "SEALED", str(tmp_path / "runs" / "sealed"))
    (tmp_path / "baskets").mkdir()
    return tmp_path


def write_basket(box, b):
    p = box / "baskets" / (b["basket_id"] + ".json")
    p.write_text(json.dumps(b, indent=1))
    return "baskets/" + p.name


def queue(box, job, job_id):
    d = box / "queue" / "pending"
    d.mkdir(parents=True, exist_ok=True)
    job["job_id"] = job_id
    (d / (job_id + ".json")).write_text(json.dumps(job))


def all_files(root, skip=()):
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs
                  if not any(os.path.relpath(os.path.join(d, f), root).startswith(s) for s in skip))


THREE = [member(1, ["EURUSD", "GBPUSD"]), member(2, ["EURUSD"], per_year=90), member(3, ["GBPUSD"], cls="C", tf="h4", per_year=20)]


# ------------------------------------------------------------------ the basket file
def test_basket_file_checks(box):
    ok = basket(THREE, cls="C")
    assert PF.load_basket(str(box / write_basket(box, ok)))["named_modes"] == ["M0", "M2"]
    bad = [dict(ok, **{"class": "B", "named_modes": ["M0", "M2", "M3"]}),                       # not its highest member class
           dict(ok, named_modes=["M0", "M2", "M3"]),                                         # not item 9's modes for class C
           dict(ok, members=THREE + [THREE[0]]),                                             # a member twice
           dict(ok, members=THREE[:1]),                                                      # too few
           dict(ok, weights=[1, 1, 1]),                                                      # no weights in the file
           dict(ok, members=[dict(THREE[0], weight=1.0)] + THREE[1:]),
           dict(ok, members=[{k: v for k, v in THREE[0].items() if k != "null_profile"}] + THREE[1:]),
           dict(ok, members=[dict(THREE[0], expected_trades_per_year=0)] + THREE[1:]),
           dict(ok, members=[dict(THREE[0], param_steps={"hold_h": [12.0]})] + THREE[1:]),          # one step each way
           dict(ok, members=[dict(THREE[0], param_steps={"not_a_param": [1, 2]})] + THREE[1:]),
           dict(ok, members=[{k: v for k, v in THREE[0].items() if k != "param_steps"}] + THREE[1:]),
           dict(ok, basket_id="BASKET-T2")]                                                  # not the file's name
    for b in bad:
        (box / "baskets" / "BASKET-T1.json").write_text(json.dumps(b))
        with pytest.raises(ValueError):
            PF.load_basket(str(box / "baskets" / "BASKET-T1.json"))


def test_validate_fills_in_members_weights_period_and_named_modes(box):
    rel = write_basket(box, basket(THREE, cls="C"))
    j = R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel}, require_committed=False)
    assert j["basket_id"] == "BASKET-T1" and j["modes"] == ["M0", "M2"] and j["period"] == ["2024-01", "2024-02"]
    assert np.mean(j["weights"]) == pytest.approx(1.0) and j["weights"][2] / j["weights"][1] == pytest.approx(np.sqrt(90 / 20))
    assert [m["idea_id"] for m in j["members"]] == ["IDEA-4901", "IDEA-4902", "IDEA-4903"]
    assert all(m["lane"] == "basket" and m["card_flags"]["grid_size"] == 1 and m["modes"] == ["M0", "M2"] for m in j["members"])
    with pytest.raises(ValueError, match="committed files only"):
        R.validate({"lane": "basket", "stage": "basket", "basket_file": rel}, require_committed=False)
    with pytest.raises(ValueError, match="stage"):
        R.validate({"lane": "basket", "stage": "screen", "basket_file": rel}, require_committed=False)
    with pytest.raises(ValueError, match="not found"):
        R.validate({"lane": "basket", "stage": "mechanics", "basket_file": "ideas/BASKET-T1.json"}, require_committed=False)
    bad = basket([dict(THREE[0], symbols=["NOSUCH"])] + THREE[1:], cls="C")
    with pytest.raises(ValueError, match="member 1"):
        R.validate({"lane": "basket", "stage": "mechanics", "basket_file": write_basket(box, bad)}, require_committed=False)


# ------------------------------------------------------------------ the mechanics job
def test_mechanics_job_counts_only_and_no_file(box):
    rel = write_basket(box, basket(THREE, cls="C"))
    queue(box, R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel}, require_committed=False), "JB1")
    # the same members as ordinary null jobs: the reference for the trade counts
    for k, m in enumerate(THREE):
        queue(box, R.validate({"idea_id": f"N{k}", "card": "null/PLAN.json", "lane": "null", "stage": "null-screen", "strategy": NULL,
                               "params": m["params"], "symbols": m["symbols"], "timeframe": m["timeframe"],
                               "period": ["2024-01", "2024-02"], "class": m["class"], "modes": ["M0", "M2"]},
                              require_committed=False), f"JN{k}")
    assert R.run_batch(workers=2, log=lambda s: None) == 4
    rows = PF.read()
    assert len(rows) == 1 and rows[0]["stage"] == "mechanics" and rows[0]["test_id"].startswith("P")
    ref = {r["idea_id"]: r for f in R.ledger_files() for r in map(json.loads, open(f))}
    assert len(ref) == 3 and not any(r.get("lane") == "basket" for r in ref.values())       # no basket row in ledger/
    for k, m in enumerate(rows[0]["members"]):
        assert m["runs"] and m["trades"] == {mode: ref[f"N{k}"]["metrics"][mode]["trades"] for mode in ("M0", "M2")}
        assert m["trades"]["M0"] > 0 and m["expected_trades"] == round(THREE[k]["expected_trades_per_year"] * 60 / 365.25, 1)
    PF.check_mechanics_row(rows[0])
    text = json.dumps(rows[0])
    assert "net_r" not in text and "metrics" not in text and "run_path" not in text
    # trade files exist for the three null jobs only; the basket job left nothing in runs/
    npz = [f for f in all_files(box / "runs") if f.endswith(".npz")]
    assert len(npz) == 2 * sum(len(m["symbols"]) for m in THREE) and not os.path.exists(S.SEALED)
    assert (box / "queue" / "done" / "JB1.json").exists()


def test_mechanics_reports_a_member_that_does_not_run(box):
    broken = [THREE[0], member(2, ["EURUSD"], long_share=2.0), THREE[2]]                       # null_random refuses long_share 2
    rel = write_basket(box, basket(broken, cls="C"))
    queue(box, R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel, "note": "t"}, require_committed=False), "JB2")
    assert R.run_batch(workers=2, log=lambda s: None) == 1
    ms = PF.read()[0]["members"]
    assert [m["runs"] for m in ms] == [True, False, True] and "long_share" in ms[1]["error"] and ms[1]["trades"] is None
    assert not [f for f in all_files(box / "runs") if f.endswith(".npz")]


# ------------------------------------------------------------------ the judged run
@pytest.fixture(scope="module")
def key(tmp_path_factory):
    d = tmp_path_factory.mktemp("throwaway-key")
    prv, pub = str(d / "t.pem"), str(d / "t-public.pem")
    subprocess.run([S.OPENSSL, "genrsa", "-out", prv, "3072"], check=True, capture_output=True)
    subprocess.run([S.OPENSSL, "rsa", "-in", prv, "-pubout", "-out", pub], check=True, capture_output=True)
    return prv, pub


def judged_job(box, members, cls="C"):
    """A judged job as check_judged_run would leave it (that check needs git; it has its own tests below)."""
    rel = write_basket(box, basket(members, cls=cls))
    j = R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel}, require_committed=False)
    j.update(stage="basket", k_b=1, sigma0={m: 0.31 for m in j["modes"]}, floor={m: 0.51 for m in j["modes"]},
             card_commit="c1", basket_file_commit="c2", registry_commit="c3", null_commit="c4")
    for m in j["members"]:
        m["stage"] = "basket"
    return j


def test_judged_run_bars_first_then_sealed_files_then_one_row(box, key, monkeypatch):
    monkeypatch.setattr(S, "PUBLIC_KEY", key[1])
    queue(box, judged_job(box, THREE), "JB3")
    assert R.run_batch(workers=2, log=lambda s: None) == 1
    rows = PF.read()
    assert len(rows) == 1
    r = rows[0]
    assert r["stage"] == "basket" and r["modes"] == ["M0", "M2"] and set(r["result"]) == {"M0", "M2"} and r["k_b"] == 1
    assert r["pass"] is False and "years" in r["result"]["M0"]["actual"]["failed"]            # two months cannot pass ten years
    assert r["result"]["M0"]["members"] == 3 and r["result"]["M0"]["trades"] > 0 and r["n_members"] == 3
    assert r["result"]["M0"]["actual"]["luck_bar"]["floor"] == 0.51
    assert len(r["fit_risk"]["M0"]["firms"]) == 5 and "FTMO 2-step" in r["fit_risk"]["M0"]["firms"]
    assert r["g2_log_tests"] == PF.G2_NOT_WRITTEN                      # item 9 failed: nothing more about the members is written
    assert r["unscheduled_gap_flats"] == {m: {"over_1pct_of_trades": False, "over_10pct_of_net_r": False} for m in ("M0", "M2")}
    # member data: only sealed files, 3 members x 2 modes, hashes in the row; nothing else of a member on disk or in the row
    assert len(r["sealed"]) == 6 and all(S.verify(v, base=str(box)) for v in r["sealed"].values())
    files = all_files(box / "runs")
    assert len(files) == 12 and all(f.startswith(f"sealed/BASKET-T1-{r['test_id']}/member-") for f in files)
    text = json.dumps({k: v for k, v in r.items() if k != "sealed"})
    assert "IDEA-49" not in text and "EURUSD" not in text and "GBPUSD" not in text and "taken" not in text
    assert not os.path.isdir(box / "ledger") or not all_files(box / "ledger", skip=(".lock",))
    got = S.unpack(S.unseal(box / r["sealed"]["member-01-M0"]["file"], box / r["sealed"]["member-01-M0"]["key_file"], key[0]))
    assert {"entry_t", "r_net_ftmo", "symbol", "taken", "weight", "daily_net"} <= set(got) and len(got["taken"]) == len(got["entry_t"])
    assert got["daily_net"].sum() == pytest.approx(float((got["r_net_ftmo"] * got["taken"]).sum() * got["weight"][0]), abs=1e-8)


def test_a_judged_run_with_a_member_that_fails_writes_nothing(box, key, monkeypatch):
    monkeypatch.setattr(S, "PUBLIC_KEY", key[1])
    queue(box, judged_job(box, [THREE[0], member(2, ["EURUSD"], long_share=2.0), THREE[2]]), "JB4")
    assert R.run_batch(workers=2, log=lambda s: None) == 0
    assert PF.read() == [] and not os.path.exists(S.SEALED) and (box / "queue" / "failed" / "JB4.json").exists()
    assert not [f for f in all_files(box / "runs") if f.endswith(".npz")]


# ------------------------------------------------------------------ the runner's refusals for a judged run (item 15e)
def fake_runner(box, uncommitted=(), newer=()):
    def _git(*a):
        if a[0] == "ls-files":
            return types.SimpleNamespace(returncode=0, stdout="\n".join("baskets/" + f for f in os.listdir(box / "baskets")
                                                                         if f.startswith("BASKET-") and f.endswith(".md")))
        if a[0] == "merge-base":
            return types.SimpleNamespace(returncode=1 if a[2] in newer else 0, stdout="")
        raise AssertionError(a)
    return types.SimpleNamespace(committed=lambda p: None if p in uncommitted else "c-" + os.path.basename(p), _git=_git,
                                 QUEUE=str(box / "queue"), engine_hash=lambda: "hash-after")


def ready(box, key, monkeypatch, k_b_before=()):
    """A committed basket with its registry entry and per-card null: check_judged_run passes."""
    monkeypatch.setattr(S, "PUBLIC_KEY", key[1])
    rel = write_basket(box, basket(THREE, cls="C"))
    (box / "baskets" / "BASKET-T1.md").write_text("card")
    reg = [{"basket_id": b, "commit": "x", "counts_in_k_b": True, "status": "discarded, counted"} for b in k_b_before] + \
          [{"basket_id": "BASKET-T1", "commit": "x", "counts_in_k_b": True, "status": "committed", "thresholds_sha256": PF.thresholds_sha(),
            "public_key_sha256": PF.file_sha(key[1])}]
    (box / "baskets" / "REGISTRY.json").write_text(json.dumps(reg))
    j = R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel}, require_committed=False)
    j["stage"] = "basket"
    for m in j["members"]:
        m.update(card_commit="m-card", strategy_commit="m-mod", strategy_deps={})
    floors = {str(k): 0.5 + k / 100 for k in range(1, 11)}
    (box / "baskets" / "BASKET-T1-NULL.json").write_text(json.dumps(
        {"basket_file_sha256": j["basket_file_sha256"], "modes": {m: {"sigma0_measured": 0.32, "floor": floors} for m in ("M0", "M2")}}))
    return j


def test_a_ready_basket_passes_the_checks_and_gets_its_k_b(box, key, monkeypatch):
    j = PF.check_judged_run(ready(box, key, monkeypatch, k_b_before=("BASKET-T0",)), fake_runner(box))
    assert j["k_b"] == 2 and j["sigma0"] == {"M0": 0.32, "M2": 0.32} and j["floor"] == {"M0": 0.52, "M2": 0.52}
    assert j["card_commit"] == "c-BASKET-T1.md" and j["null_commit"] == "c-BASKET-T1-NULL.json"


def test_refusals(box, key, monkeypatch):
    def refused(match, runner=None, edit=None, job_edit=None):
        j = ready(box, key, monkeypatch)
        if edit:
            edit()
        if job_edit:
            job_edit(j)
        with pytest.raises(ValueError, match=match):
            PF.check_judged_run(j, runner or fake_runner(box))

    refused("basket card is not committed", fake_runner(box, uncommitted=("baskets/BASKET-T1.md",)))
    refused("basket file is not committed", fake_runner(box, uncommitted=("baskets/BASKET-T1.json",)))
    refused("per-card null is not committed", fake_runner(box, uncommitted=("baskets/BASKET-T1-NULL.json",)))
    refused("changed after the basket card", fake_runner(box, newer=("m-mod",)))
    refused("changed after the basket card", fake_runner(box, newer=("m-card",)))
    refused("lacks committed basket card", edit=lambda: (box / "baskets" / "BASKET-T9.md").write_text("another card"))
    (box / "baskets" / "BASKET-T9.md").rename(box / "BASKET-T9.md.away")
    reg = box / "baskets" / "REGISTRY.json"
    refused("a threshold changed", edit=lambda: reg.write_text(json.dumps(
        [dict(json.loads(reg.read_text())[0], thresholds_sha256="0" * 64)])))
    refused("not a committed, counted entry", edit=lambda: reg.write_text(json.dumps(
        [dict(json.loads(reg.read_text())[0], counts_in_k_b=False)])))
    refused("not a committed, counted entry", edit=lambda: reg.write_text(json.dumps(
        [dict(json.loads(reg.read_text())[0], status="discarded, counted")])))
    refused("another version of the basket file", job_edit=lambda j: j.update(basket_file_sha256="f" * 64))
    refused("public.pem is missing", edit=lambda: monkeypatch.setattr(S, "PUBLIC_KEY", str(box / "none.pem")))
    other = box / "other-public.pem"
    other.write_text(open(key[1]).read() + "\n")                          # another file than the pinned one
    refused("not the one pinned", edit=lambda: monkeypatch.setattr(S, "PUBLIC_KEY", str(other)))
    refused("not the one pinned", edit=lambda: reg.write_text(json.dumps(
        [{k: v for k, v in json.loads(reg.read_text())[0].items() if k != "public_key_sha256"}])))
    refused("not its standing judged row", job_edit=lambda j: j.update(correction_of="P1"))


def test_one_run_per_basket_and_one_basket_a_month(box, key, monkeypatch):
    from datetime import datetime, timezone
    j = ready(box, key, monkeypatch)
    PF.append(lambda t, c: {"test_id": t, "lane": "basket", "stage": "basket", "basket_id": "BASKET-T0", "ts": "2026-11-30 22:30:00"})
    PF.append(lambda t, c: {"test_id": t, "lane": "basket", "stage": "mechanics", "basket_id": "BASKET-T1", "members": []})
    PF.append(lambda t, c: {"test_id": t, "lane": "basket", "stage": "g2-cost", "basket_id": "BASKET-T0", "ts": "2026-12-20 10:00:00"})
    run = lambda now: PF.check_judged_run(dict(j), fake_runner(box), now_utc=datetime(*now, tzinfo=timezone.utc))   # noqa: E731
    with pytest.raises(ValueError, match="already run this calendar month"):
        run((2026, 11, 30, 22, 45))                                    # 23:45 Amsterdam, still November
    assert run((2026, 11, 30, 23, 30))["k_b"] == 1                     # 00:30 Amsterdam on 1 December: a new month
    with pytest.raises(ValueError, match="already run this calendar month"):
        PF.check_judged_run(dict(j), fake_runner(box), now_utc=datetime(2026, 11, 12, tzinfo=timezone.utc))
    queue(box, {"lane": "basket", "stage": "basket", "basket_id": "BASKET-T7"}, "JQ")
    with pytest.raises(ValueError, match="already queued"):
        run((2027, 1, 5))
    (box / "queue" / "pending" / "JQ.json").rename(box / "JQ.away")
    PF.append(lambda t, c: {"test_id": t, "lane": "basket", "stage": "basket", "basket_id": "BASKET-T1", "ts": "2026-12-03 10:00:00"})
    with pytest.raises(ValueError, match="a basket runs once"):
        run((2027, 1, 5))


# ------------------------------------------------------------------ G2's log-only tests (item 12)
def test_g2_log_tests_pass_fail_only(monkeypatch):
    """Synthetic members (tests/test_basket.py's bars and logs): each of the four tests can fail on its own, and what comes back
    is four booleans."""
    import test_basket as TB
    from engine import basket as B, pipeline as P
    bars = {s: TB.make_bars(10 + i) for i, s in enumerate(TB.SYMS)}
    real = B.prepare
    monkeypatch.setattr(B, "prepare", lambda lg, w, a=None, b=None: real(lg, w, bars=bars, costs=TB.COSTS))   # the synthetic bars

    def run(logs, members=None):
        job = {"weights": [1.0] * len(logs), "k_b": 1, "sigma0": {"M0": 0.3}, "floor": {"M0": 0.0},
               "members": members or [{"symbols": [str(lg["symbol"][0])]} for lg in logs]}
        ms = [B.prepare(lg, 1.0) for lg in logs]
        rep, prv = B.judge(ms)
        return rep, PF.g2_log_tests(job, logs, prv, B.FIRST_MS, B.END_MS, "M0")

    good = [TB.make_log(bars, s, 100 + i, edge=0.15) for i, s in enumerate(TB.SYMS)]
    rep, g = run(good)
    assert rep["pass"] and g == {"top5_trades": True, "fx2015": True, "long_short": True, "best_symbol": True}
    assert all(isinstance(v, bool) for v in g.values()) and set(g) == set(PF.G2_LOG_TESTS)
    # five huge winners carry a losing basket
    lucky = [TB.make_log(bars, s, 100 + i, edge=-0.02) for i, s in enumerate(TB.SYMS)]
    lucky[0]["r_net_ftmo"][:5] += 60.0
    assert run(lucky)[1]["top5_trades"] is False
    # one symbol carries it
    one = [TB.make_log(bars, s, 100 + i, edge=0.6 if s == "XAUUSD" else -0.03) for i, s in enumerate(TB.SYMS)]
    rep, g = run(one)
    assert rep["actual"]["net_r"] > 0 and g["best_symbol"] is False
    # the shorts lose more than 0.05 R a trade
    sided = [TB.make_log(bars, s, 100 + i, edge=0.15) for i, s in enumerate(TB.SYMS)]
    for lg in sided:
        d = lg["side"] < 0
        for k in ("r_gross", "r_net_ftmo", "r_mid"):
            lg[k] = lg[k] - 0.45 * d
    rep, g = run(sided)
    assert g["long_short"] is False
    # the whole edge sits in FX trades of May-Jul 2015: without them the basket no longer passes item 9
    flat = [TB.make_log(bars, s, 100 + i, edge=0.0) for i, s in enumerate(TB.SYMS)]
    q = P.fx_quarantine_mask(flat[0])
    assert q.sum() > 5
    for k in ("r_gross", "r_net_ftmo", "r_mid"):
        flat[0][k] = flat[0][k] + 40.0 * q
    rep, g = run(flat)
    assert rep["actual"]["net_r"] > 0 and g["fx2015"] is False
    assert run(flat[3:])[1]["fx2015"] is True                           # no FX member (US500, XAUUSD): nothing to remove


# ------------------------------------------------------------------ G2's re-run stresses (item 12)
def base_row(box, j, passed=True, net=10.0):
    """A judged row as the base of the stress jobs (written straight to the temporary ledger-portfolio), with the basket's
    registry entry pinning the sealing key in use."""
    (box / "baskets" / "REGISTRY.json").write_text(json.dumps(
        [{"basket_id": "BASKET-T1", "counts_in_k_b": True, "status": "committed", "public_key_sha256": PF.file_sha(S.PUBLIC_KEY)}]))
    return PF.append(lambda t, c: {
        "test_id": t, "lane": "basket", "stage": "basket", "basket_id": "BASKET-T1", "ts": "2026-12-03 10:00:00", "pass": passed,
        "basket_file_sha256": j["basket_file_sha256"], "k_b": 1, "modes": ["M0", "M2"], "sigma0_measured": {"M0": 0.31, "M2": 0.31},
        "floor": {"M0": 0.5, "M2": 0.5}, "result": {m: {"actual": {"net_r": net}} for m in ("M0", "M2")},
        "g2_log_tests": {m: {t_: True for t_ in PF.G2_LOG_TESTS} for m in ("M0", "M2")} if passed else PF.G2_NOT_WRITTEN})


def stress_job(box, base, stage, **kw):
    return R.validate(dict({"lane": "basket", "stage": stage, "basket_file": "baskets/BASKET-T1.json", "base": base}, **kw),
                      require_committed=False)


def test_stress_jobs_change_only_what_item_12_names(box, key, monkeypatch):
    monkeypatch.setattr(S, "PUBLIC_KEY", key[1])
    rel = write_basket(box, basket(THREE, cls="C"))
    j0 = R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel}, require_committed=False)
    b = base_row(box, j0)["test_id"]
    noise, cost, swap0 = (stress_job(box, b, s) for s in ("g2-noise", "g2-cost", "g2-swap0"))
    up, down = stress_job(box, b, "g2-neighbours-up"), stress_job(box, b, "g2-neighbours-down")
    assert all(m["noise"] == {"seed": 7, "jitter_spreads": 1.0, "shift_bars": 1} for m in noise["members"])
    assert [m["stress"]["spread_mult"] for m in cost["members"]] == [1.5] * 3 and [m["stress"]["swap_mult"] for m in cost["members"]] == [1.5] * 3
    assert all(m["stress"]["zero_positive_swap"] and m["stress"]["spread_mult"] == 1.0 for m in swap0["members"])
    assert [m["params"]["hold_h"] for m in up["members"]] == [48.0] * 3 and [m["params"]["hold_h"] for m in down["members"]] == [12.0] * 3
    assert all(m["params"]["seed"] == THREE[i]["params"]["seed"] and not m.get("noise") for i, m in enumerate(up["members"]))
    assert noise["k_b"] == 1 and noise["sigma0"] == {"M0": 0.31, "M2": 0.31} and noise["base_net_r"] == {"M0": 10.0, "M2": 10.0}
    for bad, match in (({"stage": "g2-cot", "seed": 11}, "no member reads a COT"), ({"stage": "g2-cot"}, "needs 'seed'"),
                       ({"stage": "g2-noise", "seed": 7}, "takes no seed"), ({"stage": "g2-noise", "base": "P0"}, "not the standing")):
        with pytest.raises(ValueError, match=match):
            stress_job(box, bad.pop("base", b), bad.pop("stage"), **bad)
    (box / "baskets" / "BASKET-T1.json").write_text(json.dumps(basket(THREE[:2], cls="B")))
    with pytest.raises(ValueError, match="not the one the judged run used"):
        stress_job(box, b, "g2-noise")
    write_basket(box, basket(THREE, cls="C"))
    (box / "baskets" / "REGISTRY.json").write_text(json.dumps(
        [{"basket_id": "BASKET-T1", "counts_in_k_b": True, "status": "committed", "public_key_sha256": "0" * 64}]))
    with pytest.raises(ValueError, match="not the one pinned"):
        stress_job(box, b, "g2-swap0")                                  # a stress job seals too: the pinned key or none


def test_fewer_than_three_stepping_members_give_pass_fail_only(box, key, monkeypatch):
    """With one or two members declaring a parameter step, the share of the base P&L kept would show their own sensitivity
    (A25 item 12): the neighbours row then stores pass / fail only. Three stepping members: the share is stored (the end-to-end
    test above)."""
    monkeypatch.setattr(S, "PUBLIC_KEY", key[1])
    assert PF.NEIGHBOUR_SHARE_MIN_MEMBERS == 3
    one = THREE[:2] + [dict(THREE[2], param_steps={})]                   # two of three members step
    rel = write_basket(box, basket(one, cls="C"))
    j0 = R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel}, require_committed=False)
    b = base_row(box, j0, net=-5.0)["test_id"]
    queue(box, stress_job(box, b, "g2-neighbours-up"), "JS-up")
    queue(box, stress_job(box, b, "g2-noise"), "JS-noise")
    assert R.run_batch(workers=2, log=lambda s: None) == 2
    rows = {r["stage"]: r for r in PF.read() if r.get("base") == b}
    assert set(rows["g2-neighbours-up"]["result"]["M0"]) == {"needed", "pass"}
    assert set(rows["g2-noise"]["result"]["M0"]) == {"share_of_base_kept", "needed", "pass"}   # noise moves every member


def test_members_must_be_unchanged_since_the_judged_run(box):
    j = {"basket_id": "BASKET-T1", "members": [{"card_commit": "m-card", "strategy_commit": "m-mod", "strategy_deps": {"x.py": "m-dep"}}]}
    PF.check_members_unchanged(j, "judged-commit", fake_runner(box))
    for newer in ("m-card", "m-mod", "m-dep"):
        with pytest.raises(ValueError, match="changed after the basket card"):
            PF.check_members_unchanged(j, "judged-commit", fake_runner(box, newer=(newer,)))
    with pytest.raises(ValueError, match="no basket_file_commit"):
        PF.check_members_unchanged(j, None, fake_runner(box))          # a stress, replay or locked job on a row without it
    with pytest.raises(ValueError, match="changed after"):
        PF.check_members_unchanged({"basket_id": "B", "members": [{"card_commit": None, "strategy_commit": "m"}]}, "c", fake_runner(box))
    rv = {"basket_id": "BASKET-T1", "members": [{"card_commit": "m-card", "strategy_commit": "m-mod", "strategy_deps": {},
                                                 "review": {"id": "null_random@abc", "verdict": "PASS"}}]}
    PF.check_members_unchanged(rv, "judged-commit", fake_runner(box))
    with pytest.raises(ValueError, match="look-ahead review changed after"):          # a review recorded after the judged run
        PF.check_members_unchanged(rv, "judged-commit", fake_runner(box, newer=("c-null_random@abc.json",)))
    with pytest.raises(ValueError, match="look-ahead review changed after"):
        PF.check_members_unchanged(rv, "judged-commit", fake_runner(box, uncommitted=("reviews/null_random@abc.json",)))
    same = {"basket_id": "BASKET-T1", "basket_file": "baskets/BASKET-T1.json", "base_basket_file_commit": "c-BASKET-T1.json",
            "base_null_commit": "c-BASKET-T1-NULL.json"}
    PF.check_same_files(same, fake_runner(box))                            # the files' last commits are the judged row's
    for bad in (dict(same, base_null_commit="another"), dict(same, base_basket_file_commit="another"),
                {k: v for k, v in same.items() if k != "base_null_commit"}):
        with pytest.raises(ValueError, match="not the one the judged run used"):
            PF.check_same_files(bad, fake_runner(box))
    with pytest.raises(ValueError, match="not the one the judged run used"):
        PF.check_same_files(same, fake_runner(box, uncommitted=("baskets/BASKET-T1-NULL.json",)))


def test_basket_jobs_refuse_another_data_folder(box, monkeypatch, tmp_path_factory):
    """EDGE_DATA_REPO pointing elsewhere would give the one-run and one-open checks another ledger to read."""
    rel = write_basket(box, basket(THREE, cls="C"))
    job = {"lane": "basket", "stage": "mechanics", "basket_file": rel}
    R.validate(job, require_committed=False)
    other = tmp_path_factory.mktemp("copied-project")
    monkeypatch.setattr(PF, "LEDGER_PORTFOLIO", str(other / "ledger-portfolio"))
    with pytest.raises(ValueError, match="not the repo's own ledger-portfolio"):
        R.validate(job, require_committed=False)
    with pytest.raises(ValueError, match="not the repo's own ledger-portfolio"):
        PF.finish({"stage": "mechanics"}, {}, {}, {})
    monkeypatch.setattr(PF, "LEDGER_PORTFOLIO", str(box / "ledger-portfolio"))
    monkeypatch.setattr(S, "SEALED", str(other / "runs" / "sealed"))
    with pytest.raises(ValueError, match="not the repo's own runs/sealed"):
        R.validate(job, require_committed=False)
    with pytest.raises(ValueError, match="not the repo's own runs/sealed"):
        PF.locked_open(rel, str(other), "2025-03-14", "t" * 32)


def test_replay_says_identical_yes_or_no_and_nothing_else(box, key, monkeypatch):
    monkeypatch.setattr(S, "PUBLIC_KEY", key[1])
    j = judged_job(box, THREE)
    queue(box, j, "JB5")
    assert R.run_batch(workers=2, log=lambda s: None) == 1
    led = next(iter(PF.files()))
    base = json.loads(open(led).read().splitlines()[0])
    open(led, "w").write(json.dumps(dict(base, **{"pass": True})) + "\n")                 # a passed judged row (two months cannot pass)
    rj = R.validate({"lane": "basket", "stage": "replay", "basket_file": j["basket_file"]}, require_committed=False)
    assert rj["base"] == base["test_id"] and rj["k_b"] == 1 and rj["period"] == ["2024-01", "2024-02"]
    queue(box, rj, "JR1")
    sealed_before = all_files(box / "runs")
    assert R.run_batch(workers=2, log=lambda s: None) == 1
    rep = [r for r in PF.read() if r["stage"] == "replay"]
    assert len(rep) == 1 and rep[0]["identical"] is True and rep[0]["engine_hash"] == R.engine_hash()
    assert "result" not in rep[0] and "sealed" not in rep[0] and "net_r" not in json.dumps(rep[0])
    assert all_files(box / "runs") == sealed_before                                        # a replay writes no member file
    assert PF.replay_row(base["test_id"], R.engine_hash())["test_id"] == rep[0]["test_id"]
    with pytest.raises(ValueError, match="already replayed"):
        R.validate({"lane": "basket", "stage": "replay", "basket_file": j["basket_file"]}, require_committed=False)
    changed = json.loads(json.dumps(base))
    changed["pass"] = True
    changed["fit_risk"]["M2"]["dd95_1y_r"] += 1e-9                                         # any basket figure, in the last digits
    open(led, "w").write(json.dumps(changed) + "\n")
    queue(box, R.validate({"lane": "basket", "stage": "replay", "basket_file": j["basket_file"]}, require_committed=False), "JR2")
    assert R.run_batch(workers=2, log=lambda s: None) == 1
    assert [r["identical"] for r in PF.read() if r["stage"] == "replay"] == [False]


def test_stress_only_after_an_item_9_pass(box, key, monkeypatch):
    monkeypatch.setattr(S, "PUBLIC_KEY", key[1])
    rel = write_basket(box, basket(THREE, cls="C"))
    j0 = R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel}, require_committed=False)
    with pytest.raises(ValueError, match="did not pass item 9"):
        stress_job(box, base_row(box, j0, passed=False)["test_id"], "g2-noise")


def test_stress_rows_end_to_end_and_the_g2_verdict(box, key, monkeypatch):
    monkeypatch.setattr(S, "PUBLIC_KEY", key[1])
    rel = write_basket(box, basket(THREE, cls="C"))
    j0 = R.validate({"lane": "basket", "stage": "mechanics", "basket_file": rel}, require_committed=False)
    b = base_row(box, j0, net=-5.0)["test_id"]                          # the null members lose: a negative base keeps the shares simple
    assert PF.g2_verdict(b)["complete"] is False and PF.g2_verdict(b)["pass"] is None
    for k, st in enumerate(("g2-noise", "g2-cost", "g2-swap0", "g2-neighbours-up", "g2-neighbours-down")):
        queue(box, stress_job(box, b, st), f"JS{k}")
    with pytest.raises(ValueError, match="each stress runs once"):
        stress_job(box, b, "g2-cost")                                   # already queued
    assert R.run_batch(workers=2, log=lambda s: None) == 5
    rows = {r["stage"]: r for r in PF.read() if r.get("base") == b}
    assert set(rows) == {"g2-noise", "g2-cost", "g2-swap0", "g2-neighbours-up", "g2-neighbours-down"}
    assert set(rows["g2-noise"]["result"]["M0"]) == {"share_of_base_kept", "needed", "pass"} and rows["g2-noise"]["result"]["M0"]["needed"] == 0.75
    assert rows["g2-neighbours-up"]["result"]["M2"]["needed"] == 0.7
    assert set(rows["g2-cost"]["result"]["M0"]) == {"profit_factor", "needed", "pass"} and rows["g2-cost"]["pass"] is False
    assert set(rows["g2-swap0"]["result"]["M0"]) == {"pass"} and rows["g2-swap0"]["pass"] is False
    for r in rows.values():
        assert len(r["sealed"]) == 6 and all(S.verify(v, base=str(box)) for v in r["sealed"].values())
        text = json.dumps({k: v for k, v in r.items() if k != "sealed"})
        assert "IDEA-49" not in text and "EURUSD" not in text and "net_r" not in text
    assert not [f for f in all_files(box / "runs") if not f.startswith("sealed/")]
    with pytest.raises(ValueError, match="each stress runs once"):
        stress_job(box, b, "g2-noise")                                  # already has a row
    v = PF.g2_verdict(b)
    assert v["complete"] and v["pass"] is False and v["tests"]["top5_trades"] is True and "cot" not in v["tests"]
    assert PF.g2_verdict(b, cot=True)["complete"] is False              # a COT member: five seed rows still owed
    fake = PF.read() + [{"base": b, "stage": "g2-cot", "seed": s, "pass": s in (11, 12, 13)} for s in (11, 12, 13, 14, 15)]
    assert PF.g2_verdict(b, rows=fake)["tests"]["cot"] is True
    fake[-3]["pass"] = False
    assert PF.g2_verdict(b, rows=fake)["tests"]["cot"] is False         # 2 of 5


# ------------------------------------------------------------------ the correction path (item 15e)
def test_correction_path(box, key, monkeypatch):
    j = ready(box, key, monkeypatch, k_b_before=("BASKET-T0",))
    first = PF.append(lambda t, c: {"test_id": t, "lane": "basket", "stage": "basket", "basket_id": "BASKET-T1", "k_b": 1,
                                    "ts": "2026-12-03 10:00:00", "engine_hash": "hash-before"})["test_id"]
    (box / "tests").mkdir()
    (box / "tests" / "test_fault.py").write_text("def test_fault():\n    assert True\n")
    (box / "tests" / "test_uses_basket.py").write_text("B = 'baskets/BASKET-T1.json'\n")
    corr = box / "baskets" / "BASKET-T1-CORRECTION.md"

    def write(**kw):
        f = {"engine fault": "swap booked a day late", "test": "tests/test_fault.py", "engine hash before": "hash-before",
             "engine hash after": "hash-after", "fix commit": "fixc0mmit"}
        f.update(kw)
        corr.write_text("# Correction\n\n| field | value |\n|---|---|\n" + "".join(f"| {k} | `{v}` |\n" for k, v in f.items() if v))

    def run(runner=None, **kw):
        return PF.check_judged_run(dict(j, correction_of=first, **kw), runner or fake_runner(box))

    with pytest.raises(ValueError, match="a basket runs once"):
        PF.check_judged_run(dict(j), fake_runner(box))                  # without the correction path: refused as a second run
    with pytest.raises(ValueError, match="CORRECTION.md is not committed"):
        run(fake_runner(box, uncommitted=("baskets/BASKET-T1-CORRECTION.md",)))
    write()
    ok = run()
    assert ok["supersedes"] == first and ok["k_b"] == 1                 # the first row's k_b, not today's 2
    assert ok["floor"] == {"M0": 0.51, "M2": 0.51} and ok["correction_commit"] == "c-BASKET-T1-CORRECTION.md"
    for kw, match in (({"engine hash before": "other"}, "engine hashes"), ({"engine hash after": "hash-before"}, "engine hashes"),
                      ({"test": "tests/none.py"}, "committed file under tests/ or null/"),
                      ({"test": "gatekeeper/x.py"}, "committed file under tests/ or null/"),
                      ({"test": "tests/test_uses_basket.py"}, "shown without it"), ({"fix commit": None}, "lacks the rows")):
        write(**kw)
        with pytest.raises(ValueError, match=match):
            run()
    write()
    with pytest.raises(ValueError, match="after the fix commit"):
        run(fake_runner(box, newer=("fixc0mmit",)))                     # the fix is not an ancestor of the file's commit
    with pytest.raises(ValueError, match="not its standing judged row"):
        PF.check_judged_run(dict(j, correction_of="P-none"), fake_runner(box))
    with pytest.raises(ValueError, match="changed after the basket card"):
        run(fake_runner(box, newer=("m-mod",)))                         # a member module changed: not an engine fault


def test_locked_result_adjusts_every_member_on_every_symbol(monkeypatch):
    """Synthetic members: an FX member that is 90% long in a rising market keeps a positive actual stream, and the adjustment
    applied to every symbol (FX included, no 65% filter) takes its drift out."""
    import test_basket as TB
    from engine import basket as B, daily as DL
    bars = {s: TB.make_bars(10 + i, drift=0.004 if s in ("EURGBP", "US500") else 0.0) for i, s in enumerate(TB.SYMS)}
    logs = [TB.make_log(bars, "EURGBP", 7, per_year=40, hold_h=100.0, long_share=0.9),
            TB.make_log(bars, "US500", 8, per_year=40, hold_h=100.0, long_share=0.5)]
    ms = [B.prepare(lg, 1.0, bars=bars, costs=TB.COSTS) for lg in logs]
    out = PF.locked_result(ms)
    assert set(out) == {"trades", "days", "net_r", "net_r_drift_adjusted", "nw_t", "pass"}
    want = sum(DL.series(m["td"], "drift").sum() for m in ms)           # every trade's drift term, both members
    assert out["net_r"] - out["net_r_drift_adjusted"] == pytest.approx(want, abs=1e-8) and want > 0
    rep, prv = B.judge(ms, drop_best=0)
    assert prv["flags"][0] == {} and rep["drift_adjusted"]["net_r"] > out["net_r_drift_adjusted"]    # research rule: FX never adjusted
    assert out["pass"] == (out["net_r"] > 0 and out["net_r_drift_adjusted"] > 0) and out["trades"] == rep["trades"]
    x = np.random.default_rng(1).normal(0.05, 1.0, 500)
    assert PF.nw_t(x) == pytest.approx(x.mean() * np.sqrt(500) / (x.std() * np.sqrt(__import__("engine.metrics", fromlist=["x"]).nw_variance_ratio(x))))
    assert PF.nw_t(np.zeros(100)) is None


def test_a88_answers_are_two_booleans(monkeypatch):
    from engine import gaps as UF
    from engine import rules as RU
    t0 = 1_700_000_000_000
    n = 400
    lg = {"entry_t": t0 + np.arange(n) * 3_600_000, "exit_t": t0 + np.arange(n) * 3_600_000 + 60_000, "symbol": np.array(["EURUSD"] * n),
          "exit_name": np.array(["time"] * n, dtype=object), "r_net_ftmo": np.full(n, 0.1)}
    job = {"weights": [2.0]}
    win = np.array([[t0 + 3_600_000 * 10, t0 + 3_600_000 * 16]], np.int64)                 # exits of trades 10..15 fall inside
    monkeypatch.setattr(UF, "gaps", lambda s: (np.zeros(0, np.int64), np.zeros(0, np.int64)))
    monkeypatch.setattr(UF, "unscheduled_flat_windows", lambda breaks: win)
    taken = [np.ones(n, bool)]
    assert PF.a88_flags(job, [lg], taken) == {"over_1pct_of_trades": False, "over_10pct_of_net_r": False}    # not exit 'flat'
    lg["exit_name"][10:16] = "flat"                                                         # 6 of 400 = 1.5% of trades and of R
    assert PF.a88_flags(job, [lg], taken) == {"over_1pct_of_trades": True, "over_10pct_of_net_r": False}
    lg["r_net_ftmo"][10:16] = 2.0                                                           # now 12 of 51.4 R
    assert PF.a88_flags(job, [lg], taken) == {"over_1pct_of_trades": True, "over_10pct_of_net_r": True}
    skip = np.ones(n, bool)
    skip[10:16] = False                                                                     # shadow positions do not count
    assert PF.a88_flags(job, [lg], [skip]) == {"over_1pct_of_trades": False, "over_10pct_of_net_r": False}


def test_locked_recheck_uses_todays_k_b_and_never_a_lower_bar():
    from engine import basket as B
    def stream(sh):
        return {"sharpe": sh, "vr": 1.0, "luck_bar": {"bar": B.luck_bar(1)["bar"]}}
    base = {"test_id": "P1", "basket_id": "BASKET-T1", "k_b": 1, "modes": ["M0", "M2"], "sigma0_measured": {"M0": 0.31, "M2": 0.31},
            "result": {m: {"actual": stream(0.70), "drift_adjusted": stream(0.62)} for m in ("M0", "M2")}}
    null = {"modes": {m: {"floor": {str(k): 0.5 for k in range(1, 11)}} for m in ("M0", "M2")}}
    reg = lambda n: [{"basket_id": f"B{i}", "counts_in_k_b": True} for i in range(n)] + [{"basket_id": "X", "counts_in_k_b": False}]   # noqa: E731
    one = PF.locked_recheck(base, reg(1), null)
    assert one["pass"] and one["k_b_now"] == 1 and one["modes"]["M0"]["actual"]["bar_now"] == pytest.approx(0.5444, abs=1e-4)
    two = PF.locked_recheck(base, reg(2), null)                         # a second basket was committed since: bar 0.647
    assert two["k_b_now"] == 2 and two["modes"]["M0"]["actual"]["ok"] and not two["modes"]["M0"]["drift_adjusted"]["ok"] and not two["pass"]
    null["modes"]["M2"]["floor"]["1"] = 0.72                            # a floor above the formula bar counts
    assert not PF.locked_recheck(base, reg(1), null)["modes"]["M2"]["actual"]["ok"]
    base["result"]["M0"]["actual"]["luck_bar"]["bar"] = 0.9             # the bar it was judged at was higher: never lower now
    assert PF.locked_recheck(base, reg(1), {"modes": {m: {"floor": {str(k): 0.5 for k in range(1, 11)}} for m in ("M0", "M2")}})["modes"]["M0"]["actual"]["bar_now"] == 0.9


def test_locked_guard_refuses_the_repo_the_research_store_and_a_run_by_hand(tmp_path, monkeypatch):
    from engine import locked as LK, store
    monkeypatch.setattr(LK, "REQUIRE_COMMITTED_OPENS", False)          # the log of this test is a temporary file
    good = tmp_path / "locked-store"
    good.mkdir()
    log = tmp_path / "OPENS.md"
    token = "a" * 32
    log.write_text("# Opens\n\n- 2026-12-01 IDEA-1001 opened\n- 2027-02-01 BASKET-T1 opening, token " + token + "\n")
    import hashlib
    assert PF.locked_guard("BASKET-T1", str(good), token, str(log)) == hashlib.sha256(token.encode()).hexdigest()
    monkeypatch.setattr(LK, "REQUIRE_COMMITTED_OPENS", True)           # as in every real run: the opening line must be committed
    with pytest.raises(ValueError, match="must be committed before the run"):
        PF.locked_guard("BASKET-T1", str(good), token, str(log))
    monkeypatch.setattr(LK, "REQUIRE_COMMITTED_OPENS", False)
    for root in (PF.REPO, os.path.join(PF.REPO, "runs"), store.RESEARCH_STORE_ROOT, os.path.join(store.RESEARCH_STORE_ROOT, "EURUSD"),
                 os.path.dirname(store.RESEARCH_STORE_ROOT), str(tmp_path / "missing")):
        with pytest.raises(ValueError):
            PF.locked_guard("BASKET-T1", root, token, str(log))
    for bid, tok in (("BASKET-T2", token), ("BASKET-T1", "b" * 32), ("BASKET-T1", ""), ("BASKET-T1", "aaaa")):
        with pytest.raises(ValueError, match="open runs only from"):
            PF.locked_guard(bid, str(good), tok, str(log))
    log.write_text(log.read_text() + "- 2027-02-01 BASKET-T1 opened: net > 0\n")       # the token line is no longer the last
    with pytest.raises(ValueError):
        PF.locked_guard("BASKET-T1", str(good), token, str(log))
    with pytest.raises(ValueError):
        PF.locked_guard("BASKET-T1", str(good), token, str(tmp_path / "no-log.md"))


def test_engine_gaps_equals_the_gatekeepers_tool():
    """The moved code gives what the tool gives: the same break kinds, windows and flags (the tool's own tests cover its logic)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from engine import gaps as G
    from tools.gapcheck import unscheduled_flats as UF
    ams = lambda *a: int(datetime(*a, tzinfo=ZoneInfo("Europe/Amsterdam")).timestamp() * 1000)   # noqa: E731
    assert G.HOLIDAYS == UF.HOLIDAYS
    br = [(ams(2015, 4, 24, 22, 57), ams(2015, 4, 26, 23, 5), False), (ams(2015, 4, 28, 2, 36), ams(2015, 4, 28, 8, 24), False),
          (ams(2015, 4, 29, 18, 0), ams(2015, 4, 30, 4, 0), False), (ams(2018, 12, 24, 19, 0), ams(2018, 12, 26, 1, 0), False),
          (ams(2016, 3, 8, 22, 0), ams(2016, 3, 9, 1, 0), True)]
    assert [G.kind(*b) for b in br] == [UF.kind(*b) for b in br] == ["weekend", "unscheduled", "unscheduled", "holiday", "regular"]
    w, w0 = G.unscheduled_flat_windows(br), UF.unscheduled_flat_windows(br)
    assert (w == w0).all() and len(w) == 2
    rng = np.random.default_rng(0)
    t = rng.integers(ams(2015, 4, 20), ams(2015, 5, 5), 3000)
    name = np.where(rng.random(3000) < 0.5, "flat", "stop")
    assert (G.flag(t, name, w) == UF.flag(t, name, w0)).all() and G.flag(t, name, w).sum() > 0
