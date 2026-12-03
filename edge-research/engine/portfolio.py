"""Process 2's ledger and row rules (DESIGN A22 items 7, 10, 15c, 15e; Stage B, null/PLAN-A22-STAGE-B.md).

`ledger-portfolio/` holds the basket runs, the mechanics checks and the basket stress rows. It is written only by the runner,
through append(); no reader of real tests opens it (pipeline.read_ledger lists ledger/ only), so process 1's k never sees it.

Rows (lane 'basket'):
  stage 'basket'      one judged run of a basket card: basket totals and pass / fail per news mode, fit risk per firm, the sealed
                      files' hashes. Counts in k_b. No per-symbol, per-side or per-member figure (item 10).
  stage 'mechanics'   the mechanics check before a card's commit: per member 'runs' and its trade count against the card's
                      expected count, nothing else. No field holds R or P&L (check_mechanics_row). Never counts in k_b.
  stage 'g2-*'        basket stress rows. Never count in k_b.
  stage 'replay'      before a locked open on an engine that changed since the judged run: the research run replayed in memory
                      and its basket totals compared with the judged row to the last digit; the row holds "identical" only.
  stage 'locked'      the basket's one locked-period open (item 13, A23 item 7): basket-level figures only. Written only by a
                      locked run (engine.locked), which only locked_open starts. Never counts in k_b.
Test ids: P<yyyymmdd>-<n>, n = the row's number in this ledger.
"""
import fcntl
import glob
import hashlib
import json
import os
from datetime import datetime, timezone

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("EDGE_DATA_REPO") or REPO
LEDGER_PORTFOLIO = os.path.join(DATA, "ledger-portfolio")
LANE = "basket"
STAGE_BASKET, STAGE_MECHANICS = "basket", "mechanics"
STAGES_G2 = ("g2-noise", "g2-cost", "g2-swap0", "g2-neighbours-up", "g2-neighbours-down", "g2-cot")
STAGE_LOCKED = "locked"                                   # the one locked-period open of a basket (item 13); never in k_b
NEIGHBOUR_SHARE_MIN_MEMBERS = 3                           # the neighbours row stores its share only from 3 stepping members on
FIGURES = ("result", "fit_risk", "g2_log_tests", "unscheduled_gap_flats")   # every basket figure of a judged row (the replay compares them)
STAGE_REPLAY = "replay"                                   # the research run replayed on a changed engine: "identical: yes / no" only
STAGES = (STAGE_BASKET, STAGE_MECHANICS) + STAGES_G2 + (STAGE_LOCKED, STAGE_REPLAY)
MECHANICS_ROW_KEYS = {"test_id", "ts", "job_id", "lane", "stage", "basket_id", "card", "basket_file", "basket_file_sha256",
                      "period", "modes", "engine_hash", "cost_hash", "data_hash", "members", "rerun_of", "note", "count_at_run"}
MECHANICS_MEMBER_KEYS = {"member", "idea_id", "runs", "error", "trades", "expected_trades", "symbols_without_trades"}


def check_folders():
    """Basket rows and sealed files live in the repo's own ledger-portfolio/ and runs/sealed/. With EDGE_DATA_REPO pointing
    elsewhere the "already run", "same month" and "opened already" checks would read another ledger than the project's
    (sceptic, 2026-11-29), so every basket-lane job is refused when the folders differ."""
    from engine import seal as S
    for have, want in ((LEDGER_PORTFOLIO, os.path.join(REPO, "ledger-portfolio")), (S.SEALED, os.path.join(REPO, "runs", "sealed"))):
        if os.path.realpath(have) != os.path.realpath(want):
            raise ValueError(f"basket job: {have} is not the repo's own {os.path.relpath(want, REPO)}/ (EDGE_DATA_REPO is set to "
                             "another folder); basket runs write to the project's ledger and sealed folder only")


def is_portfolio(row):
    return row.get("lane") == LANE


def files(ledger_dir=None):
    return sorted(glob.glob(os.path.join(ledger_dir or LEDGER_PORTFOLIO, "*.jsonl")))


def read(ledger_dir=None):
    return [json.loads(x) for f in files(ledger_dir) for x in open(f) if x.strip()]


def check_mechanics_row(row):
    """Item 15c: a mechanics row holds, per member, only 'runs' and trade counts. Any other key is refused, so no R can ride along."""
    extra = set(row) - MECHANICS_ROW_KEYS
    if extra:
        raise ValueError(f"mechanics row: keys {sorted(extra)} are not allowed (no P&L is kept; DESIGN A22 item 15c)")
    for m in row.get("members", []):
        extra = set(m) - MECHANICS_MEMBER_KEYS
        if extra:
            raise ValueError(f"mechanics row: member keys {sorted(extra)} are not allowed (DESIGN A22 item 15c)")
        tr = m.get("trades")
        if tr is not None and not (isinstance(tr, dict) and all(isinstance(v, int) and not isinstance(v, bool) for v in tr.values())):
            raise ValueError("mechanics row: 'trades' is {news mode: whole number of trades}")
        if not isinstance(m.get("runs"), bool):
            raise ValueError("mechanics row: 'runs' is true or false")


def check_row(row):
    if not is_portfolio(row):
        raise ValueError(f"{row.get('lane')!r} row refused for ledger-portfolio/: basket rows only")
    if row.get("stage") not in STAGES:
        raise ValueError(f"ledger-portfolio/: stage {row.get('stage')!r} is not one of {STAGES}")
    if not row.get("basket_id"):
        raise ValueError("ledger-portfolio/: a row needs its basket_id")
    if row["stage"] == STAGE_LOCKED:
        from engine import locked as LK
        if not LK.active():
            raise ValueError("ledger-portfolio/: a 'locked' row is written only by a locked run (engine.portfolio.locked_open)")
    if row["stage"] == STAGE_MECHANICS:
        check_mechanics_row(row)


def append(row_fn, ledger_dir=None):
    """Append one row under a lock; row_fn(test_id, count_at_run) builds it. Returns the row. The row is checked before anything
    is written."""
    d = ledger_dir or LEDGER_PORTFOLIO
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            n = sum(1 for f in files(d) for x in open(f) if x.strip())
            day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            row = row_fn(f"P{day.replace('-', '')}-{n + 1:05d}", {"rows": n + 1})
            check_row(row)
            with open(os.path.join(d, day + ".jsonl"), "a") as fh:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)
    return row


def basket_rows(rows, basket_id=None):
    """The judged basket rows that stand: stage 'basket', not superseded by a later correction row."""
    judged = [r for r in rows if r.get("stage") == STAGE_BASKET and (basket_id is None or r.get("basket_id") == basket_id)]
    gone = {r["supersedes"] for r in judged if r.get("supersedes")}
    return [r for r in judged if r["test_id"] not in gone]


# ------------------------------------------------------------------ the basket file (baskets/BASKET-NN.json)
# Transcribed by the gatekeeper's script from the card's member table (gatekeeper, 2026-11-25). No weights in it: item 6's weights
# are computed here from the expected trades a year.
CLASS_RANK = {"A": 0, "B": 1, "C": 2}
NAMED_MODES = {"A": ["M0", "M2", "M3"], "B": ["M0", "M2", "M3"], "C": ["M0", "M2"]}     # item 9
BASKET_KEYS = {"basket_id", "class", "named_modes", "members"}
MEMBER_KEYS = {"idea_id", "card", "strategy", "params", "param_steps", "symbols", "timeframe", "class",
               "expected_trades_per_year", "context", "series", "fx_index", "null_profile"}
MAX_PARAMS = 4                                             # A24 part A: 2 base parameters + 2 added conditions with one each
MEMBER_NEED = MEMBER_KEYS - {"context", "series", "fx_index"}
NULL_PROFILE_KEYS = {"stop_atr", "target_r", "hold_h", "long_share"}
SIZE = (10, 20)                                            # item 2, A23 item 5; tests may pass another range


def period():
    """The basket run's period (item 7): 2014-11 -> 2024-12, from the frozen thresholds."""
    from engine import pipeline as P
    return list(P.TH["a22"]["period"])


def file_sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load_basket(path, size=None):
    """The basket file, checked: exact keys, members in card order, the basket class = its highest member class, the named modes
    = item 9's for that class, 10-20 members, no member twice."""
    size = size or SIZE
    d = json.load(open(path))
    if set(d) != BASKET_KEYS:
        raise ValueError(f"basket file: keys must be exactly {sorted(BASKET_KEYS)}, not {sorted(d)}")
    if d["basket_id"] != os.path.basename(path)[:-len(".json")]:
        raise ValueError(f"basket file: basket_id {d['basket_id']!r} is not the file's name")
    ms = d["members"]
    if not isinstance(ms, list) or not size[0] <= len(ms) <= size[1]:
        raise ValueError(f"basket file: {len(ms) if isinstance(ms, list) else 'no'} members; a basket has {size[0]}-{size[1]}")
    for i, m in enumerate(ms):
        if not MEMBER_NEED <= set(m) <= MEMBER_KEYS:
            raise ValueError(f"basket file: member {i + 1} needs {sorted(MEMBER_NEED)} and may add context / series / fx_index; "
                             f"it has {sorted(m)}")
        if m["class"] not in CLASS_RANK:
            raise ValueError(f"basket file: member {i + 1} class {m['class']!r}")
        if not float(m["expected_trades_per_year"]) > 0:
            raise ValueError(f"basket file: member {i + 1} needs expected trades a year > 0")
        st = m["param_steps"]                              # item 3: one declared step each way per parameter, {name: [down, up]}
        if not isinstance(st, dict) or len(st) > MAX_PARAMS or not set(st) <= set(m["params"]) or \
                not all(isinstance(v, list) and len(v) == 2 for v in st.values()):
            raise ValueError(f"basket file: member {i + 1} param_steps must be {{parameter: [one step down, one step up]}} for at "
                             f"most {MAX_PARAMS} of its params")
        if set(m["null_profile"]) != NULL_PROFILE_KEYS:
            raise ValueError(f"basket file: member {i + 1} null_profile must hold exactly {sorted(NULL_PROFILE_KEYS)}")
    ids = [m["idea_id"] for m in ms]
    if len(set(ids)) != len(ids):
        raise ValueError("basket file: a member appears twice")
    top = max((m["class"] for m in ms), key=CLASS_RANK.get)
    if d["class"] != top:
        raise ValueError(f"basket file: class {d['class']!r}, but its highest member class is {top!r} (item 9)")
    if d["named_modes"] != NAMED_MODES[top]:
        raise ValueError(f"basket file: named modes for class {top} are {NAMED_MODES[top]}, not {d['named_modes']}")
    return d


def thresholds_sha():
    """SHA-256 of engine/thresholds.json as it stands: pinned in the registry at a basket card's commit ("a threshold changed")."""
    return file_sha(os.path.join(os.path.dirname(os.path.abspath(__file__)), "thresholds.json"))


def registry(path=None):
    """baskets/REGISTRY.json (the gatekeeper's): [{"basket_id", "commit", "counts_in_k_b", "status", "thresholds_sha256"}, ...] in
    commit order."""
    p = path or os.path.join(REPO, "baskets", "REGISTRY.json")
    if not os.path.isfile(p):
        raise ValueError("baskets/REGISTRY.json not found: a judged basket run needs the registry (k_b)")
    reg = json.load(open(p))
    ids = [e.get("basket_id") for e in reg]
    if len(set(ids)) != len(ids) or not all(isinstance(e.get("counts_in_k_b"), bool) for e in reg):
        raise ValueError("baskets/REGISTRY.json: every entry has one basket_id and counts_in_k_b true or false")
    return reg


def check_key(basket_id, reg=None):
    """The sealing key on disk must be the one pinned on the basket's registry entry at its card's commit (gatekeeper,
    2026-11-29): the key file is outside the engine hash, so a swapped key would otherwise only show in the rows."""
    from engine import seal as S
    if not os.path.isfile(S.PUBLIC_KEY):
        raise ValueError("basket job: engine/seal/public.pem is missing (the user's public key; item 10)")
    entry = next((e for e in (registry() if reg is None else reg) if e.get("basket_id") == basket_id), None)
    pinned = (entry or {}).get("public_key_sha256")
    if not pinned or pinned != file_sha(S.PUBLIC_KEY):
        raise ValueError(f"{basket_id}: the sealing key on disk is not the one pinned on its registry entry (public_key_sha256)")
    return pinned


def k_b_of(basket_id, reg):
    """The basket's 1-based position among the registry entries that count (item 11; discarded-and-counted drafts included)."""
    counted = [e["basket_id"] for e in reg if e["counts_in_k_b"]]
    if basket_id not in counted:
        raise ValueError(f"{basket_id} is not a counted entry of baskets/REGISTRY.json")
    return counted.index(basket_id) + 1


def ams_month(ts_utc):
    """'YYYY-MM' in Amsterdam of a row's UTC timestamp 'YYYY-MM-DD HH:MM:SS' (item 16)."""
    from zoneinfo import ZoneInfo
    t = datetime.strptime(ts_utc, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    return t.astimezone(ZoneInfo("Europe/Amsterdam")).strftime("%Y-%m")


def check_judged_run(j, runner, now_utc=None):
    """The runner's refusals for a judged basket run (item 15e). Called with require_committed. Fills in k_b, sigma0 and floors."""
    bid, rel = j["basket_id"], j["basket_file"]
    com = {name: runner.committed(p) for name, p in (("basket file", rel), ("basket card", j["card"]),
                                                     ("registry", "baskets/REGISTRY.json"),
                                                     ("per-card null", f"baskets/{bid}-NULL.json"))}
    for name, c in com.items():
        if not c:
            raise ValueError(f"basket job: the {name} is not committed or has uncommitted changes (basket card first, item 15e)")
    reg = registry()
    listed = {e["basket_id"] for e in reg}
    cards = {os.path.basename(p)[:-3] for p in runner._git("ls-files", "baskets/BASKET-*.md").stdout.split()
             if not p.endswith("-CORRECTION.md")}
    if cards - listed:
        raise ValueError(f"baskets/REGISTRY.json lacks committed basket card(s) {sorted(cards - listed)}: k_b cannot be trusted")
    entry = next((e for e in reg if e["basket_id"] == bid), None)
    if entry is None or not entry["counts_in_k_b"] or entry.get("status") != "committed":
        raise ValueError(f"{bid}: not a committed, counted entry of baskets/REGISTRY.json")
    if entry.get("thresholds_sha256") != thresholds_sha():
        raise ValueError(f"{bid}: engine/thresholds.json has changed since the basket card's commit (a threshold changed)")
    j["k_b"] = k_b_of(bid, reg)
    j["basket_file_commit"], j["card_commit"], j["registry_commit"] = com["basket file"], com["basket card"], com["registry"]
    check_members_unchanged(j, com["basket file"], runner)
    null = json.load(open(os.path.join(REPO, "baskets", f"{bid}-NULL.json")))
    if null.get("basket_file_sha256") != j["basket_file_sha256"]:
        raise ValueError(f"{bid}: baskets/{bid}-NULL.json was measured on another version of the basket file")
    j["null_commit"] = com["per-card null"]
    j["sigma0"] = {m: float(null["modes"][m]["sigma0_measured"]) for m in j["modes"]}
    j["floor"] = {m: float(null["modes"][m]["floor"][str(j["k_b"])]) for m in j["modes"]}
    check_key(bid, reg)
    rows = read()
    stand = basket_rows(rows, bid)
    queued = [p for q in ("pending", "running") for p in glob.glob(os.path.join(runner.QUEUE, q, "*.json"))
              if _is_judged_job(p, None)]
    if queued:
        raise ValueError(f"a judged basket job is already queued ({os.path.basename(queued[0])})")
    if j.get("correction_of"):                              # the one named exception to "second run" and "same month" (item 15e)
        check_correction(j, stand, runner)
        return j
    if stand:
        raise ValueError(f"{bid}: already run ({stand[0]['test_id']}); a basket runs once (item 15e)")
    month = ams_month((now_utc or datetime.now(timezone.utc)).strftime("%Y-%m-%d %H:%M:%S"))
    same = [r["test_id"] for r in basket_rows(rows) if ams_month(r["ts"]) == month]
    if same:
        raise ValueError(f"a basket was already run this calendar month ({same[0]}, {month} Amsterdam): at most one a month (item 16)")
    return j


def check_members_unchanged(j, basket_file_commit, runner):
    """Nothing of a member (its card, its module, a repo module it imports) may be newer than the basket file's commit. Used by
    the judged run against the basket file's own commit, and by every stress, replay and locked job against the commit stored
    in the judged row (A22 item 13: "exactly the basket as tested")."""
    if not basket_file_commit:
        raise ValueError(f"{j['basket_id']}: the judged row holds no basket_file_commit to check the members against")
    for i, m in enumerate(j["members"]):
        rid = (m.get("review") or {}).get("id")              # its look-ahead review record (reviews/<module>@<commit>.json)
        rev = (("look-ahead review", runner.committed(os.path.join("reviews", rid + ".json"))),) if rid else ()
        for what, c in (("card", m.get("card_commit")), ("module", m.get("strategy_commit"))) + \
                tuple((f"import {d}", c) for d, c in (m.get("strategy_deps") or {}).items()) + rev:
            if not c or runner._git("merge-base", "--is-ancestor", c, basket_file_commit).returncode != 0:
                raise ValueError(f"{j['basket_id']}: member {i + 1}'s {what} changed after the basket card's commit")


def check_same_files(j, runner):
    """A stress, replay or locked job runs on the basket file and the per-card null file the judged run used: both files' last
    commits must be the ones the judged row recorded (A25 item 6)."""
    bid = j["basket_id"]
    for what, path, key in (("basket file", j["basket_file"], "base_basket_file_commit"),
                            ("per-card null file", f"baskets/{bid}-NULL.json", "base_null_commit")):
        if not j.get(key) or runner.committed(path) != j[key]:
            raise ValueError(f"{bid}: the {what} is not the one the judged run used (changed, uncommitted, or the judged row "
                             "holds no commit for it)")


CORRECTION_FIELDS = ("engine fault", "test", "engine hash before", "engine hash after", "fix commit")


def correction_fields(text):
    """The machine-read rows `| field | value |` of baskets/BASKET-NN-CORRECTION.md; each exactly once."""
    out = {}
    for line in text.splitlines():
        c = [x.strip().strip("`") for x in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(c) >= 2 and c[0].lower() in CORRECTION_FIELDS:
            if c[0].lower() in out:
                raise ValueError(f"correction file: '{c[0]}' is given twice")
            out[c[0].lower()] = c[1]
    miss = [f for f in CORRECTION_FIELDS if not out.get(f)]
    if miss:
        raise ValueError(f"correction file lacks the rows {miss}")
    return out


def check_correction(j, stand, runner):
    """Item 15e's correction path: a judged run hit by an engine fault is re-run on the fixed engine; the new row supersedes the
    first, k_b unchanged. What code can check is checked here; that the re-run happens whichever way the first result went, and
    that a member bug is no engine fault, stay rules the gatekeeper holds (a member file newer than the basket file is refused
    above in any case)."""
    bid = j["basket_id"]
    first = next((r for r in stand if r["test_id"] == j["correction_of"]), None)
    if first is None:
        raise ValueError(f"{bid}: 'correction_of' {j['correction_of']!r} is not its standing judged row")
    rel = f"baskets/{bid}-CORRECTION.md"
    com = runner.committed(rel)
    if not com:
        raise ValueError(f"{bid}: {rel} is not committed (the gatekeeper commits it after the sceptic has read it)")
    f = correction_fields(open(os.path.join(REPO, rel), encoding="utf-8").read())
    now = runner.engine_hash()
    if first["engine_hash"] != f["engine hash before"] or now != f["engine hash after"] or now == first["engine_hash"]:
        raise ValueError(f"{bid}: the correction file's engine hashes ({f['engine hash before']} -> {f['engine hash after']}) are not "
                         f"the first row's ({first['engine_hash']}) and the engine's now ({now}), or the engine has not changed")
    fix = f["fix commit"]
    if runner._git("merge-base", "--is-ancestor", fix, com).returncode != 0 or com.startswith(fix) or fix.startswith(com):
        raise ValueError(f"{bid}: {rel} must be committed after the fix commit {fix}")
    test = f["test"]
    tp = os.path.join(REPO, test)
    if not (test.startswith("tests/") or test.startswith("null/")) or not os.path.isfile(tp) or not runner.committed(test):
        raise ValueError(f"{bid}: the correction's test {test!r} must be a committed file under tests/ or null/")
    text = open(tp, encoding="utf-8").read()
    if bid in text or "baskets/" in text:
        raise ValueError(f"{bid}: the correction's test {test} uses the basket; the fault must be shown without it (item 15e)")
    j["k_b"] = first["k_b"]                                 # unchanged, whatever the registry says today
    j["floor"] = {m: float(json.load(open(os.path.join(REPO, "baskets", f"{bid}-NULL.json")))["modes"][m]["floor"][str(j["k_b"])])
                  for m in j["modes"]}
    j["supersedes"] = first["test_id"]
    j["correction_commit"] = com


def _is_judged_job(path, basket_id):
    try:
        x = json.load(open(path))
    except (OSError, ValueError):
        return False
    return x.get("lane") == LANE and x.get("stage") == STAGE_BASKET and (basket_id is None or x.get("basket_id") == basket_id)


def validate(job, require_committed, runner, size=None):
    """A basket-lane job before it is queued. job: {"lane": "basket", "stage": "basket" | "mechanics", "basket_file":
    "baskets/BASKET-NN.json"}. Every member goes through the runner's own validation as a real job (card rows, inputs, committed
    module, look-ahead review). Returns the job with the members, weights, period and named modes filled in; a judged run also
    passes check_judged_run."""
    from engine import basket as B
    member_validate = runner.validate
    j = dict(job)
    if j.get("stage") not in STAGES:
        raise ValueError(f"basket job: stage {j.get('stage')!r} is not one of {STAGES}")
    rel = j.get("basket_file") or ""
    path = os.path.join(REPO, rel)
    if not rel.startswith("baskets/") or not os.path.isfile(path):
        raise ValueError(f"basket job: basket file {rel!r} not found under baskets/")
    b = load_basket(path, size)
    from engine import locked as LK
    check_folders()
    if j["stage"] == STAGE_LOCKED and not LK.active():
        raise ValueError("basket job: the locked period is opened only by engine.portfolio.locked_open (gatekeeper/open_locked.py)")
    j.update(basket_id=b["basket_id"], idea_id=b["basket_id"], card=rel[:-len(".json")] + ".md", basket_class=b["class"],
             period=[LK.FIRST, LK.CONFIG["until"]] if j["stage"] == STAGE_LOCKED else period(),
             modes=list(b["named_modes"]), basket_file_sha256=file_sha(path), venue="ftmo")
    j["weights"] = [float(w) for w in B.weights([m["expected_trades_per_year"] for m in b["members"]])]
    j["members"] = []
    if j["stage"] in STAGES_G2:
        check_stress_job(j, b, runner, require_committed)
    if j["stage"] == STAGE_LOCKED:
        check_locked_job(j, b, runner, require_committed)
    if j["stage"] == STAGE_REPLAY:
        check_replay_job(j, runner, require_committed)
    for i, m in enumerate(b["members"]):
        unit = {"idea_id": m["idea_id"], "card": m["card"], "lane": LANE, "route": "base",
                "stage": "basket-locked" if j["stage"] == STAGE_LOCKED else j["stage"],
                "strategy": m["strategy"], "params": m["params"], "symbols": m["symbols"], "timeframe": m["timeframe"],
                "class": m["class"], "period": j["period"], "modes": j["modes"], "venue": "ftmo", "_member": i,
                **{k: m[k] for k in ("context", "series", "fx_index") if m.get(k)}}
        if j["stage"] in STAGES_G2:
            unit.update(stress_fields(j, m))
        try:
            v = member_validate(unit, require_committed)
        except Exception as e:
            raise ValueError(f"basket job: member {i + 1} ({m['idea_id']}): {e}") from e
        if require_committed and (v.get("review") or {}).get("verdict") != "PASS":
            raise ValueError(f"basket job: member {i + 1} ({m['idea_id']}) has no PASS look-ahead review of its committed module")
        v["expected_trades_per_year"] = float(m["expected_trades_per_year"])
        j["members"].append(v)
    if j["stage"] == STAGE_BASKET:
        if not require_committed:
            raise ValueError("basket job: a judged run is validated with committed files only")
        check_judged_run(j, runner)
    if require_committed and j["stage"] in STAGES_G2 + (STAGE_LOCKED, STAGE_REPLAY):
        check_members_unchanged(j, j.get("base_basket_file_commit"), runner)     # exactly the basket as tested (item 13)
        check_same_files(j, runner)
    return j


def units(job):
    """The member runs of a basket-lane job, as work units for the runner: run in memory, no trade file (item 10, 15c)."""
    return [dict(m, job_id=f"{job['job_id']}#m{i + 1:02d}", _parent=job["job_id"], _in_memory=True, _tmp_dir=None)
            for i, m in enumerate(job["members"])]


def _years(job):
    from engine import pipeline as P
    return (P.month_ms(job["period"][1], 1) - P.month_ms(job["period"][0])) / (365.25 * 86_400_000)


# ------------------------------------------------------------------ the mechanics check (item 15c)
def finish_mechanics(job, parts, errors, stamp):
    """One mechanics row. parts: {member index: {symbol: {mode: (log, counters)}}} for the members that ran; errors: {member
    index: text}. Keeps counts only: no log, no series and no file leaves this function."""
    yrs = _years(job)
    members = []
    for i, m in enumerate(job["members"]):
        ok = i in parts and i not in errors
        rec = {"member": i + 1, "idea_id": m["idea_id"], "runs": bool(ok), "trades": None,
               "expected_trades": round(m["expected_trades_per_year"] * yrs, 1)}
        if ok:
            rec["trades"] = {mode: int(sum(len(parts[i][s][mode][0]["entry_t"]) for s in m["symbols"])) for mode in job["modes"]}
            rec["symbols_without_trades"] = sorted(s for s in m["symbols"]
                                                   if all(len(parts[i][s][mode][0]["entry_t"]) == 0 for mode in job["modes"]))
        else:
            rec["error"] = str(errors.get(i, "did not run"))[:300]
        members.append(rec)

    def row(test_id, count):
        return {"test_id": test_id, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "job_id": job["job_id"],
                "lane": LANE, "stage": STAGE_MECHANICS, "basket_id": job["basket_id"], "card": job["card"],
                "basket_file": job["basket_file"], "basket_file_sha256": job["basket_file_sha256"], "period": job["period"],
                "modes": job["modes"], "members": members, "rerun_of": job.get("rerun_of"), "note": job.get("note"),
                "count_at_run": count, **stamp}
    return append(row)


# ------------------------------------------------------------------ G2's re-run stresses (item 12): one job and one row each
def reads_cot(m):
    return any(str(n).startswith("cot:") for n in (m.get("series") or []))


def stress_fields(job, m):
    """What a stress stage changes on one member's run. The specs are process 1's fixed ones (pipeline.NOISE, A20's COT seeds)."""
    from engine import pipeline as P
    st = job["stage"]
    if st == "g2-noise":                                   # prices jittered by 1 spread, signals +1 bar (A4.4), seed 7
        return {"noise": dict(P.NOISE)}
    if st == "g2-cost":                                    # spread x 1.5; swap x 1.5 for class B / C
        return {"stress": {"spread_mult": 1.5, "swap_mult": 1.5 if m["class"] in ("B", "C") else 1.0}}
    if st == "g2-swap0":                                   # positive swap set to zero (A20.1)
        return {"stress": {"zero_positive_swap": True}}
    if st in ("g2-neighbours-up", "g2-neighbours-down"):   # every member one declared step, all its parameters together
        k = 1 if st.endswith("up") else 0
        return {"params": dict(m["params"], **{name: v[k] for name, v in m["param_steps"].items()})}
    if st == "g2-cot":                                     # COT +-1% on the members that read a COT series; the others unchanged
        return {"stress": {"cot_perturb": {"seed": int(job["seed"]), "pct": P.A20["cot_pct"]}}} if reads_cot(m) else {}
    raise ValueError(st)


def stress_key(x):
    return (x.get("base"), x.get("stage"), x.get("seed"))


def check_stress_job(j, b, runner, require_committed):
    """A basket stress job runs only on a judged row that stands and passed item 9 in every named mode, on the same basket file,
    once per kind (COT: once per fixed seed). It takes k_b, sigma0 and the floors from that row."""
    from engine import pipeline as P, seal as S
    rows = read()
    base = next((r for r in basket_rows(rows, j["basket_id"]) if r["test_id"] == j.get("base")), None)
    if base is None:
        raise ValueError(f"basket stress job: 'base' {j.get('base')!r} is not the standing judged row of {j['basket_id']}")
    if not base.get("pass"):
        raise ValueError(f"basket stress job: {base['test_id']} did not pass item 9; G2 is for a basket that passes (item 12)")
    if base["basket_file_sha256"] != j["basket_file_sha256"]:
        raise ValueError("basket stress job: the basket file is not the one the judged run used")
    if require_committed and not runner.committed(j["basket_file"]):
        raise ValueError("basket stress job: the basket file is not committed or has uncommitted changes")
    if j["stage"] == "g2-cot":
        if j.get("seed") not in P.A20["cot_seeds"]:
            raise ValueError(f"basket stress job: g2-cot needs 'seed', one of {P.A20['cot_seeds']} (A20 item 2)")
        if not any(reads_cot(m) for m in b["members"]):
            raise ValueError("basket stress job: no member reads a COT series")
    elif "seed" in j:
        raise ValueError(f"basket stress job: {j['stage']} takes no seed")
    if j["stage"].startswith("g2-neighbours") and not any(m["param_steps"] for m in b["members"]):
        raise ValueError("basket stress job: no member declares a parameter step")
    j["stepping_members"] = sum(1 for m in b["members"] if m["param_steps"])
    j["base_basket_file_commit"] = base.get("basket_file_commit")
    j["base_null_commit"] = base.get("null_commit")
    taken = [r["test_id"] for r in rows if stress_key(r) == stress_key(j)]
    queued = [os.path.basename(p) for q in ("pending", "running") for p in glob.glob(os.path.join(runner.QUEUE, q, "*.json"))
              if _stress_key_of(p) == stress_key(j)]
    if taken or queued:
        raise ValueError(f"basket stress job: {j['stage']} of {j['base']} already has {(taken or queued)[0]}; each stress runs once")
    check_key(j["basket_id"])
    j.update(k_b=base["k_b"], sigma0=base["sigma0_measured"], floor=base["floor"],
             base_net_r={m: base["result"][m]["actual"]["net_r"] for m in j["modes"]})


def _stress_key_of(path):
    try:
        x = json.load(open(path))
    except (OSError, ValueError):
        return None
    return stress_key(x) if x.get("lane") == LANE and x.get("stage") in STAGES_G2 else None


def finish_stress(job, parts, stamp):
    """One basket stress row: the stressed members re-judged in memory at the base row's k_b, sigma0 and floor; the row holds
    pass / fail per named mode and, where item 12 asks for one, the basket-level figure (share of the base P&L kept, trade-level
    profit factor). Member files are sealed as in the judged run."""
    from engine import basket as B, pipeline as P, seal as S
    first_ms, end_ms = P.month_ms(job["period"][0]), P.month_ms(job["period"][1], 1)
    th = P.TH["stress"]
    result, payload = {}, {}
    for mode in job["modes"]:
        logs = [P.concat([parts[i][s][mode][0] for s in m["symbols"]]) for i, m in enumerate(job["members"])]
        logs = [P.take(lg, np.asarray(lg["entry_t"]) >= first_ms) if P.n_of(lg) else lg for lg in logs]
        members = [B.prepare(lg, job["weights"][i], first_ms, end_ms) for i, lg in enumerate(logs)]
        report, private = B.judge(members, k_b=job["k_b"], sigma0=job["sigma0"][mode], floor=job["floor"][mode])
        net = float(private["actual"].sum())
        if job["stage"] in ("g2-noise", "g2-neighbours-up", "g2-neighbours-down"):
            keep = th["noise_keep"] if job["stage"] == "g2-noise" else th["neighbour_keep"]
            share = net / job["base_net_r"][mode]
            result[mode] = {"share_of_base_kept": round(share, 4), "needed": keep, "pass": bool(share >= keep)}
            if job["stage"] != "g2-noise" and job.get("stepping_members", 0) < NEIGHBOUR_SHARE_MIN_MEMBERS:
                del result[mode]["share_of_base_kept"]      # few members step: the share would show their own sensitivity (A25 item 12)
        elif job["stage"] == "g2-cost":
            wr = np.concatenate([np.asarray(lg["r_net_ftmo"], float)[k] * job["weights"][i] if P.n_of(lg) else np.zeros(0)
                                 for i, (lg, k) in enumerate(zip(logs, private["taken"]))])
            pf = P.pf(wr)
            result[mode] = {"profit_factor": round(pf, 4) if np.isfinite(pf) else None, "needed": th["cost_profit_factor"],
                            "pass": bool(pf >= th["cost_profit_factor"])}
        else:                                              # swap0, cot: still passes item 9
            result[mode] = {"pass": bool(report["pass"])}
        for i, lg in enumerate(logs):
            arrays = {k: (np.asarray(v).astype(str) if np.asarray(v).dtype == object else np.asarray(v)) for k, v in lg.items()}
            payload[f"member-{i + 1:02d}-{mode}"] = dict(arrays, taken=private["taken"][i], weight=np.array([job["weights"][i]]))

    def row(test_id, count):
        sealed = S.seal_members(f"{job['basket_id']}-{test_id}", payload)
        return {"test_id": test_id, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "job_id": job["job_id"],
                "lane": LANE, "stage": job["stage"], "basket_id": job["basket_id"], "card": job["card"], "base": job["base"],
                **({"seed": job["seed"]} if "seed" in job else {}), "basket_file": job["basket_file"],
                "basket_file_sha256": job["basket_file_sha256"], "period": job["period"], "modes": job["modes"], "k_b": job["k_b"],
                "result": result, "pass": bool(all(r["pass"] for r in result.values())), "sealed": sealed,
                "note": job.get("note"), "count_at_run": count, **stamp}
    return append(row)


def g2_verdict(base_test_id, rows=None, cot=None):
    """Item 12 for one judged row: every test's pass / fail (None while its row is missing) and the verdict once complete.
    cot: whether a member reads COT (default: read from the rows present). Safety bars, no near miss."""
    from engine import pipeline as P
    rows = read() if rows is None else rows
    base = next(r for r in rows if r["test_id"] == base_test_id)
    mine = [r for r in rows if r.get("base") == base_test_id and r.get("stage") in STAGES_G2]
    one = lambda st: next((bool(r["pass"]) for r in mine if r["stage"] == st), None)       # noqa: E731
    tests = {"noise": one("g2-noise"), "cost": one("g2-cost"), "swap0": one("g2-swap0"),
             "neighbours_up": one("g2-neighbours-up"), "neighbours_down": one("g2-neighbours-down")}
    seeds = {r["seed"]: bool(r["pass"]) for r in mine if r["stage"] == "g2-cot"}
    if cot or (cot is None and seeds):
        done = len(seeds) == len(P.A20["cot_seeds"])
        tests["cot"] = (sum(seeds.values()) >= P.A20["cot_min_pass"]) if done else None
    logt = base.get("g2_log_tests")
    for t in G2_LOG_TESTS:
        tests[t] = bool(all(logt[m][t] for m in base["modes"])) if isinstance(logt, dict) else None
    complete = all(v is not None for v in tests.values())
    return {"base": base_test_id, "tests": tests, "complete": complete, "pass": bool(all(tests.values())) if complete else None}


# ------------------------------------------------------------------ G2's log-only tests (item 12), in the judged job's memory
G2_LOG_TESTS = ("top5_trades", "fx2015", "long_short", "best_symbol")
G2_NOT_WRITTEN = "not written (item 9 failed)"


def g2_log_tests(job, logs, private, first_ms, end_ms, mode):
    """The four G2 tests that need member trades, for one news mode: pass / fail only (gatekeeper, 2026-11-25: a total next to
    the full total would be a per-trade, per-symbol or per-side figure, which item 10 bars).
      top5_trades   the actual stream's net R without the 5 taken trades with the largest weighted net R: still > 0
                    (the trades are taken out of the sum; the firm rules are not re-applied for five trades)
      fx2015        FX-symbol trades entered May-Jul 2015 removed (every symbol of a member that reads an FX context symbol or a
                    currency index, as pipeline.fx_idea), the firm rules re-applied: still passes every item-9 bar. True when
                    no member trades or reads FX.
      long_short    per side, the weighted net R per taken trade (sum of w x R / sum of w): none below -0.05
      best_symbol   without every trade on the symbol with the largest weighted net R (taken trades, all members), the firm
                    rules re-applied: the actual stream still > 0 (A4.1)"""
    from engine import basket as B, pipeline as P
    w = job["weights"]
    taken = private["taken"]
    wr = [np.asarray(lg["r_net_ftmo"], float)[k] * w[i] if P.n_of(lg) else np.zeros(0) for i, (lg, k) in enumerate(zip(logs, taken))]
    allr = np.concatenate(wr) if wr else np.zeros(0)
    out = {"top5_trades": bool(allr.sum() - np.sort(allr)[::-1][:5].sum() > 0)}

    def rerun(keep_fn):
        cut = [P.take(lg, keep_fn(i, lg)) if P.n_of(lg) else lg for i, lg in enumerate(logs)]
        ms = [B.prepare(lg, w[i], first_ms, end_ms) for i, lg in enumerate(cut)]
        return B.judge(ms, k_b=job["k_b"], sigma0=job["sigma0"][mode], floor=job["floor"][mode])

    fx = [P.fx_idea(m["symbols"], m.get("context"), m.get("fx_index")) for m in job["members"]]
    if any(f[0] for f in fx):
        rep, _ = rerun(lambda i, lg: ~P.fx_quarantine_mask(lg, every_symbol=fx[i][1]) if fx[i][0] else np.ones(P.n_of(lg), bool))
        out["fx2015"] = bool(rep["pass"])
    else:
        out["fx2015"] = True
    side = np.concatenate([np.asarray(lg["side"])[k] if P.n_of(lg) else np.zeros(0) for lg, k in zip(logs, taken)])
    wt = np.concatenate([np.full(int(k.sum()), w[i]) for i, k in enumerate(taken)])
    lim = P.TH["stress"]["side_min_r_per_trade"]
    out["long_short"] = bool(all(allr[side == d].sum() / wt[side == d].sum() >= lim for d in (1, -1) if (side == d).any()))
    sym = np.concatenate([np.asarray(lg["symbol"]).astype(str)[k] if P.n_of(lg) else np.zeros(0, str) for lg, k in zip(logs, taken)])
    if len(sym):
        names = np.unique(sym)
        best = names[int(np.argmax([allr[sym == s].sum() for s in names]))]
        _, prv = rerun(lambda i, lg: np.asarray(lg["symbol"]).astype(str) != best)
        out["best_symbol"] = bool(prv["actual"].sum() > 0)
    else:
        out["best_symbol"] = False
    return out


# ------------------------------------------------------------------ the A8.8 guard's two answers (read at the locked open)
A88_TRADES, A88_NET_R = 0.01, 0.10


def a88_flags(job, logs, taken):
    """DESIGN A8.8 for a basket (A22 item 13): are the basket's trades flattened at an unscheduled gap over 1% of its taken
    trades, and over 10% of its net R (weighted)? Two yes / no answers, no numbers (gatekeeper, 2026-11-25: they describe the run,
    not a member). The break kinds and the flag are engine.gaps' (moved unchanged from the gatekeeper's tool)."""
    from engine import pipeline as P, rules as RU
    from engine import gaps as UF
    n = k = 0
    r_all = r_flag = 0.0
    for i, (lg, tk) in enumerate(zip(logs, taken)):
        if not P.n_of(lg):
            continue
        sym = np.asarray(lg["symbol"]).astype(str)
        fl = np.zeros(len(sym), bool)
        for s_ in np.unique(sym):
            m = sym == s_
            win = UF.unscheduled_flat_windows(RU.breaks_from_gaps(*UF.gaps(str(s_))))
            fl[m] = UF.flag(np.asarray(lg["exit_t"])[m], np.asarray(lg["exit_name"])[m], win)
        r = np.asarray(lg["r_net_ftmo"], float) * job["weights"][i]
        n += int(tk.sum())
        k += int((fl & tk).sum())
        r_all += float(r[tk].sum())
        r_flag += float(r[fl & tk].sum())
    share_r = abs(r_flag) / abs(r_all) if r_all else (float("inf") if r_flag else 0.0)
    return {"over_1pct_of_trades": bool(n and k / n > A88_TRADES), "over_10pct_of_net_r": bool(share_r > A88_NET_R)}


# ------------------------------------------------------------------ the judged run (items 7-11)
def judged_figures(job, parts):
    """Everything a judged run computes from the members' logs, in memory: per named mode the basket report (basket.judge at the
    job's k_b, sigma0 and floor), fit risk per firm, G2's four log-only tests and the A8.8 answers; and the members' payloads
    for sealing. The judged run and the replay share it, so a replay compares like with like."""
    from engine import basket as B, pipeline as P
    first_ms, end_ms = P.month_ms(job["period"][0]), P.month_ms(job["period"][1], 1)
    result, fit, payload, g2, a88 = {}, {}, {}, {}, {}
    for mode in job["modes"]:
        logs = [P.concat([parts[i][s][mode][0] for s in m["symbols"]]) for i, m in enumerate(job["members"])]
        logs = [P.take(lg, np.asarray(lg["entry_t"]) >= first_ms) if P.n_of(lg) else lg for lg in logs]
        members = [B.prepare(lg, job["weights"][i], first_ms, end_ms) for i, lg in enumerate(logs)]
        report, private = B.judge(members, k_b=job["k_b"], sigma0=job["sigma0"][mode], floor=job["floor"][mode])
        result[mode] = report
        g2[mode] = g2_log_tests(job, logs, private, first_ms, end_ms, mode)
        a88[mode] = a88_flags(job, logs, private["taken"])
        f = B.fit_risk(private["actual"], private["open_risk"])
        fit[mode] = {"dd95_1y_r": f["dd95_1y_r"], "open_risk_p99_r": f["open_risk_p99_r"], "net_r_per_year": f["net_r_per_year"],
                     "firms": f["firms"]}
        for i, lg in enumerate(logs):
            arrays = {k: (np.asarray(v).astype(str) if np.asarray(v).dtype == object else np.asarray(v)) for k, v in lg.items()}
            payload[f"member-{i + 1:02d}-{mode}"] = dict(arrays, taken=private["taken"][i], weight=np.array([job["weights"][i]]),
                                                         daily_net=B.member_stream(members[i], private["taken"][i]))
    passed = all(result[m]["pass"] for m in job["modes"])
    figures = {"result": result, "fit_risk": fit, "g2_log_tests": g2 if passed else G2_NOT_WRITTEN, "unscheduled_gap_flats": a88}
    return figures, bool(passed), payload


def check_replay_job(j, runner, require_committed):
    """A replay runs on the basket's standing judged row that passed, on the same basket file, at that row's k_b, sigma0 and
    floors, once per engine hash."""
    rows = read()
    base = next((r for r in basket_rows(rows, j["basket_id"]) if r.get("pass")), None)
    if base is None:
        raise ValueError(f"replay: {j['basket_id']} has no standing judged row that passed item 9")
    if base["basket_file_sha256"] != j["basket_file_sha256"]:
        raise ValueError("replay: the basket file is not the one the judged run used")
    if require_committed and not runner.committed(j["basket_file"]):
        raise ValueError("replay: the basket file is not committed or has uncommitted changes")
    now = runner.engine_hash()
    if any(r.get("stage") == STAGE_REPLAY and r.get("base") == base["test_id"] and r.get("engine_hash") == now for r in rows):
        raise ValueError(f"replay: {base['test_id']} was already replayed on engine {now}")
    j.update(base=base["test_id"], k_b=base["k_b"], sigma0=base["sigma0_measured"], floor=base["floor"],
             base_figures={k: base.get(k) for k in FIGURES}, base_basket_file_commit=base.get("basket_file_commit"),
             base_null_commit=base.get("null_commit"))


def finish_replay(job, parts, stamp):
    """The replay's row: whether the research run on the current engine gives the judged row's basket report to the last digit,
    in every named mode. "identical: yes / no" and nothing else: no totals, no member file."""
    figures, _, _ = judged_figures(job, parts)
    same = json.loads(json.dumps(figures)) == job["base_figures"]       # every basket figure of the judged row, to the last digit

    def row(test_id, count):
        return {"test_id": test_id, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "job_id": job["job_id"],
                "lane": LANE, "stage": STAGE_REPLAY, "basket_id": job["basket_id"], "card": job["card"], "base": job["base"],
                "basket_file_sha256": job["basket_file_sha256"], "period": job["period"], "modes": job["modes"],
                "identical": bool(same), "count_at_run": count, **stamp}
    return append(row)


def replay_row(base_test_id, engine_hash, rows=None):
    return next((r for r in (read() if rows is None else rows) if r.get("stage") == STAGE_REPLAY
                 and r.get("base") == base_test_id and r.get("engine_hash") == engine_hash), None)


def finish_basket(job, parts, stamp):
    """One judged basket row. Everything that needs member data is computed here, in memory, before any file is written: the
    firm rules, both streams and every item-9 bar per named mode, fit risk per firm. Then the members' logs are sealed
    (runs/sealed/, engine.seal) and the row is appended with basket totals, pass / fail and the sealed files' hashes only."""
    from engine import seal as S
    figures, passed, payload = judged_figures(job, parts)

    def row(test_id, count):
        sealed = S.seal_members(f"{job['basket_id']}-{test_id}", payload)
        return {"test_id": test_id, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "job_id": job["job_id"],
                "lane": LANE, "stage": STAGE_BASKET, "basket_id": job["basket_id"], "card": job["card"],
                "card_commit": job["card_commit"], "basket_file": job["basket_file"], "basket_file_commit": job["basket_file_commit"],
                "basket_file_sha256": job["basket_file_sha256"], "registry_commit": job["registry_commit"],
                "null_commit": job["null_commit"], "thresholds_sha256": thresholds_sha(), "class": job["basket_class"],
                "n_members": len(job["members"]), "period": job["period"], "modes": job["modes"], "k_b": job["k_b"],
                "sigma0_measured": job["sigma0"], "floor": job["floor"], **figures, "pass": bool(passed), "sealed": sealed, "supersedes": job.get("supersedes"),
                **({"correction_commit": job["correction_commit"]} if job.get("correction_commit") else {}),
                "note": job.get("note"), "count_at_run": count, **stamp}
    return append(row)


def finish(job, parts, errors, stamp):
    check_folders()
    if job["stage"] == STAGE_REPLAY:
        return finish_replay(job, parts, stamp)
    if job["stage"] == STAGE_MECHANICS:
        return finish_mechanics(job, parts, errors, stamp)
    if job["stage"] in STAGES_G2:
        return finish_stress(job, parts, stamp)
    if job["stage"] == STAGE_LOCKED:
        return finish_locked(job, parts, stamp)
    return finish_basket(job, parts, stamp)


def log_line(row):
    """What the runner prints for a basket row: counts and pass / fail only (item 10)."""
    if row["stage"] == STAGE_MECHANICS:
        return f"{sum(m['runs'] for m in row['members'])} of {len(row['members'])} members run"
    if row["stage"] == STAGE_REPLAY:
        return f"identical: {'yes' if row['identical'] else 'no'}"
    if row["stage"] in STAGES_G2 + (STAGE_LOCKED,):
        return f"{'pass' if row['pass'] else 'fail'} ({', '.join(row['modes'])})"
    return f"{'PASS' if row['pass'] else 'FAIL'} at k_b = {row['k_b']} ({', '.join(row['modes'])})"


# ------------------------------------------------------------------ the locked period: what is judged (item 13, A23 item 7)
def nw_t(stream):
    """Newey-West t of a daily stream's mean (Bartlett weights, the A11.4 lag): mean x sqrt(T) / the long-run sd."""
    from engine import metrics as M
    x = np.asarray(stream, float)
    sd = x.std()
    if len(x) < 3 or sd <= 0:
        return None
    return float(x.mean() * np.sqrt(len(x)) / (sd * np.sqrt(M.nw_variance_ratio(x))))


def locked_result(members):
    """The locked bar's figures for one news mode, from the members' locked-period logs (basket.prepare on the locked calendar,
    whose m is the locked period's own): the firm rules and shadow positions as tested; net on the actual stream; net on the
    stream with the drift adjustment applied to EVERY member on EVERY symbol (A23 item 7: no 65% filter, FX and oil included);
    and the Newey-West t of the actual stream, reported for the scale gate. Basket-level figures only."""
    from engine import basket as B
    taken, _ = B.combine(members)
    actual = np.sum([B.member_stream(m, taken[i]) for i, m in enumerate(members)], axis=0)
    drift = np.sum([B.member_drift(m, taken[i], {str(s): True for s in np.unique(m["symbol"])}) for i, m in enumerate(members)], axis=0)
    net, adj = float(actual.sum()), float((actual - drift).sum())
    return {"trades": int(sum(int(k.sum()) for k in taken)), "days": int(len(actual)), "net_r": net, "net_r_drift_adjusted": adj,
            "nw_t": nw_t(actual), "pass": bool(net > 0 and adj > 0)}


# ------------------------------------------------------------------ before the locked open (item 13)
def locked_recheck(base, reg=None, null=None):
    """DESIGN A11.4 for a basket: the research Sharpe of both streams, in every named mode, must still clear the luck bar at
    TODAY's k_b (the counted registry entries so far), with the row's own sigma0 and VR and today's floor. base: the standing
    judged row. Returns basket-level figures and pass / fail."""
    from engine import basket as B
    reg = registry() if reg is None else reg
    k_now = sum(1 for e in reg if e["counts_in_k_b"])
    if null is None:
        null = json.load(open(os.path.join(REPO, "baskets", f"{base['basket_id']}-NULL.json")))
    out = {"basket_id": base["basket_id"], "base": base["test_id"], "k_b_then": base["k_b"], "k_b_now": k_now, "modes": {}}
    for mode in base["modes"]:
        floor = float(null["modes"][mode]["floor"][str(min(k_now, 10))])
        rec = {}
        for stream in ("actual", "drift_adjusted"):
            r = base["result"][mode][stream]
            bar = max(B.luck_bar(k_now, r["vr"], base["sigma0_measured"][mode], floor)["bar"], r["luck_bar"]["bar"])   # never lower
            rec[stream] = {"sharpe": r["sharpe"], "bar_then": r["luck_bar"]["bar"], "bar_now": bar,
                           "ok": bool(r["sharpe"] is not None and r["sharpe"] >= bar)}
        out["modes"][mode] = rec
    out["pass"] = bool(all(v["ok"] for m in out["modes"].values() for v in m.values()))
    return out


def locked_guard(basket_id, data_root, token, opens_log=None):
    """What must hold before any locked-period data is read for a basket (gatekeeper, 2026-11-25): the data root is outside the
    repo and is not the research store (nor inside it); and the gatekeeper's opens log ends with this basket's opening line
    carrying the token the gatekeeper's script passes, in a commit made before the run, so the open cannot be started by hand
    and leaves a trace. Returns the token's SHA-256."""
    from engine import store
    root = os.path.realpath(data_root)
    inside = lambda p, parent: os.path.commonpath([os.path.realpath(parent), p]) == os.path.realpath(parent)   # noqa: E731
    if not os.path.isdir(root):
        raise ValueError("locked open: the data root does not exist")
    research = store.RESEARCH_STORE_ROOT
    if inside(root, REPO) or inside(root, research) or inside(os.path.realpath(research), root):
        raise ValueError("locked open: the data root is inside the repo or the research store; locked data lives on the gatekeeper's path")
    from engine import locked as LK
    return LK.opening_guard(basket_id, token, opens_log or os.path.join(REPO, "gatekeeper", "OPENS.md"))


# ------------------------------------------------------------------ the locked open itself (a locked run only)
def check_locked_job(j, b, runner, require_committed):
    """What must hold inside the locked process before any member runs: the guards again, the basket's standing judged row
    that passed item 9, a complete and passed G2, the same basket file, no earlier open of this basket, the same engine hash as
    the judged row (or a named bit-identity sample), and locked rate and news files whose pre-2025 parts equal the committed
    ones."""
    from engine import costs as C, locked as LK, news as NW
    cfg, bid = LK.CONFIG, j["basket_id"]
    if cfg["basket_id"] != bid:
        raise ValueError(f"locked open: this process was started for {cfg['basket_id']}, not {bid}")
    j["token_sha256"] = locked_guard(bid, cfg["root"], cfg["token"])
    rows = read()
    base = next((r for r in basket_rows(rows, bid) if r.get("pass")), None)
    if base is None:
        raise ValueError(f"locked open: {bid} has no standing judged row that passed item 9")
    if base["basket_file_sha256"] != j["basket_file_sha256"]:
        raise ValueError("locked open: the basket file is not the one the judged run used")
    if require_committed and not runner.committed(j["basket_file"]):
        raise ValueError("locked open: the basket file is not committed or has uncommitted changes")
    if any(r.get("stage") == STAGE_LOCKED and r.get("basket_id") == bid for r in rows):
        raise ValueError(f"locked open: {bid} has been opened already; one open per basket (item 13)")
    from engine import seal as S
    check_key(bid)
    left = os.path.join(S.SEALED, locked_group(bid))
    if os.path.isdir(left) and os.listdir(left):            # an earlier attempt sealed member files and wrote no row
        raise ValueError(f"locked open: sealed files of an open of {bid} exist without a row; this goes to the user and the "
                         "sceptic, not to a re-start (gatekeeper, 2026-11-26)")
    g2 = g2_verdict(base["test_id"], rows, cot=any(reads_cot(m) for m in b["members"]))
    if not g2["complete"] or not g2["pass"]:
        raise ValueError(f"locked open: {bid}'s G2 is not complete and passed ({g2['tests']})")
    now = runner.engine_hash()
    j["replay"] = None
    if now != base["engine_hash"]:                           # the engine changed since the judged run: only after an identical replay
        rep_row = replay_row(base["test_id"], now, rows)
        if rep_row is None or rep_row.get("identical") is not True:
            raise ValueError(f"locked open: the engine ({now}) is not the judged row's ({base['engine_hash']}) and no replay of "
                             "the research run on this engine is identical to it; the correction path, not the open")
        j["replay"] = rep_row["test_id"]
    recheck, a88 = refuse_before_open(base)
    # only now is anything under the locked root read (A25 item 7: a refused open reads no data after 2024)
    from engine import store
    for m in b["members"]:                                  # the locked store must reach the open month for every traded symbol
        for sym in m["symbols"]:
            months = set(store.store_meta(sym)["months"])
            if cfg["until"] not in months or LK.FIRST not in months:
                raise ValueError(f"locked open: the locked store has no ticks for {sym} from {LK.FIRST} to the open month {cfg['until']}")
    j.update(base=base["test_id"], k_b=base["k_b"], recheck=recheck, base_basket_file_commit=base.get("basket_file_commit"),
             base_null_commit=base.get("null_commit"),
             unscheduled_gap_flats=a88, open_date=cfg["open_date"],
             rates_sha256=LK.check_rates(C.RATES_JSON, C.RATES_COMMITTED),
             news_sha256=LK.check_news(LK.path("news", "dates"), NW.tracked(os.path.join("dates", "*.csv"))))


def refuse_before_open(base):
    """Item 13's two conditions that stop the open before any member runs and before any data after 2024 is read: the A11.4
    re-check must pass (a fail kills the basket), and neither A8.8 answer may be "yes" (then the research run is recomputed
    without that flatten first). A refused open is not the basket's one open. Returns (re-check, A8.8 answers)."""
    bid = base["basket_id"]
    recheck = locked_recheck(base)
    if not recheck["pass"]:
        raise ValueError(f"locked open: {bid}'s research Sharpe no longer clears the luck bar at k_b = {recheck['k_b_now']} (A11.4)")
    a88 = base.get("unscheduled_gap_flats")
    if not isinstance(a88, dict) or any(v for m in a88.values() for v in m.values()):
        raise ValueError(f"locked open: {bid}'s research run crossed an A8.8 line (trades flattened at an unscheduled gap) or "
                         "holds no answer; the research run is recomputed without that flatten before any open (item 13)")
    return recheck, a88


def locked_group(basket_id):
    """The sealed folder of a basket's one locked open: a fixed name, so an attempt that sealed files and wrote no row is seen."""
    return f"{basket_id}-locked"


def finish_locked(job, parts, stamp):
    """The locked row: per named mode the locked bar's figures (locked_result), the A11.4 re-check and the judged row's A8.8
    answers; member files sealed. Basket-level figures only."""
    from engine import basket as B, pipeline as P, seal as S
    first_ms = P.month_ms(job["period"][0])
    end_ms = int((np.datetime64(job["open_date"], "D") + 1).astype("datetime64[ms]").astype(np.int64))
    result, payload = {}, {}
    for mode in job["modes"]:
        logs = [P.concat([parts[i][s][mode][0] for s in m["symbols"]]) for i, m in enumerate(job["members"])]
        logs = [P.take(lg, (np.asarray(lg["entry_t"]) >= first_ms) & (np.asarray(lg["exit_t"]) < end_ms)) if P.n_of(lg) else lg
                for lg in logs]
        # the calendar runs 3 days past the open date: an exit late on a Friday is an Amsterdam Saturday, booked on the Monday
        members = [B.prepare(lg, job["weights"][i], first_ms, end_ms + 3 * 86_400_000) for i, lg in enumerate(logs)]
        result[mode] = locked_result(members)
        taken, _ = B.combine(members)
        for i, lg in enumerate(logs):
            arrays = {k: (np.asarray(v).astype(str) if np.asarray(v).dtype == object else np.asarray(v)) for k, v in lg.items()}
            payload[f"member-{i + 1:02d}-{mode}"] = dict(arrays, taken=taken[i], weight=np.array([job["weights"][i]]))

    def row(test_id, count):                               # the last two steps, in this order: the sealed files, then the row
        sealed = S.seal_members(locked_group(job["basket_id"]), payload)
        return {"test_id": test_id, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "job_id": job["job_id"],
                "lane": LANE, "stage": STAGE_LOCKED, "basket_id": job["basket_id"], "card": job["card"], "base": job["base"],
                "basket_file": job["basket_file"], "basket_file_sha256": job["basket_file_sha256"], "period": job["period"],
                "open_date": job["open_date"], "modes": job["modes"], "k_b": job["k_b"], "result": result,
                "pass": bool(all(r["pass"] for r in result.values())), "recheck_a11_4": job["recheck"],
                "unscheduled_gap_flats": job["unscheduled_gap_flats"], "rates_sha256": job["rates_sha256"],
                "news_sha256": job["news_sha256"], "replay": job.get("replay"), "token_sha256": job["token_sha256"],
                "sealed": sealed,
                "note": job.get("note"), "count_at_run": count, **stamp}
    return append(row)


def replay(basket_file, workers=None):
    """Replay the basket's research run on the current engine, in memory, through the runner's own work units (a research
    process). Returns the replay row."""
    from engine import runner as R
    job = R.validate({"lane": LANE, "stage": STAGE_REPLAY, "basket_file": basket_file}, True)
    job["job_id"] = "JR" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    d = os.path.join(R.QUEUE, "running")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, job["job_id"] + ".json")
    json.dump(job, open(path, "w"), indent=1)
    R._run_claimed([(path, job)], workers or R.WORKERS, lambda s_: None)
    row = next((r for r in read() if r.get("job_id") == job["job_id"]), None)
    if row is None:
        raise RuntimeError("replay failed: no row was written (see queue/failed)")
    return row


def locked_open(basket_file, data_root, open_date, token, workers=None, python=None):
    """Open the locked period for one basket: called by gatekeeper/open_locked.py and by nothing else. Checks the guards; if the
    engine has changed since the judged run, first replays the research run on it (identical to the last digit, or no open);
    then starts the locked run as its own process (engine.locked_run) with the locked mode switched on for that process only,
    and returns its row: basket-level figures, pass / fail, hashes."""
    import subprocess
    import sys
    from engine import runner as R
    check_folders()
    b = load_basket(os.path.join(REPO, basket_file))
    locked_guard(b["basket_id"], data_root, token)
    base = next((r for r in basket_rows(read(), b["basket_id"]) if r.get("pass")), None)
    if base is None:
        raise ValueError(f"locked open: {b['basket_id']} has no standing judged row that passed item 9")
    refuse_before_open(base)                                # A11.4 and A8.8: before any locked process exists (A25 item 7)
    now = R.engine_hash()
    if now != base["engine_hash"]:
        rep_row = replay_row(base["test_id"], now) or replay(basket_file, workers)
        if rep_row.get("identical") is not True:
            raise RuntimeError(f"locked open: the research run replayed on engine {now} is not identical to the judged row; "
                               "the correction path, not the open")
    cfg = {"root": os.path.realpath(data_root), "until": open_date[:7], "open_date": open_date, "basket_id": b["basket_id"],
           "token": token}
    cmd = [python or sys.executable, "-m", "engine.locked_run", basket_file] + (["--workers", str(workers)] if workers else [])
    out = subprocess.run(cmd, cwd=REPO, env=dict(os.environ, EDGE_LOCKED=json.dumps(cfg)), capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError("locked open failed: " + (out.stderr.strip().splitlines() or ["no message"])[-1])
    return json.loads(out.stdout.strip().splitlines()[-1])
