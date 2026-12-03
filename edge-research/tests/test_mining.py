"""DESIGN A15: the mining sweep's plumbing (engine/mining.py, runner, open_locked). One test per guard of §2 / §10."""
import hashlib
import importlib.util
import json
import os
import time

import numpy as np
import pytest

from engine import mining as MI, pipeline as P, runner as R

DAY = 86_400_000
BASE = {"seed": 7, "freq": 150.0, "stop_atr": 1.5, "target_r": 1.5, "hold_h": 0.0, "exit_mult": 1.0, "entry_variant": 0.0,
        "stop_mult": 1.0}


STRAT = "strategies/null_random.py:intents"        # stands in for mining/composer.py in these tests (BOUND.json "strategy")


def _def(seed=7, **kw):
    d = dict(BASE, seed=seed, symbols=["XTIUSD"], timeframe="h4", **{"class": "A"}, context=[], series=[], filters={})
    d.update(kw)
    return d


def _job(rule_id="R00001", seed=7, stage="screen", d=None, **kw):
    j = MI.job_for(rule_id, d or _def(seed), stage=stage, strategy=STRAT)
    j.update(kw)
    return j


def _bind(repo, defs, strategy=STRAT):
    os.makedirs(os.path.join(repo, "mining"), exist_ok=True)
    lines = "".join(json.dumps({"rule_id": rid, "def_hash": MI.def_hash(d), "def": d}, sort_keys=True) + "\n" for rid, d in defs).encode()
    open(os.path.join(repo, "mining", "rules-sweep1.jsonl"), "wb").write(lines)
    json.dump({"n_rules": len(defs), "list_file": "mining/rules-sweep1.jsonl", "list_sha256": hashlib.sha256(lines).hexdigest(),
               "sampler_sha256": "test", "composer_sha256": "test", "seed": 1, "null_seed": 2, "strategy": strategy},
              open(os.path.join(repo, "mining", "BOUND.json"), "w"))


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    runs = os.path.join(R.REPO, "runs", "_mining", f"{time.strftime('%Y%m%d%H%M%S')}-{os.getpid()}-{time.time_ns()}")
    os.makedirs(runs, exist_ok=True)
    monkeypatch.setattr(R, "LEDGER", str(tmp_path / "ledger"))
    monkeypatch.setattr(R, "LEDGER_MINING", str(tmp_path / "ledger-mining"))
    monkeypatch.setattr(R, "QUEUE", str(tmp_path / "queue"))
    monkeypatch.setattr(R, "RUNS", runs)
    monkeypatch.setattr(MI, "REPO", str(tmp_path))
    _bind(str(tmp_path), [("R00001", _def(7)), ("R00002", _def(8))])
    return tmp_path


def _queue(j, jid):
    j = R.validate(j, require_committed=False)
    j["job_id"] = jid
    os.makedirs(os.path.join(R.QUEUE, "pending"), exist_ok=True)
    json.dump(j, open(os.path.join(R.QUEUE, "pending", jid + ".json"), "w"))


# ------------------------------------------------------------------ §2 guards
def test_is_real_excludes_mining_lanes():
    assert not P.is_real({"lane": "mining", "stage": "screen"}) and not P.is_real({"lane": "mining-null", "stage": "screen"})
    assert P.is_real({"lane": "market logic", "stage": "screen"})


def test_runner_refuses_rules_off_the_bound_list(sandbox):
    R.validate(_job("R00001", 7), require_committed=False)
    with pytest.raises(ValueError, match="not on the bound list"):
        R.validate(_job("R99999", 7), require_committed=False)
    with pytest.raises(ValueError, match="definition hash"):
        R.validate(_job("R00001", 9), require_committed=False)             # same id, another definition
    with pytest.raises(ValueError, match="no jobs"):
        R.validate(_job("R00001", 7, lane="mining-null"), require_committed=False)
    lines = open(os.path.join(sandbox, "mining", "rules-sweep1.jsonl")).read()
    open(os.path.join(sandbox, "mining", "rules-sweep1.jsonl"), "w").write(lines.replace('"seed": 8', '"seed": 18'))
    with pytest.raises(ValueError, match="SHA-256|def_hash"):              # the list changed after binding
        R.validate(_job("R00001", 7), require_committed=False)


def test_every_job_field_comes_from_the_definition(sandbox):
    """Sceptic, SPEC v1 item 3: a bound id and hash can't carry other symbols, timeframe, class, filters, context, series, period,
    modes or strategy."""
    for k, v in (("symbols", ["XBRUSD"]), ("timeframe", "h1"), ("class", "B"), ("filters", {"session": "ny"}),
                 ("context", ["US500"]), ("series", ["vix:VIX:close"]), ("period", ["2016-11", "2024-12"]),
                 ("modes", ["M0"]), ("strategy", "strategies/other.py:intents")):
        with pytest.raises(ValueError, match="differ from what the rule definition gives"):
            R.validate(_job("R00001", 7, **{k: v}), require_committed=False)
    with pytest.raises(ValueError, match="def_hash"):
        R.validate(_job("R00001", 7, def_hash="0" * 64), require_committed=False)
    d = _def(7, filters={"session": "ny", "trend": "with"})                 # engine filters only in job.filters
    assert MI.derived(d)["filters"] == {"session": "ny"}


def test_g2_rows_of_a_bound_rule(sandbox):
    n = _def(7, stop_atr=2.0)                                                # one ordered parameter, one step
    R.validate(_job("R00001/n1", d=n, stage="g2-neighbour", parent_rule_id="R00001"), require_committed=False)
    with pytest.raises(ValueError, match="parent rule"):
        R.validate(_job("X/n1", d=n, stage="g2-neighbour", parent_rule_id="R77777"), require_committed=False)
    with pytest.raises(ValueError, match="exactly one ordered"):
        R.validate(_job("R00001/n2", d=_def(7, stop_atr=2.0, target_r=2.0), stage="g2-neighbour", parent_rule_id="R00001"),
                   require_committed=False)
    with pytest.raises(ValueError, match="exactly one ordered"):
        R.validate(_job("R00001/n3", d=_def(7, symbols=["XBRUSD"]), stage="g2-neighbour", parent_rule_id="R00001"),
                   require_committed=False)
    R.validate(_job("R00001/c", 7, stage="g2-cost", parent_rule_id="R00001", stress={"spread_mult": 1.5}), require_committed=False)
    with pytest.raises(ValueError, match="must equal the parent"):
        R.validate(_job("R00001/c", d=n, stage="g2-cost", parent_rule_id="R00001"), require_committed=False)


def test_mining_rows_never_go_to_the_main_ledger(sandbox):
    with pytest.raises(ValueError, match="refused"):
        R.append_ledger(lambda tid, c: {"test_id": tid, "lane": "mining"}, mining=False)
    with pytest.raises(ValueError, match="refused"):
        R.append_ledger(lambda tid, c: {"test_id": tid, "lane": "market logic"}, mining=True)
    assert not os.listdir(R.LEDGER) or not [f for f in os.listdir(R.LEDGER) if f.endswith(".jsonl")]


def test_mining_run_compact_arrays_and_ledger_split(sandbox):
    _queue(_job("R00001", 7), "JM1")
    _queue(_job("R00002", 8, stage="judge-full", full_trades=True), "JM2")
    assert R.run_batch(workers=4, log=lambda s: None) == 0                 # the main runner never takes mining jobs
    assert R.run_batch(workers=4, log=lambda s: None, mining=True) == 2
    assert P.read_ledger(R.LEDGER) == []
    rows = P.read_ledger(R.LEDGER_MINING)
    assert len(rows) == 2 and all(r["test_id"].startswith("M") and r["lane"] == "mining" for r in rows)
    a, b = sorted(rows, key=lambda r: r["rule_id"])
    assert a["rule_id"] == "R00001" and a["def_hash"] == MI.def_hash(_def(7)) and "runs/" in a["run_path"]
    da = os.path.join(R.REPO, a["run_path"])
    assert sorted(os.listdir(da)) == ["compact.npz"]                        # no full trade folder
    db = os.path.join(R.REPO, b["run_path"])
    assert "compact.npz" in os.listdir(db) and "XTIUSD_M3.npz" in os.listdir(db)
    comp = MI.load_compact(os.path.join(db, "compact.npz"))
    full = np.load(os.path.join(db, "XTIUSD_M3.npz"))
    o = np.argsort(full["entry_t"], kind="stable")
    assert np.array_equal(comp["M3"]["entry_t"], full["entry_t"][o]) and np.allclose(comp["M3"]["r_net_ftmo"], full["r_net_ftmo"][o])
    assert np.allclose(comp["M3"]["r_mid"], full["r_mid"][o]) and (comp["M3"]["symbol"] == "XTIUSD").all()
    ca = MI.load_compact(os.path.join(da, "compact.npz"))
    assert all(len(ca[m]["entry_t"]) == a["metrics"][m]["trades"] for m in ("M0", "M1", "M2", "M3"))
    assert b["metrics"]["M3"]["trades"] == len(comp["M3"]["entry_t"])


def test_real_jobs_first_and_the_daily_cap(sandbox, monkeypatch):
    _queue(_job("R00001", 7), "JM1")
    real = {"idea_id": "IDEA-X", "card": "runs/_test_cards/x.md", "lane": "null", "stage": "null-screen",
            "strategy": "strategies/null_random.py:intents", "symbols": ["XTIUSD"], "timeframe": "h4", "period": ["2024-11", "2024-12"],
            "class": "A", "params": BASE, "modes": ["M0"]}
    _queue(real, "JREAL")
    assert R._claim(mining=True) == []                                     # a non-mining job waits: no mining claim
    got = R._claim(mining=False)
    assert [j["job_id"] for _, j in got] == ["JREAL"]
    assert R._claim(mining=True) == []                                     # still running: mining waits
    for p, _ in got:
        os.rename(p, os.path.join(R.QUEUE, "pending", "x.done"))
    monkeypatch.setattr(MI, "DAILY_CAP", 0)
    assert R._claim(mining=True) == []                                     # cap reached
    monkeypatch.setattr(MI, "DAILY_CAP", 10_000)
    assert [j["job_id"] for _, j in R._claim(mining=True)] == ["JM1"]
    assert MI.mining_room(R.LEDGER_MINING) == MI.BATCH_MAX


# ------------------------------------------------------------------ k (§4, §10.2)
def test_count_k_mining_and_frozen_k(tmp_path):
    mrows = [{"lane": "mining", "stage": "screen", "rule_id": f"R{i}"} for i in range(5)] + \
            [{"lane": "mining", "stage": "g2-neighbour", "rule_id": "N1"}]
    main = [{"lane": "market logic", "stage": "screen"}] * 49 + [{"lane": "null", "stage": "screen"}] * 9
    kc = MI.count_k_mining(mrows, main)
    assert kc["k"] == 50_000 + 49 and kc["screened_rules"] == 5
    assert MI.count_k_mining(mrows, main, n_drawn=3)["k"] == 5 + 49
    p = str(tmp_path / "K-FROZEN.json")
    with pytest.raises(ValueError, match="not frozen"):
        MI.frozen_k(p)
    MI.freeze_k(mrows, main, p)
    assert MI.frozen_k(p) == 50_049
    with pytest.raises(ValueError, match="frozen once"):
        MI.freeze_k(mrows, main + main, p)


# ------------------------------------------------------------------ window, side rule, fx2015 (§3.3-3.4, §10.1, §10.5)
def _log(n=1500, seed=3, mu=0.2, long_share=0.5, start="2014-11", syms=("EURUSD", "XAUUSD")):
    rng = np.random.default_rng(seed)
    t = np.sort(rng.integers(P.month_ms(start), P.month_ms("2024-12", 1) - 5 * DAY, n)).astype(np.int64)
    side = np.where(rng.random(n) < long_share, 1, -1)
    r = rng.normal(mu, 1.0, n)
    return {"entry_t": t, "exit_t": t + 3_600_000, "side": side, "r_mid": r + 0.02, "r_net_ftmo": r,
            "symbol": np.array([syms[i % len(syms)] for i in range(n)])}


def test_one_window_from_2014_11():
    lg = _log()
    g = MI.judge(lg, k=50_049)
    assert g["luck"]["years"] == 10.168 and abs(g["luck"]["sigma"] / max(1, np.sqrt(g["luck"]["vr"])) - 0.3173) < 1e-4
    assert not g["near_miss"]
    lb = P.luck_bar(50_049, MI.FROM_MS, 1.0)
    assert lb["sigma"] == 0.3173 and abs(lb["bar"] - 0.3173 * 4.7488) < 2e-3
    assert len(P.year_blocks(lg, MI.FROM_MS)) == 10                       # judging and G2 count years from 2014-11
    st = MI.g2(lg, "M3", "A", {}, [], g, ["EURUSD", "XAUUSD"])
    assert st["tests"]["fx2015"]["pass"] in (True, False) and "without_best_year" in st["tests"]


def test_mined_side_rule():
    assert MI.side_tests(_log(long_share=0.5))["long"][0] and MI.side_tests(_log(long_share=0.5))["short"][0]
    s = MI.side_tests(_log(long_share=0.2))
    assert not s["long"][0] and s["short"][0]                               # a side under 25% of trades fails
    one = _log(long_share=1.0)
    assert not MI.side_tests(one)["short"][0]                               # an empty side never passes
    g = MI.judge(one, k=10)
    st = MI.g2(one, "M3", "A", {}, [], g, ["EURUSD", "XAUUSD"])
    assert "short" in st["failed"] and not st["pass"]


def test_mined_fx2015_removes_quarantine_trades_same_k_and_sigma():
    lg = _log()
    q = P.fx_quarantine_mask(lg, every_symbol=True)
    assert q.any()
    out = MI.fx2015_log(lg)
    assert P.n_of(out) == P.n_of(lg) - int(q.sum())
    g = MI.judge(lg, k=500)
    fn = P.stress_g1(g, MI.FROM_MS)
    r = fn(out)
    assert r["luck"] == g["luck"]                                           # same k, sigma, VR and bar


# ------------------------------------------------------------------ the null (§5, §10.3)
def test_null_signs_and_flip():
    assert MI.NULL_REPLICATES == 60
    tab, idx = MI.sign_tables(11, replicates=3, symbols=["EURUSD", "XAUUSD"])
    tab2, _ = MI.sign_tables(11, replicates=3, symbols=["EURUSD", "XAUUSD"])
    assert np.array_equal(tab, tab2) and set(np.unique(tab)) == {-1, 1}
    lg = _log(n=200)
    f0 = MI.flip(lg, tab[0], idx)
    assert np.allclose(np.abs(f0["r_mid"]), np.abs(lg["r_mid"]))
    assert np.allclose(f0["r_mid"] - f0["r_net_ftmo"], lg["r_mid"] - lg["r_net_ftmo"])   # costs unflipped
    d = MI.entry_day(lg["entry_t"]) - MI.DAY0
    same = (lg["symbol"] == lg["symbol"][0]) & (d == d[0])
    assert len(set(np.sign(f0["r_mid"][same] / lg["r_mid"][same]))) == 1   # one sign per (symbol, day)
    lg3 = dict(lg, r_mid=lg["r_mid"] * 2, r_net_ftmo=lg["r_net_ftmo"] * 2)  # another mode / row: same signs
    f3 = MI.flip(lg3, tab[0], idx)
    assert np.array_equal(np.sign(f3["r_mid"] * lg3["r_mid"]), np.sign(f0["r_mid"] * lg["r_mid"]))


def test_null_run_and_zstar(tmp_path):
    paths = []
    for i, mu in enumerate((0.0, 0.3)):
        lg = _log(n=1200, seed=20 + i, mu=mu)
        logs = [{"entry_t": lg["entry_t"][lg["symbol"] == s], "exit_t": lg["exit_t"][lg["symbol"] == s],
                 "side": lg["side"][lg["symbol"] == s], "r_mid": lg["r_mid"][lg["symbol"] == s],
                 "r_net_ftmo": lg["r_net_ftmo"][lg["symbol"] == s]} for s in ("EURUSD", "XAUUSD")]
        p = str(tmp_path / f"c{i}.npz")
        MI.save_compact(p, {m: logs for m in ("M0", "M1", "M2", "M3")}, ["EURUSD", "XAUUSD"])
        paths.append(p)
    out = MI.null_run(paths, null_seed=5, symbols=["EURUSD", "XAUUSD"], replicates=4, workers=2)
    assert out["n_replicates"] == 4 and len(out["replicates"]) == 4
    zs = [r["max_z"] for r in out["replicates"] if r["max_z"] is not None]
    assert out["zstar"] == (round(max(zs) + 0.01, 4) if zs else None)
    assert MI.zstar([{"max_z": None}] * 60) is None                         # nothing passes the non-luck bars: z = z_k
    g = MI.judge(_log(), k=50_049, zstar=9.0)
    assert g["luck"]["bar"] == round(g["luck"]["sigma"] * 9.0, 4)          # z* only raises the bar
    g2 = MI.judge(_log(), k=50_049, zstar=1.0)
    assert g2["luck"]["bar"] == P.luck_bar(50_049, MI.FROM_MS, g2["luck"]["vr"])["bar"]


# ------------------------------------------------------------------ ledger hashes (§2)
def test_ledger_hashes_audit(tmp_path):
    d = tmp_path / "lm"
    d.mkdir()
    (d / "2026-11-20.jsonl").write_text('{"a": 1}\n')
    h = str(tmp_path / "H.md")
    MI.ledger_hashes(str(d), h)
    (d / "2026-11-20.jsonl").write_text('{"a": 1}\n{"a": 2}\n')             # appended: still fine
    assert MI.audit_hashes(str(d), h) == []
    MI.ledger_hashes(str(d), h)
    (d / "2026-11-20.jsonl").write_text('{"a": 9}\n{"a": 2}\n')             # a row rewritten: caught
    assert len(MI.audit_hashes(str(d), h)) == 2


# ------------------------------------------------------------------ the locked open (§10.2)
def test_open_uses_the_frozen_mining_k(tmp_path):
    spec = importlib.util.spec_from_file_location("open_locked", os.path.join(R.REPO, "gatekeeper", "open_locked.py"))
    OL = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(OL)
    kp = str(tmp_path / "K-FROZEN.json")
    MI.freeze_k([], [{"lane": "market logic", "stage": "screen"}] * 49, kp)
    lg = _log(mu=0.25)
    g = MI.judge(lg, k=50_049)
    stored = {"idea_id": "R1", "rule_id": "R1", "route": "mined", "ts": "x", "k": {"k": 50_049}, "g1": {m: g for m in ("M1", "M2", "M3")}}
    chk = OL.mined_recheck(stored, k_path=kp)
    assert chk["k_now"] == chk["k_then"] == 50_049 and all(v["bar_now"] == v["bar_then"] for v in chk["modes"].values())
    rec = OL.guard("R1", "mined", g1_rows=[stored], checks=str(tmp_path / "c.jsonl"), mined=True, k_path=kp)
    assert rec["result"] in ("guard passed", "refused: luck bar") and rec["k_now"] == 50_049
    with pytest.raises(ValueError, match="frozen mining k"):
        OL.mined_recheck(dict(stored, k={"k": 60_000}), k_path=kp)          # a judgement at another k is never re-used


# ------------------------------------------------------------------ cost test order (§10.4)
def test_spread_x2_outside_the_cash_session_only():
    from engine import costs as C, data
    c = C.load()
    base = data.ticks("US500", "2019-03", "2019-03", costs=c)
    x2 = data.ticks("US500", "2019-03", "2019-03", costs=c, spread_mult=2.0, cash_session=["America/New_York", "09:30", "16:00"])
    allh = data.ticks("US500", "2019-03", "2019-03", costs=c, spread_mult=2.0)
    inside = data.in_session(base.t, ["America/New_York", "09:30", "16:00"])
    assert inside.any() and (~inside).any()
    sp0, sp2, spa = base.ask - base.bid, x2.ask - x2.bid, allh.ask - allh.bid
    assert np.allclose(sp2[inside], sp0[inside]) and np.allclose(sp2[~inside], 2 * sp0[~inside])
    assert np.allclose(spa, 2 * sp0) and np.allclose(x2.mid, base.mid)


def test_zero_intent_symbol_writes_a_row(sandbox):
    """Sceptic, SPEC v1 item 4: a mining rule with no entry on a symbol writes its row (all 50,000 rows exist)."""
    d = _def(7, symbols=["XBRUSD", "XTIUSD"])
    _bind(str(sandbox), [("R00009", d)], strategy="tests/fixtures/zero_on_brent.py:intents")
    j = MI.job_for("R00009", d, strategy="tests/fixtures/zero_on_brent.py:intents")
    _queue(j, "JZ")
    assert R.run_batch(workers=2, log=lambda s: None, mining=True) == 1
    row = P.read_ledger(R.LEDGER_MINING)[-1]
    assert row["rule_id"] == "R00009" and row["zero_trade_symbols"] == ["XBRUSD"]


# ------------------------------------------------------------------ sceptic SPEC v2 conditions 1, 3, 4
def test_g2_stress_is_fixed_by_the_def_per_symbol(sandbox):
    """Condition 1: a mixed-route rule's g2-cost2x doubles only its x2-route symbols, each outside its own cash session; any other
    stress, or a cost2x on a rule without an x2 symbol, is refused."""
    d = _def(7, symbols=["EURUSD", "US500", "XAUUSD"], **{"class": "B"})
    _bind(str(sandbox), [("R00001", _def(7)), ("R00005", d)])
    j = R.validate(_job("R00005/x2", d=d, stage="g2-cost2x", parent_rule_id="R00005"), require_committed=False)
    by = j["stress"]["by_symbol"]
    assert by["EURUSD"] == {"spread_mult": 1.0}                                 # G3 route: not doubled
    assert by["US500"] == {"spread_mult": 2.0, "cash_session": ["America/New_York", "09:30", "16:00"]}
    assert by["XAUUSD"] == {"spread_mult": 2.0, "cash_session": ["America/New_York", "08:20", "13:30"]}
    assert R.tick_key(j, "EURUSD") == ("EURUSD", "ftmo", 1.0, None)
    assert R.tick_key(j, "XAUUSD") == ("XAUUSD", "ftmo", 2.0, ("America/New_York", "08:20", "13:30"))
    bad = json.loads(json.dumps(_job("R00005/x2", d=d, stage="g2-cost2x", parent_rule_id="R00005")))
    bad["stress"]["by_symbol"]["EURUSD"] = {"spread_mult": 2.0}
    with pytest.raises(ValueError, match="fixed ones"):
        R.validate(bad, require_committed=False)
    with pytest.raises(ValueError, match="fixed ones"):
        R.validate(_job("R00005/c", d=d, stage="g2-cost", parent_rule_id="R00005", stress={"spread_mult": 1.2}),
                   require_committed=False)
    j = R.validate(_job("R00005/c", d=d, stage="g2-cost", parent_rule_id="R00005"), require_committed=False)
    assert j["stress"]["spread_mult"] == 1.5 and j["stress"]["swap_mult"] == 1.5           # class B: swap x1.5 too
    with pytest.raises(ValueError, match="fixed ones"):
        R.validate(_job("R00001", 7, stress={"spread_mult": 2.0}), require_committed=False)  # a screen row has no stress
    with pytest.raises(ValueError, match="no symbol on the x2 route"):
        R.validate(_job("R00001/x2", 7, stage="g2-cost2x", parent_rule_id="R00001", d=_def(7, symbols=["EURUSD"])),
                   require_committed=False)
    j = R.validate(_job("R00001/nz", 7, stage="g2-noise", parent_rule_id="R00001"), require_committed=False)
    assert j["noise"] == MI.NOISE
    with pytest.raises(ValueError, match="sorted"):
        R.validate(_job("R00005", d=dict(d, symbols=["US500", "EURUSD", "XAUUSD"])), require_committed=False)


def test_bound_checks_spec_numpy_engine_and_null_symbols(sandbox):
    from engine.hash import engine_hash
    open(os.path.join(sandbox, "mining", "SPEC.md"), "w").write("spec v2\n")
    meta = json.load(open(os.path.join(sandbox, "mining", "BOUND.json")))
    meta.update(spec_sha256=hashlib.sha256(b"spec v2\n").hexdigest(), numpy_version=np.__version__, engine_hash=engine_hash(),
                null_symbols=["EURUSD", "XAUUSD"])
    json.dump(meta, open(os.path.join(sandbox, "mining", "BOUND.json"), "w"))
    assert MI.bound()[0]["null_symbols"] == ["EURUSD", "XAUUSD"]
    open(os.path.join(sandbox, "mining", "SPEC.md"), "w").write("spec v2, edited after the draw\n")
    with pytest.raises(ValueError, match="spec_sha256"):
        MI.bound()
    open(os.path.join(sandbox, "mining", "SPEC.md"), "w").write("spec v2\n")
    json.dump(dict(meta, numpy_version="1.0.0"), open(os.path.join(sandbox, "mining", "BOUND.json"), "w"))
    with pytest.raises(ValueError, match="numpy"):
        MI.bound()
    json.dump(dict(meta, engine_hash="000000000000"), open(os.path.join(sandbox, "mining", "BOUND.json"), "w"))
    with pytest.raises(ValueError, match="pinned"):
        MI.bound()
    with pytest.raises(ValueError, match="null_symbols"):
        MI.sign_tables(1, 2)                                                    # never the store listing
    t1, _ = MI.sign_tables(1, 2, ["EURUSD", "XAUUSD"])
    t2, _ = MI.sign_tables(1, 2, ["EURUSD", "XAUUSD"])
    assert np.array_equal(t1, t2)


def test_a_half_written_job_file_is_never_claimed(sandbox):
    """A job file still being written (unparseable) is left in pending by both runners; the next claim takes it whole."""
    os.makedirs(os.path.join(R.QUEUE, "pending"), exist_ok=True)
    half = os.path.join(R.QUEUE, "pending", "JHALF.json")
    open(half, "w").write('{"lane": "mining", "stage": "scr')
    assert R._claim(mining=False) == [] and os.path.exists(half)
    assert R._claim(mining=True) == [] and os.path.exists(half)            # mining waits too (unknown job)
    j = R.validate(_job("R00001", 7), require_committed=False)
    j["job_id"] = "JHALF"
    json.dump(j, open(half, "w"))
    assert R._claim(mining=False) == []                                     # whole now: a mining job, main leaves it
    assert [x["job_id"] for _, x in R._claim(mining=True)] == ["JHALF"]
    p = R.submit.__code__.co_consts                                         # submit writes atomically (tmp + rename)
    assert any(".json.part" in str(c) for c in p)
