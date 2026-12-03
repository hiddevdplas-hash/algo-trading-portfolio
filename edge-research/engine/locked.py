"""The locked run mode (DESIGN §9, A22 item 13, A23 item 7): the one switch that lets the engine read data after 2024-12-31.

It is OFF in every research process. It is on only in a process started with the environment variable EDGE_LOCKED set, which
engine.portfolio.locked_open does after its guards have passed (the gatekeeper's opens log ends with the basket's opening line
and token; the data root is outside the repo and the research store). The switch is read once, at import: a locked run is its
own process, so no cache is shared with research and nothing in a research process can flip it.

EDGE_LOCKED is JSON: {"root": <the gatekeeper's locked path>, "until": "YYYY-MM" (the open month), "open_date": "YYYY-MM-DD",
"basket_id": ..., "token": ...}. Under the root, built by the gatekeeper's script at the open and never earlier:
  store/<SYMBOL>/...             the engine's store format (engine.store.convert_symbol), bars from 2023-01 for warm-up, ticks
                                 at least from 2025-01, to the open date
  policy_rates_locked.json       engine/policy_rates.json's format with the decisions after 2024; its pre-2025 part must equal
                                 the committed file (check_rates)
  news/dates/*.csv               news/dates/'s files and format with the 2025-> rows; no pre-2025 row may differ (check_news)
  series/<kind>/<name>.npz       the series store's format, for the series the basket's members declare

What it changes when on, and only then: engine.store.STORE_ROOT; the month guard in engine.data; the policy-rate file in
engine.costs; the dates files and last day in engine.news; the series root in engine.series; the year range of holiday and
calendar tables. Everything else (kernel, rules, costs table, thresholds, strategy modules) is the committed code.
"""
import csv
import hashlib
import json
import os

ENV = "EDGE_LOCKED"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST, WARM_FROM = "2025-01", "2023-01"                    # the locked period's first month; the earliest month a run may name
CUT = "2025-01-01"
KEYS = {"root", "until", "open_date", "basket_id", "token"}


def _parse():
    raw = os.environ.get(ENV)
    if not raw:
        return None
    c = json.loads(raw)
    if set(c) != KEYS:
        raise ValueError(f"{ENV}: keys must be exactly {sorted(KEYS)}")
    root = os.path.realpath(c["root"])
    if not os.path.isdir(root) or os.path.commonpath([root, os.path.realpath(REPO)]) == os.path.realpath(REPO):
        raise ValueError(f"{ENV}: the locked root must exist and lie outside the repo")
    if not (FIRST <= c["until"] <= "2099-12") or c["open_date"][:7] != c["until"] or len(c["open_date"]) != 10:
        raise ValueError(f"{ENV}: 'until' is the open month (from {FIRST}) and 'open_date' a day in it")
    return dict(c, root=root)


CONFIG = _parse()


def active():
    return CONFIG is not None


def path(*parts):
    if CONFIG is None:
        raise RuntimeError("the locked run mode is off")
    return os.path.join(CONFIG["root"], *parts)


def month_ok(s):
    return CONFIG is not None and WARM_FROM <= s <= CONFIG["until"]


def last_year(research_last):
    """The last year a holiday or calendar table must cover: the research one, or the open year in a locked run."""
    return research_last if CONFIG is None else max(research_last, int(CONFIG["until"][:4]))


REQUIRE_COMMITTED_OPENS = True                             # only a test's own process sets this to False


def opening_guard(basket_id, token, opens_log=None):
    """The gatekeeper's opens log must end with this basket's opening line carrying the token (16+ characters), and that line
    must be committed before the run (sceptic, 2026-11-29: the token's freshness leaves a trace). Returns the token's SHA-256,
    which the locked row stores. Guards the locked open and any store conversion that reaches past 2024."""
    import subprocess
    p = opens_log or os.path.join(REPO, "gatekeeper", "OPENS.md")
    lines = [x.strip() for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []
    last = next((x for x in reversed(lines) if x), "")
    if not token or len(str(token)) < 16 or str(token) not in last or not basket_id or str(basket_id) not in last \
            or "opening" not in last.lower():
        raise ValueError("locked open: gatekeeper/OPENS.md does not end with this basket's opening line and token; "
                         "the open runs only from gatekeeper/open_locked.py")
    if REQUIRE_COMMITTED_OPENS:
        rel = os.path.relpath(os.path.realpath(p), os.path.realpath(REPO))
        git = lambda *a: subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True).returncode   # noqa: E731
        if rel.startswith("..") or git("ls-files", "--error-unmatch", rel) != 0 or git("diff", "--quiet", "HEAD", "--", rel) != 0:
            raise ValueError("locked open: the opening line in gatekeeper/OPENS.md must be committed before the run")
    return hashlib.sha256(str(token).encode()).hexdigest()


def file_sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def check_rates(locked_path, committed_path):
    """The locked policy-rate file must carry every committed series, and its entries dated before 2025 must equal the committed
    ones exactly. Returns the file's SHA-256."""
    a, b = json.load(open(locked_path)), json.load(open(committed_path))
    for ccy, ser in b.items():
        if not isinstance(ser, list):
            continue
        if not isinstance(a.get(ccy), list):
            raise ValueError(f"locked policy rates: no series for {ccy}")
        old = [list(x) for x in a[ccy] if x[0] < CUT]
        if old != [list(x) for x in ser if x[0] < CUT]:
            raise ValueError(f"locked policy rates: the pre-2025 part of {ccy} differs from engine/policy_rates.json")
        days = [x[0] for x in a[ccy]]
        if days != sorted(days) or len(set(days)) != len(days):
            raise ValueError(f"locked policy rates: {ccy} is not in date order")
    return file_sha(locked_path)


def _csv_rows(p):
    with open(p, newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(l for l in fh if l.strip() and not l.lstrip().startswith("#"))
        return rd.fieldnames, [dict(r) for r in rd]


def check_news(locked_dir, committed_files):
    """Every committed dates file has a locked twin with the same columns, and no pre-2025 row differs (none added, none
    removed, none changed). Returns {file name: SHA-256} of the locked files."""
    out = {}
    for p in committed_files:
        name = os.path.basename(p)
        q = os.path.join(locked_dir, name)
        if not os.path.isfile(q):
            raise ValueError(f"locked news dates: {name} is missing")
        ha, ra = _csv_rows(q)
        hb, rb = _csv_rows(p)
        if ha != hb:
            raise ValueError(f"locked news dates: {name} has other columns than the committed file")
        key = lambda r: json.dumps(r, sort_keys=True)                    # noqa: E731
        if sorted(key(r) for r in ra if (r.get("date") or "") < CUT) != sorted(key(r) for r in rb if (r.get("date") or "") < CUT):
            raise ValueError(f"locked news dates: a pre-2025 row of {name} differs from the committed file")
        out[name] = file_sha(q)
    extra = sorted(set(f for f in os.listdir(locked_dir) if f.endswith(".csv")) - set(out))
    if extra:
        raise ValueError(f"locked news dates: files {extra} have no committed twin")
    return out
