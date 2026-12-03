"""Import of the literature pilot's cards and modules from a card worker's folder (DESIGN A27 1.1 item 2, section 0 items 2,
7, 8, section 6 step 4). Nothing is queued and nothing is committed by this script.

  check <worker folder>       validates every card in `out/` and writes an import report per card to
                              gatekeeper/literature-pilot/import/IDEA-NNNN.md: refusals, warnings, and the gatekeeper's to-do
                              (the latest sample end over every note on the card's concept rows; A15 §6.4 candidates among the
                              mined rules that reached judging; mining-sweep overlap). Exit 1 if any card is refused.
  place <worker folder> IDEA-NNNN --latest-sample-end YYYY-MM --a15 yes|no
                              copies the card (with the gatekeeper's rows filled) to ideas/cards/ and the module to
                              strategies/, after the same checks. The card's first commit (by the gatekeeper, after the
                              look-ahead review) is what the shortlist script reads.

Refusals (any one stops a card): a number outside the worker's range or a cap exceeded (3 a worker, 6 in all); a required card
row missing (versions with both strategy strings and the primary, sample dates, latest sample end, locked period seen, source
overlap, data-mined, class, symbols, decision timeframe); no "Assumptions added to the published rule" section, a line in it
without ADDED ASSUMPTION, or an added stop that is not the first line; a module without `intents_p` and `intents_a`, or strategy
strings that do not name that module; a concept row x market group on the excluded list; a source that is a paper cited by a
card of ours, a paper in the other worker's slice, or a source of another pilot card (A27 1.1 item 4; user 2026-12-01).
Run: ~/.venvs/fastbt/bin/python gatekeeper/pilot_import.py check ~/Projects/Card-Worker-1"""
import argparse, ast, glob, hashlib, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import basket_prep as BP  # noqa: E402
import literature_intake as LI  # noqa: E402
import pilot_exclusions as PX  # noqa: E402

CARDS_DIR = os.path.join(REPO, "ideas", "cards")
STRAT_DIR = os.path.join(REPO, "strategies")
REPORT_DIR = os.path.join(PX.OUT, "import")
RANGES = {1: [2104], 2: [2204]}                                # DESIGN A28 section 7 (A27's 2101-2103 / 2201-2203 were never used)
CAP_WORKER, CAP_PILOT = 1, 2                                   # A28 section 5: one card a worker, two in the batch
REQUIRED = ["versions", "sample dates", "latest sample end", "locked period seen", "source overlap", "data-mined", "class",
            "expected genuine trades", "written by"]
TIMEFRAMES = ("m5", "m15", "m30", "h1", "h4", "d1")
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


# ---------------------------------------------------------------------------------------------------------------- parsing
def fields(card):
    """The card's field table: {first words of the field name, lowercased: value}."""
    out = {}
    for m in re.finditer(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$", card, re.M):
        name = re.sub(r"\s*\(.*$", "", m.group(1)).strip().lower()
        if name not in ("field", "---") and not set(name) <= set("-: "):
            out.setdefault(name, m.group(2))
    return out


def field(f, name):
    return next((v for k, v in f.items() if k.startswith(name)), "")


def versions(f):
    v = field(f, "versions")
    out = {}
    for s, which in re.findall(r"`(strategies/idea_\d{4}_[a-z0-9_]+\.py:intents_([pa]))`", v or ""):
        out[which.upper()] = s
    m = re.search(r"primary\W+(P|A)\b", v or "")
    return out, (m.group(1) if m else None)


def rule_line(card, label):
    m = re.search(rf"^- \*\*{label}[^\n]*", card, re.M | re.I)
    return m.group(0) if m else ""


def symbols(card):
    line = rule_line(card, "Symbols")
    return sorted({s for s in re.findall(r"\b[A-Z][A-Z0-9]{2,6}\b", line) if s in BP.SYMBOL_GROUP})


def timeframe(card):
    line = re.sub(r"\([^)]*\)", "", rule_line(card, "Decision timeframe").lower())   # drop the template's hint in brackets
    m = re.search(r"\b(m5|m15|m30|h1|h4|d1|daily)\b", line)
    return {"daily": "d1"}.get(m.group(1), m.group(1)) if m else None


def assumptions(card):
    m = re.search(r"^##\s*Assumptions added to the published rule[^\n]*\n(.*?)(?=^## |\Z)", card, re.M | re.S)
    if not m:
        return None
    return [l.strip() for l in m.group(1).split("\n") if re.match(r"\s*([-*]|\d+\.)\s", l)]


def module_functions(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ---------------------------------------------------------------------------------------------------------------- paper keys
def cites(card, row):
    """True when the card's text cites the intake row's paper: a shared identifier, the row's title words, or its first
    author and year close together (a year that starts a date such as 2016-11 does not count)."""
    text_ids = set(LI.ids(card))
    if text_ids & set(k for k in row["keys"] if ":" in k and not k.startswith("title:")):
        return True
    low = re.sub(r"[^a-z0-9 ]+", " ", card.lower())
    for k in row["keys"]:
        if k.startswith("title:"):
            words = k.split(":", 2)[2]
            if len(words.split()) >= 3 and words in re.sub(r"\s+", " ", low):
                return True
    # another version of the same study (A28 2 item 3): the first author named and most of the title's words in one quoted title
    quoted = [set(re.findall(r"[a-z0-9]{4,}", q.lower())) for q in re.findall(r'["“]([^"”]{8,})["”]', card)]
    for k in row["keys"]:
        if k.startswith("title:") and k.count(":") == 2:
            sur, words = k.split(":")[1], set(w for w in k.split(":")[2].split() if len(w) >= 4)
            if sur and len(words) >= 2 and re.search(rf"\b{re.escape(sur)}\b", card, re.I) and \
                    any(len(words & q) >= 0.7 * len(words) for q in quoted):
                return True
    for k in row.get("ay", []):
        m = re.fullmatch(r"([a-z]+)-(\d{4})", k)
        if m and len(m.group(1)) >= 3 and re.search(rf"\b{m.group(1)}\b[^\n]{{0,60}}?\b{m.group(2)}\b(?![-–]\d)", card, re.I):
            return True
    return False


def returned_rows(folder):
    """Rows of the worker's returned INTAKE.md: {key: {concept rows, status, stop reason, paper}}."""
    out = {}
    path = os.path.join(folder, "INTAKE.md")
    for line in open(path, encoding="utf-8") if os.path.exists(path) else []:
        if not line.startswith("| ") or line.startswith("| key"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 7 and not set(c[0]) <= set("-: "):
            out[c[0]] = {"paper": c[1], "rows": [int(x) for x in re.findall(r"\d+", c[2])], "status": c[6] if len(c) > 6 else "",
                         "stop": c[7] if len(c) > 7 else ""}
    return out


# ---------------------------------------------------------------------------------------------------------------- dates
def dates_in(text):
    """(year, month) pairs in free text: 'March 2011', 'Mar 2011', '2011-03', '2011m3', or a bare year (month 12)."""
    out = []
    for m in re.finditer(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+((?:19|20)\d{2})\b", text, re.I):
        out.append((int(m.group(2)), MONTHS[m.group(1).lower()[:3]]))
    for m in re.finditer(r"\b((?:19|20)\d{2})[-/m](0?[1-9]|1[0-2])\b(?![-/]\d)", text):
        out.append((int(m.group(1)), int(m.group(2))))
    with_month = {y for y, _ in out}
    for m in re.finditer(r"(?<![\d-])\b((?:19|20)\d{2})\b(?![-/]\d)", text):
        if int(m.group(1)) not in with_month:          # a bare year only where no month of that year is named
            out.append((int(m.group(1)), 12))
    return out


def note_sample_ends(rows):
    """Per evidence note on the card's concept rows: the latest date its 'Markets, sample and dates' section names, before 2025.
    A proposal for the gatekeeper, who checks it against the paper (A27 section 0 item 2, [S 18])."""
    out = []
    for r in rows:
        for p in sorted(glob.glob(os.path.join(REPO, "concepts", "evidence", f"{r}-*.md"))):
            text = open(p, encoding="utf-8").read()
            m = re.search(r"^## Markets, sample and dates\n(.*?)(?=^## |\Z)", text, re.M | re.S)
            ds = [d for d in dates_in(m.group(1) if m else "") if d < (2025, 1)]
            out.append((os.path.basename(p), max(ds) if ds else None))
    return out


# ---------------------------------------------------------------------------------------------------------------- mining
def judged_mined_rules():
    """The mined rules that reached judging (green on M0 at the screen; A15 §6.4): rule id, family, symbols, timeframe. No
    metric is read."""
    ids = [json.loads(l)["rule_id"] for l in open(os.path.join(REPO, "runs", "mining", "g1.jsonl"))]
    out = {}
    for f in sorted(glob.glob(os.path.join(REPO, "ledger-mining", "*.jsonl"))):
        for line in open(f):
            if not any(i in line for i in ids):
                continue
            r = json.loads(line)
            if r["rule_id"] in ids:
                out[r["rule_id"]] = {"family": r["variant"]["family"], "symbols": r["symbols"], "timeframe": r["timeframe"]}
    return out


# ---------------------------------------------------------------------------------------------------------------- check
def pilot_cards():
    return sorted(os.path.basename(p)[:9] for p in glob.glob(os.path.join(CARDS_DIR, "IDEA-2[12]04-*.md")))


def check_card(folder, worker, card_path, rows=None, P=None, other_cards=()):
    """Refusals, warnings and the gatekeeper's to-do for one card. `rows` = the intake list's rows (built if None)."""
    card = open(card_path, encoding="utf-8").read()
    name = os.path.basename(card_path)
    cid = name[:9]
    num = int(cid[5:])
    refuse, warn, todo = [], [], []
    rows = LI.build_merged() if rows is None else rows
    P = PX.pairs()[1] if P is None else P
    if num not in RANGES[worker]:
        refuse.append(f"{cid} is not worker {worker}'s number ({', '.join(f'IDEA-{n}' for n in RANGES[worker])})")
    f = fields(card)
    for r in REQUIRED:
        if not field(f, r).strip() or field(f, r).strip().startswith("<"):
            refuse.append(f"card row missing or empty: {r}")
    vs, primary = versions(f)
    if set(vs) != {"P", "A"}:
        refuse.append("versions row must name both strategy strings, `strategies/idea_NNNN_<slug>.py:intents_p` and `:intents_a`")
    if primary is None:
        refuse.append("versions row must name the primary version (P or A)")
    mods = sorted(glob.glob(os.path.join(folder, "out", f"idea_{num}_*.py")))
    if len(mods) != 1:
        refuse.append(f"expected one module out/idea_{num}_<slug>.py, found {len(mods)}")
        mod = None
    else:
        mod = mods[0]
        fn = module_functions(mod)
        if not {"intents_p", "intents_a"} <= fn:
            refuse.append(f"module lacks {sorted({'intents_p', 'intents_a'} - fn)}")
        for which, s in vs.items():
            if s.split(":")[0] != "strategies/" + os.path.basename(mod):
                refuse.append(f"version {which}'s strategy string {s} does not name the module {os.path.basename(mod)}")
    added = assumptions(card)
    if added is None:
        refuse.append('no section "Assumptions added to the published rule" (A27 2 item 3a)')
    else:
        bad = [l for l in added if "ADDED ASSUMPTION" not in l]
        if bad:
            refuse.append(f"{len(bad)} line(s) in the assumptions section without ADDED ASSUMPTION")
        stops = [i for i, l in enumerate(added) if re.search(r"\bstop\b", l, re.I)]
        if stops and stops[0] != 0:
            refuse.append("an added stop is listed, but not as the first ADDED ASSUMPTION line")
        if not stops and re.search(r"ATR", rule_line(card, "Stop")):
            warn.append("the stop is an ATR stop but no ADDED ASSUMPTION line names a stop: check whether the paper used one")
        if any(re.search(r"\b(stop|exit|forced flat|flat before)\b", l, re.I) for l in added) and \
                "published rule with added assumptions" not in card:
            refuse.append('P must be called "the published rule with added assumptions" when a stop, exit or forced flat is added')
    syms = symbols(card)
    groups = sorted({BP.SYMBOL_GROUP[s] for s in syms})
    if not syms:
        refuse.append("no traded symbol found on the Symbols line")
    tf = timeframe(card)
    if tf is None:
        refuse.append("no decision timeframe found")
    # paper keys: the card's sources against the project's list (user 2026-12-01: the prior-paper exclusion, this pilot only)
    matched = [r for r in rows if cites(card, r)]
    title = card.split("\n", 1)[0]
    primary_text = title + " " + (field(f, "sample dates").split(";")[0] if field(f, "sample dates") else "")
    for r in matched:
        if r.get("cards"):
            refuse.append(f"cites {LI.key_of(r)}, a paper cited by a card of ours ({', '.join(r['cards'])}): the prior-paper "
                          f"exclusion (A28 2 item 3)")
        elif LI.label(r) == LI.SEEN and cites(primary_text, r):
            refuse.append(f"its primary paper is {LI.key_of(r)}, already seen (in some version): a repeat (A28 2 item 3)")
        elif LI.label(r) == LI.SEEN:
            warn.append(f"cites {LI.key_of(r)}, a paper already seen, as a supporting source: check it is not the carded rule")
    for other, text in other_cards:
        shared = [LI.key_of(r) for r in matched if cites(text, r)]
        if shared:
            refuse.append(f"shares a source with {other}: {', '.join(shared)}")
    # concept rows: from the worker's returned intake rows for the papers it cites, else from the intake list
    ret = returned_rows(folder)
    low = card.lower()

    def returned_cited(k, v):
        core = k.split(":", 1)[-1].lower()
        if k.startswith("title:"):
            core = core.split(":", 1)[-1]
        t = re.search(r'["“]([^"”]{8,})["”]', v["paper"])
        return (len(core) >= 8 and core in low) or (t and t.group(1).lower() in low) or any(k == LI.key_of(r) for r in matched)
    crow = sorted({x for r in matched for x in r["rows"]} | {x for k, v in ret.items() for x in v["rows"] if returned_cited(k, v)})
    if not crow:
        todo.append("concept row: none found from the card's sources; the gatekeeper assigns it (in doubt, stop)")
    for r_ in crow:
        for g in groups:
            if (r_, g) in P:
                refuse.append(f"concept row {r_} × {g} is on the excluded list")
    # the gatekeeper's to-do
    ends = note_sample_ends(crow)
    card_end = re.search(r"((?:19|20)\d{2})-(\d{2})", field(f, "latest sample end"))
    card_end = (int(card_end.group(1)), int(card_end.group(2))) if card_end else None
    cands = [e for _, e in ends if e] + ([card_end] if card_end else [])
    proposal = max(cands) if cands else None
    todo.append(f"latest sample end: card says {field(f, 'latest sample end') or '—'}; over every note on rows "
                f"{crow or '—'}: proposal {'%d-%02d' % proposal if proposal else '—'} (check against the papers)")
    todo += [f"   {n}: {('%d-%02d' % e) if e else 'no date found'}" for n, e in ends]
    mined = judged_mined_rules()
    hits = {k: v for k, v in mined.items() if set(v["symbols"]) & set(syms) and v["timeframe"] == ({"d1": "h4"}.get(tf, tf))}
    todo.append("A15 §6.4 backstop: " + ("no judged mined rule shares a symbol and the timeframe: no" if not hits else
                "decide the entry family (in doubt, yes): " + "; ".join(f"{k} {v['family']} {v['timeframe']} "
                                                                          f"{','.join(v['symbols'])}" for k, v in hits.items())))
    mo = json.load(open(os.path.join(PX.OUT, "MINING-OVERLAP.json"), encoding="utf-8"))["pairs"]
    overlap = sorted(f"{r_} × {g}" for r_ in crow for g in groups if f"{r_} × {g}" in mo)
    todo.append(f"mining sweep overlap: {'yes (' + ', '.join(overlap) + ')' if overlap else 'no'}")
    return {"card": cid, "file": name, "module": os.path.basename(mod) if mod else None, "refuse": refuse, "warn": warn,
            "todo": todo, "versions": vs, "primary": primary, "symbols": syms, "groups": groups, "timeframe": tf,
            "rows": crow, "a15_candidates": sorted(hits), "mining_overlap": bool(overlap),
            "sha": {name: sha(card_path), **({os.path.basename(mod): sha(mod)} if mod else {})}}


def worker_of(folder):
    m = re.search(r"Card-Worker-(\d)", os.path.abspath(folder))
    brief = os.path.join(folder, "BRIEF.md")
    m2 = re.search(r"You are card worker (\d)", open(brief).read()) if os.path.exists(brief) else None
    w = int((m2 or m).group(1)) if (m2 or m) else None
    if w not in (1, 2):
        sys.exit(f"refused: cannot tell which worker {folder} belongs to")
    return w


def check_folder(folder):
    w = worker_of(folder)
    cards = sorted(glob.glob(os.path.join(folder, "out", "IDEA-*.md")))
    rows, P = LI.build_merged(), PX.pairs()[1]
    texts = {os.path.basename(p)[:9]: open(p, encoding="utf-8").read() for p in cards}
    existing = pilot_cards()
    res = []
    for p in cards:
        cid = os.path.basename(p)[:9]
        others = [(c, t) for c, t in texts.items() if c != cid] + \
                 [(c, open(glob.glob(os.path.join(CARDS_DIR, c + "-*.md"))[0], encoding="utf-8").read()) for c in existing
                  if c != cid]
        r = check_card(folder, w, p, rows, P, others)
        res.append(r)
    if len(cards) > CAP_WORKER:
        for r in res:
            r["refuse"].append(f"worker {w} returned {len(cards)} cards; the cap is {CAP_WORKER}")
    if len(set(existing) | {r["card"] for r in res}) > CAP_PILOT:
        for r in res:
            r["refuse"].append(f"the pilot would hold more than {CAP_PILOT} cards")
    return w, res


def report(w, r):
    lines = [f"# Import check: {r['card']} (worker {w})", "",
             f"Card `{r['file']}`, module `{r['module']}`. sha256: " + "; ".join(f"`{k}` {v}" for k, v in r["sha"].items()), "",
             f"**{'REFUSED' if r['refuse'] else 'importable'}**", ""]
    lines += ["## Refusals", ""] + [f"- {x}" for x in r["refuse"]] + ([""] if r["refuse"] else ["- none", ""])
    lines += ["## Warnings", ""] + [f"- {x}" for x in r["warn"]] + ([""] if r["warn"] else ["- none", ""])
    lines += ["## Gatekeeper's to-do before the card's first commit", ""] + [f"- {x}" if not x.startswith("   ") else
                                                                              f"  - {x.strip()}" for x in r["todo"]]
    lines += ["", f"Versions: P `{r['versions'].get('P')}`, A `{r['versions'].get('A')}`; primary {r['primary']}. Symbols "
                  f"{', '.join(r['symbols'])} ({', '.join(r['groups'])}); timeframe {r['timeframe']}; concept rows {r['rows']}."]
    return "\n".join(lines) + "\n"


def cmd_check(a):
    w, res = check_folder(a.folder)
    os.makedirs(REPORT_DIR, exist_ok=True)
    for r in res:
        open(os.path.join(REPORT_DIR, f"{r['card']}.md"), "w", encoding="utf-8").write(report(w, r))
        print(f"{r['card']}: {'REFUSED' if r['refuse'] else 'importable'} ({len(r['refuse'])} refusals, {len(r['warn'])} warnings)")
    if not res:
        print(f"worker {w}: no card in out/")
    return 1 if any(r["refuse"] for r in res) else 0


def fill(card, cid, worker, end, a15, overlap):
    """The gatekeeper's rows: lane, latest sample end (recomputed), mining sweep overlap, A15 §6.4 backstop, and data-mined
    yes when the backstop applies."""
    def setrow(text, name, value):
        pat = re.compile(rf"^(\|\s*{re.escape(name)}[^|]*\|)\s*(.*?)\s*\|\s*$", re.M | re.I)
        if pat.search(text):
            return pat.sub(lambda m: f"{m.group(1)} {value} |", text, count=1)
        anchor = re.search(r"^\|\s*card version[^\n]*\n", text, re.M | re.I) or re.search(r"^\|[^\n]*\|\s*\n(?!\|)", text, re.M)
        return text[:anchor.end()] + f"| {name} | {value} |\n" + text[anchor.end():]
    card = setrow(card, "lane", f"literature, Route A (A28; worker {worker})")
    card = setrow(card, "latest sample end", f"{end} (recomputed by the gatekeeper at import over every note on the row)")
    card = setrow(card, "mining sweep overlap", "yes" if overlap else "no")
    card = setrow(card, "A15 §6.4 backstop", a15)
    if a15 == "yes":
        card = setrow(card, "data-mined", "yes")
        card = setrow(card, "data-mined, why", "A15 §6.4 backstop: shares a traded symbol, the timeframe and the entry family "
                                               "with a mined rule that reached judging")
    return card


def cmd_place(a):
    w, res = check_folder(a.folder)
    r = next((x for x in res if x["card"] == a.card), None)
    if r is None:
        sys.exit(f"refused: {a.card} is not in {a.folder}/out")
    if r["refuse"]:
        sys.exit(f"refused: {a.card} fails the import check:\n- " + "\n- ".join(r["refuse"]))
    if not re.fullmatch(r"(19|20)\d{2}-(0[1-9]|1[0-2])", a.latest_sample_end) or a.latest_sample_end > "2024-12":
        sys.exit("refused: --latest-sample-end is YYYY-MM, at most 2024-12")
    if a.a15 not in ("yes", "no"):
        sys.exit("refused: --a15 is yes or no")
    if r["a15_candidates"] == [] and a.a15 == "yes":
        print("note: A15 §6.4 set to yes although no judged mined rule shares a symbol and the timeframe")
    dst_card = os.path.join(CARDS_DIR, r["file"])
    dst_mod = os.path.join(STRAT_DIR, r["module"])
    for d in (dst_card, dst_mod):
        if os.path.exists(d):
            sys.exit(f"refused: {d} exists already (a card is placed once; a fix after review is a new module commit)")
    card = open(os.path.join(a.folder, "out", r["file"]), encoding="utf-8").read()
    open(dst_card, "w", encoding="utf-8").write(fill(card, r["card"], w, a.latest_sample_end, a.a15, r["mining_overlap"]))
    shutil.copy(os.path.join(a.folder, "out", r["module"]), dst_mod)
    os.makedirs(REPORT_DIR, exist_ok=True)
    with open(os.path.join(REPORT_DIR, f"{r['card']}.md"), "a", encoding="utf-8") as fh:
        fh.write(f"\n## Placed\n- card → `ideas/cards/{r['file']}`, module → `strategies/{r['module']}`; latest sample end "
                 f"{a.latest_sample_end}; A15 §6.4 {a.a15}; mining sweep overlap {'yes' if r['mining_overlap'] else 'no'}. "
                 f"Worker originals: " + "; ".join(f"`{k}` {v}" for k, v in r["sha"].items()) + "\n")
    print(f"placed {r['card']}: {dst_card}, {dst_mod}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("check"); p.add_argument("folder")
    p = sp.add_parser("place"); p.add_argument("folder"); p.add_argument("card")
    p.add_argument("--latest-sample-end", required=True); p.add_argument("--a15", required=True)
    a = ap.parse_args(argv)
    a.folder = os.path.expanduser(a.folder)
    return {"check": cmd_check, "place": cmd_place}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
