"""DESIGN A15: the one mining sweep's plumbing (engine owner). The grammar, sampler and composer belong to the mining session
(`mining/SPEC.md`, `mining/sampler.py`, `mining/composer.py`); this module holds the guards, storage, k, judging helpers and the null.

Bound rule list (A15 §1.2, mining/SPEC.md §8, §13)
  `mining/BOUND.json` (committed before the first mining job): {"n_rules": 50000, "list_file": "mining/rules-sweep1.jsonl[.gz]",
  "list_sha256": <of the uncompressed bytes>, "sampler_sha256", "composer_sha256", "seed", "null_seed", "strategy" (default
  mining/composer.py:intents)}. Each list line: {"rule_id", "def_hash" = SHA-256 of the canonical def, "def"}. A mining job's params
  IS the def; the runner recomputes def_hash and refuses any job field that differs from what the def gives (`derived`).
  G2 rows carry "parent_rule_id" (on the list): a g2-neighbour changes exactly one ordered parameter; the other G2 stages keep the
  parent's def.

Storage (A15 §2, §3.1)
  Rows go to `ledger-mining/` (git-ignored; runner only; test ids "M<day>-<n>"). Each row's folder `runs/mining/<day>/<test_id>/`
  holds one `compact.npz`: per news mode, entry_t, exit_t, symbol (index into `symbols`), side, r_mid, r_net (FTMO). Full trade
  folders only for jobs with "full_trades": true (rules that reach judging).

k (A15 §4): k = max(N_RULES, distinct drawn rules with a screen row) + the main pipeline's real rows, frozen once at the null's
  review (`mining/K-FROZEN.json`, written by freeze_k); judging, G2 and the locked-open re-check read the frozen k, never recount.

Window (A15 §3.3, §10.1): FROM_MS = 2014-11-01 in every mined code path (judging, G2 incl. year_blocks, stress re-checks, null
  re-scoring, the open re-check): years 10.168, sigma 0.3173 at VR 1.
"""
import glob
import hashlib
import json
import os
from datetime import datetime, timezone

import numpy as np

from engine import pipeline as P
from engine.metrics import DAY
from engine.timeutil import ams_offset_ms

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MINING = os.path.join(REPO, "mining")
LANES = ("mining", "mining-null")
N_RULES = 50_000
DAILY_CAP = 10_000
BATCH_MAX = 500                                   # a mining batch never holds real jobs back by more than this many rows
NULL_REPLICATES = 60
FROM_MS = P.month_ms("2014-11")
SCREEN_STAGE = "screen"
G2_STAGES = ("g2-noise", "g2-cost", "g2-cost2x", "g2-swap0", "g2-neighbour", "g2-feed")
STAGES = (SCREEN_STAGE, "judge-full") + G2_STAGES
SIDE_MIN_SHARE = 0.25
COMPACT_KEYS = ("entry_t", "exit_t", "side", "r_mid", "r_net_ftmo")


def is_mining(row_or_job):
    return row_or_job.get("lane") in LANES


# ------------------------------------------------------------------ the bound list (A15 §1.2; mining/SPEC.md §1, §8, §13)
COMPOSER = "mining/composer.py:intents"
PERIOD = ["2014-11", "2024-12"]
MODES = ["M0", "M1", "M2", "M3"]
ORDERED = ("n", "t", "p", "H", "m", "fast", "slow", "w", "T", "stop_atr", "r", "b")      # SPEC §13: parameters with neighbours


# SPEC §12.1 (routes, fixed per symbol) and §12.4 (cash sessions), copied here so the runner fixes every G2 stress (sceptic v2, 1)
ROUTE_NONE = ("AUDCAD", "AUDCHF", "AUDNZD", "CADCHF", "CHFJPY", "EURGBP", "EURNZD", "GBPAUD", "GBPCAD", "GBPCHF", "GBPNZD", "GBPUSD",
              "JP225", "NZDCHF", "NZDUSD", "USDCHF")
ROUTE_G3 = ("AUDJPY", "AUDUSD", "CADJPY", "EURAUD", "EURCAD", "EURCHF", "EURJPY", "EURUSD", "GBPJPY", "NZDCAD", "NZDJPY", "USDCAD",
            "USDJPY")
ROUTE_X2 = ("DE40", "STOXX50", "UK100", "US30", "US500", "USTEC", "XAGUSD", "XAUUSD", "XBRUSD", "XTIUSD")
CASH = {"US500": ["America/New_York", "09:30", "16:00"], "USTEC": ["America/New_York", "09:30", "16:00"],
        "US30": ["America/New_York", "09:30", "16:00"], "DE40": ["Europe/Berlin", "09:00", "17:30"],
        "STOXX50": ["Europe/Berlin", "09:00", "17:30"], "UK100": ["Europe/London", "08:00", "16:30"],
        "XAUUSD": ["America/New_York", "08:20", "13:30"], "XAGUSD": ["America/New_York", "08:20", "13:30"],
        "XTIUSD": ["America/New_York", "09:00", "14:30"], "XBRUSD": ["America/New_York", "09:00", "14:30"]}
NOISE = {"seed": 7, "jitter_spreads": 1.0, "shift_bars": 1}          # the main G2 noise test (§6.7, engine/nullcheck.py)


def route(symbol):
    for name, syms in (("none", ROUTE_NONE), ("g3", ROUTE_G3), ("x2", ROUTE_X2)):
        if symbol in syms:
            return name
    raise ValueError(f"{symbol}: no cost route in SPEC §12.1")


def expected_stress(stage, d):
    """(stress, noise) a mining job of this stage must carry, from the rule's def alone (sceptic SPEC v2, condition 1).
    g2-cost: x1.5 spread (+ swap x1.5 for class B / C), as the main G2; g2-cost2x: per symbol, x2 outside its cash session for the
    x2-route symbols, nothing for none / G3 symbols; g2-swap0: positive swap zeroed (class B / C only); g2-noise: the main noise."""
    base = {"spread_mult": 1.0, "swap_mult": 1.0, "zero_positive_swap": False}
    cls = d["class"]
    if stage == "g2-cost":
        return dict(base, spread_mult=1.5, swap_mult=1.5 if cls in ("B", "C") else 1.0), None
    if stage == "g2-cost2x":
        x2 = [x for x in d["symbols"] if route(x) == "x2"]
        if not x2:
            raise ValueError("g2-cost2x: the rule has no symbol on the x2 route (SPEC §12.1)")
        return dict(base, by_symbol={x: {"spread_mult": 2.0, "cash_session": CASH[x]} if route(x) == "x2" else {"spread_mult": 1.0}
                                     for x in d["symbols"]}), None
    if stage == "g2-swap0":
        if cls not in ("B", "C"):
            raise ValueError("g2-swap0 is for class B / C rules only (§6.7)")
        return dict(base, zero_positive_swap=True), None
    if stage == "g2-noise":
        return base, dict(NOISE)
    return base, None


def canonical(d):
    return json.dumps(d, sort_keys=True, separators=(",", ":"))


def def_hash(d):
    """SPEC §1, §8: SHA-256 of the rule definition's canonical JSON (sorted keys, no spaces)."""
    return hashlib.sha256(canonical(d).encode()).hexdigest()


def derived(d, strategy=COMPOSER):
    """Every job field a rule definition fixes (sceptic, SPEC v1 item 3): a mining job must carry exactly these."""
    from engine.context import FILTERS
    return {"strategy": strategy, "params": d, "symbols": list(d["symbols"]), "timeframe": d["timeframe"], "class": d["class"],
            "context": list(d.get("context") or []), "series": list(d.get("series") or []),
            "filters": {k: v for k, v in (d.get("filters") or {}).items() if k in FILTERS}, "period": list(PERIOD),
            "modes": list(MODES)}


def job_for(rule_id, d, stage=SCREEN_STAGE, strategy=COMPOSER, **extra):
    """The mining job of a rule definition (for the mining session's queueing script)."""
    st, nz = expected_stress(stage, d)
    j = {"idea_id": rule_id, "card": "mining/SPEC.md", "lane": "mining", "stage": stage, "rule_id": rule_id,
         "def_hash": def_hash(d), **derived(d, strategy), "stress": st}
    if nz:
        j["noise"] = nz
    j.update(extra)
    return j


def _leaves(d, pre=()):
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            out.update(_leaves(v, pre + (k,)))
        return out
    return {pre: json.dumps(d, sort_keys=True)}


def bound(repo=None):
    """The committed bound: BOUND.json and the rule list it names (jsonl, or .gz), its SHA-256 over the uncompressed bytes, every
    line's def_hash recomputed. Returns (meta, {rule_id: (def_hash, def)})."""
    import gzip
    repo = repo or REPO
    p = os.path.join(repo, "mining", "BOUND.json")
    if not os.path.isfile(p):
        raise ValueError("mining/BOUND.json is not there: no mining job before the rule list is bound (A15 §1.2)")
    meta = json.load(open(p))
    lp = os.path.join(repo, meta["list_file"])
    raw = gzip.open(lp).read() if lp.endswith(".gz") else open(lp, "rb").read()
    if hashlib.sha256(raw).hexdigest() != meta["list_sha256"]:
        raise ValueError(f"{meta['list_file']}: SHA-256 differs from BOUND.json's list_sha256")
    rules = {}
    for line in raw.decode().splitlines():
        if not line.strip():
            continue
        x = json.loads(line)
        if x["rule_id"] in rules:
            raise ValueError(f"rule list: {x['rule_id']} twice")
        if def_hash(x["def"]) != x["def_hash"]:
            raise ValueError(f"rule list: {x['rule_id']}'s def_hash is not the hash of its def")
        rules[x["rule_id"]] = (x["def_hash"], x["def"])
    if len(rules) != int(meta["n_rules"]):
        raise ValueError(f"rule list holds {len(rules)} rules, BOUND.json says {meta['n_rules']}")
    if "spec_sha256" in meta or "numpy_version" in meta or "engine_hash" in meta:     # all three required once bound for the draw
        sp = os.path.join(repo, "mining", "SPEC.md")
        if hashlib.sha256(open(sp, "rb").read()).hexdigest() != meta.get("spec_sha256"):
            raise ValueError("mining/SPEC.md differs from BOUND.json's spec_sha256 (any change voids the list)")
        if np.__version__ != meta.get("numpy_version"):
            raise ValueError(f"numpy {np.__version__} differs from BOUND.json's {meta.get('numpy_version')}")
        from engine.hash import engine_hash
        if engine_hash() != meta.get("engine_hash"):
            raise ValueError(f"engine hash {engine_hash()} differs from BOUND.json's pinned {meta.get('engine_hash')} (A15 §10.6)")
    if meta.get("null_symbols") is not None and not isinstance(meta["null_symbols"], list):
        raise ValueError("BOUND.json null_symbols must be the list of symbols")
    return meta, rules


def check_job(job, repo=None, rules=None, meta=None):
    """Runner guard for a mining job (A15 §1.2, §2; sceptic SPEC v1 item 3). Raises ValueError unless the job is exactly a drawn
    rule (or a G2 row of one): def_hash recomputed from params, every other field derived from the definition."""
    if job["lane"] == "mining-null":
        raise ValueError("lane 'mining-null' has no jobs: the null re-scores the stored arrays (A15 §5)")
    if job["stage"] not in STAGES:
        raise ValueError(f"mining stage {job['stage']!r}: one of {STAGES}")
    if rules is None:
        meta, rules = bound(repo)
    strategy = (meta or {}).get("strategy", COMPOSER)
    d = job.get("params") or {}
    if job.get("def_hash") not in (None, def_hash(d)):
        raise ValueError(f"{job.get('rule_id')}: the job's def_hash is not the hash of its params")
    for k in ("symbols", "context", "series"):
        v = list(d.get(k) or [])
        if v != sorted(v):
            raise ValueError(f"{job.get('rule_id')}: def {k} must be sorted (the hash is over the def as given)")
    want = derived(d, strategy)
    diff = [k for k, v in want.items() if (job.get(k) if k not in ("modes",) else sorted(job.get(k) or [])) != v]
    if diff:
        raise ValueError(f"{job.get('rule_id')}: job fields {diff} differ from what the rule definition gives (2014-11 -> 2024-12, "
                         f"all four modes, symbols / timeframe / class / context / series / engine filters from params)")
    if job["stage"] in (SCREEN_STAGE, "judge-full"):
        rid = job.get("rule_id")
        if rid not in rules:
            raise ValueError(f"mining rule {rid!r} is not on the bound list")
        if rules[rid][0] != def_hash(d):
            raise ValueError(f"mining rule {rid}: definition hash {def_hash(d)[:16]} differs from the bound list's {rules[rid][0][:16]}")
    else:
        pid = job.get("parent_rule_id")
        if pid not in rules:
            raise ValueError(f"G2 row: parent rule {pid!r} is not on the bound list")
        a, b = _leaves(rules[pid][1]), _leaves(d)
        changed = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
        if job["stage"] == "g2-neighbour":
            if len(changed) != 1 or changed[0][-1] not in ORDERED:
                raise ValueError(f"G2 neighbour of {pid}: must change exactly one ordered parameter {ORDERED}, changes {changed}")
        elif changed:
            raise ValueError(f"G2 row of {pid} ({job['stage']}): the definition must equal the parent's, changes {changed}")
    if job.get("synthetic_edge_r"):
        raise ValueError("a mining job has no synthetic edge")
    st, nz = expected_stress(job["stage"], d)
    have = {"spread_mult": 1.0, "swap_mult": 1.0, "zero_positive_swap": False, **(job.get("stress") or {})}
    if have != st or (job.get("noise") or None) != nz:
        raise ValueError(f"{job.get('rule_id')} ({job['stage']}): stress {job.get('stress')} / noise {job.get('noise')} differ from "
                         f"the fixed ones {st} / {nz} (SPEC §12, sceptic v2 condition 1)")
    return job


# ------------------------------------------------------------------ daily cap, real jobs first (A15 §7, §9)
def rows_today(ledger_dir, day=None):
    day = day or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    p = os.path.join(ledger_dir, day + ".jsonl")
    return sum(1 for x in open(p) if x.strip()) if os.path.isfile(p) else 0


def mining_room(ledger_dir, day=None):
    """How many mining jobs may still be claimed today (the 10,000 rows/day cap), at most BATCH_MAX at once."""
    return max(0, min(BATCH_MAX, DAILY_CAP - rows_today(ledger_dir, day)))


# ------------------------------------------------------------------ compact arrays (A15 §3.1)
def save_compact(path, logs_by_mode, symbols):
    """logs_by_mode: {mode: [trade log per symbol in `symbols` order]} -> one compact.npz."""
    out = {"symbols": np.array(symbols)}
    for m, logs in logs_by_mode.items():
        parts = [(i, lg) for i, lg in enumerate(logs) if len(lg["entry_t"])]
        sym = np.concatenate([np.full(len(lg["entry_t"]), i, np.int16) for i, lg in parts]) if parts else np.zeros(0, np.int16)
        for k, src in (("entry_t", "entry_t"), ("exit_t", "exit_t"), ("side", "side"), ("r_mid", "r_mid"), ("r_net", "r_net_ftmo")):
            v = [np.asarray(lg[src]) for _, lg in parts]
            dt = {"entry_t": np.int64, "exit_t": np.int64, "side": np.int8}.get(k, np.float64)
            out[f"{m}.{k}"] = np.concatenate(v).astype(dt) if v else np.zeros(0, dt)
        out[f"{m}.symbol"] = sym
    np.savez_compressed(path, **out)


def load_compact(path, modes=("M0", "M1", "M2", "M3")):
    """{mode: log} with the pipeline's names (entry_t, exit_t, symbol (str), side, r_mid, r_net_ftmo), sorted by entry time."""
    z = np.load(path, allow_pickle=False)
    syms = z["symbols"].astype(str)
    out = {}
    for m in modes:
        lg = {"entry_t": z[f"{m}.entry_t"], "exit_t": z[f"{m}.exit_t"], "side": z[f"{m}.side"].astype(np.int64),
              "r_mid": z[f"{m}.r_mid"], "r_net_ftmo": z[f"{m}.r_net"],
              "symbol": syms[z[f"{m}.symbol"].astype(int)] if len(syms) else np.zeros(0, str)}
        o = np.argsort(lg["entry_t"], kind="stable")
        out[m] = {k: v[o] for k, v in lg.items()}
    return out


# ------------------------------------------------------------------ k (A15 §4)
def count_k_mining(mining_rows, main_rows, n_drawn=N_RULES, g1_rows=None):
    """k = max(n_drawn, distinct drawn rules with a screen row) + the main pipeline's real rows (DESIGN A20 item 4: without the real
    ideas' G2 stress rows, pipeline.k_rows; g1_rows: results/g1.jsonl when None)."""
    screened = {r.get("rule_id") for r in mining_rows if is_mining(r) and r.get("stage") == SCREEN_STAGE and r.get("rule_id")}
    real = len(P.k_rows(main_rows, g1_rows)[0])
    return {"k": max(n_drawn, len(screened)) + real, "drawn": n_drawn, "screened_rules": len(screened), "main_real_rows": real}


def freeze_k(mining_rows, main_rows, path=None, note=""):
    """Write mining/K-FROZEN.json once (at the null's review). Refuses to overwrite."""
    p = path or os.path.join(REPO, "mining", "K-FROZEN.json")
    if os.path.exists(p):
        raise ValueError(f"{p} exists: the mining k is frozen once (A15 §4)")
    kc = count_k_mining(mining_rows, main_rows)
    rec = dict(kc, frozen_utc=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), note=note)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(rec, open(p, "w"), indent=1)
    return rec


def frozen_k(path=None):
    p = path or os.path.join(REPO, "mining", "K-FROZEN.json")
    if not os.path.isfile(p):
        raise ValueError("the mining k is not frozen yet (mining/K-FROZEN.json): no mined verdict before the null's review")
    return json.load(open(p))["k"]


def luck(k, log):
    """The mining luck bar of A15 §4 at the frozen k, window FROM_MS, the log's own VR; z = max(z_k, z*) via zstar."""
    return P.luck_bar(k, FROM_MS, P.variance_ratio(log, FROM_MS))


# ------------------------------------------------------------------ judging (A15 §3.3) and G2 (§3.4, §10)
def judge(log, k, zstar=None, firm="FTMO"):
    """G1 of a mined rule, one news mode: every G1 bar over the full window (from FROM_MS), the mining luck bar at the frozen k
    (raised to z* if the null's is higher), no near miss."""
    lk = luck(k, log)
    if zstar is not None:
        from statistics import NormalDist
        zk = NormalDist().inv_cdf(P.TH["luck_bar"]["quantile"] ** (1.0 / k))
        if zstar > zk:
            lk = dict(lk, bar=round(lk["sigma"] * zstar, 4), zstar=round(float(zstar), 4))
    g = P.g1(log, firm, FROM_MS, k=k, luck=lk)
    g["near_miss"] = False
    return g


def side_tests(log):
    """A15 §3.4: a side with under 25% of the trades fails; an empty side never passes."""
    n = P.n_of(log)
    out = {}
    for name, m in (("long", log["side"] > 0), ("short", log["side"] < 0)):
        share = float(m.sum()) / n if n else 0.0
        ok = bool(m.any()) and share >= SIDE_MIN_SHARE
        out[name] = (ok, ok, round(share, 4))
    return out


def fx2015_log(log):
    """A15 §10.5: the trades entered in the FX quarantine months removed (every symbol's: the mined rule is judged as one)."""
    return P.take(log, ~P.fx_quarantine_mask(log, every_symbol=True))


def g2(base, mode, cls, stressed, neighbours_logs, g1_res, declared_symbols):
    """G2 of a mined rule, one mode: the main G2 (§6.7) with FROM_MS for year_blocks, the mined side rule replacing the main one,
    and fx2015 = the judged log without the quarantine trades, at the same k and sigma (stress_g1 reuses the stored luck bar)."""
    stressed = dict(stressed)
    stressed["fx2015"] = fx2015_log(base)
    out = P.g2(base, mode, cls, True, stressed, neighbours_logs, P.stress_g1(g1_res, FROM_MS), declared_symbols=declared_symbols,
               from_ms=FROM_MS)
    for name, v in side_tests(base).items():
        out["tests"][name] = {"pass": v[0], "near": v[1], "value": v[2]}
    out["failed"] = [k for k, v in out["tests"].items() if not v["pass"]]
    out["pass"] = not out["failed"]
    return out


def judge_row(row, k, zstar=None, data_repo=None):
    """A mined rule's judgement from its row's compact arrays: per news mode judge(), eligible modes M1-M3 (no near miss)."""
    path = os.path.join(data_repo or REPO, row["run_path"], "compact.npz")
    logs = load_compact(path)
    g = {m: judge(lg, k, zstar) for m, lg in logs.items()}
    return {"idea_id": row["rule_id"], "rule_id": row["rule_id"], "route": "mined", "mined": True, "lane": "mining",
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "test_id": row["test_id"], "from_ms": FROM_MS,
            "k": {"k": k, "frozen": True}, "zstar": zstar, "g1": g, "eligible": P.eligible_modes(g, allow_near_miss=False)}


def record(res, path=None):
    """Append a mined judgement to runs/mining/g1.jsonl (never edited; inside the firewall, A15 §6)."""
    p = path or os.path.join(REPO, "runs", "mining", "g1.jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a") as fh:
        fh.write(json.dumps(res, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    return res


# ------------------------------------------------------------------ the null (A15 §5, §10.3)
def entry_day(t):
    """Amsterdam calendar day of each entry (days since 1970-01-01)."""
    t = np.asarray(t, np.int64)
    return (t + ams_offset_ms(t)) // DAY


def null_symbols():
    """Every store symbol, in a fixed order (the sign tables' rows)."""
    from engine import store
    return sorted(d for d in os.listdir(store.STORE_ROOT) if not d.startswith("."))


DAY0 = int(entry_day([FROM_MS])[0])
N_DAYS = int(entry_day([P.month_ms("2025-01")])[0]) - DAY0 + 2


def sign_tables(null_seed, replicates=NULL_REPLICATES, symbols=None):
    """[replicate, symbol, entry day] of +-1: one seeded sign per (symbol, Amsterdam entry day), the same in every mode and row.
    symbols: the list bound in BOUND.json (null_symbols; sceptic v2 condition 3), never whatever the store holds when the null runs."""
    if symbols is None:
        raise ValueError("sign_tables: pass BOUND.json's null_symbols")
    out = np.empty((replicates, len(symbols), N_DAYS), np.int8)
    for r in range(replicates):
        out[r] = np.random.default_rng([int(null_seed), int(r)]).choice(np.array([-1, 1], np.int8), size=(len(symbols), N_DAYS))
    return out, {s: i for i, s in enumerate(symbols)}


def flip(log, table, sym_index):
    """r_mid sign-flipped by one replicate's (symbol, entry day) sign; costs unflipped: r_net = flipped r_mid - (r_mid - r_net)."""
    if not P.n_of(log):
        return dict(log)
    si = np.array([sym_index[x] for x in log["symbol"].astype(str)]) if P.n_of(log) else np.zeros(0, int)
    d = entry_day(log["entry_t"]) - DAY0
    if d.min() < 0 or d.max() >= N_DAYS:
        raise ValueError("null flip: an entry outside 2014-11-01 -> 2024-12-31")
    sg = table[si, d].astype(float)
    out = dict(log)
    out["r_mid"] = log["r_mid"] * sg
    out["r_net_ftmo"] = out["r_mid"] - (log["r_mid"] - log["r_net_ftmo"])
    return out


def null_statistic(log_by_mode, firm="FTMO"):
    """A15 §5.2 for one null rule in one replicate: None unless it is green at the screen (M0, FTMO costs) and passes every judging
    bar except the luck bar in at least one of M1-M3; then the largest standardized Sharpe S / (sigma * max(1, sqrt(VR)))."""
    if not P.is_green(log_by_mode["M0"]["r_net_ftmo"]):
        return None
    best = None
    for m in ("M1", "M2", "M3"):
        lg = log_by_mode[m]
        g = P.g1(lg, firm, FROM_MS, k=None)
        if g["failed"] or g["daily_sharpe"] is None:
            continue
        z = g["daily_sharpe"] / P.luck_bar(1, FROM_MS, P.variance_ratio(lg, FROM_MS))["sigma"]
        best = z if best is None or z > best else best
    return best


def null_rule(path, tables, sym_index):
    """One mining row's compact arrays through every replicate: [standardized Sharpe or None per replicate]."""
    logs = load_compact(path)
    out = []
    for r in range(len(tables)):
        m0 = flip(logs["M0"], tables[r], sym_index)
        if not P.is_green(m0["r_net_ftmo"]):
            out.append(None)
            continue
        out.append(null_statistic({"M0": m0, **{m: flip(logs[m], tables[r], sym_index) for m in ("M1", "M2", "M3")}}))
    return out


def null_run(paths, null_seed, symbols, replicates=NULL_REPLICATES, workers=12):
    """A15 §5: the sweep's rows re-scored in `replicates` sign-flipped replicates (exactly 60 for the sweep, §10.3). No ledger rows.
    null_seed and symbols from BOUND.json. Returns per replicate the max standardized Sharpe and the count of null rules passing every
    non-luck bar, and z*."""
    from concurrent.futures import ProcessPoolExecutor
    tables, idx = sign_tables(null_seed, replicates, symbols)
    per = [[] for _ in range(replicates)]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(null_rule, paths, [tables] * len(paths), [idx] * len(paths), chunksize=50):
            for r, z in enumerate(res):
                if z is not None:
                    per[r].append(z)
    reps = [{"replicate": r, "max_z": round(max(z), 4) if z else None, "n_pass_nonluck": len(z)} for r, z in enumerate(per)]
    return {"replicates": reps, "zstar": zstar(reps), "rules": len(paths), "null_seed": int(null_seed), "n_replicates": replicates}


def zstar(replicates):
    """A15 §5.3 / §10.3: the highest standardized Sharpe of any null rule in any replicate + 0.01; None if no null rule passes
    the non-luck bars in any replicate (then z = z_k)."""
    zs = [r["max_z"] for r in replicates if r["max_z"] is not None]
    return round(max(zs) + 0.01, 4) if zs else None


# ------------------------------------------------------------------ ledger hashes (A15 §2)
def ledger_hashes(ledger_dir, out=None):
    """Append today's (byte length, SHA-256) of every ledger-mining file to mining/LEDGER-HASHES.md."""
    out = out or os.path.join(MINING, "LEDGER-HASHES.md")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = []
    for f in sorted(glob.glob(os.path.join(ledger_dir, "*.jsonl"))):
        b = open(f, "rb").read()
        lines.append(f"| {stamp} | {os.path.basename(f)} | {len(b)} | {hashlib.sha256(b).hexdigest()} |")
    new = not os.path.isfile(out)
    with open(out, "a") as fh:
        if new:
            fh.write("# ledger-mining hashes (A15 §2): one line per file per day\n\n| recorded | file | bytes | sha256 |\n|---|---|---|---|\n")
        fh.write("\n".join(lines) + ("\n" if lines else ""))
    return lines


def audit_hashes(ledger_dir, path=None):
    """Every recorded (bytes, sha256) must equal the hash of today's file cut to that length (append-only). Returns failures."""
    path = path or os.path.join(MINING, "LEDGER-HASHES.md")
    bad = []
    for line in open(path):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) != 4 or not c[2].isdigit():
            continue
        f = os.path.join(ledger_dir, c[1])
        b = open(f, "rb").read()[: int(c[2])] if os.path.isfile(f) else b""
        if len(b) != int(c[2]) or hashlib.sha256(b).hexdigest() != c[3]:
            bad.append((c[0], c[1]))
    return bad
