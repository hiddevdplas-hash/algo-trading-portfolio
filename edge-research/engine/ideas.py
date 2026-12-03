"""The real-idea route (DESIGN §6.3-6.6, A10.4, A11): screen zone -> tune grid -> walk-forward G1 with the ledger's k.

Pure reading of ledger rows and trade files; nothing here runs a backtest (the runner does) or writes the ledger (only the runner
does). Every route G1 judgement is appended to results/g1.jsonl by route_g1 itself (one row per judgement, never edited; DESIGN A20:
with its g1_id and ledger_seq, which stress jobs and the k filter read): the stored daily Sharpe,
k, sigma, VR and luck bar per news mode are what gatekeeper/open_locked.py re-checks before a locked-period open (A11.4).

  ~/.venvs/fastbt/bin/python -m engine.ideas screen IDEA-1000             zone of the idea's screen row(s)
  ~/.venvs/fastbt/bin/python -m engine.ideas exit-coverage IDEA-1000      A18 item 4: the symbols an exit variation covers
  ~/.venvs/fastbt/bin/python -m engine.ideas stress-jobs IDEA-1000 V1 [--submit]   G2 stress jobs of a route's stored G1 (§6.7, A20)
  ~/.venvs/fastbt/bin/python -m engine.ideas g2 IDEA-1000 V1              G2 of the route from its stress rows -> results/g2.jsonl

Exit variations (DESIGN A18): a route whose screen row carries an exit_override (X1 / X2, engine/exits.py) is judged with item 5's
rules: the green test on drift-adjusted R when the drift share > 1/3 (screen_result), the same switch for the luck bar's Sharpe and
the class C X1 Newey-West lag in G1 (route_g1 -> pipeline.g1_exit), and the G2 tests (65% on covered index / metal symbols, 30 per
side pooled) computed on each mode's stitched unseen log and stored with the judgement for G2 (pipeline.g2_with_exit merges them).
The override's symbols must equal exit_coverage() (the drift limit read from the idea's first screen row), and every tune row of the
route must carry the same override.
  ~/.venvs/fastbt/bin/python -m engine.ideas batch                        the weekly batch test (A11.5) as JSON
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from engine import pipeline as P, rules  # noqa: E402
from engine.hash import engine_hash  # noqa: E402

RESULTS = os.path.join(REPO, "results")
G1_FILE = P.G1_FILE
G2_FILE = os.path.join(RESULTS, "g2.jsonl")
STRESS_JOBS = os.path.join(REPO, "runs", "stress-jobs")
NULL_CN = os.path.join(REPO, "null", "COST-NEUTRAL.json")


def load_row(row, modes):
    """Trade logs of a row; entry_px and risk come along (A18's drift term reads them; nothing else does)."""
    return P.load_logs(os.path.join(REPO, row["run_path"]), row["symbols"], modes, extra=P.EXIT_LOG_KEYS)


def screen_stage(route):
    return "screen" if route == "base" else f"amber-{route}"


# ------------------------------------------------------------------ screen
def exit_coverage(idea_id, rows=None, load=load_row):
    """DESIGN A18 item 4: (covered symbols, long share per symbol) from the idea's FIRST real screen row (M0, default parameters):
    an index or metal symbol with more than 65% of those trades on one side keeps its original exit. [] = out of the route."""
    rows = P.read_ledger() if rows is None else rows
    first = [r for r in rows if P.is_real(r) and r.get("idea_id") == idea_id and r.get("stage") == "screen"]
    if not first:
        raise ValueError(f"{idea_id}: no real screen row")
    return P.drift_limit(load(first[0], ["M0"])["M0"], first[0]["symbols"])


def check_exit_override(row, rows=None, load=load_row):
    """An exit-variation row: its route is V1-V3 and its override covers exactly exit_coverage(). Returns the override."""
    ov = row.get("exit_override")
    if P.route_of(row) not in ("V1", "V2", "V3"):
        raise ValueError(f"{row['test_id']}: an exit override belongs to an amber variation route (V1-V3), not {P.route_of(row)}")
    cov, _ = exit_coverage(row["idea_id"], rows, load)
    if not cov:
        raise ValueError(f"{row['idea_id']}: every index / metal symbol is over the drift limit: out of the exit route (A18 item 4)")
    if sorted(ov["symbols"]) != sorted(cov):
        raise ValueError(f"{row['test_id']}: override symbols {ov['symbols']} differ from the drift limit's coverage {cov} (A18 item 4)")
    return ov


def screen_result(row, load=load_row, rows=None):
    """The zone of one screen / amber row (M0, FTMO costs; amber before costs, A11.1). An exit-variation row (A18): green only by the
    green test on drift-adjusted R when the drift switch is on; its drift share, dropped and gained entries are added. rows: the
    ledger, to check the override's coverage (A18 item 4); None skips that check (route_g1 always makes it)."""
    lg = load(row, ["M0"])["M0"]
    z = P.screen_zone(lg)
    ov = row.get("exit_override")
    if ov:
        if rows is not None:
            check_exit_override(row, rows, load)
        e = P.exit_screen_green(lg)
        z = dict(z, zone="green" if e["green"] else ("red" if z["zone"] == "red" else "amber"),
                 a18=dict(e, item=ov["item"], covered=ov["symbols"], dropped_entries=(ov.get("dropped_entries") or {}).get("M0"),
                          gained_entries=(ov.get("gained_entries") or {}).get("M0")))
    return dict(z, idea_id=row["idea_id"], stage=row["stage"], route=P.route_of(row), test_id=row["test_id"])


# ------------------------------------------------------------------ tune -> G1
def grid_points(axes):
    """axes: [(param name, [values]), ...] in the card's order -> (shape, list of value tuples in C order)."""
    shape = tuple(len(v) for _, v in axes)
    return shape, list(itertools.product(*[list(v) for _, v in axes]))


_ov_key = P.ov_key


def route_g1(idea_id, route, axes, rows=None, from_ms=None, load=load_row, rho_fn=P.route_rho, hold_h=None, g1_rows=None, out=None):
    """G1 of one route of a real idea from its tune rows in the ledger.
    axes: the card's declared grid [(param, [values])...]; every point must have exactly one real 'tune' row of this route whose
    other parameters, symbols and filters equal the route's screen row. The screen row's parameters are the card defaults: the
    walk-forward falls back to them in a training window without trades (A11.2). k = count_k over the ledger rows now (A10.4,
    A11.3-4); each news mode is judged with that k (luck bar with sigma from the mode's VR, A11.4).
    An exit-variation route (DESIGN A18; the screen row carries exit_override): every tune row carries the same override, its
    symbols equal exit_coverage(), G1 is pipeline.g1_exit (drift switch for the luck bar's Sharpe, class C X1 lag) and item 5's G2
    tests are stored per mode. hold_h: the largest finite hold on the declared grid in hours, before x 3 (required for class C X1).
    DESIGN A20: every judgement is recorded in results/g1.jsonl (out: another file) with its g1_id and the ledger's last test number
    (ledger_seq); a route with a stress row is never re-judged (item 4b). g1_rows: the recorded judgements, for count_k's stress
    filter (read from the file when None)."""
    rows = P.read_ledger() if rows is None else rows
    mine = [r for r in rows if P.is_real(r) and r.get("idea_id") == idea_id]
    st = [r["test_id"] for r in mine if P.route_of(r) == route and str(r.get("stage", "")).startswith("stress-")]
    if st:
        raise ValueError(f"{idea_id}/{route}: has stress rows ({st[0]} ...): its G1 is fixed and never re-judged (DESIGN A20 item 4b)")
    scr = [r for r in mine if r.get("stage") == screen_stage(route)]
    if not scr:
        raise ValueError(f"{idea_id}/{route}: no {screen_stage(route)} row")
    scr = scr[0]
    names = [a for a, _ in axes]
    shape, pts = grid_points(axes)
    pinned = P.first_screen_flags([r for r in rows if P.is_real(r)]).get(idea_id, {}).get("grid_size")
    if pinned != len(pts):                                              # sceptic re-check (D): the axes are the declared grid
        raise ValueError(f"{idea_id}/{route}: the axes give {len(pts)} points, the first screen row's grid size is {pinned}")
    rest = {k: v for k, v in (scr.get("variant") or {}).items() if k not in names}
    by = {}
    for r in mine:
        if r.get("stage") != P.GRID_STAGE or P.route_of(r) != route:
            continue
        v = r.get("variant") or {}
        if {k: x for k, x in v.items() if k not in names} != rest or r["symbols"] != scr["symbols"] \
                or (r.get("filters") or {}) != (scr.get("filters") or {}) or _ov_key(r) != _ov_key(scr):
            raise ValueError(f"{r['test_id']}: tune row differs from the route's screen row outside the grid axes")
        key = tuple(v.get(n) for n in names)
        if key not in pts:
            raise ValueError(f"{r['test_id']}: point {key} is not on the declared grid")
        if key in by:
            raise ValueError(f"{idea_id}/{route}: grid point {key} has two tune rows ({by[key]['test_id']}, {r['test_id']})")
        by[key] = r
    missing = [p for p in pts if p not in by]
    if missing:
        raise ValueError(f"{idea_id}/{route}: {len(missing)} of {len(pts)} grid points have no tune row yet")
    d_key = tuple((scr.get("variant") or {}).get(n) for n in names)
    if d_key not in pts:
        raise ValueError(f"{idea_id}/{route}: the screen's defaults {d_key} are not on the declared grid")
    modes = list(rules.MODES)
    grid_rows = [by[p] for p in pts]
    gl = [load(r, modes) for r in grid_rows]
    default = pts.index(d_key)
    choices = P.wf_select(gl, shape, default=default)
    kc = P.count_k(rows, idea_id, rho_fn=rho_fn, g1_rows=read_g1() if g1_rows is None else g1_rows)
    ov = scr.get("exit_override")
    extra = {}
    if ov:
        check_exit_override(scr, rows, load)
        if scr["class"] == "C" and ov["item"] == "X1" and not hold_h:
            raise ValueError(f"{idea_id}/{route}: a class C X1 route needs hold_h (the grid's largest finite hold, hours) for its NW lag")
        st = {m: P.wf_stitch(gl, choices, m) for m in modes}
        g = {m: P.g1_exit(st[m], scr["class"], ov["item"], hold_h, from_ms, k=kc["k"]) for m in modes}
        extra = {"exit_override": {"item": ov["item"], "symbols": ov["symbols"]}, "hold_h": hold_h,
                 "a18_g2_tests": {m: P.g2_exit_tests(st[m], ov["symbols"], from_ms) for m in modes},
                 "dropped_entries": {r["test_id"]: (r.get("exit_override") or {}).get("dropped_entries") for r in grid_rows}}
    else:
        g = {m: P.g1(P.wf_stitch(gl, choices, m), from_ms=from_ms, k=kc["k"]) for m in modes}
    seqs = [q for q in (P.test_seq(r.get("test_id")) for r in rows) if q is not None]
    res = {**extra, "idea_id": idea_id, "route": route, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "engine_hash": engine_hash(),
           "axes": [[a, list(v)] for a, v in axes], "default_index": default, "choices": choices, "from_ms": from_ms,
           "tune_test_ids": [r["test_id"] for r in grid_rows], "screen_test_id": scr["test_id"],
           "card_flags": P.first_screen_flags([r for r in rows if P.is_real(r)])[idea_id], "k": kc, "g1": g,
           "eligible": P.eligible_modes(g), "ledger_seq": max(seqs) if seqs else 0}
    res = dict(res, g1_id=P.g1_id(res))
    return record(res, out)


def record(res, path=None):
    """Append a route judgement to results/g1.jsonl (never edited)."""
    p = os.path.abspath(path or G1_FILE)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a") as fh:
        fh.write(json.dumps(res, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    return res


def read_g1(path=None):
    return P.read_g1(path or G1_FILE)


# ------------------------------------------------------------------ weekly batch test (A11.5)
def _before_luck(g):
    return [x for x in g["failed"] if x != "luck"]


def real_rates(rows=None, g1_rows=None, zone_fn=None):
    """Real ideas at the batch-test stages: green at the screen, >= 1 green route (screen or amber), through the G1 bars before
    the luck bar (any route, any mode M1-M3), through G1 with the luck bar. zone_fn(row) -> zone (default: screen_result)."""
    rows = P.read_ledger() if rows is None else rows
    g1_rows = read_g1() if g1_rows is None else g1_rows
    zone_fn = zone_fn or (lambda r: screen_result(r)["zone"])
    real = [r for r in rows if P.is_real(r)]
    ideas = sorted({r["idea_id"] for r in real if r.get("stage") == "screen"})
    green, route_green, g1_pre, g1_luck = set(), set(), set(), set()
    for r in real:
        if r.get("stage") in P.SCREEN_STAGES and r["idea_id"] in ideas:
            z = zone_fn(r)
            if z == "green":
                route_green.add(r["idea_id"])
                if r["stage"] == "screen":
                    green.add(r["idea_id"])
    for g in g1_rows:
        for m in ("M1", "M2", "M3"):
            if m in g["g1"] and not _before_luck(g["g1"][m]):
                g1_pre.add(g["idea_id"])
            if m in g["g1"] and g["g1"][m]["pass"]:
                g1_luck.add(g["idea_id"])
    n = len(ideas)
    sh = lambda s: round(len(s & set(ideas)) / n, 4) if n else None
    return {"ideas_screened": n, "green_at_screen": sh(green), "green_route": sh(route_green), "g1_before_luck": sh(g1_pre),
            "g1_with_luck": sh(g1_luck)}


def expected_noise_clears(g1_rows):
    """Per quarter: route judgements, and the expected number of zero-edge routes clearing the luck bar at the k in force,
    sum over routes of 1 - 0.95^(w / k), w = the route's k_eff weight (A10.4), k = the k it was judged at."""
    q = P.TH["luck_bar"]["quantile"]
    out = {}
    for g in g1_rows:
        y, mth = int(g["ts"][:4]), int(g["ts"][5:7])
        key = f"{y}-Q{(mth - 1) // 3 + 1}"
        k = g["k"]["k"]
        w = (g["k"].get("per_route") or {}).get(f"{g['idea_id']}/{g['route']}", {}).get("k_eff", g["k"].get("own_k_eff", 1.0))
        o = out.setdefault(key, {"routes_judged": 0, "expected_noise_clears": 0.0})
        o["routes_judged"] += 1
        o["expected_noise_clears"] = round(o["expected_noise_clears"] + 1 - q ** (min(w, k) / k), 4)
    return out


def locked_by_quarter(path=None):
    p = path or os.path.join(REPO, "gatekeeper", "locked-checks.jsonl")
    out = {}
    for x in (json.loads(l) for l in open(p) if l.strip()) if os.path.isfile(p) else []:
        y, mth = int(x["ts"][:4]), int(x["ts"][5:7])
        o = out.setdefault(f"{y}-Q{(mth - 1) // 3 + 1}", {"opened": 0, "refused_luck_bar": 0, "guard_passed": 0})
        o[{"opened": "opened", "refused: luck bar": "refused_luck_bar"}.get(x["result"], "guard_passed")] += 1
    return out


COST_NEUTRAL_NOTE = ("PROXY (sceptic re-check C): the cost-neutral null's green-route and 'G1 before luck' shares come from each random "
                     "strategy's default path on M0, amber variations as slices of the screen log, no grid, no walk-forward, no G2; "
                     "the real ideas' G1 shares are walk-forward on the grid, all modes. Compare the levels, not exactly.")


def batch_test(rows=None, g1_rows=None, zone_fn=None):
    """DESIGN §7 + A11.5: the real ideas' rates next to the cost-neutral null (null/COST-NEUTRAL.json) and the 0.5% reference;
    locked opens per quarter next to the expected false finalists from noise."""
    g1_rows = read_g1() if g1_rows is None else g1_rows
    cn = json.load(open(NULL_CN)) if os.path.isfile(NULL_CN) else None
    return {"real": real_rates(rows, g1_rows, zone_fn),
            "null_cost_neutral": None if cn is None else cn["rates"],
            "null_cost_neutral_note": COST_NEUTRAL_NOTE,
            "null_reference_reaching_gatekeeper": P.TH["null"]["target_share"],
            "locked_opens_by_quarter": locked_by_quarter(),
            "expected_noise_clears_by_quarter": expected_noise_clears(g1_rows)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=("screen", "batch", "exit-coverage", "stress-jobs", "g2"))
    ap.add_argument("idea", nargs="?")
    ap.add_argument("route", nargs="?")
    ap.add_argument("--submit", action="store_true")
    a = ap.parse_args(argv)
    if a.action == "screen":
        allr = P.read_ledger()
        rows = [r for r in allr if P.is_real(r) and r["idea_id"] == a.idea and r.get("stage") in P.SCREEN_STAGES]
        print(json.dumps([screen_result(r, rows=allr) for r in rows], indent=1))
    elif a.action == "stress-jobs":
        jobs = stress_jobs(a.idea, a.route)
        d = os.path.join(STRESS_JOBS, f"{a.idea}-{a.route}-{time.strftime('%Y%m%d%H%M%S')}")
        os.makedirs(d, exist_ok=True)
        paths = []
        for k, j in enumerate(jobs):
            paths.append(os.path.join(d, f"{k:03d}-{j['stage']}.json"))
            json.dump(j, open(paths[-1], "w"), indent=1)
        print(f"{len(jobs)} jobs in {os.path.relpath(d, REPO)}")
        if a.submit:
            from engine import runner as R
            print(f"queued {len(R.submit(paths))}")
    elif a.action == "g2":
        res = record_g2(route_g2(a.idea, a.route))
        print(json.dumps({"verdict": res["verdict"], "failed": {m: g["failed"] for m, g in res["g2"].items()},
                          "cot": {m: g["tests"]["cot"] for m, g in res["g2"].items() if "cot" in g["tests"]}}, indent=1))
    elif a.action == "exit-coverage":
        cov, ls = exit_coverage(a.idea)
        print(json.dumps({"idea_id": a.idea, "covered": cov, "long_share_first_screen_m0": ls}, indent=1))
    else:
        print(json.dumps(batch_test(), indent=1))




# ------------------------------------------------------------------ G2 stress (DESIGN §6.7, A4, A11.4, A14 item 7, A18 item 5, A20)
NOISE = P.NOISE                                                  # the noise test of the null and the mining G2 (one definition)
stress_kinds = P.stress_kinds                                    # {kind: [fields per fixed seed]} (A20 items 2 and 7)


def stored_g1(idea_id, route, g1_rows=None):
    """The route's latest G1 judgement in results/g1.jsonl (G2 runs on its parameter path, k, sigma and luck bar)."""
    g1_rows = read_g1() if g1_rows is None else g1_rows
    mine = [g for g in g1_rows if g["idea_id"] == idea_id and g["route"] == route]
    if not mine:
        raise ValueError(f"{idea_id}/{route}: no stored G1 judgement in results/g1.jsonl")
    return mine[-1]


def _by_test(rows):
    return {r["test_id"]: r for r in rows}


def _stress_rows(rows, idea_id, route):
    return [r for r in rows if P.is_real(r) and r.get("idea_id") == idea_id and P.route_of(r) == route
            and str(r.get("stage", "")).startswith("stress-")]


def _slot_name(kind, seed, kinds):
    return kind if len(kinds[kind]) == 1 else f"{kind}:{seed}"


def green_routes_without_g1(idea_id, rows, g1_rows, zone_fn=None):
    """DESIGN A20 item 4, order of work: the idea's green routes (screen or amber row, zone by screen_result) that have no recorded
    G1 judgement yet. Stress jobs wait for them: the first stress row freezes the idea, after which no tune job runs."""
    zone_fn = zone_fn or (lambda r: screen_result(r, rows=rows)["zone"])
    have = {g["route"] for g in g1_rows if g.get("idea_id") == idea_id}
    out = []
    for r in rows:
        if P.is_real(r) and r.get("idea_id") == idea_id and r.get("stage") in P.SCREEN_STAGES:
            rt = P.route_of(r)
            if rt not in have and rt not in out and zone_fn(r) == "green":
                out.append(rt)
    return out


def stress_jobs(idea_id, route, rows=None, g1_rows=None, zone_fn=None):
    """The G2 stress jobs of a route: one per grid point, kind and fixed seed (COT: 11-15), each a copy of that point's tune row
    (same module, parameters, symbols, filters, inputs and exit override) with the stage stress-<kind> and the g1_id of the G1 it is
    built from (the route's latest). Only for a route eligible at >= 1 firm mode (§6.6), without stress rows yet (A20 item 4: a
    rerun is a full supersedes set after a logged engine fix, not built), and once every green route of the idea has a recorded G1
    (A20 item 4, order of work; zone_fn(row) -> zone, default screen_result). The runner refuses any other stress job."""
    rows = P.read_ledger() if rows is None else rows
    g1_rows = read_g1() if g1_rows is None else g1_rows
    g = stored_g1(idea_id, route, g1_rows)
    if not g.get("g1_id"):
        raise ValueError(f"{idea_id}/{route}: its stored G1 has no g1_id (recorded before DESIGN A20): no stress jobs from it")
    if not g.get("eligible"):
        raise ValueError(f"{idea_id}/{route}: not eligible at any firm mode in its stored G1: no G2")
    done = _stress_rows(rows, idea_id, route)
    if done:
        raise ValueError(f"{idea_id}/{route}: already has stress rows ({done[0]['test_id']} ...): no new stress jobs (DESIGN A20 item 4)")
    wait = green_routes_without_g1(idea_id, rows, g1_rows, zone_fn)
    if wait:
        raise ValueError(f"{idea_id}: green route(s) {wait} have no recorded G1 yet: stress jobs wait for them (DESIGN A20 item 4, "
                         f"order of work; the first stress row freezes the idea)")
    bt = _by_test(rows)
    tune = [bt[t] for t in g["tune_test_ids"]]
    jobs = []
    for kind, specs in stress_kinds(tune[0]["class"], tune[0].get("series")).items():
        for fields in specs:
            for r in tune:
                j = {"idea_id": r["idea_id"], "card": r["card"], "lane": r["lane"], "stage": f"stress-{kind}", "route": route,
                     "strategy": r["strategy"], "params": r["variant"], "grid_id": r["grid_id"], "grid_size": r["grid_size"],
                     "symbols": r["symbols"], "timeframe": r["timeframe"], "period": r["period"], "class": r["class"],
                     "modes": list(rules.MODES), "filters": r.get("filters") or {}, "venue": r.get("venue", "ftmo"), "g1_id": g["g1_id"],
                     "note": f"G2 stress {kind} of {idea_id}/{route}, tune row {r['test_id']}, G1 {g['g1_id']}",
                     **json.loads(json.dumps(fields))}
                for key in ("context", "series", "fx_index"):
                    if r.get(key):
                        j[key] = r[key]
                if r.get("exit_override"):
                    j["exit_override"] = {"item": r["exit_override"]["item"], "symbols": r["exit_override"]["symbols"]}
                jobs.append(j)
    return jobs


def route_g2(idea_id, route, rows=None, g1_rows=None, load=load_row):
    """G2 of a route from its stress rows in the ledger, on the parameter path, k and luck bar of the G1 judgement its stress jobs
    were built from (their g1_id; refused if the route was re-judged at G1 after it, A20 item 4b). Every stress row matches one tune
    row of that G1 exactly (module commit and its pinned deps, parameters, symbols, filters, inputs, exit override) and carries one
    of its kind's fixed specs; each kind and seed covers every grid point once. Judged in the route's eligible modes; the verdict per
    mode is pass / near miss / fail (§6.6a: a near miss on at most one non-safety bar over G1 and G2). COT (A20 item 2): a mode
    passes if >= 3 of its 5 seeded runs pass G1 outright, a safety bar."""
    rows = P.read_ledger() if rows is None else rows
    g1_rows = read_g1() if g1_rows is None else g1_rows
    st = _stress_rows(rows, idea_id, route)
    if not st:
        raise ValueError(f"{idea_id}/{route}: no stress rows yet")
    ids = sorted({str(r.get("g1_id")) for r in st})
    if len(ids) != 1:
        raise ValueError(f"{idea_id}/{route}: stress rows name {len(ids)} G1 judgements {ids}: one route, one G1 (A20 item 4b)")
    mine = [x for x in g1_rows if x["idea_id"] == idea_id and x["route"] == route]
    at = [i for i, x in enumerate(mine) if x.get("g1_id") == ids[0]]
    if not at:
        raise ValueError(f"{idea_id}/{route}: G1 {ids[0]} of its stress rows is not in results/g1.jsonl")
    if at[0] != len(mine) - 1:
        raise ValueError(f"{idea_id}/{route}: re-judged at G1 after G1 {ids[0]} its stress jobs were built from: refused (A20 item 4b)")
    g = mine[at[0]]
    if not g.get("eligible"):
        raise ValueError(f"{idea_id}/{route}: not eligible at any firm mode in its stored G1: no G2")
    bt = _by_test(rows)
    tune = [bt[t] for t in g["tune_test_ids"]]
    names = [a for a, _ in g["axes"]]
    shape = tuple(len(v) for _, v in g["axes"])
    key = lambda r: tuple((r.get("variant") or {}).get(n) for n in names)
    pos = {key(r): k for k, r in enumerate(tune)}
    kinds = stress_kinds(tune[0]["class"], tune[0].get("series"))
    seeds = {k: [P.stress_seed(dict(f, stage=f"stress-{k}")) for f in v] for k, v in kinds.items()}
    by = {(k, s): [None] * len(tune) for k, v in seeds.items() for s in v}
    for r in st:
        kind = r["stage"][len("stress-"):]
        if kind not in kinds:
            raise ValueError(f"{r['test_id']}: stage {r['stage']} is not a G2 stress of this route ({sorted(kinds)})")
        why = P.stress_match(r, g, bt)
        if why:
            raise ValueError(f"{r['test_id']}: {why}")
        if not P.stress_spec_ok(r):
            raise ValueError(f"{r['test_id']}: ran {P.stress_spec(r)}, not one of the fixed {r['stage']} specs")
        slot = (kind, P.stress_seed(r))
        p = pos[key(r)]
        if by[slot][p] is not None:
            raise ValueError(f"{idea_id}/{route}: point {key(r)} has two {slot} rows ({by[slot][p]['test_id']}, {r['test_id']})")
        by[slot][p] = r
    missing = {_slot_name(k, s, kinds): sum(x is None for x in v) for (k, s), v in by.items() if any(x is None for x in v)}
    if missing:
        raise ValueError(f"{idea_id}/{route}: stress rows missing per kind {missing}")
    modes = list(rules.MODES)
    gl = [load(r, modes) for r in tune]
    if P.wf_select(gl, shape, default=g["default_index"]) != g["choices"]:
        raise ValueError(f"{idea_id}/{route}: the tune rows no longer give the stored parameter path")
    stress_gl = {k: [load(r, modes) for r in by[(k, seeds[k][0])]] for k in kinds if k != "cot"}
    if "cot" in kinds:
        stress_gl["cot"] = [[load(r, modes) for r in by[("cot", s)]] for s in seeds["cot"]]
    t0 = tune[0]
    fx = P.fx_idea(t0["symbols"], t0.get("context") or (), t0.get("fx_index") or ())
    ov = g.get("exit_override")
    res = P.g2_route(gl, stress_gl, g["choices"], shape, g["default_index"], g["g1"], g["eligible"], t0["class"], t0["symbols"], fx=fx,
                     from_ms=g.get("from_ms"), exit_route=dict(ov, hold_h=g.get("hold_h")) if ov else None)
    return {"idea_id": idea_id, "route": route, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "engine_hash": engine_hash(),
            "g1_id": g["g1_id"], "g1_ts": g["ts"], "k": g["k"], "from_ms": g.get("from_ms"), "eligible": g["eligible"],
            "fx2015": bool(fx[0]), "exit_override": ov,
            "stress_test_ids": {_slot_name(k, s, kinds): [r["test_id"] for r in v] for (k, s), v in by.items()},
            "g2": {m: x["g2"] for m, x in res.items()}, "verdict": {m: x["verdict"] for m, x in res.items()},
            "passed_modes": [m for m, x in res.items() if x["verdict"] in ("pass", "near_miss")]}


def record_g2(res, path=None):
    """Append a route's G2 judgement to results/g2.jsonl (never edited). The first G2 judgement of a route governs (A20 item 4b): a
    second is refused (a rerun after a logged engine fix names the one it supersedes: not built yet)."""
    p = path or G2_FILE
    prior = [x for x in P.read_g1(p) if x.get("idea_id") == res["idea_id"] and x.get("route") == res["route"]]
    if prior:
        raise ValueError(f"{res['idea_id']}/{res['route']}: already judged at G2 ({prior[0]['ts']}); the first judgement governs (A20)")
    return record(res, p)

if __name__ == "__main__":
    main()
