"""Job queue, runner and ledger writer (DESIGN §4.4, §4.6, §7). The only writer of the ledger.

  ~/.venvs/fastbt/bin/python -m engine.runner submit <job.json> [...]   validate and queue (queue/pending/)
  ~/.venvs/fastbt/bin/python -m engine.runner run [--workers 14] [--once] [--poll 30]
  ~/.venvs/fastbt/bin/python -m engine.runner status

Job file (JSON):
  idea_id, card (repo path, committed and unchanged), lane, stage, strategy ("strategies/<file>.py:<function>", committed and
  unchanged), params, grid_id, grid_size, symbols, timeframe ("m5" ... "h4"), period ["YYYY-MM", "YYYY-MM"] inside 2014-11 ... 2024-12,
  class (A / B / C), modes (default all four), stress {spread_mult, swap_mult, zero_positive_swap} (default none), review (look-ahead
  review id, or null until reviewed), note, exit_override {"item": "X1" | "X2", "symbols": [...]} (DESIGN A18, engine/exits.py),
  g1_id (a real G2 stress job: the recorded G1 judgement it is built from, DESIGN A20; see check_a20 for what the runner refuses).
One job = one test = one ledger row, with metrics per news mode over all its symbols. Trade logs go to runs/<day>/<test_id>/.

Shared tick memory: the runner loads one symbol's FTMO-venue ticks once (t, bid, ask, the add-on and the conversion rate) into
shared memory for the union of the queued periods; up to 14 workers read it without copies (about 32 bytes a tick: 11 GB for the
largest symbol). Nothing is cached on disk. Work runs symbol by symbol; a job's row is written once all its symbols are done.
"""
import argparse
import fcntl
import glob
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from multiprocessing import shared_memory

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from engine import context as CX, costs as C, data, exits as EX, fxindex as FXI, inputs as IN, kernel as K, metrics as M, mining as MI, portfolio as PF, rules, store, tradelog  # noqa: E402
import zlib  # noqa: E402
from engine.hash import engine_hash  # noqa: E402

# DESIGN A15 §10.6: the mining sweep runs this code from a pinned checkout; its queue, ledgers and runs live in the main folder
# (EDGE_DATA_REPO, or --data on the command line). The main runner: code and data in the same folder.
DATA = os.environ.get("EDGE_DATA_REPO") or REPO
QUEUE = os.path.join(DATA, "queue")
LEDGER = os.path.join(DATA, "ledger")
LEDGER_MINING = os.path.join(DATA, "ledger-mining")
RUNS = os.path.join(DATA, "runs")
WORKERS = 14
STAGES_FORBIDDEN = ("locked",)          # the locked period is opened only by gatekeeper/open_locked.py
TFS = ("m1", "m5", "m10", "m15", "m30", "h1", "h2", "h4")
DEFAULT_STRESS = {"spread_mult": 1.0, "swap_mult": 1.0, "zero_positive_swap": False}
# DESIGN A15 §10.4: stress may also carry "cash_session": [zone, "HH:MM", "HH:MM"] (spread_mult only outside it); absent = all hours


# ------------------------------------------------------------------ helpers
def _git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True)


def committed(path):
    """Commit of a repo file, or None if it is untracked or has uncommitted changes."""
    if _git("ls-files", "--error-unmatch", path).returncode != 0:
        return None
    if _git("diff", "--quiet", "HEAD", "--", path).returncode != 0:
        return None
    return _git("log", "-1", "--format=%H", "--", path).stdout.strip() or None


def month_ms(m, end=False):
    d = np.datetime64(m, "M") + (1 if end else 0)
    return int(d.astype("datetime64[ms]").astype(np.int64))


def cost_hash():
    d = json.load(open(C.COSTS_JSON))
    d.pop("built_utc", None)
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:12]


def data_hash(symbols, series=None):
    h = hashlib.sha256()
    for s in sorted(symbols):
        m = store.store_meta(s)
        h.update(json.dumps([s, m["months"], m.get("converted_utc")], sort_keys=True).encode())
    if series:                                            # A14 §2: the series store files the job reads (none: hash unchanged)
        from engine import series as SR
        h.update(b"series\0" + SR.store_hash(series).encode())
    return h.hexdigest()[:12]


def local_imports(path, seen=None):
    """Repo files a strategy module imports, directly or through other repo modules (strategies.*, tests.*, tools.*); the engine is
    covered by the engine hash."""
    import ast
    seen = set() if seen is None else seen
    tree = ast.parse(open(os.path.join(REPO, path)).read())
    for node in ast.walk(tree):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
            ([node.module] + [f"{node.module}.{a.name}" for a in node.names] if isinstance(node, ast.ImportFrom) and node.module else [])
        for n in names:
            if n.split(".")[0] not in ("strategies", "tests", "tools", "mining"):
                continue
            for cand in (n.replace(".", "/") + ".py", n.rsplit(".", 1)[0].replace(".", "/") + ".py"):
                if os.path.isfile(os.path.join(REPO, cand)) and cand != path and cand not in seen:
                    seen.add(cand)
                    local_imports(cand, seen)
    return sorted(seen)


def validate(job, require_committed=True):
    """Checks a job before it is queued; returns the job with defaults and provenance filled in."""
    from engine import locked as LK
    if LK.active() and not (job.get("lane") == PF.LANE and job.get("stage") in (PF.STAGE_LOCKED, "basket-locked")):
        raise ValueError("a locked process accepts only its basket's locked job (engine.portfolio.locked_open)")
    if job.get("lane") == PF.LANE and "_member" not in job:    # DESIGN A22: a basket or mechanics job; its members come back here
        return PF.validate(job, require_committed, sys.modules[__name__])
    j = dict(job)
    for k in ("idea_id", "card", "lane", "stage", "strategy", "symbols", "timeframe", "period", "class"):
        if k not in j:
            raise ValueError(f"job lacks '{k}'")
    if j["stage"] in STAGES_FORBIDDEN:
        raise ValueError("the locked period is opened only by gatekeeper/open_locked.py")
    if j["class"] not in rules.CLASSES:
        raise ValueError(f"class {j['class']}")
    if j["timeframe"] not in TFS:
        raise ValueError(f"timeframe {j['timeframe']}")
    a, b = j["period"]
    data._month(a), data._month(b)
    if a > b:
        raise ValueError("period runs backwards")
    j.setdefault("modes", list(rules.MODES))
    if not set(j["modes"]) <= set(rules.MODES):
        raise ValueError(f"modes {j['modes']}")
    j["stress"] = {**DEFAULT_STRESS, **(j.get("stress") or {})}
    cp = j["stress"].get("cot_perturb")                    # DESIGN A14 item 7: the COT +-1% G2 stress, COT cards only
    if cp is not None:
        if not isinstance(cp, dict) or set(cp) != {"seed", "pct"} or not float(cp["pct"]) > 0:
            raise ValueError(f"stress.cot_perturb {cp!r}: {{'seed': int, 'pct': > 0}}")
        if not any(str(n).startswith("cot:") for n in (j.get("series") or [])):
            raise ValueError("stress.cot_perturb: the job reads no COT series")
    j.setdefault("params", {})
    j.setdefault("grid_id", None)
    j.setdefault("grid_size", 1)
    j.setdefault("review", None)
    j.setdefault("filters", {})
    CX.filter_mask("EURUSD", np.zeros(0, np.int64), j["filters"])          # refuses names / values outside the menu
    j.setdefault("noise", None)
    if j["noise"] and set(j["noise"]) - {"seed", "jitter_spreads", "shift_bars"}:
        raise ValueError(f"noise {j['noise']}")
    j.setdefault("synthetic_edge_r", 0.0)
    if j.get("exit_override") and j["lane"] in MI.LANES:
        raise ValueError("exit_override is for amber ideas and the null calibration (DESIGN A18), not for mined rules")
    if j.get("exit_override"):                             # DESIGN A18 item 6: job-level exit override, per symbol
        j["exit_override"] = EX.check(j["exit_override"], j["symbols"])
    if j["lane"] in MI.LANES:                              # DESIGN A15: a drawn rule on the bound list (or a G2 row of one)
        MI.check_job(j)
        j["def_hash"] = MI.def_hash(j["params"])
    if j["synthetic_edge_r"] and j["lane"] != "null":
        raise ValueError("a synthetic edge is for the null calibration only")
    # DESIGN A10.4: a real idea's card states data-mined / seen family as exactly yes / no and its grid size (the luck bar's k);
    # every real job names its route (base / V1-V3: derived for screen and amber stages, required for the others)
    if j["lane"] not in ("null", "referee") + MI.LANES:
        from engine import pipeline as P
        cp = os.path.join(REPO, j["card"])
        if not os.path.isfile(cp):
            raise ValueError(f"card {j['card']} not found")
        j["card_flags"] = P.card_flags(open(cp, encoding="utf-8").read())
        derived = "base" if j["stage"] == "screen" else j["stage"][len("amber-"):] if j["stage"].startswith("amber-V") else None
        j.setdefault("route", derived)
        if j["route"] not in P.ROUTES or (derived and j["route"] != derived):
            raise ValueError(f"route {j.get('route')!r}: one of {P.ROUTES} (stage {j['stage']})")
        if j.get("exit_override") and j["lane"] not in ("null", "referee") + MI.LANES and j.get("route") not in ("V1", "V2", "V3"):
            raise ValueError(f"exit_override: an amber variation route V1-V3 only (DESIGN A18 item 1), not route {j.get('route')!r}")
    # DESIGN A14.1: context symbols, inputs only (never traded, no grid axis); a real job's list equals its card's declared row
    if j.get("context"):
        IN.check_context(j["context"], j["symbols"])
    if j.get("series"):                                    # DESIGN A14 §2: outside series, each known and in the store
        from engine import series as SR
        if not isinstance(j["series"], list) or len(set(j["series"])) != len(j["series"]):
            raise ValueError(f"series must be a list of distinct names, not {j['series']!r}")
        for n in j["series"]:
            if not n.startswith("calendar:"):
                SR.series(n)
    if j["lane"] not in ("null", "referee") + MI.LANES:
        text = open(os.path.join(REPO, j["card"]), encoding="utf-8").read()
        declared = IN.card_context(text)
        if sorted(declared or []) != sorted(j.get("context") or []):
            raise ValueError(f"context {j.get('context') or []} differs from the card's '| context symbols |' row "
                             f"{declared if declared is not None else '(no row)'} (A14.1: changing them is a new card)")
        declared = IN.card_series(text)
        if sorted(declared or []) != sorted(j.get("series") or []):
            raise ValueError(f"series {j.get('series') or []} differ from the card's '| outside series |' row "
                             f"{declared if declared is not None else '(no row)'} (A14 §2.4: fixed inputs)")
        declared = FXI.card_indices(text)                  # DESIGN A16 §1.3: currency indices equal the card's row, both ways
        if j.get("fx_index"):
            j["fx_index"] = FXI.check(j["fx_index"])
        if (declared or []) != (j.get("fx_index") or []):
            raise ValueError(f"currency indices {j.get('fx_index') or []} differ from the card's '| currency indices |' row "
                             f"{declared if declared is not None else '(no row)'} (A16 §1.3)")
        if j.get("fx_index") and j["stage"] == "screen":   # A16 §1.5: one screen job holds all of a multi-pair index card's pairs
            seen = [r["test_id"] for r in _ledger_rows_of(j["idea_id"]) if r.get("stage") == "screen"]
            queued = [os.path.basename(p) for q in ("pending", "running") for p in glob.glob(os.path.join(QUEUE, q, "*.json"))
                      if _job_is(p, j["idea_id"], "screen")]
            if seen or queued:
                raise ValueError(f"{j['idea_id']}: an index card has one base screen row (A16 §1.5); already {seen or queued}")
    j.setdefault("venue", "ftmo")
    if j["venue"] not in ("ftmo", "ic"):
        raise ValueError(f"venue {j['venue']}")
    if j["venue"] == "ic" and j["lane"] != "referee":
        raise ValueError("research is judged on the FTMO venue (DESIGN §3.5); IC runs are for referees only")
    for s in j["symbols"]:
        store.store_meta(s)
    path, _, fn = j["strategy"].partition(":")
    if not fn or not os.path.isfile(os.path.join(REPO, path)):
        raise ValueError(f"strategy {j['strategy']}: expected 'strategies/<file>.py:<function>'")
    if require_committed:
        j["card_commit"] = committed(j["card"])
        j["strategy_commit"] = committed(path)
        if not j["card_commit"]:
            raise ValueError(f"card {j['card']} is not committed or has uncommitted changes (idea card first)")
        if not j["strategy_commit"]:
            raise ValueError(f"strategy {path} is not committed or has uncommitted changes")
        j["strategy_deps"] = {}
        for dep in local_imports(path):                                 # repo code the module imports is pinned too
            c = committed(dep)
            if not c:
                raise ValueError(f"{dep} (imported by {path}) is not committed or has uncommitted changes")
            j["strategy_deps"][dep] = c
        from engine import reviews
        j["review"] = reviews.lookup(path, j["strategy_commit"], j["strategy_deps"])   # on the ledger row; only PASS counts (§6.2)
    if j["lane"] not in ("null", "referee") + MI.LANES:
        check_a20(j)
    return j


def _queued_jobs(idea_id):
    """Pending and running job files of an idea."""
    out = []
    for q in ("pending", "running"):
        for p in sorted(glob.glob(os.path.join(QUEUE, q, "*.json"))):
            try:
                x = json.load(open(p))
            except (OSError, ValueError):
                continue
            if x.get("idea_id") == idea_id:
                out.append(x)
    return out


def check_a20(j):
    """DESIGN A20 item 4 for a real job. (a) The idea freezes at its first stress row (or queued stress job): no later screen, amber
    or tune job. A stress-* job is refused unless: its stage is a fixed kind; no screen / amber / tune job of the idea is still queued;
    it names (g1_id) the route's latest G1 judgement in results/g1.jsonl, eligible at >= 1 firm mode; it matches one of that G1's
    tune rows on route_g2's fields; it carries exactly one of its kind's fixed specs (noise seed 7, COT seeds 11-15); and its
    (route, grid point, kind, seed) has no row or queued job yet."""
    from engine import ideas as I, pipeline as P
    rows = [r for r in _ledger_rows_of(j["idea_id"]) if P.is_real(r)]
    queued = _queued_jobs(j["idea_id"])
    is_st = lambda x: str(x.get("stage", "")).startswith("stress-")
    pre = lambda x: x.get("stage") in P.SCREEN_STAGES + (P.GRID_STAGE,)
    if pre(j):
        hit = [r["test_id"] for r in rows if is_st(r)] + [x.get("job_id") for x in queued if is_st(x)]
        if hit:
            raise ValueError(f"{j['idea_id']}: frozen at its first stress row or job {hit[0]} (DESIGN A20 item 4a): no {j['stage']} job")
    if not is_st(j):
        return
    if j["stage"] not in P.STRESS_STAGES:
        raise ValueError(f"stage {j['stage']}: a stress job is one of {P.STRESS_STAGES} (DESIGN A20 item 4)")
    wait = [x.get("job_id") for x in queued if pre(x)]
    if wait:
        raise ValueError(f"{j['idea_id']}: screen / amber / tune jobs still queued ({wait[0]} ...): stress jobs after them (A20 item 4)")
    mine = [g for g in I.read_g1() if g.get("idea_id") == j["idea_id"] and g.get("route") == j.get("route")]
    g = [x for x in mine if x.get("g1_id") and x.get("g1_id") == j.get("g1_id")]
    if not g:
        raise ValueError(f"{j['idea_id']}/{j.get('route')}: no recorded G1 judgement {j.get('g1_id')!r} (DESIGN A20 item 4)")
    g = g[0]
    if g is not mine[-1]:
        raise ValueError(f"{j['idea_id']}/{j.get('route')}: G1 {g['g1_id']} is not the route's latest judgement")
    if not g.get("eligible"):
        raise ValueError(f"{j['idea_id']}/{j.get('route')}: G1 {g['g1_id']} is eligible at no firm mode: no G2")
    jr = dict(j, variant=j.get("params"))
    why = P.stress_match(jr, g, {r["test_id"]: r for r in rows})
    if why:
        raise ValueError(f"stress job of {j['idea_id']}/{j.get('route')}: {why}")
    if not P.stress_spec_ok(jr):
        raise ValueError(f"stress job: {P.stress_spec(jr)} is not one of the fixed {j['stage']} specs (DESIGN A20 items 2, 7)")
    names = [a for a, _ in g["axes"]]
    slot = lambda x: (P.route_of(x), tuple((x.get("variant") or x.get("params") or {}).get(n) for n in names), x.get("stage"),
                      P.stress_seed(x))
    taken = [r["test_id"] for r in rows if is_st(r) and slot(r) == slot(jr)] + \
            [x.get("job_id") for x in queued if is_st(x) and slot(x) == slot(jr)]
    if taken:
        raise ValueError(f"stress job: its (route, point, kind, seed) already has {taken[0]} (DESIGN A20 item 4; a rerun is a full "
                         f"supersedes set after a logged engine fix, not built)")


def submit(paths, require_committed=True):
    os.makedirs(os.path.join(QUEUE, "pending"), exist_ok=True)
    out = []
    for p in paths:
        j = validate(json.load(open(p)), require_committed)
        j["job_id"] = j.get("job_id") or "J" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
        j["submitted_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        dst = os.path.join(QUEUE, "pending", j["job_id"] + ".json")
        tmp = os.path.join(QUEUE, "pending", "." + j["job_id"] + ".json.part")    # atomic: never a half-written job file
        with open(tmp, "w") as fh:
            json.dump(j, fh, indent=1)
        os.replace(tmp, dst)
        out.append(dst)
    return out


# ------------------------------------------------------------------ ledger
# Null-lane rows (the calibration) go to ledger/null/<day>-pNN.jsonl, a new part from NULL_PART_BYTES on, so no file nears GitHub's
# 50 MB warning (2026-11-18: one calibration day made a 56 MB day file). Test ids stay one sequence over ledger/ and ledger/null/;
# real-row readers (pipeline.read_ledger) read ledger/*.jsonl only, as before. Rows already written stay where they are.
NULL_SUBDIR = "null"
NULL_PART_BYTES = 40_000_000


def ledger_files(with_null=True):
    """Every ledger file in reading order: ledger/*.jsonl, then ledger/null/*.jsonl."""
    out = sorted(glob.glob(os.path.join(LEDGER, "*.jsonl")))
    return out + (sorted(glob.glob(os.path.join(LEDGER, NULL_SUBDIR, "*.jsonl"))) if with_null else [])


def _null_part(day):
    d = os.path.join(LEDGER, NULL_SUBDIR)
    os.makedirs(d, exist_ok=True)
    parts = sorted(glob.glob(os.path.join(d, f"{day}-p*.jsonl")))
    if parts and os.path.getsize(parts[-1]) < NULL_PART_BYTES:
        return parts[-1]
    return os.path.join(d, f"{day}-p{len(parts) + 1:02d}.jsonl")


def _ledger_rows_of(idea_id):
    out = []
    for f in ledger_files():
        for line in open(f):
            if line.strip() and f'"{idea_id}"' in line:
                r = json.loads(line)
                if r.get("idea_id") == idea_id:
                    out.append(r)
    return out


def _job_is(path, idea_id, stage):
    try:
        x = json.load(open(path))
    except (OSError, ValueError):
        return False
    return x.get("idea_id") == idea_id and x.get("stage") == stage


def _ledger_rows():
    n, ideas = 0, set()
    for f in ledger_files():
        for line in open(f):
            if line.strip():
                n += 1
                ideas.add(json.loads(line).get("idea_id"))
    return n, ideas


def _mining_count(d):
    """Rows in ledger-mining (a counter file kept under the lock; rebuilt by counting lines if missing)."""
    p = os.path.join(d, ".count")
    if os.path.isfile(p):
        return int(open(p).read().strip() or 0)
    return sum(1 for f in glob.glob(os.path.join(d, "*.jsonl")) for x in open(f) if x.strip())


def append_ledger(row_fn, mining=False):
    """Appends one row under a lock; row_fn(test_id, count_at_run) builds it. Returns the row.
    DESIGN A15 §2: mining rows go to ledger-mining/ only (test ids M<day>-<n>), every other row to ledger/ only; a row in the wrong
    ledger is refused before anything is written."""
    d = LEDGER_MINING if mining else LEDGER
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if mining:
            n = _mining_count(d)
            test_id = f"M{day.replace('-', '')}-{n + 1:07d}"
            row = row_fn(test_id, {"tests": n + 1, "ideas": None})
        else:
            n, ideas = _ledger_rows()
            test_id = f"T{day.replace('-', '')}-{n + 1:06d}"
            row = row_fn(test_id, {"tests": n + 1, "ideas": len(ideas | {None}) - 1})
        if MI.is_mining(row) != mining:
            raise ValueError(f"{row.get('lane')!r} row refused for {d}: mining rows go to ledger-mining/ only, others to ledger/ only")
        if PF.is_portfolio(row):                           # DESIGN A22: basket rows go to ledger-portfolio/ only (portfolio.append)
            raise ValueError(f"{row.get('lane')!r} row refused for {d}: basket rows go to ledger-portfolio/ only")
        path = _null_part(day) if not mining and row.get("lane") == "null" else os.path.join(d, day + ".jsonl")
        with open(path, "a") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        if mining:
            with open(os.path.join(d, ".count"), "w") as fh:
                fh.write(str(n + 1))
        fcntl.flock(lk, fcntl.LOCK_UN)
    return row


# ------------------------------------------------------------------ shared ticks
class SharedTicks:
    """One symbol's fill-ready ticks in shared memory (created by the runner, attached by workers)."""
    FIELDS = (("t", np.int64), ("bid", np.float64), ("ask", np.float64), ("half_addon", np.float32), ("conv", np.float32))

    def __init__(self, symbol, first_month, last_month, spread_mult, costs, venue="ftmo", cash_session=None):
        tk = data.ticks(symbol, first_month, last_month, venue=venue, costs=costs, spread_mult=spread_mult,
                        cash_session=list(cash_session) if cash_session else None)
        arrays = {"t": tk.t, "bid": tk.bid, "ask": tk.ask, "half_addon": tk.half_addon,
                  "conv": np.zeros(0) if tk.conv_bid is None else (tk.conv_bid + tk.conv_ask) / 2}
        self.shm, self.spec = [], {}
        for name, dt in self.FIELDS:
            a = np.ascontiguousarray(arrays[name], dtype=dt)
            sm = shared_memory.SharedMemory(create=True, size=max(a.nbytes, 1))
            np.ndarray(a.shape, dt, buffer=sm.buf)[:] = a
            self.shm.append(sm)
            self.spec[name] = (sm.name, a.shape, np.dtype(dt).str)
        self.breaks = rules.market_breaks(tk.t, tk.close_ms)        # A8: closes, regular daily flag
        self.info = {"symbol": symbol, "ticks": int(len(tk.t)), "n_dropped_crossed": tk.n_dropped_crossed,
                     "n_zeroed_crossed": tk.n_zeroed_crossed, "spread_mult": spread_mult, "venue": venue,
                     **({"cash_session": list(cash_session)} if cash_session else {})}
        del tk, arrays

    def release(self):
        for sm in self.shm:
            sm.close()
            sm.unlink()


def attach(spec):
    """Worker side: views on the shared arrays (no copies). Returns (arrays, handles)."""
    arrays, handles = {}, []
    for name, (shm_name, shape, dt) in spec.items():
        sm = shared_memory.SharedMemory(name=shm_name)    # workers share the parent's resource tracker: the parent unlinks
        handles.append(sm)
        arrays[name] = np.ndarray(shape, np.dtype(dt), buffer=sm.buf)
    return arrays, handles


class _Ticks:
    """FillTicks-like view for the trade log."""
    def __init__(self, a, lo, hi, symbol, venue):
        self.symbol, self.venue = symbol, venue
        self.t, self.bid, self.ask = a["t"][lo:hi], a["bid"][lo:hi], a["ask"][lo:hi]
        self.half_addon = a["half_addon"][lo:hi]
        conv = a["conv"][lo:hi] if len(a["conv"]) else None
        self.conv_bid = self.conv_ask = conv


# ------------------------------------------------------------------ worker
_MODS = {}
ENTRY_KEYS = ("side", "otype", "price", "sl_dist", "tp_dist", "expiry_ms", "hold_ms")


def shift_signals(I, rng, k):
    """Moves every entry intent k bars later (G2 noise, DESIGN A4.4); a move onto a bar that already has an entry, or past the
    last bar, is dropped. Exits and trails stay where they are. (rng is kept in the signature; the jitter uses it.)"""
    side = np.asarray(I["side"])
    n = len(side)
    out = dict(I)
    for key in ENTRY_KEYS:
        if key in I:
            a = np.asarray(I[key])
            out[key] = np.zeros_like(a) if key in ("side", "otype") else np.full(n, np.nan)
    idx = np.flatnonzero(side != 0)
    dst = idx + k                                   # DESIGN A4.4: later only (an earlier move would use the later bar's levels)
    taken = set()
    for i, d in zip(idx, dst):
        if 0 <= d < n and d not in taken:
            taken.add(d)
            for key in ENTRY_KEYS:
                if key in I:
                    out[key][d] = np.asarray(I[key])[i]
    return out



def _strategy(spec):
    if spec not in _MODS:
        path, _, fn = spec.partition(":")
        s = importlib.util.spec_from_file_location("strat_" + hashlib.md5(path.encode()).hexdigest()[:8], os.path.join(REPO, path))
        mod = importlib.util.module_from_spec(s)
        s.loader.exec_module(mod)
        _MODS[spec] = getattr(mod, fn)
    return _MODS[spec]


class ZeroIntentError(ValueError):
    pass


def work(job, symbol, spec, breaks, out_dir, events, far):
    """One job on one symbol, every news mode. Returns {mode: (log, counters)} with the trade logs saved under out_dir."""
    a, handles = attach(spec)
    try:
        first_ms, end_ms = month_ms(job["period"][0]), month_ms(job["period"][1], end=True)
        lo, hi = np.searchsorted(a["t"], first_ms), np.searchsorted(a["t"], end_ms)
        tk = _Ticks(a, lo, hi, symbol, job["venue"])
        costs = C.load()
        meta = store.store_meta(symbol)
        tick = float(meta["tick_size"])
        b = data.bars(symbol, job["timeframe"])
        keep = b["close_ms"] <= end_ms
        b = {k: v[keep] for k, v in b.items()}
        ctx = {"symbol": symbol, "timeframe": job["timeframe"], "tick": tick,
               "digits": int(meta.get("symbol_digits") or meta["digits"]), "first_ms": first_ms, "end_ms": end_ms}
        if job.get("context"):                             # A14.1: closed context bars aligned to the traded bars' closes
            ctx["context"] = IN.context(job["context"], job["timeframe"], b["close_ms"], end_ms)
        if job.get("fx_index"):                            # A16 §1: currency-strength indices, declared currencies only
            ctx["fx_index"] = FXI.fx_index(job["fx_index"], job["timeframe"], b["close_ms"], end_ms)
        if job.get("series"):                              # A14 §2: values visible from the first bar closing after release
            from engine import series as SR
            ctx["series"] = SR.outside(job["series"], b["close_ms"], cot_perturb=job["stress"].get("cot_perturb"))
        noise = job.get("noise")
        rng = np.random.default_rng([int(noise["seed"]), zlib.crc32(symbol.encode())]) if noise else None
        if noise and noise.get("jitter_spreads"):          # G2 noise: each bar shifted by up to +-1 spread (one offset per bar)
            sample = (tk.ask[::1000] - tk.bid[::1000]) if hi > lo else np.zeros(1)
            off = rng.uniform(-1, 1, len(b["c"])) * float(np.median(sample)) * float(noise["jitter_spreads"])
            b = dict(b, o=b["o"] + off, h=b["h"] + off, l=b["l"] + off, c=b["c"] + off)
        I = dict(_strategy(job["strategy"])(b, dict(job["params"]), ctx))
        own_flat = np.asarray(I.pop("flat_ms", []), np.int64)
        # Guard (2026-11-15, IDEA-2000 'EU50' vs the store's 'STOXX50'): a real job whose strategy gives no entry intent on a
        # declared symbol over the whole period is refused here, before any trade is simulated (no result exists, no ledger row).
        # Checked before the job's filters: a filter may empty a symbol legitimately (that is flagged on the row, not refused).
        if job["lane"] not in ("null", "referee") + MI.LANES:
            live = (np.asarray(b["open_ms"]) >= first_ms) & (np.asarray(b["close_ms"]) <= end_ms)
            if not (np.asarray(I["side"])[live] != 0).any():
                raise ZeroIntentError(f"ZERO INTENTS: {job['strategy']} gives no entry intent on {symbol} over {job['period'][0]} -> "
                                      f"{job['period'][1]} (symbol name the module doesn't know?); job refused before any trade ran")
        if job.get("filters"):                             # amber / random filter menu, at the decision bar's close
            I["side"] = np.where(CX.filter_mask(symbol, b["close_ms"], job["filters"]), np.asarray(I["side"]), 0)
        if noise and noise.get("shift_bars"):              # G2 noise: every entry signal moved one bar later (A4.4)
            I = shift_signals(I, rng, int(noise["shift_bars"]))
        before = np.asarray(b["open_ms"]) < first_ms       # decisions only from the period start (the strategy may not enforce it)
        if before.any():
            I["side"] = np.where(before, 0, np.asarray(I["side"]))
        ov = job.get("exit_override")                      # DESIGN A18: after module, filters, noise and the period mask
        I_run, kx = EX.apply(I, ov, symbol, b)
        out = {}
        st = job["stress"]

        def price_at(ms):                                  # mid at the first tick at or after a window opens (far-stop bp -> price)
            k = min(int(np.searchsorted(tk.t, ms)), len(tk.t) - 1)
            return (tk.bid[k] + tk.ask[k]) / 2
        for mode in job["modes"]:
            kw, info = rules.build_parts(symbol, job["class"], mode, tk.t, breaks, events, far, price_at)
            kw["flat_ms"] = np.union1d(kw["flat_ms"], own_flat[(own_flat >= first_ms) & (own_flat < end_ms)])
            tr, cnt = K.run(tk.t, tk.bid, tk.ask, b["close_ms"], min_step=tick / 2,
                            pip_size=float(meta["pip_size"]), **I_run, **kw, **kx)
            if EX.covers(ov, symbol):                      # entries dropped / gained against the same run without the override
                tr0, _ = K.run(tk.t, tk.bid, tk.ask, b["close_ms"], min_step=tick / 2, pip_size=float(meta["pip_size"]), **I, **kw)
                cnt["exit_override_dropped"], cnt["exit_override_gained"] = EX.entry_change(tr0["bar"], tr["bar"])
            log = tradelog.build(tr, tk, symbol, costs, events=events, swap_mult=st["swap_mult"],
                                 zero_positive_swap=st["zero_positive_swap"], synthetic_edge_r=float(job.get("synthetic_edge_r") or 0),
                                 decision_ms=b["close_ms"][tr["bar"]])
            if job.get("_in_memory"):                      # a basket member: its trades never touch the disk unsealed (A22 item 10)
                pass
            elif job["lane"] not in MI.LANES or job.get("full_trades"):   # mined rows: compact arrays only (A15 §3.1)
                np.savez_compressed(os.path.join(out_dir, f"{symbol}_{mode}.npz"),
                                    **{k: (v.astype(str) if v.dtype == object else v) for k, v in log.items()})
            out[mode] = (log, cnt, info)
        return out
    finally:
        for h in handles:
            h.close()


# ------------------------------------------------------------------ runner
def _lane_of(p):
    """The job file's lane; None while it can't be read (being written, or taken by the other runner): such a file is skipped."""
    try:
        return json.load(open(p)).get("lane")
    except (OSError, ValueError):
        return None


def _is_mining_file(p):
    return _lane_of(p) in MI.LANES


def _claim(mining=False):
    """The main runner claims every non-mining job; the mining runner (DESIGN A15 §7, §9) claims mining jobs only when no other job
    is pending or running (real jobs always first), at most BATCH_MAX at a time and never past the 10,000 rows a day."""
    os.makedirs(os.path.join(QUEUE, "running"), exist_ok=True)
    pending = sorted(glob.glob(os.path.join(QUEUE, "pending", "*.json")))
    lanes = {p: _lane_of(p) for p in pending}
    if mining:
        others = [p for p, ln in lanes.items() if ln is None or ln not in MI.LANES] + \
                 [p for p in glob.glob(os.path.join(QUEUE, "running", "*.json")) if not _is_mining_file(p)]
        if others:
            return []
        pending = [p for p in pending if lanes[p] in MI.LANES][:MI.mining_room(LEDGER_MINING)]
    else:                                                  # unreadable files are being written: the next run takes them
        pending = [p for p in pending if lanes[p] is not None and lanes[p] not in MI.LANES]
    jobs = []
    for p in pending:
        dst = os.path.join(QUEUE, "running", os.path.basename(p))
        try:
            os.rename(p, dst)
        except FileNotFoundError:                          # taken by the other runner
            continue
        try:
            jobs.append((dst, json.load(open(dst))))
        except ValueError:                                 # changed between the check and the claim: put it back
            os.rename(dst, p)
    return jobs


def _finish(path, job, parts, eh, ch, info):
    """All symbols of a job done: metrics per mode, one ledger row, job file to done/."""
    first_ms, end_ms = month_ms(job["period"][0]), month_ms(job["period"][1], end=True)
    by_mode = {}
    for mode in job["modes"]:
        logs = [parts[s][mode][0] for s in job["symbols"]]
        cnt = {}
        for s in job["symbols"]:
            for k, v in parts[s][mode][1].items():
                cnt[k] = cnt.get(k, 0) + v
        by_mode[mode] = M.compute(logs, cnt, first_ms, end_ms)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    # symbols without a single trade in any mode run (e.g. a filter that empties a symbol): flagged on the row (2026-11-15)
    zero = sorted(s for s in job["symbols"] if all(len(parts[s][m][0]["entry_t"]) == 0 for m in job["modes"]))

    mining = job["lane"] in MI.LANES

    def row(test_id, count):
        run_dir = os.path.join(RUNS, "mining", day, test_id) if mining else os.path.join(RUNS, day, test_id)
        os.makedirs(os.path.dirname(run_dir), exist_ok=True)
        if mining:                                         # A15 §3.1: one compact trade array per news mode
            MI.save_compact(os.path.join(job["_tmp_dir"], "compact.npz"),
                            {m: [parts[s][m][0] for s in job["symbols"]] for m in job["modes"]}, job["symbols"])
        os.rename(job["_tmp_dir"], run_dir)
        return {"test_id": test_id, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "job_id": job["job_id"],
                "idea_id": job["idea_id"], "card": job["card"], "card_commit": job.get("card_commit"),
                "card_version": job.get("card_version"), "lane": job["lane"], "stage": job["stage"],
                "strategy": job["strategy"], "strategy_commit": job.get("strategy_commit"), "strategy_deps": job.get("strategy_deps"), "variant": job["params"],
                "grid_id": job["grid_id"], "grid_size": job["grid_size"], "symbols": job["symbols"], "timeframe": job["timeframe"],
                "period": job["period"], "class": job["class"], "venue": job["venue"], "stress": job["stress"],
                "filters": job.get("filters"), "noise": job.get("noise"), "synthetic_edge_r": job.get("synthetic_edge_r"),
                "engine_hash": eh, "cost_hash": ch,
                "data_hash": data_hash(sorted(set(job["symbols"] + list(job.get("context") or []) +
                                                  (list(FXI.PAIRS) if job.get("fx_index") else []))), job.get("series")),
                "review": job["review"],
                "metrics": by_mode, "news_flag": M.news_flag(by_mode), "zone": None, "verdict": None,
                "run_path": os.path.relpath(run_dir, REPO), "count_at_run": count, "data_info": info, "note": job.get("note"),
                "route": job.get("route"), "card_flags": job.get("card_flags"),
                "zero_trade_symbols": zero, **({"context": job["context"]} if job.get("context") else {}),
                **({"series": job["series"]} if job.get("series") else {}),
                **({"fx_index": job["fx_index"]} if job.get("fx_index") else {}),
                **({"g1_id": job["g1_id"]} if job.get("g1_id") else {}),
                **({"exit_override": dict(job["exit_override"],
                                          dropped_entries={m: sum(parts[s][m][1].get("exit_override_dropped", 0) for s in job["symbols"])
                                                           for m in job["modes"]},
                                          gained_entries={m: sum(parts[s][m][1].get("exit_override_gained", 0) for s in job["symbols"])
                                                          for m in job["modes"]})}
                   if job.get("exit_override") else {}),
                **({k: job.get(k) for k in ("rule_id", "def_hash", "parent_rule_id", "full_trades")} if mining else {})}
    r = append_ledger(row, mining=mining)
    os.makedirs(os.path.join(QUEUE, "done"), exist_ok=True)
    job.pop("_tmp_dir", None)
    job["test_id"] = r["test_id"]
    json.dump(job, open(path, "w"), indent=1)
    os.rename(path, os.path.join(QUEUE, "done", os.path.basename(path)))
    return r


def _fail(path, job, err):
    os.makedirs(os.path.join(QUEUE, "failed"), exist_ok=True)
    job["error"] = err
    json.dump({k: v for k, v in job.items() if k != "_tmp_dir"}, open(path, "w"), indent=1)
    os.rename(path, os.path.join(QUEUE, "failed", os.path.basename(path)))


def run_batch(workers=WORKERS, log=print, mining=False):
    from engine import locked as LK
    if LK.active():
        raise RuntimeError("a locked process runs no queue: only its basket's locked job (engine.locked_run)")
    jobs = _claim(mining)
    if not jobs:
        return 0
    awake = None
    if os.path.exists("/usr/bin/caffeinate"):     # keep the Mac awake only while a batch runs (idle waiting doesn't)
        awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    try:
        return _run_claimed(jobs, workers, log)
    finally:
        if awake is not None:
            awake.terminate()


def tick_key(job, symbol):
    """(symbol, venue, spread multiplier, cash session) of the shared ticks a job's symbol runs on. A15: a mined g2-cost2x row carries
    per-symbol stress (stress.by_symbol), each symbol on its own route and window."""
    ps = (job["stress"].get("by_symbol") or {}).get(symbol, {})
    cs = ps.get("cash_session", job["stress"].get("cash_session"))
    return (symbol, job["venue"], float(ps.get("spread_mult", job["stress"]["spread_mult"])), tuple(cs) if cs else None)


def _run_claimed(jobs, workers, log):
    from engine import locked as LK
    if LK.active() and not all(j.get("lane") == PF.LANE and j.get("stage") == PF.STAGE_LOCKED and
                               j.get("basket_id") == LK.CONFIG["basket_id"] for _, j in jobs):
        raise RuntimeError("a locked process runs only its basket's locked job")
    eh, ch = engine_hash(), cost_hash()
    costs = C.load()
    try:
        from engine import news
        events, far = news.events(), news.far_thresholds()
    except ImportError:
        events, far = [], {}
    # work units grouped by (symbol, spread multiplier); each group shares one copy of the ticks
    groups = {}
    baskets = {}                                           # DESIGN A22: a basket-lane job runs as its members, in memory
    for path, job in jobs:
        if job.get("lane") == PF.LANE:
            us = PF.units(job)
            baskets[job["job_id"]] = {"path": path, "job": job, "units": us, "parts": {}, "errors": {}, "left": 0, "symbols": set()}
            for u in us:
                for s in u["symbols"]:
                    groups.setdefault(tick_key(u, s), []).append((path, u))
                    baskets[job["job_id"]]["left"] += 1
            continue
        job["_tmp_dir"] = os.path.join(RUNS, "_tmp", job["job_id"])
        os.makedirs(job["_tmp_dir"], exist_ok=True)
        for s in job["symbols"]:
            groups.setdefault(tick_key(job, s), []).append((path, job))
    parts = {job["job_id"]: {} for _, job in jobs if job.get("lane") != PF.LANE}
    infos = {job["job_id"]: {} for _, job in jobs}
    failed = set()
    done = 0

    def basket_unit_done(unit, sym, result, err, info):
        """A member's symbol came back. The whole job is finished (or failed) when its last unit has."""
        nonlocal done
        bk = baskets[unit["_parent"]]
        job, i = bk["job"], unit["_member"]
        bk["left"] -= 1
        infos[job["job_id"]][sym] = info
        if err is not None:
            bk["errors"].setdefault(i, err)
        else:
            bk["parts"].setdefault(i, {})[sym] = {m: result[m][:2] for m in job["modes"]}
        if bk["left"]:
            return
        if bk["errors"] and job["stage"] != PF.STAGE_MECHANICS:      # a judged run with a member that did not run is no run
            _fail(bk["path"], job, "; ".join(f"member {k + 1}: {v}" for k, v in sorted(bk["errors"].items())))
            log(f"FAILED {job['job_id']} {job['basket_id']} {job['stage']}: {len(bk['errors'])} member(s) did not run")
            return
        stamp = {"engine_hash": eh, "cost_hash": ch,
                 "data_hash": data_hash(sorted({s for u in bk["units"] for s in u["symbols"] + list(u.get("context") or [])} |
                                               (set(FXI.PAIRS) if any(u.get("fx_index") for u in bk["units"]) else set())),
                                        sorted({n for u in bk["units"] for n in (u.get("series") or [])}) or None)}
        try:
            r = PF.finish(job, bk["parts"], bk["errors"], stamp)
        except Exception as e:
            _fail(bk["path"], job, traceback.format_exc())
            log(f"FAILED {job['job_id']} {job['basket_id']} {job['stage']}: {type(e).__name__}: {e}")
            return
        os.makedirs(os.path.join(QUEUE, "done"), exist_ok=True)
        job["test_id"] = r["test_id"]
        json.dump(job, open(bk["path"], "w"), indent=1)
        os.rename(bk["path"], os.path.join(QUEUE, "done", os.path.basename(bk["path"])))
        done += 1
        log(f"{r['test_id']} {job['basket_id']} {job['stage']}: " + PF.log_line(r))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for (sym, venue, sm, cs), members in sorted(groups.items(), key=lambda kv: (kv[0][:3], str(kv[0][3]))):
            first = min(j["period"][0] for _, j in members)
            last = max(j["period"][1] for _, j in members)
            t0 = time.time()
            sh = SharedTicks(sym, first, last, sm, costs, venue, cs)
            log(f"{sym} {venue} x{sm}: {sh.info['ticks']:,} ticks {first}..{last} in shared memory ({time.time() - t0:.0f} s), "
                f"{len(members)} jobs")
            try:
                futs = {pool.submit(work, job, sym, sh.spec, sh.breaks, job["_tmp_dir"], events, far): (path, job)
                        for path, job in members if job["job_id"] not in failed}
                for f in as_completed(futs):
                    path, job = futs[f]
                    if job.get("_parent"):                 # a basket member unit: counts only reach the log (A22 item 10)
                        try:
                            basket_unit_done(job, sym, f.result(), None, sh.info)
                        except Exception as e:
                            basket_unit_done(job, sym, None, f"{type(e).__name__}: {e}", sh.info)
                        continue
                    try:
                        parts[job["job_id"]][sym] = f.result()
                        infos[job["job_id"]][sym] = sh.info
                    except Exception as e:
                        failed.add(job["job_id"])
                        _fail(path, job, traceback.format_exc())
                        log(f"FAILED {job['job_id']} {job['idea_id']} {job['stage']} on {sym}: {type(e).__name__}: {e}")
                        continue
                    if len(parts[job["job_id"]]) == len(job["symbols"]):
                        pj = {s: {m: parts[job["job_id"]][s][m][:2] for m in job["modes"]} for s in job["symbols"]}
                        r = _finish(path, job, pj, eh, ch, infos[job["job_id"]])
                        done += 1
                        m0 = r["metrics"].get("M0", {})
                        log(f"{r['test_id']} {job['idea_id']} {job['stage']}: M0 {m0.get('trades')} trades, net {m0.get('net_r')} R")
                        if r["zero_trade_symbols"]:
                            log(f"WARNING {r['test_id']} {job['idea_id']}: no trades in any mode on {r['zero_trade_symbols']}")
                        parts[job["job_id"]] = {}
            finally:
                sh.release()
    return done


def status():
    out = {}
    for q in ("pending", "running", "done", "failed"):
        out[q] = len(glob.glob(os.path.join(QUEUE, q, "*.json")))
    n, ideas = _ledger_rows()
    out["ledger_tests"], out["ledger_ideas"] = n, len(ideas)
    from engine import ideas as I, pipeline as P                 # DESIGN A20: stress rows reported as their own count
    rows = P.read_ledger(LEDGER)
    counted, out_k = P.k_rows(rows, I.read_g1())
    out["real_rows_in_k"] = len(counted)
    out["real_stress_rows"] = sum(1 for r in rows if P.is_real(r) and str(r.get("stage", "")).startswith("stress-"))
    out["stress_rows_out_of_k"] = out_k
    out["engine_hash"] = engine_hash()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--poll", type=int, default=30)
    ap.add_argument("--mining", action="store_true", help="the A15 sweep's runner (pinned checkout): mining jobs only, real first")
    ap.add_argument("action", choices=("submit", "run", "status"))
    ap.add_argument("files", nargs="*")
    a = ap.parse_args(argv)
    if a.action == "submit":
        for p in submit(a.files):
            print("queued", os.path.relpath(p, REPO))
    elif a.action == "status":
        print(json.dumps(status(), indent=1))
    else:
        while True:
            n = run_batch(a.workers, log=lambda s: print(datetime.now().strftime("%H:%M:%S"), s, flush=True), mining=a.mining)
            if a.once:
                break
            if not n:
                time.sleep(a.poll)


if __name__ == "__main__":
    main()
