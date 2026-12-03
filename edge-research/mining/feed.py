"""DESIGN A15 mining sweep 1: the feed. Submits the next bound rules not yet submitted (list order, engine.mining.job_for, stage
screen) and runs the mining runner on them, in batches of at most 500, then stops. Real jobs always first.

Run it from the PINNED checkout (A15 §10.6, engine/MINING-API.md), with queue, ledgers and runs in the main folder:

    cd "<pin path from mining/PIN.json>" && EDGE_DATA_REPO="<repo>" \
        ~/.venvs/fastbt/bin/python -m mining.feed --chunk 2500

Guards (each refuses to start, exit 0 with a one-line reason, so a scheduled run just skips):
  - another feed holds the lock (runs/mining/feed.lock);
  - any non-mining job in queue/pending or queue/running (real jobs first), or any mining job in queue/running;
  - a mining job in queue/pending that this feed did not submit (its own leftovers are run first);
  - not run from the pinned checkout named in mining/PIN.json, at that commit, clean; EDGE_DATA_REPO not the main folder;
  - the pin's engine hash, composer / sampler / SPEC SHA-256 or numpy differ from mining/BOUND.json;
  - today's (UTC) mining rows already at the 10,000 cap.
Between batches it stops when a real job appears, when --max-hours has passed, or at the cap. A rule is never submitted twice: the
state file (runs/mining/feed-state.json, git-ignored) records every submitted rule id and its job id before the runner starts.
Runner log lines (which carry per-rule results) go to runs/mining/feed-logs/ only; stdout prints counts and times.
"""
import argparse
import fcntl
import glob
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

PIN_FILE = os.path.join("mining", "PIN.json")
BATCH = 500


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def say(msg):
    print(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def queue_files(queue, q):
    return sorted(glob.glob(os.path.join(queue, q, "*.json")))


def is_mining(p):
    try:
        return json.load(open(p)).get("lane") in ("mining", "mining-null")
    except (OSError, ValueError):
        return False


def load_state(path):
    if os.path.isfile(path):
        return json.load(open(path))
    return {"next_index": 0, "submitted": {}, "chunks": []}


def save_state(path, st):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, indent=0)
    os.replace(tmp, path)


def preflight(code, data):
    """Refusal reason, or None. code = this checkout (must be the pin), data = the main folder."""
    pin = json.load(open(os.path.join(data, PIN_FILE)))
    if os.path.realpath(code) != os.path.realpath(pin["path"]):
        return f"not run from the pinned checkout {pin['path']} (running from {code})"
    if os.path.realpath(data) == os.path.realpath(code):
        return "EDGE_DATA_REPO must be the main Edge Research folder, not the pin"
    head = subprocess.check_output(["git", "-C", code, "rev-parse", "HEAD"]).decode().strip()
    if head != pin["commit"]:
        return f"pin is at {head[:12]}, mining/PIN.json says {pin['commit'][:12]}"
    if subprocess.check_output(["git", "-C", code, "status", "--porcelain", "--untracked-files=no"]).decode().strip():
        return "the pinned checkout has local changes"
    b = json.load(open(os.path.join(code, "mining", "BOUND.json")))
    for f, k in (("mining/composer.py", "composer_sha256"), ("mining/sampler.py", "sampler_sha256"), ("mining/SPEC.md", "spec_sha256")):
        if sha(os.path.join(code, f)) != b[k]:
            return f"{f} differs from BOUND.json {k}"
    import numpy as np
    from engine.hash import engine_hash
    if np.__version__ != b["numpy_version"]:
        return f"numpy {np.__version__} != {b['numpy_version']}"
    if engine_hash() != b["engine_hash"]:
        return f"engine hash {engine_hash()} != BOUND.json {b['engine_hash']}"
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="A15 mining feed: next bound rules, real jobs first")
    ap.add_argument("--chunk", type=int, required=True, help="rules to run this time (at most; cap and real jobs stop it earlier)")
    ap.add_argument("--max-hours", type=float, default=2.5, help="no new batch starts after this many hours")
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args(argv)

    code = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data = os.environ.get("EDGE_DATA_REPO")
    if not data:
        say("REFUSED: set EDGE_DATA_REPO to the main Edge Research folder")
        return 0
    sys.path.insert(0, code)
    base = os.path.join(data, "runs", "mining")
    os.makedirs(os.path.join(base, "feed-logs"), exist_ok=True)
    os.makedirs(os.path.join(base, "feed-jobs"), exist_ok=True)
    lock = open(os.path.join(base, "feed.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        say("SKIPPED: another feed is running")
        return 0

    why = preflight(code, data)
    if why:
        say(f"REFUSED: {why}")
        return 0

    from engine import mining as MI
    from engine import runner as R                       # DATA = EDGE_DATA_REPO: queue, ledger-mining and runs in the main folder
    assert os.path.realpath(R.DATA) == os.path.realpath(data)

    state_path = os.path.join(base, "feed-state.json")
    st = load_state(state_path)
    mine = set(st["submitted"].values())

    def blockers():
        others = [p for q in ("pending", "running") for p in queue_files(R.QUEUE, q) if not is_mining(p)]
        if others:
            return f"{len(others)} real job(s) in the queue (real jobs first)"
        if any(is_mining(p) for p in queue_files(R.QUEUE, "running")):
            return "a mining job is already running"
        foreign = [p for p in queue_files(R.QUEUE, "pending")
                   if is_mining(p) and json.load(open(p)).get("job_id") not in mine]
        if foreign:
            return f"{len(foreign)} mining job(s) in queue/pending not submitted by this feed"
        return None

    why = blockers()
    if why:
        say(f"SKIPPED: {why}")
        return 0

    meta, rules = MI.bound(code)
    order = sorted(rules)                                # M00001 ... M50000 = list order
    t0 = time.time()
    log_path = os.path.join(base, "feed-logs", datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + ".log")
    logf = open(log_path, "a")

    def log(s):
        logf.write(datetime.now().strftime("%H:%M:%S ") + s + "\n")
        logf.flush()

    chunk = {"start_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "rows": 0, "submitted": 0,
             "first_index": st["next_index"], "log": os.path.relpath(log_path, data)}
    left = a.chunk
    stop = None
    while True:
        room = MI.mining_room(R.LEDGER_MINING)
        if room <= 0:
            stop = "daily cap (10,000 mining rows a UTC day)"
            break
        own_pending = [p for p in queue_files(R.QUEUE, "pending") if is_mining(p)]
        n_new = min(BATCH - len(own_pending), left - len(own_pending), room - len(own_pending), len(order) - st["next_index"])
        if n_new > 0:
            paths = []
            for i in range(st["next_index"], st["next_index"] + n_new):
                rid = order[i]
                if rid in st["submitted"]:
                    raise SystemExit(f"{rid} already submitted (state file): refusing to resubmit")
                p = os.path.join(base, "feed-jobs", rid + ".json")
                job = MI.job_for(rid, rules[rid][1], strategy=meta.get("strategy", MI.COMPOSER))
                job["job_id"] = "JM-" + rid                  # one fixed job id per rule (never two queue files for one rule)
                json.dump(job, open(p, "w"))
                paths.append(p)
            queued = R.submit(paths)
            for p in queued:
                j = json.load(open(p))
                st["submitted"][j["rule_id"]] = j["job_id"]
                mine.add(j["job_id"])
            st["next_index"] += n_new
            chunk["submitted"] += n_new
            save_state(state_path, st)                   # recorded before the runner starts: never resubmitted
        if not [p for p in queue_files(R.QUEUE, "pending") if is_mining(p)]:
            stop = "nothing left to run" if st["next_index"] >= len(order) else "chunk done"
            break
        tb = time.time()
        done = R.run_batch(a.workers, log=log, mining=True)
        chunk["rows"] += done
        left -= done
        say(f"batch: {done} rows in {time.time() - tb:.0f} s ({(time.time() - tb) / max(done, 1):.1f} s a row); "
            f"chunk {chunk['rows']} rows; sweep {st['next_index']} of {len(order)} submitted")
        if done == 0:
            stop = "the runner claimed nothing (a real job arrived?)"
            break
        if left <= 0:
            stop = "chunk done"
            break
        if (time.time() - t0) / 3600 > a.max_hours:
            stop = f"--max-hours {a.max_hours} reached"
            break
        why = blockers()
        if why:
            stop = why
            break
    failed = sum(1 for p in queue_files(R.QUEUE, "failed") if json.load(open(p)).get("job_id") in mine)
    chunk.update(end_utc=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), seconds=round(time.time() - t0),
                 stop=stop, failed_total=failed, next_index=st["next_index"])
    st["chunks"].append(chunk)
    save_state(state_path, st)
    say(f"STOP ({stop}): {chunk['rows']} rows in {chunk['seconds']} s; {st['next_index']} of {len(order)} rules submitted; "
        f"{failed} failed so far (queue/failed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
