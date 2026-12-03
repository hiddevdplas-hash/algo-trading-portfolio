"""End-to-end rehearsal of the gatekeeper's locked open (gatekeeper/open_locked.py, basket mode), so that its first execution is
never the real open (sceptic, 2026-11-29). Everything is synthetic and temporary:

  - a clone of this repository in a temporary folder (with the working tree's engine and script laid over it and committed
    there), so the script's git commits, its opens log and its ledger are the clone's, never the project's;
  - a synthetic raw export folder (random-walk prices to a week AFTER the rehearsal's open date, to see the cutoff work), from
    which the script itself builds the locked store with engine.store.convert_symbol;
  - ten null members (strategies/null_random.py) on two symbols; a stand-in judged row and G2 rows; a throwaway sealing key.
No real export, no real locked data, no real basket and not the user's key are touched; nothing is pushed anywhere.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_open_locked_rehearsal.py -q        (about a minute)
"""
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from engine import costs as C, news as NW, seal as S, store

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY, MIN = 86_400_000, 60_000
OPEN_DATE = "2025-03-14"
SYMS = ("EURUSD", "GBPUSD")
TFS = {"m1": 1, "m5": 5, "m10": 10, "m15": 15, "m30": 30, "h1": 60, "h2": 120, "h4": 240}
BID = "BASKET-T1"


def ms(day):
    return int(np.datetime64(day, "D").astype("datetime64[ms]").astype(np.int64))


def sh(cwd, *cmd, check=True, **kw):
    return subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True, check=check, **kw)


def git(cwd, *args, check=True):
    return sh(cwd, "git", *args, check=check)


def synth_export(root, symbol, seed):
    """A raw export folder as engine.store.convert_symbol reads it: meta.json, bars_<tf>.csv.gz, ticks.csv.gz. One price a
    minute on weekdays, bars from 2024-07, ticks from 2024-12, both to 2025-03-21: a week past the rehearsal's open date."""
    d = os.path.join(root, f"{symbol}_m5_20140119")
    os.makedirs(d)
    t = np.arange(ms("2024-07-01"), ms("2025-03-22"), MIN, dtype=np.int64)
    t = t[((t // DAY + 3) % 7) < 5]
    px = np.round(1.10 + np.cumsum(np.random.default_rng(seed).normal(0, 0.00005, len(t))), 5)
    for tf, k in TFS.items():
        g = t // (k * MIN)
        _, first = np.unique(g, return_index=True)
        pd.DataFrame({"open_ms": g[first] * k * MIN, "open": px[first], "high": np.maximum.reduceat(px, first),
                      "low": np.minimum.reduceat(px, first), "close": px[np.r_[first[1:] - 1, len(px) - 1]],
                      "tick_volume": np.diff(np.r_[first, len(px)])}).to_csv(os.path.join(d, f"bars_{tf}.csv.gz"), index=False,
                                                                           compression="gzip", float_format="%.5f")
    live = t >= ms("2024-12-02")
    pd.DataFrame({"time_ms": t[live] + 1, "bid": px[live], "ask": np.round(px[live] + 0.00008, 5),
                  "till_close_100ns": -1}).to_csv(os.path.join(d, "ticks.csv.gz"), index=False, compression="gzip",
                                                  float_format="%.5f")
    json.dump({"symbol": symbol, "digits": 5, "tick_size": 1e-05, "pip_size": 0.0001, "lot_size": 100000.0,
               "base_asset": symbol[:3], "quote_asset": symbol[3:], "conversion_symbol": None, "conversion_inverted": False,
               "swap_long": -0.8, "swap_short": 0.13, "chart_timeframe": "m5", "atr_length": 14, "market_hours": [],
               "symbol_properties": {"SwapCalculationType": "Pips", "Swap3DaysRollover": "Wednesday", "Commission": "30",
                                     "CommissionType": "UsdPerMillionUsdVolume"},
               "last_tick_ms": str(int(t[-1]))}, open(os.path.join(d, "meta.json"), "w"))   # a string of ms, as in the real exports


def member(k, syms=SYMS):
    p = {"seed": 2000 + k, "freq": 700.0, "stop_atr": 2.0, "target_r": 0.0, "hold_h": 24.0}
    return {"idea_id": f"IDEA-48{k:02d}", "card": "tests/fixtures/basket/MEMBER.md", "strategy": "strategies/null_random.py:intents",
            "params": p, "param_steps": {}, "symbols": [syms[k % 2]], "timeframe": "h1", "class": "C", "expected_trades_per_year": 40,
            "null_profile": {"stop_atr": 2.0, "target_r": 0.0, "hold_h": 24.0, "long_share": 0.5}}


@pytest.fixture(scope="module")
def outside(tmp_path_factory):
    """The gatekeeper-only side, built once: the synthetic exports, the inputs folder and a throwaway sealing key."""
    out = tmp_path_factory.mktemp("rehearsal-outside")
    keys = out / "keys"
    keys.mkdir()
    sh(str(keys), S.OPENSSL, "genrsa", "-out", "t.pem", "3072")
    sh(str(keys), S.OPENSSL, "rsa", "-in", "t.pem", "-pubout", "-out", "t-public.pem")
    exports = out / "exports"
    for i, s_ in enumerate(SYMS):
        synth_export(str(exports), s_, 30 + i)
    inputs = out / "inputs"
    (inputs / "news").mkdir(parents=True)
    rates = json.load(open(C.RATES_COMMITTED))
    json.dump(dict(rates, USD=rates["USD"] + [["2025-01-29", 4.5]]), open(inputs / "policy_rates_locked.json", "w"))
    shutil.copytree(os.path.join(REPO, "news", "dates"), inputs / "news" / "dates")
    return {"out": out, "exports": str(exports), "inputs": str(inputs), "private_key": str(keys / "t.pem"),
            "public_key": str(keys / "t-public.pem")}


def make_stage(tmp_path_factory, outside, name, syms=SYMS, judged_row=True, period=None):
    """A temporary project for one scenario: a clone with the working tree's code, the throwaway key, a stand-in basket with its
    registry entry and per-card null, and (judged_row) a stand-in judged row with its G2 rows. period: a shorter research period
    in the clone's thresholds, for the scenario that really runs a judged job and a replay."""
    work = tmp_path_factory.mktemp("rehearsal-" + name)
    clone = str(work / "repo")
    git(REPO, "clone", "--local", "-q", REPO, clone)
    changed = [p for p in git(REPO, "ls-files", "-m", "-o", "--exclude-standard", "--", "engine", "gatekeeper/open_locked.py",
                              "strategies", "tests/fixtures", "news").stdout.split("\n") if p and os.path.isfile(os.path.join(REPO, p))]
    for p in changed:
        os.makedirs(os.path.dirname(os.path.join(clone, p)), exist_ok=True)
        shutil.copyfile(os.path.join(REPO, p), os.path.join(clone, p))
    if period:
        tp = os.path.join(clone, "engine", "thresholds.json")
        th = json.load(open(tp))
        th["a22"]["period"] = list(period)
        json.dump(th, open(tp, "w"), indent=1)
        changed.append("engine/thresholds.json")
    if changed:
        git(clone, "add", "--", *changed)
        git(clone, "commit", "-q", "-m", "rehearsal: the working tree's code")
    shutil.copyfile(outside["public_key"], os.path.join(clone, "engine", "seal", "public.pem"))     # never the user's key
    key_sha = hashlib.sha256(open(outside["public_key"], "rb").read()).hexdigest()
    th_sha = hashlib.sha256(open(os.path.join(clone, "engine", "thresholds.json"), "rb").read()).hexdigest()
    b = os.path.join(clone, "baskets")
    os.makedirs(b, exist_ok=True)
    basket = {"basket_id": BID, "class": "C", "named_modes": ["M0", "M2"], "members": [member(k, syms) for k in range(10)]}
    json.dump(basket, open(os.path.join(b, BID + ".json"), "w"), indent=1)
    open(os.path.join(b, BID + ".md"), "w").write("# BASKET-T1: a rehearsal stand-in, null members only\n")
    reg_path = os.path.join(b, "REGISTRY.json")
    reg = json.load(open(reg_path)) if os.path.isfile(reg_path) else []
    reg.append({"basket_id": BID, "commit": "rehearsal", "counts_in_k_b": True, "status": "committed", "thresholds_sha256": th_sha,
                "public_key_sha256": key_sha})
    json.dump(reg, open(reg_path, "w"), indent=1)
    file_sha = hashlib.sha256(open(os.path.join(b, BID + ".json"), "rb").read()).hexdigest()
    k_now = sum(1 for e in reg if e["counts_in_k_b"])
    json.dump({"basket_file_sha256": file_sha, "modes": {m: {"sigma0_measured": 0.31, "floor": {str(k): 0.5 for k in range(1, 11)}}
                                                         for m in ("M0", "M2")}}, open(os.path.join(b, BID + "-NULL.json"), "w"))
    git(clone, "add", "--", "baskets")
    git(clone, "commit", "-q", "-m", "rehearsal: the stand-in basket")
    commit_of = lambda p: git(clone, "log", "-1", "--format=%H", "--", p).stdout.strip()   # noqa: E731
    eh = sh(clone, sys.executable, "-m", "engine.hash").stdout.strip()
    if judged_row:                                                      # stand-ins: a real judged run needs ten years of ticks
        stream = {"sharpe": 2.0, "vr": 1.0, "luck_bar": {"bar": 0.9}}
        rows = [{"test_id": "P20261201-00001", "lane": "basket", "stage": "basket", "basket_id": BID, "ts": "2026-12-01 10:00:00",
                 "pass": True, "basket_file_sha256": file_sha, "basket_file_commit": commit_of(f"baskets/{BID}.json"),
                 "null_commit": commit_of(f"baskets/{BID}-NULL.json"), "k_b": k_now, "modes": ["M0", "M2"], "engine_hash": eh,
                 "sigma0_measured": {"M0": 0.31, "M2": 0.31}, "floor": {"M0": 0.5, "M2": 0.5},
                 "result": {m: {"actual": dict(stream), "drift_adjusted": dict(stream)} for m in ("M0", "M2")},
                 "unscheduled_gap_flats": {m: {"over_1pct_of_trades": False, "over_10pct_of_net_r": False} for m in ("M0", "M2")},
                 "g2_log_tests": {m: {x: True for x in ("top5_trades", "fx2015", "long_short", "best_symbol")} for m in ("M0", "M2")}}]
        rows += [{"test_id": f"P20261201-{k + 2:05d}", "lane": "basket", "stage": st, "basket_id": BID, "base": "P20261201-00001",
                  "pass": True} for k, st in enumerate(("g2-noise", "g2-cost", "g2-swap0", "g2-neighbours-up", "g2-neighbours-down"))]
        os.makedirs(os.path.join(clone, "ledger-portfolio"), exist_ok=True)
        open(os.path.join(clone, "ledger-portfolio", "2026-12-01.jsonl"), "w").write("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
        git(clone, "add", "--", "ledger-portfolio")
        git(clone, "commit", "-q", "-m", "rehearsal: the stand-in judged row and G2 rows")
    root = work / "outside" / "locked-root"                             # outside the clone's parent? no: see below
    root = tmp_path_factory.mktemp("rehearsal-root-" + name) / "locked-root"
    driver = work / "driver.py"                                         # beside the clone, not in it
    driver.write_text(f"""
import importlib.util, os, sys
sys.path.insert(0, {clone!r})
from engine import store
store.RAW_ROOT = os.environ.get("REHEARSAL_EXPORTS", {outside["exports"]!r})     # the synthetic exports stand in for ~/cAlgo/Exports
spec = importlib.util.spec_from_file_location("open_locked", {os.path.join(clone, "gatekeeper", "open_locked.py")!r})
OL = importlib.util.module_from_spec(spec)
spec.loader.exec_module(OL)
if os.environ.get("REHEARSAL_DIE_AFTER_ROW"):               # the script dies between the row and the result line
    def die(*a, **k):
        raise KeyboardInterrupt("rehearsal: killed after the row")
    OL._result_and_seal = die
if __name__ == "__main__":
    OL.main(sys.argv[1:])
""")
    return {"clone": clone, "root": str(root), "inputs": outside["inputs"], "driver": str(driver),
            "private_key": outside["private_key"], "exports": outside["exports"], "engine_hash": eh}


@pytest.fixture(scope="module")
def stage(tmp_path_factory, outside):
    return make_stage(tmp_path_factory, outside, "open")


def run(stage, *extra, env=None, args=None):
    sceptic = "gatekeeper/sceptic/2026-11-29-ladder-sim-open-locked.md"         # any committed report stands in for gate 2's
    e = {k: v for k, v in os.environ.items() if k not in ("EDGE_LOCKED", "EDGE_DATA_REPO")}
    e.update(env or {})
    args = args if args is not None else ["--open-date", OPEN_DATE, "--root", stage["root"], "--inputs", stage["inputs"],
                                          "--sceptic", sceptic, "--user-go", "rehearsal: go"]
    return subprocess.run([sys.executable, stage["driver"], BID, *args, *extra], cwd=stage["clone"], capture_output=True, text=True,
                          env=e)


def basket_lines(stage):
    return [l.split("|")[3].strip() for l in opens(stage).split("\n") if f"| {BID} |" in l]


def locked_rows(stage):
    d = os.path.join(stage["clone"], "ledger-portfolio")
    return [r for f in sorted(os.listdir(d)) if f.endswith(".jsonl") for r in map(json.loads, (x for x in open(os.path.join(d, f)) if x.strip()))
            if r["stage"] == "locked"]


def broken_exports(outside, tmp_path_factory, name):
    """The synthetic exports with one tick file that is no gzip file: the store build fails after the opening line."""
    d = tmp_path_factory.mktemp("rehearsal-broken-" + name) / "exports"
    shutil.copytree(outside["exports"], d)
    open(os.path.join(d, f"{SYMS[1]}_m5_20140119", "ticks.csv.gz"), "wb").write(b"not a gzip file")
    return str(d)


def opens(stage):
    return open(os.path.join(stage["clone"], "gatekeeper", "OPENS.md"), encoding="utf-8").read()


def test_rehearsal_dry_check_reads_and_writes_nothing(stage):
    before, head = opens(stage), git(stage["clone"], "rev-parse", "HEAD").stdout
    out = run(stage, "--dry-check")
    assert out.returncode == 0, (out.stdout[-1500:], out.stderr[-1500:])
    assert "dry check passed" in out.stdout and opens(stage) == before and git(stage["clone"], "rev-parse", "HEAD").stdout == head
    assert not os.path.exists(stage["root"])                              # no locked store before the opening line


def test_rehearsal_the_whole_open(stage):
    clone = stage["clone"]
    head = git(clone, "rev-parse", "HEAD").stdout.strip()
    out = run(stage)
    assert out.returncode == 0, (out.stdout[-2500:], out.stderr[-2500:])
    # the opens log: an opening line with a token, then a result line; both committed, in that order, after the old head
    lines = [l for l in opens(stage).split("\n") if f"| {BID} |" in l]
    assert [("| opening |" in l, "| result |" in l) for l in lines] == [(True, False), (False, True)]
    token = lines[0].split("token ")[1].split(" ")[0].strip("|").strip()
    assert len(token) == 32 and git(clone, "status", "--porcelain", "--", "gatekeeper/OPENS.md").stdout == ""
    log = git(clone, "log", "--format=%s", f"{head}..HEAD").stdout.strip().split("\n")
    assert log[-1].endswith("opening line") and any("result" in s for s in log) and any("ledger-portfolio row" in s for s in log)
    # the row: one, stage locked, committed; basket-level figures; the token only as its hash
    rows = [json.loads(x) for f in sorted(os.listdir(os.path.join(clone, "ledger-portfolio"))) if f.endswith(".jsonl")
            for x in open(os.path.join(clone, "ledger-portfolio", f)) if x.strip()]
    locked = [r for r in rows if r["stage"] == "locked"]
    dirty = [l for l in git(clone, "status", "--porcelain", "--", "ledger-portfolio").stdout.split("\n") if l and not l.endswith(".lock")]
    assert len(locked) == 1 and dirty == []                               # the row's file is committed (the lock file is git-ignored)
    row = locked[0]
    assert row["open_date"] == OPEN_DATE and row["period"] == ["2025-01", "2025-03"] and set(row["result"]) == {"M0", "M2"}
    assert row["token_sha256"] == hashlib.sha256(token.encode()).hexdigest() and token not in json.dumps(row)
    assert all(r["trades"] > 30 and set(r) == {"trades", "days", "net_r", "net_r_drift_adjusted", "nw_t", "pass"} for r in row["result"].values())
    assert ("not failed" if row["pass"] else "failed") in lines[1] and row["test_id"] in lines[1]
    assert "locked open done" in out.stdout and "IDEA-48" not in out.stdout and "EURUSD" not in json.dumps({k: v for k, v in row.items() if k != "sealed"})
    # sealed member files: ten members x two modes, in the basket's one locked folder, and they open with the throwaway key
    sealed = os.path.join(clone, "runs", "sealed", f"{BID}-locked")
    assert len(os.listdir(sealed)) == 40 and len(row["sealed"]) == 20
    rec = row["sealed"]["member-01-M0"]
    got = S.unpack(S.unseal(os.path.join(clone, rec["file"]), os.path.join(clone, rec["key_file"]), stage["private_key"]))
    assert got["entry_t"].min() >= ms("2025-01-01") and got["exit_t"].max() < ms(OPEN_DATE) + DAY
    # the locked store the script built: nothing after the open date, although the exports ran a week longer
    for s_ in SYMS:
        root = os.path.join(stage["root"], "store")
        meta = store.store_meta(s_, root)
        assert max(meta["months"]) == "2025-03" and min(meta["months"]) == "2024-12"
        tk = store.load_ticks(s_, "2024-12", "2025-03", root)
        assert tk.t.max() < ms(OPEN_DATE) + DAY and tk.t.max() >= ms(OPEN_DATE)
        b = store.load_bars(s_, "bars_h1", root)
        assert b["open_ms"].max() + 3_600_000 <= ms(OPEN_DATE) + DAY
    assert os.path.isfile(os.path.join(stage["root"], "policy_rates_locked.json")) and os.listdir(os.path.join(stage["root"], "news", "dates"))
    # the store sealed after the open; the plain folders are left for the user to move (nothing is deleted)
    arch = os.path.join(os.path.dirname(stage["root"]), f"{BID}-locked-store.tar.enc")
    assert os.path.getsize(arch) > 100_000 and os.path.getsize(arch + ".key") == 384 and os.path.isdir(stage["root"])
    # nothing left the clone: the project's own opens log, ledger and sealed folder are untouched by the rehearsal
    assert BID not in open(os.path.join(REPO, "gatekeeper", "OPENS.md"), encoding="utf-8").read()
    assert not os.path.isdir(os.path.join(REPO, "runs", "sealed", f"{BID}-locked"))


def test_rehearsal_a_second_open_is_refused(stage):
    before = opens(stage)
    out = run(stage)
    assert out.returncode != 0 and "REFUSED" in (out.stdout + out.stderr) and "already opened" in (out.stdout + out.stderr)
    assert opens(stage) == before


def test_rehearsal_abort_after_the_opening_line_then_the_one_restart(tmp_path_factory, outside):
    st = make_stage(tmp_path_factory, outside, "abort")
    bad = broken_exports(outside, tmp_path_factory, "a")
    out = run(st, env={"REHEARSAL_EXPORTS": bad})
    assert out.returncode == 2 and "ABORTED" in out.stdout and "No row was written" in out.stdout, (out.stdout[-1500:], out.stderr[-800:])
    assert basket_lines(st) == ["opening", "aborted"] and "row written: no" in opens(st) and locked_rows(st) == []
    assert git(st["clone"], "status", "--porcelain", "--", "gatekeeper/OPENS.md").stdout == ""       # the abort is committed
    assert not any(w in out.stdout for w in ("net_r", "nw_t", "sharpe"))                           # no figure is shown
    assert not os.path.isdir(os.path.join(st["clone"], "runs", "sealed", f"{BID}-locked"))
    again = run(st)                                                       # without a crash note: refused
    assert again.returncode != 0 and "--restart-after-crash" in (again.stdout + again.stderr) and basket_lines(st) == ["opening", "aborted"]
    ok = run(st, "--restart-after-crash", "19:40 rehearsal: one tick file of the export was unreadable; export replaced")
    assert ok.returncode == 0, (ok.stdout[-2000:], ok.stderr[-1500:])
    assert basket_lines(st) == ["opening", "aborted", "crash note", "opening", "result"]
    rows = locked_rows(st)
    token = [l for l in opens(st).split("\n") if "| opening |" in l][-1].split("token ")[1].split(" ")[0]
    assert len(rows) == 1 and rows[0]["token_sha256"] == hashlib.sha256(token.encode()).hexdigest()     # the second, fresh token
    assert len(os.listdir(os.path.join(st["clone"], "runs", "sealed", f"{BID}-locked"))) == 40


def test_rehearsal_a_second_crash_goes_to_the_user(tmp_path_factory, outside):
    st = make_stage(tmp_path_factory, outside, "twice")
    bad = broken_exports(outside, tmp_path_factory, "b")
    assert run(st, env={"REHEARSAL_EXPORTS": bad}).returncode == 2
    assert run(st, "--restart-after-crash", "rehearsal: first crash", env={"REHEARSAL_EXPORTS": bad}).returncode == 2
    assert basket_lines(st) == ["opening", "aborted", "crash note", "opening", "aborted"]
    third = run(st, "--restart-after-crash", "rehearsal: second crash")
    assert third.returncode != 0 and "second crash" in (third.stdout + third.stderr) and locked_rows(st) == []
    assert basket_lines(st) == ["opening", "aborted", "crash note", "opening", "aborted"]         # nothing more was opened


def test_rehearsal_finish_when_the_script_died_after_the_row(tmp_path_factory, outside):
    st = make_stage(tmp_path_factory, outside, "finish")
    died = run(st, env={"REHEARSAL_DIE_AFTER_ROW": "1"})
    assert died.returncode != 0 and basket_lines(st) == ["opening"] and len(locked_rows(st)) == 1      # a row, no result line
    again = run(st)                                                       # a plain new open is refused: the basket has its row
    assert again.returncode != 0 and "already opened" in (again.stdout + again.stderr)
    fin = run(st, args=["--finish", "--root", st["root"], "--inputs", st["inputs"]])
    assert fin.returncode == 0, (fin.stdout[-1500:], fin.stderr[-1500:])
    assert basket_lines(st) == ["opening", "result"] and locked_rows(st)[0]["test_id"] in opens(st)
    dirty = [l for l in git(st["clone"], "status", "--porcelain", "--", "ledger-portfolio", "gatekeeper/OPENS.md").stdout.split("\n")
             if l and not l.endswith(".lock")]
    assert dirty == [] and os.path.isfile(os.path.join(os.path.dirname(st["root"]), f"{BID}-locked-store.tar.enc"))
    twice = run(st, args=["--finish", "--root", st["root"], "--inputs", st["inputs"]])
    assert twice.returncode != 0 and "REFUSED" in (twice.stdout + twice.stderr)


def test_rehearsal_replay_on_a_changed_engine(tmp_path_factory, outside):
    """A real judged run in the clone (two months of research ticks, ten null members), then an engine change, then the
    script's --replay: "identical: yes". Then a judged row that differs in one figure: "identical: no"."""
    syms = ("EURUSD", "AUDUSD")                                           # both have a cached gap scan in runs/_gapcheck
    st = make_stage(tmp_path_factory, outside, "replay", syms=syms, judged_row=False, period=("2024-01", "2024-02"))
    clone = st["clone"]
    os.makedirs(os.path.join(clone, "runs", "_gapcheck"))
    for s_ in syms:
        shutil.copyfile(os.path.join(REPO, "runs", "_gapcheck", s_ + ".json"), os.path.join(clone, "runs", "_gapcheck", s_ + ".json"))
    code = """
import json, sys
sys.path.insert(0, ".")
from engine import portfolio as PF, runner as R
if __name__ == "__main__":
    job = R.validate({"lane": "basket", "stage": "basket", "basket_file": "baskets/BASKET-T1.json"}, True)
    job["job_id"] = "JREH1"
    import os
    os.makedirs(os.path.join(R.QUEUE, "pending"), exist_ok=True)
    json.dump(job, open(os.path.join(R.QUEUE, "pending", "JREH1.json"), "w"))
    print("done", R.run_batch(workers=4, log=lambda s: None))
"""
    judge = os.path.join(os.path.dirname(clone), "judge.py")
    open(judge, "w").write(code)
    env = {k: v for k, v in os.environ.items() if k not in ("EDGE_LOCKED", "EDGE_DATA_REPO")}
    j = subprocess.run([sys.executable, judge], cwd=clone, capture_output=True, text=True, env=env)
    assert j.returncode == 0 and "done 1" in j.stdout, (j.stdout[-800:], j.stderr[-2500:])
    led = os.path.join(clone, "ledger-portfolio")
    f = os.path.join(led, sorted(x for x in os.listdir(led) if x.endswith(".jsonl"))[0])
    base = json.loads(open(f).read().splitlines()[0])
    assert base["stage"] == "basket" and base["engine_hash"] == st["engine_hash"] and base["pass"] is False
    open(f, "w").write(json.dumps(dict(base, **{"pass": True}), sort_keys=True) + "\n")     # a stand-in for "passed item 9"
    with open(os.path.join(clone, "engine", "menu.py"), "a") as fh:
        fh.write("\n# rehearsal: an engine change after the judged run\n")
    git(clone, "add", "--", "ledger-portfolio", "engine/menu.py")
    git(clone, "commit", "-q", "-m", "rehearsal: the judged row; an engine change after it")
    assert sh(clone, sys.executable, "-m", "engine.hash").stdout.strip() != base["engine_hash"]
    rp = run(st, args=["--replay"])
    assert rp.returncode == 0 and "identical: yes" in rp.stdout, (rp.stdout[-800:], rp.stderr[-2500:])
    rows = [json.loads(x) for x in open(f) if x.strip()]
    rep = [r for r in rows if r["stage"] == "replay"]
    assert len(rep) == 1 and rep[0]["identical"] is True and "result" not in rep[0] and rep[0]["base"] == base["test_id"]
    assert not any(w in rp.stdout for w in ("net_r", "sharpe"))
    twice = run(st, args=["--replay"])                                    # one replay per engine hash
    assert twice.returncode != 0 and "already replayed" in (twice.stdout + twice.stderr)
