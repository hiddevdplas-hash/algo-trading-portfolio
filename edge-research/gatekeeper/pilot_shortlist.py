"""Research shortlist check of one literature-pilot card (DESIGN A27 section 3; sceptic condition 17; engine owner's answers
null/PILOT-ENGINE-ANSWERS.md, marked [EO n]).

For one pilot idea it
  1. reads the card's FIRST commit (git log --diff-filter=A): the strategy strings of P and A, the primary version, the latest
     sample end, and the rows data-mined, source overlap, mining sweep overlap and A15 section 6.4 backstop; refuses if any is
     missing;
  2. reads the idea's ledger rows and keeps the fence (A27 2 item 4): every row must be an ordinary screen row (stage screen, route
     base, no stress, no noise, no exit override) of P's or A's strategy string; the latest row of each version is judged, earlier
     ones are counted against the pilot's twelve;
  3. loads each version's trade files for M0, M2 and M3 and cuts them to entries 2016-11 -> 2024-12 before any bar but S8 [EO 7];
  4. judges each version alone against S1-S10 in each of M0, M2 and M3 (A27 3.3, 3.3a) and prints the lines A27 3.1, 3.3 and
     2 item 3a ask for;
  5. writes a markdown report (default gatekeeper/literature-pilot/results/IDEA-NNNN.md) and prints a short summary.

Read-only except the report: no run, no queue job, no ledger row, no engine change. No combined figure across versions or cards
and no correlation between P and A is computed (A27 3.1).

  ~/.venvs/fastbt/bin/python gatekeeper/pilot_shortlist.py IDEA-NNNN [--report PATH]

Exit 0: judged (whatever the status); 2: refused (a card field missing, the fence broken, a trade file missing, ...).
"""
import argparse
import datetime
import glob
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
from engine import costs as C, metrics as M, pipeline as P, store, tradelog as TL  # noqa: E402
from engine.kernel import EXIT_NAMES  # noqa: E402

TH, W = P.TH, P.TH["walk_forward"]
RUN_FROM, JUDGED_FROM, LAST = "2014-11", W["first_test"], W["last_month"]          # 2014-11 · 2016-11 · 2024-12
RUN_MS, JUDGED_MS, END_MS = P.month_ms(RUN_FROM), P.month_ms(JUDGED_FROM), P.month_ms(LAST, 1)
MODES = ("M0", "M2", "M3")                                     # the frozen score modes (A27 3.2)
CAP_ROWS = 4                                                   # A28 1.3: at most 4 ledger rows, re-runs included (A27 had 12)
S2_MIN, S3_PF, S4_SHARE = W["min_trades"], W["profit_factor"], W["years_positive"]  # 200 · 1.15 · 0.6 (existing G1)
S5_PF = TH["stress"]["cost_profit_factor"]                     # 1.05 (G2's bar)
S6_TOP, S6_PCT = 5, 0.02                                       # the greater of the best 5 trades or the best 2%
S8_MIN, S8_HALF = 50, 0.5
NEAR_TRADES, NEAR_BLOCKS = 100, 0.5                            # A27 3.1: the near-miss line
BAND_FAIL_LO, BAND_LONG_HI, BAND_SHORT_HI, HOLD_SPLIT_H = 0.98, 1.12, 1.37, 4.0   # A27 3.3a
COVID, YEAR_OUT = ("2020-02", "2020-04"), "2022"
A_MARK = "written by a model whose knowledge runs into 2025–26 (named on the card)"   # A28 1.2 [S 12]
P_ADDED, P_PLAIN = "the published rule with added assumptions", "the published rule"
ESTIMATE = "cost stress (estimate from the trade log)"
FLAG = "BORDERLINE: a real stress rerun could change this decision"
EXTRA = ("entry_px", "risk", "r_spread_ftmo", "exit_reason", "exit_name")
NEED = ("entry_t", "exit_t", "side", "symbol", "r_net_ftmo", "r_swap_ftmo", "r_spread_ftmo")
STRAT = re.compile(r"[\w./-]+\.py:\w+")
FORCED = {"flat": "class flat time (forced flat)", "news_flat": "news flatten (forced flat, M1–M3)"}
EXIT_ROWS = (("stop", "broker-side stop"), ("trail_stop", "trailed stop"), ("flat", FORCED["flat"]),
             ("news_flat", FORCED["news_flat"]))


class Refused(Exception):
    """The script will not judge: a card field is missing, the fence is broken, a file is missing."""


# ------------------------------------------------------------------ the card's first commit
CARD_KEYS = ("versions", "latest sample end", "data-mined", "source overlap", "mining sweep overlap", "a15 §6.4 backstop",
             "lane", "class", "locked period seen", "source first read for a rating")
REQUIRED = ("versions", "latest sample end", "data-mined", "source overlap", "mining sweep overlap", "a15 §6.4 backstop")


def card_rows(text):
    """{key: value} of the card's table rows `| key (note) | value |` for CARD_KEYS; a key given twice is refused."""
    out = {}
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 2:
            continue
        key = cells[0].lower()
        for name in CARD_KEYS:
            if key == name or key.startswith(name + " ("):
                if name in out:
                    raise Refused(f"card: row '{name}' is given twice")
                out[name] = cells[1]
    return out


def yes_no(name, v):
    m = re.fullmatch(r"\**(yes|no)\**(\s*[(:;,.—–-].*)?", (v or "").strip(), re.I)
    if not m:
        raise Refused(f"card's first commit: row '{name}' must read yes or no, not {v!r}")
    return m.group(1).lower() == "yes"


def parse_versions(v):
    """(strategy string of P, of A, primary) from the row `P = …, strategy string `…` · A = …, strategy string `…` · primary: P`."""
    if (v or "").strip().strip("`").lower().startswith("none"):
        raise Refused("card's first commit: 'versions' reads none: not a literature-pilot card")
    got = {}
    for ver in ("P", "A"):
        m = re.search(rf"(?<![\w`]){ver}\s*=\s*[^`·]*`([^`]+)`", v)
        if not m or not STRAT.fullmatch(m.group(1).strip()):
            raise Refused(f"card's first commit: 'versions' gives no strategy string for {ver} "
                          f"(`strategies/<file>.py:<function>`), got {v!r}")
        got[ver] = m.group(1).strip()
    if got["P"] == got["A"]:
        raise Refused("card's first commit: P and A have the same strategy string")
    m = re.search(r"primary\s*:\s*\**\s*([PA])\b\**\s*(?:$|[·;,.(])", v)
    if not m:
        raise Refused(f"card's first commit: 'versions' names no primary version (exactly P or A), got {v!r}")
    return got["P"], got["A"], m.group(1)


def added_assumptions(text):
    """The card's `ADDED ASSUMPTION` lines (section "Assumptions added to the published rule", A27 2 item 3a)."""
    out, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line[3:].strip().lower().startswith("assumptions added to the published rule")
            continue
        if inside and "ADDED ASSUMPTION" in line:
            out.append(line.strip())
    return out


def parse_card(text):
    """The fields this script reads from the card's first commit; Refused if any is missing."""
    rows = card_rows(text)
    miss = [k for k in REQUIRED if not rows.get(k, "").strip()]
    if miss:
        raise Refused(f"card's first commit lacks the row(s) {miss}")
    p, a, primary = parse_versions(rows["versions"])
    m = re.match(r"\**(\d{4})-(\d{2})\b", rows["latest sample end"].strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise Refused(f"card's first commit: 'latest sample end' must be YYYY-MM, not {rows['latest sample end']!r}")
    end = f"{m.group(1)}-{m.group(2)}"
    if end > LAST:
        raise Refused(f"latest sample end {end} reaches the locked period: the paper is stopped at triage (A27 0 item 5)")
    try:
        flags = P.card_flags(text)                             # the engine's strict reader (data-mined, source overlap)
    except ValueError as e:
        raise Refused(f"card's first commit: {e}")
    added = added_assumptions(text)
    p_added = [x for x in added if re.search(r"\bstops?\b|\bexits?\b|\bflat\b|\bflats\b|flatten", x, re.I)]
    return {"P": p, "A": a, "primary": primary, "latest_end": end, "data_mined": flags["data_mined"],
            "source_overlap": flags["source_overlap"], "mining_overlap": yes_no("mining sweep overlap", rows["mining sweep overlap"]),
            "backstop": yes_no("A15 §6.4 backstop", rows["a15 §6.4 backstop"]), "added": added, "p_added": p_added,
            "class": rows.get("class"), "locked_seen": rows.get("locked period seen"),
            "first_read": rows.get("source first read for a rating")}


def git(*args):
    p = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    if p.returncode:
        raise Refused(f"git {' '.join(args)}: {p.stderr.strip()}")
    return p.stdout


def card_path(idea, rows=()):
    hits = sorted(set(glob.glob(os.path.join(REPO, "ideas", "cards", f"{idea}-*.md")) +
                      glob.glob(os.path.join(REPO, "ideas", "cards", f"{idea}.md"))))
    if len(hits) > 1:
        raise Refused(f"{idea}: more than one card file: {[os.path.basename(h) for h in hits]}")
    if hits:
        return os.path.relpath(hits[0], REPO)
    named = sorted({r["card"] for r in rows if r.get("idea_id") == idea and r.get("card")})
    if len(named) == 1:
        return named[0]
    raise Refused(f"{idea}: no card file under ideas/cards/")


def first_commit(path):
    """(commit, path at that commit, text) of the commit that added the card: the oldest of git log --follow --diff-filter=A."""
    out = git("log", "--follow", "--diff-filter=A", "--format=%x00%H", "--name-only", "--", path)
    recs = [[ln for ln in x.splitlines() if ln.strip()] for x in out.split("\x00") if x.strip()]
    if not recs:
        raise Refused(f"{path}: no commit adds it (the card must be committed before any run)")
    sha, names = recs[-1][0], recs[-1][1:]
    at = names[-1] if names else path
    return sha, at, git("show", f"{sha}:{at}")


def current_card(path):
    p = os.path.join(REPO, path)
    return open(p, encoding="utf-8").read() if os.path.isfile(p) else None


# ------------------------------------------------------------------ ledger and the fence
def read_rows():
    return P.read_ledger(os.path.join(REPO, "ledger"))


def read_g1():
    return P.read_g1(os.path.join(REPO, "results", "g1.jsonl"))


def seq(r):
    s = P.test_seq(r.get("test_id"))
    return -1 if s is None else s


def fence(rows, idea, card):
    """A27 2 item 4: {"P": rows, "A": rows} (ledger order) of the idea; Refused on any row that is not an ordinary screen row of
    P's or A's strategy string."""
    mine = sorted([r for r in rows if r.get("idea_id") == idea], key=seq)
    strat = {card["P"]: "P", card["A"]: "A"}
    bad = []
    for r in mine:
        why = []
        if r.get("stage") != "screen":
            why.append(f"stage {r.get('stage')}")
        if P.route_of(r) != "base":
            why.append(f"route {P.route_of(r)}")
        noise, st = P.stress_spec(r)
        if noise or st:
            why.append(f"stress {st or ''}{' noise' if noise else ''}".strip())
        if r.get("exit_override"):
            why.append("exit override")
        if float(r.get("synthetic_edge_r") or 0.0):
            why.append("synthetic edge")
        if not P.is_real(r):
            why.append(f"lane {r.get('lane')}")
        if r.get("strategy") not in strat:
            why.append(f"strategy {r.get('strategy')!r} is neither P's nor A's string in the card's first commit")
        if list(r.get("period") or []) != [RUN_FROM, LAST]:
            why.append(f"period {r.get('period')} (A27 2 item 1: {RUN_FROM} → {LAST})")
        if why:
            bad.append(f"{r.get('test_id')}: " + ", ".join(why))
    if bad:
        raise Refused("the fence around pilot cards (A27 2 item 4) is broken; only the two screen rows (and re-runs) are "
                      "allowed: " + "; ".join(bad))
    out = {"P": [r for r in mine if strat[r["strategy"]] == "P"], "A": [r for r in mine if strat[r["strategy"]] == "A"]}
    judged = [v[-1] for v in out.values() if v]
    for r in judged:
        if ((r.get("review") or {}).get("verdict")) != "PASS":
            raise Refused(f"{r.get('test_id')}: no PASS look-ahead review on the row (A27 2 item 5)")
    if len(judged) == 2:
        diff = [f for f in ("symbols", "timeframe", "class", "period", "context", "series", "fx_index", "venue")
                if (judged[0].get(f) or None) != (judged[1].get(f) or None)]
        if diff:
            raise Refused(f"P and A rows differ in {diff} (A27 2 items 1 and 6: same symbols, timeframe, class, inputs, dates)")
    return out


def is_pilot_card(text):
    try:
        v = card_rows(text).get("versions")
    except Refused:
        return False
    return bool(v) and not v.strip().strip("`").lower().startswith("none")


def pilot_rows(rows):
    """{idea: rows in the ledger} of every idea whose card (as it stands) carries a versions row other than none."""
    out = {}
    for idea in sorted({r.get("idea_id") for r in rows if r.get("idea_id") and P.is_real(r)}):
        cards = sorted({r.get("card") for r in rows if r.get("idea_id") == idea and r.get("card")})
        if any(is_pilot_card(current_card(c) or "") for c in cards):
            out[idea] = sum(1 for r in rows if r.get("idea_id") == idea)
    return out


# ------------------------------------------------------------------ trade logs
def first_data_month(symbol):
    months = store.store_meta(symbol)["months"]
    have = sorted(m for m, v in months.items() if not isinstance(v, dict) or v.get("n", 1) > 0)
    if not have:
        raise Refused(f"{symbol}: no month with data in the research store")
    return have[0]


def start_month(symbols):
    """A27 S1: the later of 2016-11 and the first month in which any of the version's symbols has data."""
    return max(JUDGED_FROM, min(first_data_month(s) for s in symbols))


def load_version(row):
    rp = row.get("run_path") or ""
    if "sealed" in rp.replace("\\", "/").split("/"):
        raise Refused(f"{row.get('test_id')}: run_path {rp} is under runs/sealed/: never read")
    d = os.path.join(REPO, rp)
    miss = [f"{s}_{m}.npz" for s in row["symbols"] for m in MODES if not os.path.isfile(os.path.join(d, f"{s}_{m}.npz"))]
    if miss:
        raise Refused(f"{row.get('test_id')}: trade files missing in {rp}: {miss}")
    logs = P.load_logs(d, row["symbols"], MODES, extra=EXTRA)
    for m, lg in logs.items():
        if P.n_of(lg):
            gone = [k for k in NEED if k not in lg]
            if gone:
                raise Refused(f"{row.get('test_id')} {m}: the trade files lack {gone}")
    return logs


def col(lg, k, n, dtype=float):
    return np.asarray(lg[k], dtype) if k in lg else np.zeros(n, dtype)


# ------------------------------------------------------------------ S9: positive swap set to zero [EO 4]
def swap_rates(costs, symbol, side, days):
    return C.swap_rate_pct(costs, symbol, "ftmo", side, days)


def swap0_column(lg, costs=None):
    """Each trade's swap with every rollover night's rate capped at 0: r_swap_ftmo x sum(min(rate, 0) w) / sum(rate w) over its
    nights (tradelog.rollovers, costs.swap_rate_pct; [EO 4]). Returns (swap0, check): check["max_rel_gap"] = the largest relative
    gap between the file's r_swap_ftmo and the same sum recomputed at the entry price (large when the cost table or policy rates in
    use are not the row's); check["approx"] = trades whose sum(rate w) is 0 with rates not all 0 (recomputed at the entry price)."""
    costs = costs or C.load()
    n = P.n_of(lg)
    out = np.zeros(n)
    if not n:
        return out, {"max_rel_gap": 0.0, "approx": 0}
    sw = np.asarray(lg["r_swap_ftmo"], float)
    syms, side = np.asarray(lg["symbol"]).astype(str), np.asarray(lg["side"])
    et, xt = np.asarray(lg["entry_t"], np.int64), np.asarray(lg["exit_t"], np.int64)
    px, risk = col(lg, "entry_px", n), col(lg, "risk", n)
    gap, approx = 0.0, 0
    for s in np.unique(syms):
        idx = np.flatnonzero(syms == s)
        tri = TL.WEEKDAY[costs["symbols"][s].get("swap_3day", "Wednesday")]
        _, days = TL.rollovers(et[idx], xt[idx], tri)
        for j, ds in zip(idx, days):
            if not ds:
                continue
            d = np.array([np.datetime64(int(x), "D") for x, _ in ds])
            w = np.array([m for _, m in ds], float)
            try:
                rate = np.asarray(swap_rates(costs, s, "long" if side[j] > 0 else "short", d), float)
            except KeyError as e:
                raise Refused(f"S9: no swap rate for {s} ({e}); see [EO 4] on HK50")
            tot, neg = float((rate * w).sum()), float((np.minimum(rate, 0.0) * w).sum())
            if px[j] > 0 and risk[j] > 0:
                est = tot / 100 * px[j] / 365 / risk[j]
                big = max(abs(est), abs(sw[j]))
                if big > 0:
                    gap = max(gap, abs(est - sw[j]) / big)
            if tot != 0:
                out[j] = sw[j] * neg / tot
            elif not np.any(rate):
                out[j] = 0.0
            else:
                out[j] = neg / 100 * px[j] / 365 / risk[j] if risk[j] > 0 else 0.0
                approx += 1
    return out, {"max_rel_gap": gap, "approx": approx}


# ------------------------------------------------------------------ the bars
def borderline(pf_est, median_hold_h):
    """A27 3.3a: the estimated profit factor sits where a real stress rerun could change the decision."""
    if BAND_FAIL_LO <= pf_est < S5_PF:
        return True
    hi = BAND_LONG_HI if median_hold_h >= HOLD_SPLIT_H else BAND_SHORT_HI
    return S5_PF <= pf_est <= hi


def sharpe_vr(r, e, x, start_ms, end_ms=END_MS):
    """The engine's daily Sharpe (exit days, metrics.daily_sharpe) and Newey-West VR (pipeline.variance_ratio) from start_ms."""
    if len(r) < 2:
        return None, 1.0
    o = np.argsort(x, kind="stable")
    sh = M.daily_sharpe(r[o], x[o], start_ms, end_ms)
    vr = P.variance_ratio({"r_net_ftmo": r, "entry_t": e, "exit_t": x}, start_ms)
    return sh, vr


def piece(r, mask):
    n = int(mask.sum())
    return {"n": n, "net": float(r[mask].sum()), "per": float(r[mask].mean()) if n else None,
            "pf": P.pf(r[mask]) if n else None}


def judge_mode(lg, r, cls, symbols, start_ms, split_ms, k_all, hold_h, swap0=None, metrics=None, raw=None):
    """One news mode. lg: the whole run's log (entries from 2014-11); r: its judged net R per trade (drift-adjusted under S10);
    raw: the unadjusted net R (reported); swap0: the S9 swap column (class B / C)."""
    n_all = P.n_of(lg)
    et, xt = col(lg, "entry_t", n_all, np.int64), col(lg, "exit_t", n_all, np.int64)
    jm = (et >= JUDGED_MS) & (et < END_MS)
    rj, ej, xj = r[jm], et[jm], xt[jm]
    sym = np.asarray(lg["symbol"]).astype(str)[jm] if n_all else np.zeros(0, str)
    side = col(lg, "side", n_all)[jm]
    n = int(jm.sum())
    tot = float(rj.sum())
    mean = tot / n if n else 0.0
    bc = cls in ("B", "C")
    sh, vr = sharpe_vr(rj, ej, xj, start_ms)
    bar1 = P.luck_bar(1, start_ms, vr)
    barK = P.luck_bar(k_all, start_ms, vr)
    blocks = P.year_blocks({"r_net_ftmo": rj, "entry_t": ej}, start_ms)
    ypos = float(np.mean([b > 0 for b in blocks])) if blocks else 0.0
    pf = P.pf(rj) if n else 0.0
    b = {}
    b["S1"] = {"pass": bool(n and mean > 0 and sh is not None and sh >= bar1["bar"]), "per": mean, "sharpe": sh,
               "bar": bar1["bar"], "vr": vr, "years": bar1["years"]}
    b["S2"] = {"pass": n >= S2_MIN, "n": n}
    b["S3"] = {"pass": bool(n and pf >= S3_PF), "pf": pf}
    b["S4"] = {"pass": bool(blocks) and ypos >= S4_SHARE, "share": ypos, "blocks": len(blocks),
               "positive": sum(x > 0 for x in blocks)}
    spread = col(lg, "r_spread_ftmo", n_all)[jm]
    swap = col(lg, "r_swap_ftmo", n_all)[jm]
    pf_s = P.pf(rj + 0.5 * spread + (0.5 * swap if bc else 0.0)) if n else 0.0
    b["S5"] = {"pass": bool(n and pf_s >= S5_PF), "pf": pf_s, "borderline": bool(n) and borderline(pf_s, hold_h)}
    srt = np.sort(rj)[::-1]
    k2 = math.ceil(S6_PCT * n)
    top5, top2 = float(srt[:S6_TOP].sum()), float(srt[:k2].sum())
    wo_top = tot - max(top5, top2)
    wo_block = tot - max(blocks) if blocks else tot
    b["S6"] = {"pass": bool(n) and wo_top > 0 and wo_block > 0, "wo_top": wo_top,
               "top": f"best {S6_TOP} trades" if top5 >= top2 else f"best 2% ({k2} trades)", "wo_block": wo_block}
    declared = sorted(set(symbols))
    if len(declared) >= 2:
        per = {s: float(rj[sym == s].sum()) for s in declared}
        best = max(per, key=per.get)
        b["S7"] = {"pass": tot - per[best] > 0, "best": best, "rest": tot - per[best]}
    else:
        b["S7"] = {"pass": True, "na": "one symbol"}
    ins, aft = et < split_ms, (et >= split_ms) & (et < END_MS)
    pin, paf = piece(r, ins), piece(r, aft)
    if paf["n"] < S8_MIN:
        b["S8"] = {"pass": False, "state": "too few later"}
    elif pin["n"] < S8_MIN:
        ok = paf["per"] > 0
        b["S8"] = {"pass": ok, "state": "pass" if ok else "fail", "case": "fewer than 50 inside: later net R/trade > 0 only"}
    else:
        ok = paf["per"] > 0 and paf["per"] >= S8_HALF * pin["per"]
        b["S8"] = {"pass": ok, "state": "pass" if ok else "fail"}
    b["S8"].update(inside=pin, after=paf)
    if bc:
        r0 = rj - swap + np.asarray(swap0, float)[jm]
        sh0, _ = sharpe_vr(r0, ej, xj, start_ms)
        m0 = float(r0.mean()) if n else 0.0
        pf0 = P.pf(r0) if n else 0.0
        b["S9"] = {"pass": bool(n and m0 > 0 and sh0 is not None and sh0 >= bar1["bar"] and pf0 >= S3_PF),
                   "per": m0, "sharpe": sh0, "bar": bar1["bar"], "pf": pf0}
    else:
        b["S9"] = {"pass": True, "na": f"class {cls}"}
    # reported, no bar
    rep = {}
    for name, sgn in (("long", 1), ("short", -1)):
        rep[name] = piece(rj, side * sgn > 0)
    cov = (ej >= P.month_ms(COVID[0])) & (ej < P.month_ms(COVID[1], 1))
    y22 = (ej >= P.month_ms(f"{YEAR_OUT}-01")) & (ej < P.month_ms(f"{YEAR_OUT}-12", 1))
    rep["no_covid"], rep["no_2022"], rep["no_both"] = piece(rj, ~cov), piece(rj, ~y22), piece(rj, ~cov & ~y22)
    if n:
        o = np.argsort(xj, kind="stable")
        ds = M.daily_series(rj[o], xj[o], start_ms, END_MS)
        rep["no_best5_days"] = tot - float(np.sort(ds)[::-1][:5].sum())
    else:
        rep["no_best5_days"] = 0.0
    if raw is not None:
        rep["raw_per"] = float(raw[jm].mean()) if n else None
    if "exit_name" in lg or "exit_reason" in lg:
        names = (np.asarray(lg["exit_name"]).astype(str) if "exit_name" in lg
                 else np.array([EXIT_NAMES.get(int(x), str(x)) for x in lg["exit_reason"]]))[jm]
        rep["exits"] = {k: {"share": float((names == k).mean()) if n else 0.0, "net": float(rj[names == k].sum()),
                            "n": int((names == k).sum())} for k, _ in EXIT_ROWS}
    drop = (metrics or {}).get("dropped") or {}
    rep["blocked"] = {"blocked_entry": int(drop.get("blocked_entry", 0)), "cancelled_block": int(drop.get("cancelled_block", 0))} \
        if metrics is not None else None
    in_end = max(split_ms, int(xt[ins].max()) + 1) if ins.any() else split_ms
    rep["inside_sharpe"] = sharpe_vr(r[ins], et[ins], xt[ins], RUN_MS, min(in_end, END_MS))[0] if pin["n"] > 1 else None
    rep["after_sharpe"] = sharpe_vr(r[aft], et[aft], xt[aft], max(split_ms, RUN_MS))[0] if paf["n"] > 1 else None
    near = tot > 0 and n >= NEAR_TRADES and ypos >= NEAR_BLOCKS
    return {"n": n, "net": tot, "per": mean, "sharpe": sh, "vr": vr, "bars": b, "luckK": {"bar": barK["bar"], "k": barK["k"],
            "clears": sh is not None and sh >= barK["bar"]}, "rep": rep, "near": near}


def status_of(res):
    """A27 3.1, 3.3 S8 special cases, 3.3a: the version's status from its per-mode bars."""
    modes = list(res)
    bars = ("S1", "S2", "S3", "S4", "S6", "S7", "S9")
    missed = {k: [m for m in modes if not res[m]["bars"][k]["pass"]] for k in bars + ("S5",)}
    s8 = {m: res[m]["bars"]["S8"]["state"] for m in modes}
    missed["S8"] = [m for m in modes if s8[m] != "pass"]
    others = all(not missed[k] for k in bars)
    s5_ok = not missed["S5"]
    flag_pass = any(res[m]["bars"]["S5"]["borderline"] and res[m]["bars"]["S5"]["pass"] for m in modes)
    flag_fail = any(res[m]["bars"]["S5"]["borderline"] and not res[m]["bars"]["S5"]["pass"] for m in modes)
    fails_flagged = all(res[m]["bars"]["S5"]["borderline"] for m in missed["S5"])
    s8_open = all(v in ("pass", "too few later") for v in s8.values())
    few = any(v == "too few later" for v in s8.values())
    flag = None
    if others and s5_ok and s8_open:
        status = "replication only" if few else "research shortlist"
        if flag_pass:
            status += ", cost stress unconfirmed"
            flag = FLAG
    else:
        status = "closed"
    near = status == "closed" and all(res[m]["near"] for m in modes)
    if status == "closed" and others and s8_open and not s5_ok and fails_flagged and flag_fail:
        near, flag = True, FLAG                                # A27 3.3a: a flagged estimated fail that meets every other bar
    s5_decides = others and s8_open                            # every other bar holds: S5's result sets the status
    return {"status": status, "near_miss": bool(near), "flag": flag, "s5_decides": bool(s5_decides),
            "s5_flagged": [m for m in modes if res[m]["bars"]["S5"]["borderline"]],
            "missed": {k: v for k, v in missed.items() if v and not (k == "S8" and status.startswith("replication only"))},
            "s8": s8}


def judge_version(logs, row, start, latest_end, k_all):
    """Every bar of one version in M0, M2, M3. logs: {mode: the whole run's log}; row: its ledger row (class, symbols,
    metrics); start: the S1 start month; latest_end: the card's latest sample end (YYYY-MM); k_all: real rows in k."""
    cls, symbols = row["class"], list(row["symbols"])
    start_ms, split_ms = P.month_ms(start), P.month_ms(latest_end, 1)
    m0 = logs["M0"]
    e0 = col(m0, "entry_t", P.n_of(m0), np.int64)
    m0cut = P.take(m0, (e0 >= JUDGED_MS) & (e0 < END_MS)) if P.n_of(m0) else m0
    covered, long_share = P.drift_limit(m0cut, symbols) if P.n_of(m0cut) else (list(symbols), {s: None for s in symbols})
    one_sided = [s for s in symbols if s not in covered]
    hold = ((col(m0cut, "exit_t", P.n_of(m0cut), np.int64) - col(m0cut, "entry_t", P.n_of(m0cut), np.int64)) / 3_600_000)
    hold_h = float(np.median(hold)) if len(hold) else 0.0
    out = {"class": cls, "symbols": symbols, "start": start, "split": latest_end, "hold_h": hold_h, "s10": bool(one_sided),
           "one_sided": one_sided, "long_share": long_share, "modes": {}, "swap_check": None}
    costs = C.load() if cls in ("B", "C") else None
    for m in MODES:
        lg = logs[m]
        n = P.n_of(lg)
        raw = col(lg, "r_net_ftmo", n)
        r = raw
        if one_sided and n:
            if "entry_px" not in lg or "risk" not in lg:
                raise Refused(f"S10 is on but the {m} trade files lack entry_px / risk")
            r = raw - P.drift_terms(lg)                        # A18's term on every trade, always on (A27 S10, [EO 5])
        sw0 = None
        if costs is not None:
            sw0, chk = swap0_column(lg, costs)
            prev = out["swap_check"] or {"max_rel_gap": 0.0, "approx": 0}
            out["swap_check"] = {"max_rel_gap": max(prev["max_rel_gap"], chk["max_rel_gap"]), "approx": prev["approx"] + chk["approx"]}
        out["modes"][m] = judge_mode(lg, r, cls, symbols, start_ms, split_ms, k_all, hold_h, sw0,
                                     ((row.get("metrics") or {}).get(m) or {}), raw if one_sided else None)
    out.update(status_of(out["modes"]))
    return out


# ------------------------------------------------------------------ report
def f(x, d=3, sign=False):
    if x is None:
        return "n/a"
    if isinstance(x, float) and not np.isfinite(x):
        return "inf"
    return f"{x:+.{d}f}" if sign else f"{x:.{d}f}"


def ok(p):
    return "PASS" if p else "FAIL"


def cells(res, fn):
    return [fn(res["modes"][m]) for m in MODES]


def bar_rows(v):
    def s1(x):
        b = x["bars"]["S1"]
        return f"{ok(b['pass'])} · {f(b['per'], 4, True)} R/trade · Sharpe {f(b['sharpe'])} vs {f(b['bar'])} (VR {f(b['vr'])})"

    def s5(x):
        b = x["bars"]["S5"]
        return f"{ok(b['pass'])} · PF {f(b['pf'])}" + (" · BORDERLINE" if b["borderline"] else "")

    def s6(x):
        b = x["bars"]["S6"]
        return f"{ok(b['pass'])} · without {b['top']} {f(b['wo_top'], 2, True)} R · without best block {f(b['wo_block'], 2, True)} R"

    def s7(x):
        b = x["bars"]["S7"]
        return f"n/a ({b['na']})" if "na" in b else f"{ok(b['pass'])} · without {b['best']} {f(b['rest'], 2, True)} R"

    def s8(x):
        b = x["bars"]["S8"]
        i, a = b["inside"], b["after"]
        head = "too few later (no shortlist; replication only if the rest passes)" if b["state"] == "too few later" else ok(b["pass"])
        return (f"{head} · after {a['n']} trades {f(a['per'], 4, True)} vs inside {i['n']} trades {f(i['per'], 4, True)}"
                + (f" · {b['case']}" if b.get("case") else ""))

    def s9(x):
        b = x["bars"]["S9"]
        return f"n/a ({b['na']})" if "na" in b else \
            f"{ok(b['pass'])} · {f(b['per'], 4, True)} R/trade · Sharpe {f(b['sharpe'])} vs {f(b['bar'])} · PF {f(b['pf'])}"
    s10 = (f"on: {', '.join(v['one_sided'])} over 65% one side (M0, judged window); S1–S9 on drift-adjusted values"
           if v["s10"] else "off: no index or metal symbol over 65% one side (M0, judged window)")
    return [("S1 net R/trade > 0 and Sharpe ≥ luck bar at k = 1", cells(v, s1)),
            (f"S2 at least {S2_MIN} trades", cells(v, lambda x: f"{ok(x['bars']['S2']['pass'])} · {x['n']}")),
            (f"S3 profit factor ≥ {S3_PF}", cells(v, lambda x: f"{ok(x['bars']['S3']['pass'])} · {f(x['bars']['S3']['pf'])}")),
            (f"S4 ≥ {int(S4_SHARE * 100)}% of 12-month blocks positive",
             cells(v, lambda x: f"{ok(x['bars']['S4']['pass'])} · {x['bars']['S4']['positive']} of {x['bars']['S4']['blocks']}")),
            (f"S5 {ESTIMATE}: PF ≥ {S5_PF}", cells(v, s5)),
            ("S6 net R > 0 without the greater of best 5 / best 2% trades, and without the best block", cells(v, s6)),
            ("S7 net R > 0 without the best symbol", cells(v, s7)),
            (f"S8 ≥ {S8_MIN} trades after {v['split']}, net R/trade > 0 and ≥ half of inside", cells(v, s8)),
            ("S9 S1 and S3 with positive swap set to zero (class B / C)", cells(v, s9)),
            ("S10 drift adjustment (A18 term, every trade)", [s10] * len(MODES))]


def tag_of(ver, card):
    if ver == "A":
        return f"A, {A_MARK}"
    return f"P, {P_ADDED if card['p_added'] else P_PLAIN}"


def table(head, rows, tag):
    out = ["| " + " | ".join(head + ["version"]) + " |", "|" + "---|" * (len(head) + 1)]
    out += ["| " + " | ".join([str(a)] + [str(c) for c in cs] + [tag]) + " |" for a, cs in rows]
    return out


def version_section(ver, card, rows_v, v, k_all):
    tag = tag_of(ver, card)
    name = P_ADDED if ver == "P" and card["p_added"] else (P_PLAIN if ver == "P" else "one adaptation")
    prim = " (primary)" if card["primary"] == ver else ""
    L = [f"## Version {ver}: {name}{prim}", ""]
    if v is None:
        return L + [f"- No ledger row of `{card[ver]}` yet: not judged. — {tag}", ""]
    row = rows_v[-1]
    earlier = [r.get("test_id") for r in rows_v[:-1]]

    def line(t):
        L.append(f"- {t} — {tag}")
    line(f"strategy `{card[ver]}` · judged row {row.get('test_id')} ({row.get('ts')}) · class {v['class']} · "
         f"{row.get('timeframe')} · symbols {', '.join(v['symbols'])} · engine {row.get('engine_hash')} · review "
         f"{(row.get('review') or {}).get('verdict')} · earlier rows of this version: {', '.join(earlier) or 'none'}")
    st = f"**Status: {v['status']}**"
    if v["near_miss"]:
        st += " · near-miss"
    if v["flag"]:
        st += f" · {v['flag']}"
    line(st)
    if v["missed"]:
        line("bars missed: " + "; ".join(f"{k} ({', '.join(ms)})" for k, ms in sorted(v["missed"].items())))
    if v["status"].startswith("replication only"):
        line(f"S8: fewer than {S8_MIN} trades after {v['split']} in {', '.join(m for m, s in v['s8'].items() if s == 'too few later')}"
             ": cannot be shortlisted; reported as replication only")
    fl = ", ".join(v["s5_flagged"])
    if v["s5_decides"]:
        dec = ("yes: every other bar holds and the estimate is borderline in " + fl + ", so a real stress rerun could change "
               "this status" if fl else "yes: every other bar holds; the estimate is outside the borderline bands in every mode")
    else:
        dec = "no: other bars decide" + (f" (the estimate is borderline in {fl}, which does not change the status)" if fl else "")
    line(f"S5 alone decides this status: {dec}. Every line reads \"{ESTIMATE}\", never \"cost stress passed\"; a real rerun is "
         "the user's decision, one more row per version (two for class B and C), in k unless a later addendum says otherwise")
    line(f"S1 start month {v['start']} ({f(v['modes']['M0']['bars']['S1']['years'])} years to {LAST}; the later of "
         f"{JUDGED_FROM} and the first month with data of any of its symbols); Sharpe, VR and the 12-month blocks start there")
    line(f"median hold (M0, judged window) {f(v['hold_h'], 1)} h: borderline band for an estimated pass "
         f"{S5_PF}–{BAND_LONG_HI if v['hold_h'] >= HOLD_SPLIT_H else BAND_SHORT_HI}; for an estimated fail {BAND_FAIL_LO}–{S5_PF}")
    ls = ", ".join(f"{s} {f(x, 2)}" for s, x in v["long_share"].items())
    line(f"S10 65% test (M0, judged window; long share per symbol: {ls}): "
         + (f"on for {', '.join(v['one_sided'])}" if v["s10"] else "off"))
    if v["swap_check"] is not None:
        g = v["swap_check"]
        line(f"S9 swap check: the file's swap and the rates in use differ by at most {f(100 * g['max_rel_gap'], 2)}% per trade"
             + (f"; {g['approx']} trades recomputed at the entry price" if g["approx"] else "")
             + ("; WARNING: above 1%, the cost table or policy rates in use are not the row's, S9 is not exact"
                if g["max_rel_gap"] > 0.01 else ""))
    if card["data_mined"] is False and card["backstop"]:
        line("WARNING: A15 §6.4 backstop yes but data-mined no; A27 0 item 7 says yes sets data-mined: yes")
    line(f"card rows: data-mined {'yes' if card['data_mined'] else 'no'} · source overlap "
         f"{'yes' if card['source_overlap'] else 'no'} · mining sweep overlap {'yes' if card['mining_overlap'] else 'no'} · "
         f"A15 §6.4 backstop {'yes' if card['backstop'] else 'no'}")
    L += ["", "### Bars, judged window (entries 2016-11 → 2024-12)", ""]
    L += table(["bar"] + list(MODES), bar_rows(v), tag)
    L += ["", f"### Luck bar at k = all real rows ({k_all}), printed mechanically (A27 3.1)", ""]
    L += table(["mode", "Sharpe", "bar", "clears"],
               [(m, (f(x["sharpe"]), f(x["luckK"]["bar"]), "yes" if x["luckK"]["clears"] else "no"))
                for m, x in v["modes"].items()], tag)
    L += ["", f"### Inside / after the paper (split by entry date after {v['split']}; entries from {RUN_FROM})", ""]
    rows = []
    for m, x in v["modes"].items():
        i, a = x["bars"]["S8"]["inside"], x["bars"]["S8"]["after"]
        rows.append((m, (i["n"], f(i["per"], 4, True), f(x["rep"]["inside_sharpe"]), a["n"], f(a["per"], 4, True),
                         f(x["rep"]["after_sharpe"]))))
    L += table(["mode", "inside: trades", "net R/trade", "Sharpe", "after: trades", "net R/trade", "Sharpe"], rows, tag)
    L += ["", "### Reported, no bar (judged window" + (", drift-adjusted values" if v["s10"] else "") + ")", ""]

    def pc(p):
        return f"{f(p['net'], 2, True)} R ({p['n']} trades, {f(p['per'], 4, True)} R/trade)"
    rep_rows = [("long side: net R/trade (trades)", cells(v, lambda x: f"{f(x['rep']['long']['per'], 4, True)} ({x['rep']['long']['n']})")),
                ("short side: net R/trade (trades)", cells(v, lambda x: f"{f(x['rep']['short']['per'], 4, True)} ({x['rep']['short']['n']})")),
                (f"without entries {COVID[0]} → {COVID[1]}", cells(v, lambda x: pc(x["rep"]["no_covid"]))),
                (f"without entries in {YEAR_OUT}", cells(v, lambda x: pc(x["rep"]["no_2022"]))),
                ("without both", cells(v, lambda x: pc(x["rep"]["no_both"]))),
                ("without its best 5 trading days (exit days)", cells(v, lambda x: f"{f(x['rep']['no_best5_days'], 2, True)} R"))]
    if v["s10"]:
        rep_rows.append(("net R/trade before the drift adjustment", cells(v, lambda x: f(x["rep"].get("raw_per"), 4, True))))
    L += table(["item"] + list(MODES), rep_rows, tag)
    if any("exits" in x["rep"] for x in v["modes"].values()):
        L += ["", "### Weight of the added assumptions (A27 2 item 3a; judged window)", ""]
        ex = [(label, cells(v, lambda x, k=k: (f"{f(100 * x['rep']['exits'][k]['share'], 1)}% · {x['rep']['exits'][k]['n']} trades · "
                                               f"{f(x['rep']['exits'][k]['net'], 2, True)} R") if "exits" in x["rep"] else "n/a"))
              for k, label in EXIT_ROWS]
        ex.append(("entries dropped by entry blocks (whole run 2014-11 → 2024-12, the row's metrics)",
                   cells(v, lambda x: "n/a" if x["rep"]["blocked"] is None else
                         f"{x['rep']['blocked']['blocked_entry']} blocked · {x['rep']['blocked']['cancelled_block']} cancelled")))
        L += table(["exit"] + list(MODES), ex, tag)
    return L + [""]


def judge(idea):
    """(report text, summary lines) for one pilot idea; Refused when it will not judge."""
    if not re.fullmatch(r"IDEA-\d{4}", idea or ""):
        raise Refused(f"not an idea id: {idea!r} (IDEA-NNNN)")
    rows = read_rows()
    path = card_path(idea, rows)
    sha, at, text = first_commit(path)
    card = parse_card(text)
    now = current_card(path)
    changed = []
    if now is not None and now != text:
        try:
            c2 = parse_card(now)
            changed = [k for k in ("P", "A", "primary", "latest_end", "data_mined", "source_overlap", "mining_overlap", "backstop")
                       if c2[k] != card[k]]
        except Refused:
            changed = ["(the current card no longer parses)"]
    by = fence(rows, idea, card)
    if not by["P"] and not by["A"]:
        raise Refused(f"{idea}: no ledger row of P's or A's strategy string yet")
    k_all = len(P.k_rows(rows, read_g1())[0])
    pilots = pilot_rows(rows)
    pilots.setdefault(idea, sum(len(v) for v in by.values()))
    used = sum(pilots.values())
    res = {}
    for ver in ("P", "A"):
        if not by[ver]:
            res[ver] = None
            continue
        row = by[ver][-1]
        res[ver] = judge_version(load_version(row), row, start_month(row["symbols"]), card["latest_end"], k_all)
    eng = None
    try:
        from engine.hash import engine_hash
        eng = engine_hash()
    except Exception:                                          # reported only
        pass
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    H = [f"# {idea}: research shortlist check (DESIGN A27 section 3)", "",
         f"- Computed {ts} by `gatekeeper/pilot_shortlist.py`; engine now `{eng}`. Read-only: no run, no queue job, no ledger row.",
         f"- Card `{path}`, read from its first commit `{sha[:12]}` (`{at}`): strategy strings, primary version, latest sample "
         f"end and card rows." + (f" The current card differs from it in {changed}; the first commit decides." if changed else ""),
         f"- Judged window: entries {JUDGED_FROM} → {LAST}, each version's fixed rule, FTMO costs; every bar must hold in each of "
         f"{', '.join(MODES)}. The window holds months inside the papers' samples and months after them that were still "
         "selected (A27 section 0): it is not a test on fresh data.",
         f"- Latest sample end {card['latest_end']}: trades are split by entry date (inside: entries {RUN_FROM} → "
         f"{card['latest_end']}; after: from the month after to {LAST}). Primary version: {card['primary']}.",
         f"- Card rows: data-mined {'yes' if card['data_mined'] else 'no'} · source overlap "
         f"{'yes' if card['source_overlap'] else 'no'} · mining sweep overlap {'yes' if card['mining_overlap'] else 'no'} · "
         f"A15 §6.4 backstop {'yes' if card['backstop'] else 'no'}"
         + (f" · locked period seen: {card['locked_seen']}" if card.get("locked_seen") else "")
         + (f" · source first read for a rating: {card['first_read']}" if card.get("first_read") else ""),
         f"- Ledger: {len(by['P']) + len(by['A'])} rows of this idea (P {len(by['P'])}, A {len(by['A'])}); the latest row of "
         f"each version is judged and every row counts against the cap. Pilot rows used so far: **{used} of {CAP_ROWS}** ("
         + ", ".join(f"{i} {n}" for i, n in sorted(pilots.items())) + ")" + (" — OVER THE CAP" if used > CAP_ROWS else "") + ".",
         f"- Real rows in k now: {k_all}. The luck bar at k = all real rows is printed for each version; no later choice moves a "
         "pilot card toward \"candidate\".",
         "- Each version is judged alone. No combined figure across versions or cards and no correlation between P and A is "
         "computed (A27 3.1); A against P is reported, not judged.",
         f"- Version A carries the mark \"{A_MARK}\" on every result line. "
         + (f"P is called \"{P_ADDED}\" on every line: the card lists an added stop, exit or forced flat "
            f"({len(card['p_added'])} of {len(card['added'])} ADDED ASSUMPTION lines)." if card["p_added"] else
            f"The card lists no added stop, exit or forced flat ({len(card['added'])} ADDED ASSUMPTION lines)."), ""]
    body = []
    summary = [f"{idea}: real rows in k {k_all}; pilot rows used {used} of {CAP_ROWS}"]
    for ver in ("P", "A"):
        body += version_section(ver, card, by[ver], res[ver], k_all)
        v = res[ver]
        prim = " [primary]" if card["primary"] == ver else ""
        if v is None:
            summary.append(f"  {ver}{prim} ({tag_of(ver, card)}): no ledger row yet")
            continue
        s = v["status"] + (" · near-miss" if v["near_miss"] else "") + (f" · {v['flag']}" if v["flag"] else "")
        miss = "; missed " + ", ".join(sorted(v["missed"])) if v["missed"] else ""
        summary.append(f"  {ver}{prim} ({tag_of(ver, card)}): {s}{miss}")
    return "\n".join(H + body), summary


def main(argv=None):
    ap = argparse.ArgumentParser(description="Research shortlist check of one literature-pilot card (DESIGN A27 section 3).")
    ap.add_argument("idea", help="IDEA-NNNN")
    ap.add_argument("--report", help="markdown report path (default gatekeeper/literature-pilot/results/IDEA-NNNN.md)")
    a = ap.parse_args(argv)
    try:
        text, summary = judge(a.idea)
    except Refused as e:
        print(f"REFUSED {a.idea}: {e}", file=sys.stderr)
        return 2
    path = a.report or os.path.join(REPO, "gatekeeper", "literature-pilot", "results", f"{a.idea}.md")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    print("\n".join(summary + [f"  report: {path}"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
