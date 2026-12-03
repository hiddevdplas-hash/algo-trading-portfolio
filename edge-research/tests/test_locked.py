"""The locked run mode (engine/locked.py, engine/locked_run.py, portfolio.locked_open's child; DESIGN A22 item 13, A23 item 7).
Synthetic data after 2024 in a temporary store: nothing here reads real locked data, and no real key or basket exists.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_locked.py -q
"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pytest

from engine import costs as C, data, locked as LK, news as NW, portfolio as PF, runner as R, seal as S, store

REPO = PF.REPO
DAY, MIN = 86_400_000, 60_000
OPEN_DATE, UNTIL = "2025-03-14", "2025-03"
TFS = {"m1": 1, "m5": 5, "m10": 10, "m15": 15, "m30": 30, "h1": 60, "h2": 120, "h4": 240}


def ms(day):
    return int(np.datetime64(day, "D").astype("datetime64[ms]").astype(np.int64))


def synth_symbol(root, symbol, seed):
    """A store folder for one symbol: one tick a minute on weekdays, bars of every timeframe from 2023-01, ticks from 2025-01."""
    meta = dict(store.store_meta(symbol, store.RESEARCH_STORE_ROOT))        # static symbol facts only (digits, sizes, swaps)
    sc = 10 ** meta["digits"]
    t = np.arange(ms("2023-01-02"), ms(OPEN_DATE) + DAY, MIN, dtype=np.int64)
    t = t[((t // DAY + 3) % 7) < 5]
    rng = np.random.default_rng(seed)
    px = np.round((1.10 + np.cumsum(rng.normal(0, 0.00005, len(t)))) * sc).astype(np.int64)
    out = os.path.join(root, "store", symbol)
    os.makedirs(os.path.join(out, "ticks"))
    for tf, k in TFS.items():
        g = t // (k * MIN)
        _, first = np.unique(g, return_index=True)
        cols = {"open_ms": g[first] * k * MIN, "open": px[first], "high": np.maximum.reduceat(px, first),
                "low": np.minimum.reduceat(px, first), "close": px[np.r_[first[1:] - 1, len(px) - 1]],
                "tick_volume": np.diff(np.r_[first, len(px)])}
        open(os.path.join(out, f"bars_{tf}.bk"), "wb").write(store.encode_month(cols, level=3))
    months = []
    live = t >= ms("2025-01-01")
    lab = t[live].astype("datetime64[ms]").astype("datetime64[M]").astype(str)
    for m in np.unique(lab):
        k = lab == m
        cols = {"t": t[live][k] + 1, "bid": px[live][k], "spread": np.full(int(k.sum()), 8, np.int64),
                "close100": np.full(int(k.sum()), -1, np.int64)}
        open(os.path.join(out, "ticks", f"{m}.tk"), "wb").write(store.encode_month(cols, level=3))
        months.append(str(m))
    meta["months"] = months if isinstance(meta["months"], list) else {m: {} for m in months}
    json.dump(meta, open(os.path.join(out, "meta.json"), "w"))


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """The gatekeeper's locked path and a stand-in project folder, as they would stand at an open."""
    locked = tmp_path_factory.mktemp("locked-root")
    proj = tmp_path_factory.mktemp("project")
    for i, s_ in enumerate(("EURUSD", "GBPUSD")):
        synth_symbol(str(locked), s_, 10 + i)
    rates = json.load(open(C.RATES_COMMITTED))
    rates["USD"] = rates["USD"] + [["2025-01-29", 4.5]]
    json.dump(rates, open(locked / "policy_rates_locked.json", "w"))
    os.makedirs(locked / "news" / "dates")
    for p in NW.tracked(os.path.join("dates", "*.csv")):
        shutil.copyfile(p, locked / "news" / "dates" / os.path.basename(p))
    os.makedirs(locked / "series")
    key = proj / "keys"
    key.mkdir()
    subprocess.run([S.OPENSSL, "genrsa", "-out", str(key / "t.pem"), "3072"], check=True, capture_output=True)
    subprocess.run([S.OPENSSL, "rsa", "-in", str(key / "t.pem"), "-pubout", "-out", str(key / "t-public.pem")], check=True, capture_output=True)
    (proj / "baskets").mkdir()
    (proj / "gatekeeper").mkdir()
    return locked, proj


def member(k, symbols):
    p = {"seed": 1000 + k, "freq": 900.0, "stop_atr": 2.0, "target_r": 0.0, "hold_h": 24.0}
    return {"idea_id": f"IDEA-49{k:02d}", "card": "tests/fixtures/basket/MEMBER.md", "strategy": "strategies/null_random.py:intents",
            "params": p, "param_steps": {}, "symbols": symbols, "timeframe": "h1", "class": "C", "expected_trades_per_year": 40,
            "null_profile": {"stop_atr": 2.0, "target_r": 0.0, "hold_h": 24.0, "long_share": 0.5}}


def prepare(proj, members, token="t" * 32, passed=True, g2=True, opened=False, key_sha=None, sharpe=0.9, a88=False,
            engine_hash=None, replay=None):
    """Basket file, judged row, G2 rows, registry, per-card null and the opens-log line."""
    for d in ("ledger-portfolio", "queue", "runs"):
        shutil.rmtree(proj / d, ignore_errors=True)                       # a temporary test folder: a fresh ledger per case
    b = {"basket_id": "BASKET-T1", "class": "C", "named_modes": ["M0", "M2"], "members": members}
    bf = proj / "baskets" / "BASKET-T1.json"
    bf.write_text(json.dumps(b))
    sha = PF.file_sha(str(bf))
    led = str(proj / "ledger-portfolio")
    stream = {"sharpe": sharpe, "vr": 1.0, "luck_bar": {"bar": 0.5444}}
    base = PF.append(lambda t, c: {
        "test_id": t, "lane": "basket", "stage": "basket", "basket_id": "BASKET-T1", "ts": "2026-12-03 10:00:00", "pass": passed,
        "basket_file_sha256": sha, "k_b": 1, "modes": ["M0", "M2"], "engine_hash": engine_hash or R.engine_hash(),
        "sigma0_measured": {"M0": 0.31, "M2": 0.31}, "floor": {"M0": 0.5, "M2": 0.5},
        "result": {m: {"actual": dict(stream), "drift_adjusted": dict(stream)} for m in ("M0", "M2")},
        "unscheduled_gap_flats": {m: {"over_1pct_of_trades": False, "over_10pct_of_net_r": bool(a88 and m == "M2")}
                                  for m in ("M0", "M2")},
        "g2_log_tests": {m: {x: True for x in PF.G2_LOG_TESTS} for m in ("M0", "M2")}}, led)["test_id"]
    if replay is not None:                                                # a replay of the research run on the current engine
        PF.append(lambda t, c: {"test_id": t, "lane": "basket", "stage": "replay", "basket_id": "BASKET-T1", "base": base,
                                "engine_hash": R.engine_hash(), "identical": replay}, led)
    if g2:
        for st in PF.STAGES_G2[:-1]:
            PF.append(lambda t, c, st=st: {"test_id": t, "lane": "basket", "stage": st, "basket_id": "BASKET-T1", "base": base, "pass": True}, led)
    (proj / "baskets" / "REGISTRY.json").write_text(json.dumps([{
        "basket_id": "BASKET-T1", "counts_in_k_b": True, "status": "committed",
        "public_key_sha256": key_sha or PF.file_sha(str(proj / "keys" / "t-public.pem"))}]))
    (proj / "baskets" / "BASKET-T1-NULL.json").write_text(json.dumps(
        {"modes": {m: {"floor": {str(k): 0.5 for k in range(1, 11)}} for m in ("M0", "M2")}}))
    (proj / "gatekeeper" / "OPENS.md").write_text("# Opens\n\n- 2027-02-01 BASKET-T1 opening, token " + token + "\n")
    return base


DRIVER = """
import sys
sys.path.insert(0, {repo!r})
from engine import locked as LK, locked_run as LR, portfolio as PF, runner as R, seal as S, store
if __name__ == "__main__":                                 # the runner's workers re-import this file
    assert LK.active() and store.STORE_ROOT.startswith({locked!r}) and store.STORE_ROOT != store.RESEARCH_STORE_ROOT
    PF.REPO, PF.SIZE, S.PUBLIC_KEY = {proj!r}, (2, 20), {pub!r}
    LK.REQUIRE_COMMITTED_OPENS = False                     # this test's opens log is a temporary file
    LR.main(["baskets/BASKET-T1.json", "--workers", "2"] + {extra!r}, require_committed=False)
"""


def run_locked(world, token="t" * 32, basket_id="BASKET-T1", extra=(), until=UNTIL, open_date=OPEN_DATE):
    locked, proj = world
    drv = proj / "driver.py"
    drv.write_text(DRIVER.format(repo=REPO, locked=os.path.realpath(str(locked)), proj=str(proj),
                                 pub=str(proj / "keys" / "t-public.pem"), extra=list(extra)))
    cfg = {"root": str(locked), "until": until, "open_date": open_date, "basket_id": basket_id, "token": token}
    env = dict(os.environ, EDGE_LOCKED=json.dumps(cfg), EDGE_DATA_REPO=str(proj))
    return subprocess.run([sys.executable, str(drv)], capture_output=True, text=True, env=env, cwd=REPO)


def test_the_mode_is_off_in_a_research_process():
    assert not LK.active() and store.STORE_ROOT == store.RESEARCH_STORE_ROOT and NW.LAST == "2024-12-31"
    assert C.RATES_JSON == C.RATES_COMMITTED
    with pytest.raises(ValueError):
        data._month("2025-01")
    with pytest.raises(RuntimeError):
        LK.path("store")
    with pytest.raises(ValueError, match="written only by a locked run"):
        PF.check_row({"lane": "basket", "stage": "locked", "basket_id": "BASKET-T1"})
    with pytest.raises(SystemExit, match="mode is off"):
        from engine import locked_run
        locked_run.main(["baskets/BASKET-T1.json"])


def test_a_research_process_cannot_queue_a_locked_job(tmp_path, monkeypatch):
    monkeypatch.setattr(PF, "REPO", str(tmp_path))
    monkeypatch.setattr(PF, "LEDGER_PORTFOLIO", str(tmp_path / "ledger-portfolio"))
    monkeypatch.setattr(S, "SEALED", str(tmp_path / "runs" / "sealed"))
    monkeypatch.setattr(PF, "SIZE", (2, 20))
    (tmp_path / "baskets").mkdir()
    (tmp_path / "baskets" / "BASKET-T1.json").write_text(json.dumps(
        {"basket_id": "BASKET-T1", "class": "C", "named_modes": ["M0", "M2"], "members": [member(1, ["EURUSD"]), member(2, ["GBPUSD"])]}))
    with pytest.raises(ValueError, match="opened only by engine.portfolio.locked_open"):
        R.validate({"lane": "basket", "stage": "locked", "basket_file": "baskets/BASKET-T1.json"}, require_committed=False)


def test_the_environment_switch_refuses_a_root_inside_the_repo_and_a_wrong_month(tmp_path):
    def start(cfg):
        return subprocess.run([sys.executable, "-c", "from engine import locked"], capture_output=True, text=True, cwd=REPO,
                              env=dict(os.environ, EDGE_LOCKED=json.dumps(cfg)))
    good = {"root": str(tmp_path), "until": "2025-03", "open_date": "2025-03-14", "basket_id": "B", "token": "x" * 32}
    assert start(good).returncode == 0
    for bad in (dict(good, root=os.path.join(REPO, "runs")), dict(good, root=REPO), dict(good, until="2024-12", open_date="2024-12-30"),
                dict(good, open_date="2025-04-01"), dict(good, root=str(tmp_path / "missing")), {k: v for k, v in good.items() if k != "token"}):
        r = start(bad)
        assert r.returncode != 0 and "EDGE_LOCKED" in r.stderr


def test_locked_files_must_agree_with_the_committed_ones_before_2025(tmp_path):
    rates = json.load(open(C.RATES_COMMITTED))
    p = tmp_path / "r.json"
    json.dump(dict(rates, USD=rates["USD"] + [["2025-01-29", 4.5], ["2025-09-17", 4.25]]), open(p, "w"))
    assert len(LK.check_rates(str(p), C.RATES_COMMITTED)) == 64
    changed = [list(x) for x in rates["USD"]]
    changed[3][1] = changed[3][1] + 0.25
    for bad in (dict(rates, USD=changed), dict(rates, USD=rates["USD"][:-1]), {k: v for k, v in rates.items() if k != "EUR"},
                dict(rates, USD=rates["USD"] + [["2025-09-17", 4.25], ["2025-01-29", 4.5]])):
        json.dump(bad, open(p, "w"))
        with pytest.raises(ValueError):
            LK.check_rates(str(p), C.RATES_COMMITTED)
    files = NW.tracked(os.path.join("dates", "*.csv"))
    d = tmp_path / "dates"
    d.mkdir()
    for f in files:
        shutil.copyfile(f, d / os.path.basename(f))
    assert set(LK.check_news(str(d), files)) == {os.path.basename(f) for f in files}
    one = d / os.path.basename(files[0])
    text = one.read_text()
    lines = text.splitlines()
    row = next(i for i, l in enumerate(lines) if l[:4] in ("2020", "2021"))
    one.write_text("\n".join(lines + [lines[row].replace(lines[row][:4], "2025", 1)]) + "\n")     # a 2025 row added: fine
    LK.check_news(str(d), files)
    one.write_text("\n".join(lines[:row] + lines[row + 1:]) + "\n")                              # a pre-2025 row removed
    with pytest.raises(ValueError, match="pre-2025 row"):
        LK.check_news(str(d), files)
    one.write_text(text)
    (d / "EXTRA.csv").write_text(lines[0] + "\n")
    with pytest.raises(ValueError, match="no committed twin"):
        LK.check_news(str(d), files)
    os.rename(d / "EXTRA.csv", tmp_path / "EXTRA.away")
    os.rename(one, tmp_path / "gone.away")
    with pytest.raises(ValueError, match="missing"):
        LK.check_news(str(d), files)


def test_a_locked_run_end_to_end_on_synthetic_2025_data(world):
    locked, proj = world
    base = prepare(proj, [member(1, ["EURUSD", "GBPUSD"]), member(2, ["EURUSD"])])
    out = run_locked(world)
    assert out.returncode == 0, out.stderr[-2000:]
    row = json.loads(out.stdout.strip().splitlines()[-1])
    assert row["stage"] == "locked" and row["base"] == base and row["period"] == ["2025-01", UNTIL] and row["open_date"] == OPEN_DATE
    assert set(row["result"]) == {"M0", "M2"} and "sealed" not in row
    for r in row["result"].values():
        assert set(r) == {"trades", "days", "net_r", "net_r_drift_adjusted", "nw_t", "pass"} and r["trades"] > 20
        assert r["days"] == len([d for d in range(ms("2025-01-01") // DAY, ms(OPEN_DATE) // DAY + 2) if (d + 3) % 7 < 5]) or r["days"] > 50
    assert row["pass"] == all(r["pass"] for r in row["result"].values()) and row["recheck_a11_4"]["pass"] is True
    assert len(row["rates_sha256"]) == 64 and len(row["news_sha256"]) > 3 and row["unscheduled_gap_flats"]["M0"]["over_1pct_of_trades"] is False
    import hashlib
    assert row["token_sha256"] == hashlib.sha256(("t" * 32).encode()).hexdigest() and row["replay"] is None and "t" * 32 not in out.stdout
    text = json.dumps(row)
    assert "IDEA-49" not in text and "EURUSD" not in text
    rows = PF.read(str(proj / "ledger-portfolio"))
    stored = [r for r in rows if r["stage"] == "locked"]
    assert len(stored) == 1 and len(stored[0]["sealed"]) == 4
    files = sorted(os.path.relpath(os.path.join(d, f), proj / "runs") for d, _, fs in os.walk(proj / "runs") for f in fs)
    assert len(files) == 8 and all(f.startswith("sealed/BASKET-T1-locked/") for f in files)      # sealed member files only
    got = S.unpack(S.unseal(proj / stored[0]["sealed"]["member-01-M0"]["file"], proj / stored[0]["sealed"]["member-01-M0"]["key_file"],
                            str(proj / "keys" / "t.pem")))
    assert got["entry_t"].min() >= ms("2025-01-01") and got["exit_t"].max() < ms(OPEN_DATE) + DAY   # trades of the locked period only
    # A25 item 9: the locked process shows no result figure before the sealed files and the row. Everything it prints besides
    # the row itself is a tick-loading line or the one closing line (pass / fail), and the row is its only standard output.
    import re
    assert len(out.stdout.strip().splitlines()) == 1
    err = [l for l in out.stderr.splitlines() if l.strip()]
    loading = re.compile(r"^[A-Z0-9]+ ftmo x1\.0: [\d,]+ ticks 2025-01\.\.2025-03 in shared memory \(\d+ s\), \d+ jobs$")
    closing = re.compile(r"^P\d{8}-\d{5} BASKET-T1 locked: (pass|fail) \(M0, M2\)$")
    assert err and closing.match(err[-1]) and all(loading.match(l) for l in err[:-1]), err
    assert not any(w in out.stderr for w in ("net_r", "nw_t", "sharpe", "trades\"", "drift"))
    assert stored[0]["test_id"] in err[-1]                                # the closing line names a row that is already written
    again = run_locked(world)                                             # one open per basket
    assert again.returncode != 0 and "opened already" in again.stderr


def test_a_locked_run_refuses(world):
    locked, proj = world
    two = [member(1, ["EURUSD"]), member(2, ["GBPUSD"])]
    for kw, setup, match in (
            ({}, dict(passed=False), "no standing judged row that passed"),
            ({}, dict(g2=False), "G2 is not complete and passed"),
            ({"token": "u" * 32}, {}, "open runs only from"),
            ({}, dict(key_sha="0" * 64), "not the one pinned"),
            ({}, dict(sharpe=0.50), "no longer clears the luck bar"),            # A11.4 fails: refused before any member runs
            ({}, dict(a88=True), "crossed an A8.8 line"),
            ({}, dict(engine_hash="000000000000"), "no replay of the research run"),
            ({}, dict(engine_hash="000000000000", replay=False), "no replay of the research run"),
            ({"basket_id": "BASKET-T2"}, {}, "started for BASKET-T2"),
            ({"until": "2025-04", "open_date": "2025-04-10"}, {}, "no ticks for EURUSD")):
        prepare(proj, two, **setup)
        out = run_locked(world, **kw)
        assert out.returncode != 0
        import re
        assert re.search(match, out.stderr), out.stderr[-600:]
    prepare(proj, two)                                                    # an earlier attempt sealed files and wrote no row
    os.makedirs(proj / "runs" / "sealed" / "BASKET-T1-locked")
    (proj / "runs" / "sealed" / "BASKET-T1-locked" / "member-01-M0.enc").write_bytes(b"left over")
    out = run_locked(world)
    assert out.returncode != 0 and "exist without a row" in out.stderr and "not to a re-start" in out.stderr
    prepare(proj, [member(1, ["EURUSD"]), member(2, ["USDJPY"])])        # USDJPY is in the research store, not in the locked one
    out = run_locked(world)
    assert out.returncode != 0 and ("USDJPY" in out.stderr or "member 2" in out.stderr)           # no fall-back to the research store
    base_rows = PF.read(str(proj / "ledger-portfolio"))
    assert not [r for r in base_rows if r["stage"] == "locked"]
    assert not [r for r in PF.read(str(proj / "ledger-portfolio")) if r["stage"] == "locked"]    # none of these spent the open
    prepare(proj, two, engine_hash="000000000000", replay=True)           # the engine changed and an identical replay exists
    out = run_locked(world)
    assert out.returncode == 0, out.stderr[-1500:]
    row = json.loads(out.stdout.strip().splitlines()[-1])
    assert row["replay"] and row["replay"].startswith("P") and "hash_sample" not in row


def test_a_locked_process_runs_nothing_but_its_baskets_locked_job(world):
    locked, proj = world
    code = """
import sys
from engine import runner as R
job = {"idea_id": "N1", "card": "null/PLAN.json", "lane": "null", "stage": "null-screen", "strategy": "strategies/null_random.py:intents",
       "params": {"seed": 1, "freq": 100.0, "stop_atr": 2.0, "target_r": 0.0, "hold_h": 24.0}, "symbols": ["EURUSD"], "timeframe": "h1",
       "period": ["2025-01", "2025-03"], "class": "B", "modes": ["M0"]}
for what, fn in (("validate", lambda: R.validate(job, require_committed=False)), ("run_batch", lambda: R.run_batch(workers=1)),
                 ("run_claimed", lambda: R._run_claimed([("x", dict(job, job_id="J1"))], 1, print))):
    try:
        fn()
        print(what, "ACCEPTED")
    except (ValueError, RuntimeError) as e:
        print(what, "refused:", e)
"""
    cfg = {"root": str(locked), "until": UNTIL, "open_date": OPEN_DATE, "basket_id": "BASKET-T1", "token": "t" * 32}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO,
                         env=dict(os.environ, EDGE_LOCKED=json.dumps(cfg), EDGE_DATA_REPO=str(proj)))
    assert out.returncode == 0, out.stderr[-800:]
    assert "ACCEPTED" not in out.stdout and out.stdout.count("refused:") == 3 and "only its basket's locked job" in out.stdout


def test_the_store_converter_refuses_a_cutoff_after_2024_without_the_opening_guard(tmp_path):
    after = store.CUTOFF_MS + DAY
    with pytest.raises(ValueError, match="open runs only from"):
        store.convert_symbol(str(tmp_path / "no-export"), store_root=str(tmp_path / "out"), cutoff_ms=after)
    with pytest.raises(ValueError, match="open runs only from"):
        store.convert_symbol(str(tmp_path / "no-export"), store_root=str(tmp_path / "out"), cutoff_ms=after, basket_id="BASKET-T1",
                             token="x" * 32)                              # no such opening line in gatekeeper/OPENS.md
    assert not os.path.exists(tmp_path / "out")
    with pytest.raises(FileNotFoundError):                               # a research conversion (cutoff 2025-01-01) is not guarded
        store.convert_symbol(str(tmp_path / "no-export"), store_root=str(tmp_path / "out2"))


def test_no_engine_file_names_the_locked_cftc_folder_or_reads_exports():
    """The locked CFTC zips and the raw exports are the gatekeeper's: no engine module may hold their paths (a locked run reads
    only what lies under the root it is given)."""
    eng = os.path.join(REPO, "engine")
    for f in sorted(os.listdir(eng)):
        if f.endswith(".py"):
            text = open(os.path.join(eng, f), encoding="utf-8").read()
            assert "cftc-cot-locked" not in text, f
    for f in ("locked.py", "locked_run.py", "portfolio.py", "menu.py", "basket.py", "daily.py", "seal.py", "gaps.py"):
        assert "cAlgo/Exports" not in open(os.path.join(eng, f), encoding="utf-8").read(), f
