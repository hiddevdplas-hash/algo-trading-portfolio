"""Judging driver for mining sweep 1 (DESIGN A15 §3.2, §3.3, §4; the sceptic's condition 2 of 2026-11-23,
`gatekeeper/sceptic/2026-11-23-mining-null.md`). Engine owner; run by the gatekeeper after the go.

What it does, in this order:
  1. checks: the checkout it runs from is the bound engine (`BOUND.json` `engine_hash`); `mining/K-FROZEN.json` exists (the frozen k);
     `mining/NULL-SWEEP1.json` is the 60-replicate null of the same engine; every `ledger-mining/` file equals its last line in
     `mining/LEDGER-HASHES.md`; the ledger holds exactly 50,000 screen rows, one per bound rule; the compact manifest has the
     committed SHA-256 and names the same 50,000 test ids;
  2. per rule: the `compact.npz` is hashed and compared with the manifest BEFORE it is read;
  3. **the screen first (A15 §3.2):** `pipeline.is_green` on the M0 net R at FTMO costs, the same function the null used
     (`mining.null_statistic`). A rule that is not green on M0 is never judged and never eligible;
  4. a green rule is judged by `mining.judge_row` at the frozen k with z = max(z_k, z*): every G1 bar and the mining luck bar,
     window from 2014-11, modes M1-M3 decide eligibility, no near miss;
  5. writes the judged (green) rules to `runs/mining/g1.jsonl` (inside the firewall, git-ignored) and **counts only** to
     `mining/JUDGE-SWEEP1.json`; prints counts only (A15 §6.1). Both outputs are written once: an existing file is never overwritten.

Which checkout judges: the PINNED one (engine c62d07775e5d), the code the rows and the null were made with. Rows' `run_path` is
relative to the pin. This file lives in main; the pin supplies `engine/`:

  cd "<pin>" && EDGE_DATA_REPO="<main Edge Research folder>" ~/.venvs/fastbt/bin/python "<main>/mining/judge_sweep1.py" --check
  cd "<pin>" && EDGE_DATA_REPO="<main Edge Research folder>" ~/.venvs/fastbt/bin/python "<main>/mining/judge_sweep1.py"

`--check` does steps 1 and 2 only (every file hashed against the manifest): it reads no trade array and judges nothing.
"""
import argparse
import gzip
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from statistics import NormalDist

if os.getcwd() not in sys.path:
    sys.path.insert(0, os.getcwd())                                   # engine/ comes from the checkout the driver is run in

from engine import hash as H                                          # noqa: E402
from engine import mining as MN                                       # noqa: E402
from engine import pipeline as P                                      # noqa: E402

MANIFEST_SHA256 = "4622d6eeeb3d23759ffff424954b32c168d356e8877599eec13bf9a6cf013d12"   # sorted lines "<test_id> <sha256>", "\n"-joined
MODES = ("M1", "M2", "M3")
BARS = ("hold_time", "trades", "profit_factor", "years_positive", "luck")


# ------------------------------------------------------------------ checks before any trade array is read
def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(path, expect_sha=MANIFEST_SHA256):
    """{test_id: sha256 of its compact.npz}; refuses a manifest whose own hash is not the committed one."""
    lines = sorted(x for x in gzip.open(path, "rt").read().split("\n") if x.strip())
    got = hashlib.sha256("\n".join(lines).encode()).hexdigest()
    if got != expect_sha:
        raise ValueError(f"compact manifest hash {got[:16]} is not the committed {expect_sha[:16]}")
    out = dict(x.split() for x in lines)
    if len(out) != len(lines):
        raise ValueError("compact manifest: a test id appears twice")
    return out


def check_ledger_hashes(ledger_dir, hashes_md):
    """Every ledger-mining file must equal, in full, its LAST recorded (bytes, sha256); no unrecorded file. Returns the file count."""
    last = {}
    for line in open(hashes_md):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 4 and c[2].isdigit():
            last[c[1]] = (int(c[2]), c[3])
    files = sorted(f for f in os.listdir(ledger_dir) if f.endswith(".jsonl"))
    if set(files) != set(last):
        raise ValueError(f"ledger-mining files and LEDGER-HASHES.md differ: {sorted(set(files) ^ set(last))}")
    for f in files:
        p = os.path.join(ledger_dir, f)
        if os.path.getsize(p) != last[f][0] or file_sha(p) != last[f][1]:
            raise ValueError(f"ledger-mining/{f} is not the recorded file (LEDGER-HASHES.md)")
    return len(files)


def screen_rows(ledger_dir, bound):
    """The sweep's screen rows, cut to what judging needs. Exactly one row per bound rule, all at the bound engine hash."""
    rows = [r for r in P.read_ledger(ledger_dir) if MN.is_mining(r) and r.get("stage") == MN.SCREEN_STAGE]
    if any(r.get("supersedes") for r in rows):
        raise ValueError("a mining screen row supersedes another: not the one-row-per-rule sweep")
    if any(r.get("engine_hash") != bound["engine_hash"] for r in rows):
        raise ValueError("a mining screen row was not made at the bound engine hash")
    ids = [r["rule_id"] for r in rows]
    if len(rows) != bound["n_rules"] or len(set(ids)) != bound["n_rules"]:
        raise ValueError(f"{len(rows)} screen rows, {len(set(ids))} distinct rules; the bound list has {bound['n_rules']}")
    return [{"rule_id": r["rule_id"], "test_id": r["test_id"], "run_path": r["run_path"]} for r in rows]


# ------------------------------------------------------------------ one rule
def screen_green(logs):
    """A15 §3.2: the §6.3 green test on M0 at FTMO costs. The same call as the null's gate (mining.null_statistic)."""
    return bool(P.is_green(logs["M0"]["r_net_ftmo"]))


def judge_one(row, sha, k, zstar, data_repo, check_only=False):
    """One rule: verify its compact file, then the screen, then (green only) the judgement. Not green: never judged, never eligible."""
    path = os.path.join(data_repo, row["run_path"], "compact.npz")
    if file_sha(path) != sha:
        raise ValueError(f"{row['test_id']}: compact.npz is not the file in the manifest")
    if check_only:
        return None
    if not screen_green(MN.load_compact(path)):
        return {"rule_id": row["rule_id"], "test_id": row["test_id"], "screen_green": False, "g1": None, "eligible": []}
    res = MN.judge_row(row, k, zstar, data_repo=data_repo)
    res["screen_green"] = True
    return res


def _one(a):
    return judge_one(*a)


# ------------------------------------------------------------------ counts only (A15 §6.1)
def counts(results):
    """Counts and nothing else: no rule id, no metric. Bars are counted over the rules that are green on M0."""
    if any(r["eligible"] and not r["screen_green"] for r in results):
        raise AssertionError("a rule that is not green on M0 came out eligible")
    green = [r for r in results if r["screen_green"]]
    nonluck = [b for b in BARS if b != "luck"]

    def ok(r, m, bars):
        return all(b not in r["g1"][m]["failed"] for b in bars)

    per_mode = {m: dict({"pass_" + b: sum(ok(r, m, [b]) for r in green) for b in BARS},
                        pass_every_bar_but_luck=sum(ok(r, m, nonluck) for r in green),
                        pass_every_bar=sum(bool(r["g1"][m]["pass"]) for r in green)) for m in MODES}
    any_mode = dict({"pass_" + b: sum(any(ok(r, m, [b]) for m in MODES) for r in green) for b in BARS},
                    pass_every_bar_but_luck=sum(any(ok(r, m, nonluck) for m in MODES) for r in green))
    return {"rows": len(results), "green_m0": len(green), "not_green_m0": len(results) - len(green),
            "per_mode": per_mode, "at_least_one_mode": any_mode,
            "finalists": sum(bool(r["eligible"]) for r in green),
            "finalists_per_mode": {m: sum(m in r["eligible"] for r in green) for m in MODES}}


# ------------------------------------------------------------------ the run
def run(main, pin, check_only=False, workers=12, manifest_sha=MANIFEST_SHA256, out_json=None, out_g1=None):
    """main: the data folder (ledger-mining/, runs/, mining/ records); pin: the checkout whose engine judges (rows' run_path is
    relative to it). Returns the counts record. Writes nothing in check mode."""
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    mdir = os.path.join(main, "mining")
    bound = json.load(open(os.path.join(mdir, "BOUND.json")))
    if os.path.realpath(MN.REPO) != os.path.realpath(pin):
        raise ValueError("the driver must be started inside the checkout that judges")
    eh = H.engine_hash()
    if eh != bound["engine_hash"]:
        raise ValueError(f"engine {eh} is not the bound engine {bound['engine_hash']}: judge from the pinned checkout")
    k = MN.frozen_k(os.path.join(mdir, "K-FROZEN.json"))
    null = json.load(open(os.path.join(mdir, "NULL-SWEEP1.json")))
    if (null["n_replicates"], null["rules"], null["engine_hash"]) != (MN.NULL_REPLICATES, bound["n_rules"], bound["engine_hash"]):
        raise ValueError("NULL-SWEEP1.json is not the 60-replicate null of the bound sweep")
    zstar = null["zstar"]
    out_json = out_json or os.path.join(mdir, "JUDGE-SWEEP1.json")
    out_g1 = out_g1 or os.path.join(main, "runs", "mining", "g1.jsonl")
    if not check_only and (os.path.exists(out_json) or os.path.exists(out_g1)):
        raise ValueError("a judging output exists: the sweep is judged once, nothing is overwritten")
    ledger_dir = os.path.join(main, "ledger-mining")
    n_files = check_ledger_hashes(ledger_dir, os.path.join(mdir, "LEDGER-HASHES.md"))
    rows = screen_rows(ledger_dir, bound)
    man = load_manifest(os.path.join(mdir, "COMPACT-MANIFEST-SWEEP1.txt.gz"), manifest_sha)
    if set(man) != {r["test_id"] for r in rows}:
        raise ValueError("the manifest's test ids are not the ledger's screen rows")
    args = [(r, man[r["test_id"]], k, zstar, pin, check_only) for r in rows]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_one, args, chunksize=50))
    else:
        results = [_one(a) for a in args]
    zk = NormalDist().inv_cdf(P.TH["luck_bar"]["quantile"] ** (1.0 / k))
    rec = {"spec": "DESIGN A15 sections 3.2, 3.3, 4; sceptic 2026-11-23 condition 2", "check_only": bool(check_only),
           "engine_hash": eh, "judged_from": "pinned checkout", "k_frozen": k, "z_k": round(zk, 4), "zstar": zstar,
           "z_used": round(max(zk, zstar) if zstar is not None else zk, 4), "ledger_files_verified": n_files,
           "compact_files_verified": len(rows), "manifest_sha256": manifest_sha,
           "driver_sha256": file_sha(os.path.abspath(__file__)),
           "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if check_only:
        rec["seconds"] = round(time.time() - t0)
        return rec
    rec["counts"] = counts(results)
    rec["seconds"] = round(time.time() - t0)
    for r in results:                                                 # everything computed before the first byte is written
        if r["screen_green"]:
            MN.record(r, out_g1)
    json.dump(rec, open(out_json, "w"), indent=1)
    return rec


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Judge mining sweep 1 (screen first, then G1 at the frozen k). Counts only.")
    ap.add_argument("--check", action="store_true", help="verify ledger, manifest and every compact file; judge nothing")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    print(json.dumps(run(os.environ["EDGE_DATA_REPO"], os.getcwd(), check_only=a.check, workers=a.workers), indent=1))
