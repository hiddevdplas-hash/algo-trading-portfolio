#!/usr/bin/env python
"""DESIGN A22 item 15a (and items 1, 3, 4): the gatekeeper's basket-prep scripts for process 2.

Writer blindness is done here, by script, never by hand:
  reports        the four taxonomy reports with our ideas and results removed (A22 item 4) + RATINGS.md (TAXONOMY §1 without
                 its "carded" column) + a removal log for the sceptic
  classifier     the process-1 cards cut to "Why should this exist" and "Rules" (item 15a), under opaque ids, with the slot
                 vocabulary and the classifier's brief, into a folder OUTSIDE ~/Projects/Algo Trading
  slots          imports the classifier's slots.jsonl, maps it back to card ids, cross-checks market groups against the ledger's
                 traded symbols, writes the committed slot list gatekeeper/basket-prep/SLOTS.md + slots.json
  writer-inputs  WRITER-INPUTS.md: inputs a card may read; every process-1 card's symbols, timeframe and concept (no ids);
                 the barred concept x market-group pairs (no reasons); earlier baskets' member slots
  siblings       for a basket card: red siblings and cross-group siblings of barred pairs (item 1, item 3)
  workspace      the writer's isolated folder (item 4): only the allowed files, a manifest with hashes, then the leak grep
  grep           the leak grep the sceptic also runs (item 5.4): IDEA-, card numbers, red / green / amber, "carded"

Usage: ~/.venvs/fastbt/bin/python gatekeeper/basket_prep.py <command> [options]   (from the repo root or anywhere)
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECTS = os.path.dirname(REPO)                       # ~/Projects/Algo Trading: isolated folders must be outside it
PREP = os.path.join(REPO, "gatekeeper", "basket-prep")
REPORTS = sorted(glob.glob(os.path.join(REPO, "concepts", "taxonomy", "[1-4]-*.md")))

# ------------------------------------------------------------------ card ids
CARD_IDS = sorted({os.path.basename(p)[5:9] for p in glob.glob(os.path.join(REPO, "ideas", "cards", "IDEA-*.md"))})
P1_IDS = [c for c in CARD_IDS if int(c) < 4000]       # process 1; 4000-4999 are basket members
YEARLIKE = {c for c in CARD_IDS if 1900 <= int(c) <= 2030}

# ------------------------------------------------------------------ slot vocabulary (A22 item 3, lanes/BASKET-WRITER.md)
MARKET_GROUPS = {
    "US indices": ["US500", "USTEC", "US30", "US2000"],
    "EU indices": ["DE40", "STOXX50", "UK100", "F40"],
    "JP225": ["JP225"],
    "USD majors": ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "NZDUSD", "USDCAD", "USDCHF"],
    "JPY crosses": ["AUDJPY", "CADJPY", "CHFJPY", "EURJPY", "GBPJPY", "NZDJPY"],
    "other FX crosses": ["AUDCAD", "AUDCHF", "AUDNZD", "CADCHF", "EURAUD", "EURCAD", "EURCHF", "EURGBP", "EURNZD", "GBPAUD",
                         "GBPCAD", "GBPCHF", "GBPNZD", "NZDCAD", "NZDCHF"],
    "gold / silver": ["XAUUSD", "XAGUSD"],
    "oil": ["XTIUSD", "XBRUSD"],
    "other indices (data-only: no member slot)": ["AUS200", "HK50"],
}
SYMBOL_GROUP = {s: g for g, ss in MARKET_GROUPS.items() for s in ss}
# item 7 blocs: all indices; all USD pairs; both metals; both oils. A cross without USD has no bloc: its own group is barred.
BLOCS = {"indices": ["US indices", "EU indices", "JP225", "other indices (data-only: no member slot)"],
         "USD pairs": ["USD majors"], "metals": ["gold / silver"], "oils": ["oil"]}
GROUP_BLOC = {g: b for b, gs in BLOCS.items() for g in gs}
MECHANISMS = ["trend", "reversal", "calendar / seasonality", "flow", "volatility regime", "intermarket / relative value",
              "positioning"]


# ------------------------------------------------------------------ leak detection
ABBREV = re.compile(r"(?:\bet al|\be\.g|\bi\.e|\bvs|\bcf|\bp|\bpp|\bNo|\bVol|\bFig|\bEq|\beq|\bapprox|\bca|\bJr|\bSt|\bDr|\bProf"
                    r"|\b[A-Z])$")
ZONE = re.compile(r"\b(red|green|amber)\b", re.I)
PROJECT = re.compile(r"carded|\b(\d+\+?|several|many|all|these|existing|our|other)\s+([\w-]+\s+)?cards\b|\bcards (already|listed|in all)"
                     r"|(?-i:FAMILIES)|CONCEPTS\.md|lanes/|\bledger\b|\bscreened\b|re-skin|this project|"
                     r"our (own )?(card|idea|test|screen|result|run|lane)", re.I)
NUM4 = re.compile(r"(?<![\d.,/-])\b(\d{4})\b(?![\d%]|[.,]\d)")


def _card_context(s, m):
    """A four-digit number in the year range that is also a card id reads as a card when a card word is next to it, or it sits in
    a list with a number that can only be a card id."""
    before, after = s[max(0, m.start() - 24):m.start()], s[m.end():m.end() + 24]
    if re.search(r"(card|idea|carded|IDEA-)s?\W{0,3}$|\b(check|if|unlike|than)\s+$", before, re.I):
        return True
    if re.match(r"(’s|'s)?\s+(does|did|already|covers|uses|trades)\b", after):
        return True
    near = s[max(0, m.start() - 12):m.end() + 12]
    return any(n in CARD_IDS and n not in YEARLIKE for n in NUM4.findall(near) if n != m.group(1))


RESULTS_ONLY = False      # dossier mode (lanes/ROTATION.md): card ids are allowed, only our results are removed
RESULT_NUM = re.compile(r"\bt(_mid| before costs)?\s*[=≈]?\s*[−+-]?\d+\.\d|[−+-]\d+\.\d+\s*R\b")
OURS = re.compile(r"\bour\b|\b\d+\s+([\w-]+\s+)?cards\b", re.I)


def _has_id(s):
    return bool(re.search(r"IDEA-\d{4}", s)) or any(_bare_id(s, m) for m in NUM4.finditer(s))


def result_reasons(s):
    """Dossier mode: a sentence is about our results when it joins a zone word or a measured number to a card or to 'our'."""
    r = []
    z, ours, num = ZONE.search(s), OURS.search(s), RESULT_NUM.search(s)
    if z and (_has_id(s) or ours):
        r.append("result: zone word with a card")
    if num and (_has_id(s) or ours):
        r.append("result: number with a card or 'our'")
    return r


def leak_reasons(s):
    if RESULTS_ONLY:
        return result_reasons(s)
    r = []
    if "IDEA-" in s:
        r.append("IDEA-")
    if ZONE.search(s):
        r.append("zone word")
    p = PROJECT.search(s)
    if p:
        r.append(f"project: {p.group(0)}")
    for m in NUM4.finditer(s):
        n = m.group(1)
        if n in CARD_IDS and (n not in YEARLIKE or _card_context(s, m)):
            r.append(f"card id {n}")
    return r


def year_like_ids(s):
    """Card numbers in the year range left in a kept sentence (reported for review, not removed: almost always years)."""
    return [m.group(1) for m in NUM4.finditer(s) if m.group(1) in YEARLIKE]


def split_sentences(text):
    out, start = [], 0
    for m in re.finditer(r"[.!?][\"”')\]*]*\s+(?=[A-Z0-9*(\[\"“_`])", text):
        head = text[start:m.start()]
        if ABBREV.search(head):
            continue
        out.append(text[start:m.end()].strip())
        start = m.end()
    if text[start:].strip():
        out.append(text[start:].strip())
    return out


def filter_text(text, where, log):
    """Drop every sentence with a leak; log each one. Returns the kept text ('' if nothing is left)."""
    kept = []
    for s in split_sentences(text):
        if RESULTS_ONLY and leak_reasons(s):
            cut = re.sub(r"\s*\([^()]*\)", lambda m: "" if leak_reasons(m.group(0)) else m.group(0), s)
            if cut != s and not leak_reasons(cut):
                log.append({"where": where, "removed": s, "kept_as": cut, "why": leak_reasons(s)})
                kept.append(cut)
                continue
        r = leak_reasons(s)
        if r:
            log.append({"where": where, "removed": s, "why": r})
        else:
            y = year_like_ids(s)
            if y:
                log.append({"where": where, "kept_year_like": y, "sentence": s})
            kept.append(s)
    return " ".join(kept).strip()


# ------------------------------------------------------------------ markdown blocks
def blocks(lines):
    """Split markdown into blocks: ('blank'|'heading'|'table'|'item'|'para'|'fence', [lines], first line number)."""
    i, out = 0, []
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            out.append(("blank", [l], i + 1)); i += 1; continue
        if l.lstrip().startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].lstrip().startswith("```"):
                j += 1
            out.append(("fence", lines[i:j + 1], i + 1)); i = j + 1; continue
        if l.startswith("#"):
            out.append(("heading", [l], i + 1)); i += 1; continue
        if l.lstrip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            out.append(("table", lines[i:j], i + 1)); i = j; continue
        item = re.match(r"^(\s*)([-*+]|\d+\.)\s+", l)
        j = i + 1
        if item:
            ind = len(item.group(1))
            while j < len(lines) and lines[j].strip() and not lines[j].lstrip().startswith(("|", "#", "```")) \
                    and not re.match(r"^\s*([-*+]|\d+\.)\s+", lines[j]) and len(lines[j]) - len(lines[j].lstrip()) > ind:
                j += 1
            out.append(("item", lines[i:j], i + 1)); i = j; continue
        while j < len(lines) and lines[j].strip() and not lines[j].lstrip().startswith(("|", "#", "```")) \
                and not re.match(r"^\s*([-*+]|\d+\.)\s+", lines[j]):
            j += 1
        out.append(("para", lines[i:j], i + 1)); i = j
    return out


def _cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def strip_table(rows, where, log, drop_carded=True):
    head = _cells(rows[0])
    drop = [k for k, h in enumerate(head) if drop_carded and not RESULTS_ONLY and re.search(r"carded", h, re.I)]
    out = []
    for n, row in enumerate(rows):
        cells = [c for k, c in enumerate(_cells(row)) if k not in drop]
        if n == 1 and set("".join(cells)) <= set("-: "):
            out.append("|" + "|".join(cells) + "|"); continue
        cells = [filter_text(c, f"{where} (table row {n + 1})", log) if leak_reasons(c) or year_like_ids(c) else c for c in cells]
        out.append("| " + " | ".join(cells) + " |")
    if drop:
        log.append({"where": where, "removed_column": [head[k] for k in drop]})
    return out


def strip_markdown(text, name, log):
    out = []
    for kind, ls, ln in blocks(text.split("\n")):
        where = f"{name}:{ln}"
        if kind in ("blank", "fence"):
            out.extend(ls); continue
        if kind == "table":
            out.extend(strip_table(ls, where, log)); continue
        if kind == "heading":
            if leak_reasons(ls[0]):
                log.append({"where": where, "removed": ls[0], "why": leak_reasons(ls[0])})
            else:
                out.append(ls[0])
            continue
        m = re.match(r"^(\s*(?:[-*+]|\d+\.)\s+)", ls[0]) if kind == "item" else None
        prefix = m.group(1) if m else ""
        body = " ".join([ls[0][len(prefix):].strip()] + [l.strip() for l in ls[1:]])
        kept = filter_text(body, where, log)
        if kept and not re.fullmatch(r"[*_\s:.;,()-]*", kept):
            out.append(prefix + kept)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out))


def ratings_table(log):
    t = open(os.path.join(REPO, "concepts", "TAXONOMY.md")).read().split("\n")
    a = next(i for i, l in enumerate(t) if l.startswith("## 1."))
    b = next(i for i, l in enumerate(t) if i > a and l.startswith("## 2."))
    rows = [l for l in t[a:b] if l.lstrip().startswith("|")]
    return strip_table(rows, "TAXONOMY.md §1", log)


def concepts():
    rows = ratings_table([])
    return [re.sub(r"\*\*", "", _cells(r)[0]) for r in rows[2:]]


# ------------------------------------------------------------------ commands
def cmd_reports(a):
    os.makedirs(a.out, exist_ok=True)
    log = []
    for p in REPORTS:
        name = os.path.basename(p)
        txt = strip_markdown(open(p).read(), name, log)
        hdr = (f"<!-- {name}: copy for the basket writer, made by gatekeeper/basket_prep.py (A22 item 4). Every sentence that names "
               f"one of the project's own ideas, or is about its ideas or results, is removed. -->\n")
        open(os.path.join(a.out, name), "w").write(hdr + txt + "\n")
    rt = ratings_table(log)
    open(os.path.join(a.out, "RATINGS.md"), "w").write(
        "# Ratings table\n\nThe concept table of the project's evidence-rated taxonomy (2026-11-20, literature only), made by script for "
        "the basket writer (DESIGN A22 item 4). Its column naming the project's own ideas and every sentence about those ideas or "
        "their results are removed. A member's evidence is rated **moderate or better** here, or by a source its card cites and reads in full.\n\n"
        + "\n".join(rt) + "\n")
    with open(os.path.join(a.out, "REMOVAL-LOG.json"), "w") as f:
        json.dump(log, f, indent=1, ensure_ascii=False)
    rem = [e for e in log if "removed" in e]
    yl = [e for e in log if "kept_year_like" in e]
    print(f"{len(rem)} sentences removed, {sum('removed_column' in e for e in log)} columns dropped, "
          f"{len(yl)} kept sentences with year-like numbers (review in REMOVAL-LOG.json); out: {a.out}")
    return 0


def card_path(cid):
    return glob.glob(os.path.join(REPO, "ideas", "cards", f"IDEA-{cid}-*.md"))[0]


def cut_card(cid, log, keep=("## Why should this exist", "## Rules")):
    lines = open(card_path(cid)).read().split("\n")
    title = re.sub(r"^#\s*IDEA-\d{4}\s*[:—-]?\s*", "", lines[0]).strip()
    secs, cur = [], None
    for l in lines[1:]:
        if l.startswith("## "):
            cur = l.startswith(keep)
            if cur:
                secs.append([l])
            continue
        if cur:
            secs[-1].append(l)
    body = "\n".join("\n".join(s) for s in secs)
    return title, strip_markdown(body, f"IDEA-{cid}", log)


def outside(path):
    p = os.path.realpath(os.path.expanduser(path))
    return not (p == os.path.realpath(PROJECTS) or p.startswith(os.path.realpath(PROJECTS) + os.sep))


def cmd_classifier(a):
    if not outside(a.out):
        sys.exit(f"refused: {a.out} is inside {PROJECTS}; the classifier works outside it (A22 items 4, 15a)")
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(PREP, exist_ok=True)
    log, cuts, mapping = [], [], {}
    for n, cid in enumerate(P1_IDS, 1):
        oid = f"C{n:03d}"
        mapping[oid] = f"IDEA-{cid}"
        title, body = cut_card(cid, log)
        cuts.append(f"# {oid}: {title}\n\n{body}\n")
    open(os.path.join(a.out, "CUTS.md"), "w").write("\n\n".join(cuts))
    vocab = ["# Slot vocabulary", "", "## Concepts (rows of the ratings table; use these names exactly)", ""]
    vocab += [f"- {c}" for c in concepts()]
    vocab += ["", "## Market groups (of the TRADED symbols only; signal or context symbols do not count)", ""]
    vocab += [f"- **{g}:** {', '.join(ss)}" for g, ss in MARKET_GROUPS.items()]
    vocab += ["", "## Mechanisms", ""] + [f"- {m}" for m in MECHANISMS]
    open(os.path.join(a.out, "SLOT-VOCAB.md"), "w").write("\n".join(vocab) + "\n")
    shutil.copy(os.path.join(PREP, "CLASSIFIER-BRIEF.md"), os.path.join(a.out, "CLASSIFIER-BRIEF.md"))
    with open(os.path.join(PREP, "classifier-map.json"), "w") as f:
        json.dump(mapping, f, indent=1)
    with open(os.path.join(PREP, "classifier-cut-log.json"), "w") as f:
        json.dump(log, f, indent=1, ensure_ascii=False)
    print(f"{len(cuts)} cards cut into {a.out}; map {os.path.relpath(PREP, REPO)}/classifier-map.json; "
          f"{sum('removed' in e for e in log)} sentences removed from the cuts")
    return manifest(a.out)


def real_rows():
    sys.path.insert(0, REPO)
    from engine import pipeline as P
    return [r for r in P.read_ledger() if P.is_real(r)]


def screen_verdicts(rows):
    """Per idea: zones of its real screen and amber-variation rows (M0, FTMO), via engine.ideas.screen_result."""
    sys.path.insert(0, REPO)
    from engine import ideas as I
    out = {}
    for r in rows:
        if r.get("stage") == "screen" or str(r.get("stage", "")).startswith("amber-"):
            z = I.screen_result(r)
            out.setdefault(r["idea_id"], []).append({"test_id": r["test_id"], "stage": r["stage"], "zone": z["zone"],
                                                     "net_r_per_trade": z["net_r_per_trade"], "symbols": r["symbols"],
                                                     "timeframe": r["timeframe"]})
    return out


def cmd_slots(a):
    mapping = json.load(open(os.path.join(PREP, "classifier-map.json")))
    names, groups = set(concepts()), set(MARKET_GROUPS)
    raw = [json.loads(l) for l in open(a.input) if l.strip()]
    rows = real_rows()
    traded = {}
    for r in rows:
        if r.get("stage") == "screen":
            traded.setdefault(r["idea_id"], set()).update(r["symbols"])
    out, problems = {}, []
    for e in raw:
        idea = mapping.get(e["id"])
        if not idea:
            problems.append(f"{e['id']}: not in the map"); continue
        bad = [c for c in e["concepts"] if c not in names] + [g for g in e["market_groups"] if g not in groups]
        if bad:
            problems.append(f"{idea}: unknown vocabulary {bad}")
        led = sorted({SYMBOL_GROUP.get(s, "?") for s in traded.get(idea, ())})
        if led and set(led) != set(e["market_groups"]):
            problems.append(f"{idea}: classifier groups {e['market_groups']} vs ledger symbols' groups {led}: both kept")
        out[idea] = {"concepts": e["concepts"], "market_groups": sorted(set(e["market_groups"]) | set(led)),
                     "traded_symbols": sorted(traded.get(idea, set())) or e.get("traded_symbols", []),
                     "timeframe": e.get("timeframe"), "screened": idea in traded, "note": e.get("note", "")}
    missing = [v for v in mapping.values() if v not in out]
    problems += [f"{m}: no classifier row" for m in missing]
    with open(os.path.join(PREP, "slots.json"), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    md = ["# Process-1 slot list (A22 item 15a)", "",
          f"Made {dt.date.today()} by `gatekeeper/basket_prep.py slots` from the isolated classifier's output ({os.path.basename(a.input)}, "
          "cards cut to \"Why should this exist\" and \"Rules\" under opaque ids). Market groups: the classifier's, plus the groups of "
          "the symbols in the idea's screen rows. Gatekeeper file: never copied to the writer.", "",
          "| idea | concept(s) | market group(s) | traded symbols | timeframe | screened |", "|---|---|---|---|---|---|"]
    for k in sorted(out):
        v = out[k]
        md.append(f"| {k} | {'; '.join(v['concepts'])} | {'; '.join(v['market_groups'])} | {', '.join(v['traded_symbols'])} | "
                  f"{v['timeframe']} | {'yes' if v['screened'] else 'no'} |")
    md += ["", "## Problems for the gatekeeper and the sceptic", ""] + ([f"- {p}" for p in problems] or ["- none"])
    open(os.path.join(PREP, "SLOTS.md"), "w").write("\n".join(md) + "\n")
    print(f"{len(out)} ideas; {len(problems)} problems; written gatekeeper/basket-prep/SLOTS.md and slots.json")
    return 0


def barred_pairs(slots, verdicts, mined):
    """Item 3: (concept, market group) pairs barred for members, with the gatekeeper-only reason."""
    bar = {}
    for idea, vs in verdicts.items():
        zones = [v for v in vs if v["zone"] in ("green", "amber")]
        if not zones or idea not in slots:
            continue
        wide = any(v["zone"] == "green" or (v["net_r_per_trade"] or 0) > 0 for v in zones)
        s = slots[idea]
        for c in s["concepts"]:
            for g in s["market_groups"]:
                gs = BLOCS[GROUP_BLOC[g]] if wide and g in GROUP_BLOC else [g]
                for gg in gs:
                    bar.setdefault((c, gg), []).append(f"{idea} {'green / amber positive after costs: bloc' if wide else 'amber: group'}")
    for m in mined:          # A15 mined rules that reached G1: concept x bloc
        for g in m["market_groups"]:
            for gg in (BLOCS[GROUP_BLOC[g]] if g in GROUP_BLOC else [g]):
                bar.setdefault((m["concept"], gg), []).append(f"mined {m['rule']} at G1: bloc")
    return bar


def cmd_writer_inputs(a):
    slots = json.load(open(a.slots))
    verdicts = screen_verdicts(real_rows())
    if a.mined:
        mined = json.load(open(a.mined))
    elif a.before_mining_judged:
        mined = []
    else:
        sys.exit("refused: pass --mined <judged mining list> or --before-mining-judged (the output is then marked provisional)")
    bar = barred_pairs(slots, verdicts, mined)
    st = open(os.path.join(REPO, "STATUS.md")).read().split("\n")
    a0 = next(i for i, l in enumerate(st) if l.startswith("## Inputs a card may read"))
    b0 = next((i for i, l in enumerate(st) if i > a0 and l.startswith("## ")), len(st))
    log = []
    inputs = strip_markdown("\n".join(st[a0 + 1:b0]), "STATUS inputs", log)
    cards = sorted({(", ".join(v["traded_symbols"]), v["timeframe"] or "?", c) for v in slots.values() for c in v["concepts"]},
                   key=lambda t: (t[2], t[0], t[1]))
    earlier = []
    for p in sorted(glob.glob(os.path.join(REPO, "baskets", "BASKET-*.md"))):
        earlier.append(f"- {os.path.basename(p)}: member slots to be read by script once a basket card exists (none yet)")
    md = ["# WRITER-INPUTS", "",
          f"Made {dt.date.today()} by `gatekeeper/basket_prep.py writer-inputs` (DESIGN A22 item 4). "
          + ("**Provisional: the mining sweep is not judged yet; mined rules that reach G1 are not in the barred list.** "
             if not a.mined else "") + "Regenerated at the basket card's commit (item 3).", "",
          "## 1. Inputs a card may read (closed set)", "", inputs, "",
          "## 2. Existing process-1 cards: traded symbols, timeframe, concept (for the copy rule)", "",
          "A member never shares traded symbol, timeframe **and** concept with any row below.", "",
          "| traded symbols | timeframe | concept |", "|---|---|---|"]
    md += [f"| {s} | {t} | {c} |" for s, t, c in cards]
    md += ["", "## 3. Barred concept × market-group pairs (item 3)", "",
           "A member never has a concept and market group listed here.", "", "| concept | market group |", "|---|---|"]
    md += [f"| {c} | {g} |" for c, g in sorted(bar)]
    md += ["", "## 4. Earlier baskets' member slots", ""] + (earlier or ["- none (no basket card yet)"])
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "WRITER-INPUTS.md"), "w").write("\n".join(md) + "\n")
    with open(a.reasons_out or os.path.join(PREP, "barred-reasons.json"), "w") as f:
        json.dump({f"{c} × {g}": why for (c, g), why in sorted(bar.items())}, f, indent=1, ensure_ascii=False)
    print(f"{len(cards)} card rows, {len(bar)} barred pairs; reasons (gatekeeper only) in gatekeeper/basket-prep/barred-reasons.json")
    return 0


def cmd_siblings(a):
    slots = json.load(open(a.slots))
    verdicts = screen_verdicts(real_rows())
    bar = barred_pairs(slots, verdicts, json.load(open(a.mined)) if a.mined else [])
    members = json.load(open(a.members))            # [{"member": "IDEA-4xxx", "concept": ..., "market_group": ...}]
    red = {}
    for idea, vs in verdicts.items():
        if idea in slots and vs and all(v["zone"] == "red" for v in vs):
            for c in slots[idea]["concepts"]:
                for g in slots[idea]["market_groups"]:
                    red.setdefault((c, g), []).append(idea)
    print("| member | concept | market group | red siblings | cross-group siblings of barred pairs | barred? |")
    print("|---|---|---|---|---|---|")
    for m in members:
        key = (m["concept"], m["market_group"])
        cross = sorted({g for (c, g) in bar if c == m["concept"] and g != m["market_group"]})
        print(f"| {m['member']} | {m['concept']} | {m['market_group']} | {', '.join(red.get(key, [])) or 'none'} | "
              f"{'; '.join(cross) or 'none'} | {'**yes: back to the writer (item 3)**' if key in bar else 'no'} |")
    return 0


def design_sections(names):
    """DESIGN excerpts by heading: '§3' (## 3.), '§6.1' (### 6.1), 'A1', 'A13', ... ('A20' gives A20 whole; A20.1 is in it)."""
    t = open(os.path.join(REPO, "DESIGN.md")).read().split("\n")
    out = []
    for n in names:
        if n.startswith("§"):
            num = n[1:]
            pat = re.compile(rf"^#{{2,3}} {re.escape(num)}[. ]")
        else:
            pat = re.compile(rf"^### {re.escape(n)} ")
        a = next(i for i, l in enumerate(t) if pat.match(l))
        lvl = len(t[a]) - len(t[a].lstrip("#"))
        b = next((i for i in range(a + 1, len(t)) if t[i].startswith("#") and len(t[i]) - len(t[i].lstrip("#")) <= lvl), len(t))
        out.append("\n".join(t[a:b]))
    return "\n\n".join(out)


def _bare_id(text, m):
    """A bare four-digit number that reads as a process-1 card id in prose (not a year, not one end of a number range such as
    1000–1999)."""
    n = m.group(1)
    if n not in P1_IDS:
        return False
    if re.search(r"\d{4}\s*[–-]\s*\d{4}", text[max(0, m.start() - 7):m.end() + 7]):
        return False
    return n not in YEARLIKE or _card_context(text, m)


def mask_ids(text, code=False):
    """Rule text keeps its words; process-1 card ids become [card] (the writer must not see ids; A22 item 5.4 grep). Code files: only
    IDEA- ids (bare numbers in code are numbers)."""
    text = re.sub(r"IDEA-(\d{4})", lambda m: "[card]" if m.group(1) in P1_IDS else m.group(0), text)
    if code:
        return text
    # a module file name in prose (strategies/idea_1001_x.py) is a card id too (sceptic 2026-12-01, folders, finding 6)
    text = re.sub(r"\bidea_(\d{4})", lambda m: "idea_NNNN" if m.group(1) in P1_IDS else m.group(0), text)
    if code:
        return text
    return NUM4.sub(lambda m: "[card]" if _bare_id(text, m) else m.group(0), text)


RESULT_MASKS = [            # aggregate results of our own tests inside DESIGN text (sceptic 2026-11-29): figures masked, rules kept
    (re.compile(r"\bk = \d[\d,]*"), "k = [count]"),
    (re.compile(r"known Sharpe is \d\.\d+"), "known Sharpe is [figure]"),
    (re.compile(r"\d+ of \d+ process-1 ideas are positive after costs"), "[some] process-1 ideas are positive after costs"),
    (re.compile(r"\(bar \d\.\d+\)"), "(bar [figure])"),
]


def mask_results(text):
    for pat, sub in RESULT_MASKS:
        text = pat.sub(sub, text)
    return text


def cmd_workspace(a):
    if not outside(a.out):
        sys.exit(f"refused: {a.out} is inside {PROJECTS}; the writer works outside it (A22 item 4)")
    if os.path.exists(a.out) and os.listdir(a.out):
        sys.exit(f"refused: {a.out} is not empty (one writer session per basket number; never re-rolled)")
    os.makedirs(a.out, exist_ok=True)
    rep = os.path.join(a.out, "reports")
    cmd_reports(argparse.Namespace(out=rep))
    # the 2026-11-20 table is superseded (sceptic 2026-11-29: two tables with different ratings confuse the writer): kept here only
    os.replace(os.path.join(rep, "RATINGS.md"), os.path.join(PREP, f"ratings-2026-11-20-{os.path.basename(a.out.rstrip('/'))}.md"))
    # A23 item 11: the ratings the writer works from are the evidence lane's, from checked notes (gatekeeper/evidence_ratings.py)
    ev = open(os.path.join(REPO, "concepts", "RATINGS-EVIDENCE.md")).read()
    open(os.path.join(a.out, "RATINGS.md"), "w").write(mask_ids(ev))
    os.makedirs(os.path.join(a.out, "evidence"))
    for n in sorted(glob.glob(os.path.join(EVIDENCE, "[0-9]*-*.md"))):          # the checked notes themselves, unchanged
        shutil.copy(n, os.path.join(a.out, "evidence"))
    shutil.move(os.path.join(rep, "REMOVAL-LOG.json"), os.path.join(PREP, f"removal-log-{os.path.basename(a.out.rstrip('/'))}.json"))
    # the writer's copy of the barred list leaves out the data-only index group (no member slot there; sceptic 2026-11-29)
    wi = "\n".join(l for l in open(a.writer_inputs).read().split("\n") if "(data-only: no member slot)" not in l)
    open(os.path.join(a.out, "WRITER-INPUTS.md"), "w").write(wi)
    open(os.path.join(a.out, "BRIEF.md"), "w").write(mask_ids(open(os.path.join(REPO, "lanes", "BASKET-WRITER.md")).read()))
    open(os.path.join(a.out, "DESIGN-EXCERPTS.md"), "w").write(
        "# DESIGN.md excerpts for the basket writer (A22 item 4): A22, §3, §6.1 (the idea card), A1, A13, A14, A16, A17, A20 "
        "(A20.1 is its item 1). Card ids masked as [card].\n\n"
        + mask_results(mask_ids(design_sections(["A22", "§3", "§6.1", "A1", "A13", "A14", "A16", "A17", "A20"]))) + "\n")
    for src, dst in [("data-checks/cost-in-R.md", "cost-in-R.md"), ("ideas/TEMPLATE.md", "TEMPLATE.md"),
                     ("engine/STRATEGY-API.md", "engine/STRATEGY-API.md")] + \
            [(f"engine/{m}.py", f"engine/{m}.py") for m in ("inputs", "context", "series", "fxindex", "sessions", "dailybars")]:
        os.makedirs(os.path.dirname(os.path.join(a.out, dst)), exist_ok=True)
        open(os.path.join(a.out, dst), "w").write(mask_ids(open(os.path.join(REPO, src)).read(), code=dst.endswith(".py")))
    rc = manifest(a.out)
    return max(rc, cmd_grep(argparse.Namespace(path=a.out)))


def cmd_dossier_inputs(a):
    """lanes/ROTATION.md, from W03: the dossier writer reads cleaned copies. Card ids stay (it must differ from the family cards);
    every sentence that joins our cards to a zone word or a measured result is removed or its parenthesis cut."""
    global RESULTS_ONLY
    RESULTS_ONLY = True
    os.makedirs(a.out, exist_ok=True)
    log = []
    md = ["concepts/TAXONOMY.md", "lanes/ROTATION.md", "lanes/FAMILIES.md", "engine/STRATEGY-API.md", "data-checks/cost-in-R.md",
          "ideas/TEMPLATE.md"] + [os.path.relpath(p, REPO) for p in REPORTS]
    for rel in md:
        dst = os.path.join(a.out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "w").write(strip_markdown(open(os.path.join(REPO, rel)).read(), rel, log) + "\n")
    open(os.path.join(a.out, "DESIGN-EXCERPTS.md"), "w").write(
        "# DESIGN.md excerpts for the dossier writer: §3, §6.1, A1, A13, A14, A16, A17, A20 (A20.1 is its item 1); sentences on the "
        "project's own results removed by script.\n\n" + strip_markdown(design_sections(["§3", "§6.1", "A1", "A13", "A14", "A16", "A17", "A20"]),
                                                             "DESIGN", log) + "\n")
    st = open(os.path.join(REPO, "STATUS.md")).read().split("\n")
    a0 = next(i for i, l in enumerate(st) if l.startswith("## Inputs a card may read"))
    b0 = next((i for i, l in enumerate(st) if i > a0 and l.startswith("## ")), len(st))
    open(os.path.join(a.out, "INPUTS.md"), "w").write("# Inputs a card may read (closed set; from STATUS.md, cleaned)\n\n"
                                                    + strip_markdown("\n".join(st[a0 + 1:b0]), "STATUS inputs", log) + "\n")
    cuts = ["# Family cards, cut to title, \"Why should this exist\", \"Rules\" and \"Parameters\" (gatekeeper's script; status, "
            "prop fit, amber budget and results removed)\n"]
    for cid in [c.strip() for c in (a.family or "").split(",") if c.strip()]:
        title, body = cut_card(cid, log, keep=("## Why should this exist", "## Rules", "## Parameters"))
        cuts.append(f"\n# IDEA-{cid}: {title}\n\n{body}\n")
    open(os.path.join(a.out, "FAMILY-CUTS.md"), "w").write("\n".join(cuts))
    # beside the folder, never inside it: the log holds the removed result sentences (gap found by the W03 / W04 writers, 2026-11-23)
    with open(a.out.rstrip("/") + "-REMOVAL-LOG.json", "w") as f:
        json.dump(log, f, indent=1, ensure_ascii=False)
    left = []
    for root, _, files in os.walk(a.out):
        for f in files:
            if f.endswith(".md"):
                for n, l in enumerate(open(os.path.join(root, f)), 1):
                    for s in split_sentences(l):
                        if any(r.startswith("result:") for r in result_reasons(s)):
                            left.append(f"{os.path.relpath(os.path.join(root, f), a.out)}:{n}: {s[:150]}")
    print(f"{sum('removed' in e for e in log)} sentences removed or cut; {len(left)} result sentences left (must be 0); out: {a.out}")
    for x in left:
        print("LEFT", x)
    return 1 if left else 0


# ------------------------------------------------------------------ evidence lane (DESIGN A23 items 9-12)
NOTE_ROWS = ("source", "read", "concept row", "locked period seen", "rating", "scale sentence met")
NOTE_SECTIONS = ("## The effect and its mechanism", "## Markets, sample and dates", "## Published effect size and costs",
                 "## Replication and post-publication evidence", "## The evidence against",
                 "## What CFD price data can and cannot express")
INBOX = os.path.join(REPO, "papers-inbox")
EVIDENCE = os.path.join(REPO, "concepts", "evidence")


def scale_text():
    t = open(os.path.join(REPO, "concepts", "TAXONOMY.md")).read().split("\n")
    a = next(i for i, l in enumerate(t) if l.startswith("**Rating scale:**"))
    b = next(i for i in range(a + 1, len(t)) if not t[i].startswith("- "))
    return "# Rating scale (definitions fixed 2026-11-20)\n\n" + "\n".join(t[a + 1:b]) + "\n"


# Project-state sentences the generic strip leaves in the reports (sceptic's folder check, 2026-11-25,
# gatekeeper/sceptic/2026-11-25-evidence-folder.md): they tell the lane what the project carded, built, closed or what its bars are.
EVIDENCE_DROP_SENTENCE = (r"A17\.5 closes fades", r"luck bar", r"walk-forward bar", r"the 1\.15 b", r"clear 1\.15",
                          r"needs conditioning that roughly doubles it")
EVIDENCE_DROP_LINE = (r"^- Concept \d there \(",)
EVIDENCE_REWRITE = ((r" and no card title matches it", ""), (r"filter on existing long-side index logic", "filter on long-side index logic"),
                    (r"filter on \*\*existing long-side index logic\*\*", "filter on **long-side index logic**"),
                    (r"with the TPO tools already used", "with TPO tools"), (r"If the family is revisited", "If tested"),
                    (r"Fibonacci and candlesticks tested and rejected", "Fibonacci and candlesticks tested and rejected in the literature"))
# A23 item 7 [S 2]: rows whose rating may lean on a source showing data after 2024 are marked for the lane to settle first
EVIDENCE_MARK_ROWS = ((r"^\| Month-end / pension rebalancing \|", " **[check first: rests partly on a 2025 working paper whose sample end is unconfirmed; "
                       "a rating that needs post-2024 data is written as the lower rating]**"),)


def evidence_patch(text, name, log):
    out = []
    for l in text.split("\n"):
        if any(re.search(p, l) for p in EVIDENCE_DROP_LINE):
            log.append({"where": name, "removed_line": l[:200]}); continue
        if any(re.search(p, l) for p in EVIDENCE_DROP_SENTENCE):
            keep = [s for s in split_sentences(l) if not any(re.search(p, s) for p in EVIDENCE_DROP_SENTENCE)]
            log.append({"where": name, "removed_sentences_from": l[:200]})
            l = " ".join(keep)
            if re.fullmatch(r"\s*(\d+\.|[-*])\s*", l):
                continue                      # nothing left but the list marker
        for a_, b_ in EVIDENCE_REWRITE:
            if re.search(a_, l):
                log.append({"where": name, "rewrote": a_}); l = re.sub(a_, b_, l)
        out.append(l)
    return "\n".join(out)


def cmd_evidence_inputs(a):
    """A23 item 10: the evidence lane's isolated folder, writer-grade strip. No dossier, no list of tested concepts or markets, no
    card, no DESIGN text. Refuses a folder inside the project or a non-empty one. Ends with the leak grep (hard hits must be 0)."""
    if not outside(a.out):
        sys.exit(f"refused: {a.out} is inside {PROJECTS}; the evidence lane works outside it (A23 item 10)")
    if os.path.exists(a.out) and os.listdir(a.out):
        used = os.listdir(os.path.join(a.out, "notes")) if os.path.isdir(os.path.join(a.out, "notes")) else ["?"]
        log_ = os.path.join(a.out, "RUN-LOG.md")
        if not a.refresh or used or not os.path.exists(log_) or open(log_).read().strip() != "# RUN-LOG":
            sys.exit(f"refused: {a.out} is not empty (--refresh rewrites it only before the first session: no note, an empty run log)")
    os.makedirs(a.out, exist_ok=True)
    rep = os.path.join(a.out, "reports")
    cmd_reports(argparse.Namespace(out=rep))
    plog = []
    for f in sorted(os.listdir(rep)):
        if f.endswith(".md") and f != "RATINGS.md":
            x = open(os.path.join(rep, f)).read().split("\n", 1)
            body = evidence_patch(x[1], f, plog)
            open(os.path.join(rep, f), "w").write(f"<!-- {f}: literature report, cleaned copy made by script. -->\n" + body)
    os.replace(os.path.join(rep, "RATINGS.md"), os.path.join(a.out, "RATINGS.md"))
    os.replace(os.path.join(rep, "REMOVAL-LOG.json"), os.path.join(PREP, f"removal-log-evidence-{dt.date.today()}.json"))
    with open(os.path.join(PREP, f"evidence-patch-log-{dt.date.today()}.json"), "w") as f:
        json.dump(plog, f, indent=1, ensure_ascii=False)
    r = [l for l in evidence_patch(open(os.path.join(a.out, "RATINGS.md")).read(), "RATINGS.md", plog).split("\n") if l.startswith("|")]
    for pat, mark in EVIDENCE_MARK_ROWS:
        r = [(l.rstrip().rstrip("|").rstrip() + mark + " |") if re.search(pat, l) else l for l in r]
    r = ["# Ratings table\n\nThe concept table in its fixed order (2026-11-20, literature only). The reading order follows it."] + r
    open(os.path.join(a.out, "RATINGS.md"), "w").write("\n".join(r) + "\n")
    open(os.path.join(a.out, "SCALE.md"), "w").write(scale_text())
    open(os.path.join(a.out, "BRIEF.md"), "w").write(mask_ids(open(os.path.join(REPO, "lanes", "EVIDENCE.md")).read()))
    open(os.path.join(a.out, "cost-in-R.md"), "w").write(mask_ids(open(os.path.join(REPO, "data-checks", "cost-in-R.md")).read()))
    shutil.copy(os.path.join(EVIDENCE, "NOTE-TEMPLATE.md"), os.path.join(a.out, "NOTE-TEMPLATE.md"))
    os.makedirs(os.path.join(a.out, "notes"), exist_ok=True); os.makedirs(os.path.join(a.out, "papers"), exist_ok=True)
    n = 0
    wanted = open(os.path.join(REPO, "concepts", "PAPERS-WANTED.md")).read()
    with open(os.path.join(PREP, "evidence-pdfs.md"), "a") as pf:
        for f in sorted(os.listdir(INBOX)) if os.path.isdir(INBOX) else []:
            if f.lower().endswith(".pdf"):
                shutil.copy(os.path.join(INBOX, f), os.path.join(a.out, "papers", f)); n += 1
                h = hashlib.sha256(open(os.path.join(INBOX, f), "rb").read()).hexdigest()
                # A23 item 12: a PDF outside PAPERS-WANTED.md is logged as user-chosen
                pf.write(f"- {dt.date.today()} | {f} | {h} | {'on the wanted list' if f in wanted else 'user-chosen'}\n")
    for f in ("BLOCKED.md", "RUN-LOG.md"):
        open(os.path.join(a.out, f), "w").write(f"# {f[:-3]}\n")
    manifest(a.out)
    print(f"{n} PDFs copied from papers-inbox/")
    return cmd_grep(argparse.Namespace(path=a.out))


def cmd_evidence_papers(a):
    """A23 item 14: copies PDFs from papers-inbox/ that a lane folder does not hold yet into its papers/ (never overwrites), and logs
    each as on the wanted list or user-chosen (A23 item 12). Used once sessions have run in the folder (--refresh is closed then)."""
    if not outside(a.to):
        sys.exit(f"refused: {a.to} is inside {PROJECTS}")
    dst = os.path.join(a.to, "papers")
    if not os.path.isdir(dst):
        sys.exit(f"refused: {dst} does not exist (not an evidence folder)")
    wanted = open(os.path.join(REPO, "concepts", "PAPERS-WANTED.md")).read()
    n = 0
    with open(os.path.join(PREP, "evidence-pdfs.md"), "a") as pf:
        for f in sorted(os.listdir(INBOX)) if os.path.isdir(INBOX) else []:
            src = os.path.join(INBOX, f)
            if not f.lower().endswith(".pdf") or os.path.exists(os.path.join(dst, f)) or open(src, "rb").read(5) != b"%PDF-":
                continue
            shutil.copy(src, os.path.join(dst, f)); n += 1
            h = hashlib.sha256(open(src, "rb").read()).hexdigest()
            pf.write(f"- {dt.date.today()} | {f} | {h} | {'on the wanted list' if f in wanted else 'user-chosen'} | to {os.path.basename(a.to.rstrip('/'))}\n")
    print(f"{n} new PDFs copied to {dst}")
    return 0


def note_problems(path, papers_dir):
    t = open(path).read()
    bad = []
    rows = {m.group(1).strip().lower(): m.group(2).strip() for m in re.finditer(r"^\|([^|\n]+)\|([^\n]*)\|\s*$", t, re.M)}
    for k in NOTE_ROWS:
        v = rows.get(k, "")
        if not v or v.startswith(("authors ·", "pages or sections", "the row of", "strong / moderate", "the sentence of", "no · or yes")):
            bad.append(f"{k}: empty or still the template text")
    # the row's rating is its first word; a qualifier after it is allowed and is the blind checker's to judge (gatekeeper 2026-11-25)
    if not re.match(r"\**(strong|moderate|weak|none)\b", rows.get("rating", "").strip().lower()):
        bad.append("rating: does not start with strong / moderate / weak / none")
    if "http" not in rows.get("source", "") and ".pdf" not in rows.get("read", "").lower():
        bad.append("source: no link and no PDF named")
    if not re.search(r"\d", rows.get("read", "")) and "full" not in rows.get("read", "").lower():
        bad.append("read: no pages or sections listed")
    for s in NOTE_SECTIONS:
        m = re.search("^" + re.escape(s) + r"[^\n]*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
        if not m or len(m.group(1).strip()) < 20:
            bad.append(f"{s[3:]}: missing or empty")
    pdfs = re.findall(r"[\w.\-]+\.pdf", rows.get("read", ""), re.I)
    for f in pdfs:
        if not os.path.exists(os.path.join(papers_dir, f)):
            bad.append(f"read: PDF {f} not in papers/")
    return bad, pdfs


def cmd_evidence_check(a):
    """A23 item 11, the gatekeeper's part: script-level checks only (every field present, source and pages listed, the PDF's hash).
    Whether a rating fits the scale is the blind checker's question, never the gatekeeper's."""
    notes = sorted(glob.glob(os.path.join(a.folder, "notes", "*.md")))
    out, fails = [], 0
    for p in notes:
        bad, pdfs = note_problems(p, os.path.join(a.folder, "papers"))
        hs = [f"{f} {hashlib.sha256(open(os.path.join(a.folder, 'papers', f), 'rb').read()).hexdigest()}" for f in pdfs
              if os.path.exists(os.path.join(a.folder, "papers", f))]
        fails += bool(bad)
        out.append((os.path.basename(p), bad, hs))
        print(("FAIL " if bad else "ok   ") + os.path.basename(p) + ("" if not bad else ": " + "; ".join(bad)))
    print(f"{len(notes)} notes, {fails} fail the script checks")
    return (1 if fails else 0), out


def cmd_checker_inputs(a):
    """A23 item 11: the blind checker's folder: the notes, the scale and its brief, nothing else. Every note, never a chosen few."""
    if not outside(a.out):
        sys.exit(f"refused: {a.out} is inside {PROJECTS}")
    if os.path.exists(a.out) and os.listdir(a.out):
        sys.exit(f"refused: {a.out} is not empty (a fresh checker per batch)")
    _, res = cmd_evidence_check(argparse.Namespace(folder=a.notes_from))
    failing = {name for name, bad, _ in res if bad}     # left out by the script check alone; they go back to the evidence lane first
    if failing:
        print("left out (fail the script checks): " + ", ".join(sorted(failing)))
    os.makedirs(os.path.join(a.out, "notes"))
    for p in sorted(glob.glob(os.path.join(a.notes_from, "notes", "*.md"))):
        if os.path.basename(p) in failing:
            continue
        if not os.path.exists(os.path.join(EVIDENCE, os.path.basename(p))):       # every note not yet imported, never a chosen few
            shutil.copy(p, os.path.join(a.out, "notes"))
    open(os.path.join(a.out, "SCALE.md"), "w").write(scale_text())
    shutil.copy(os.path.join(REPO, "lanes", "EVIDENCE-CHECKER.md"), os.path.join(a.out, "BRIEF.md"))
    return manifest(a.out)


def cmd_evidence_import(a):
    """Copies into concepts/evidence/ the notes that pass the script checks AND have a PASS line in the checker's VERDICTS.md;
    appends every bounce (note, field, sentence) to BOUNCES.md and each imported note's and PDF's hash to HASHES.md."""
    rc, res = cmd_evidence_check(argparse.Namespace(folder=a.folder))
    verdicts = {}
    for l in open(a.verdicts):
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) >= 2 and c[1] in ("PASS", "BOUNCE"):
            verdicts[c[0]] = c
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    held = set(x.strip() for x in (a.hold or "").split(",") if x.strip())
    imp = 0
    with open(os.path.join(EVIDENCE, "BOUNCES.md"), "a") as bf, open(os.path.join(EVIDENCE, "HASHES.md"), "a") as hf:
        for name, bad, hs in res:
            v = verdicts.get(name)
            if name in held:
                bf.write(f"- {stamp} | {name} | gatekeeper hold | {a.hold_reason}\n")
            elif os.path.exists(os.path.join(EVIDENCE, name)):
                continue                      # imported in an earlier batch
            elif bad:
                bf.write(f"- {stamp} | {name} | script | {'; '.join(bad)}\n")
            elif v is None:
                continue                      # not in this checker batch (written later): waits for its own batch
            elif v[1] == "BOUNCE":
                bf.write(f"- {stamp} | {name} | checker | {' | '.join(v[2:])}\n")
            else:
                src = os.path.join(a.folder, "notes", name)
                shutil.copy(src, os.path.join(EVIDENCE, name))
                hf.write(f"- {stamp} | {name} {hashlib.sha256(open(src, 'rb').read()).hexdigest()} | " + " ; ".join(hs) + "\n")
                imp += 1
    print(f"{imp} notes imported, {len(res) - imp} not (see concepts/evidence/BOUNCES.md)")
    return 0



# ------------------------------------------------------------------ intraday evidence scout (DESIGN A26)
SCOUT_REFERENCE = ("4-baltussen-2021.md", "22-boyarchenko-2022.md", "23-Krohn-2024.md", "29-Breedon-2013.md", "30-zarattini-2024.md")
SCOUT_MARKETS = (("US500", "index", "S&P 500"), ("USTEC", "index", "Nasdaq-100"), ("US30", "index", "Dow Jones Industrial Average"),
                 ("DE40", "index", "DAX"), ("STOXX50", "index", "Euro Stoxx 50"), ("UK100", "index", "FTSE 100"),
                 ("JP225", "index", "Nikkei 225"), ("XAUUSD", "metal", "gold, spot"), ("XAGUSD", "metal", "silver, spot"),
                 ("XTIUSD", "oil", "WTI crude"), ("XBRUSD", "oil", "Brent crude"))
SCOUT_BLOCK = ("Rule as printed", "Entry and exit clock times, time zone, exchange", "Prices the return is measured between",
               "Reproducible from closed 5-minute-or-slower price bars and tick count alone", "Instrument the paper tested and its trading hours",
               "Gross return per trade as printed (unit, table, page)", "The same figure for a sub-sample starting 2005 or later",
               "Trades a year per market", "The paper's own cost assumption and net result", "Sample dates, latest year, out-of-sample result",
               "Differences between the paper's instrument and a dealer-quoted CFD", "Gaps in the data", "Hold under 2 minutes",
               "Entry or exit within 5 minutes of a scheduled release", "Locked period seen")
SCOUT_FORBIDDEN = ("cost-in-R.md", "cost-in-bp.md", "cost-table.md", "RATINGS.md", "RATINGS-EVIDENCE.md", "MATCH-AND-MAP.md", "reports")


def scout_brief(classes=None, papers=None):
    """The session's BRIEF.md: lanes/EVIDENCE-SCOUT.md below its first rule line. A continuation (A26 section 7) gets its own Limits
    line with the explicit 300,000-token stop and no reference-paper paragraph."""
    b = open(os.path.join(REPO, "lanes", "EVIDENCE-SCOUT.md")).read().split("\n---\n", 1)[1].lstrip("\n")
    if classes is None:
        return b
    if not classes or not papers or papers < len(classes) or papers > 12 or any(c not in range(1, 9) for c in classes):
        sys.exit("refused: a continuation names the classes not reached (1-8) and reads one paper for each, inside the 12 (A26 section 7)")
    lim = re.search(r"^\*\*Limits:\*\*[^\n]*(\n(?!\n)[^\n]*)*", b, re.M)
    ref = re.search(r"^\*\*First, six reference papers\.\*\*.*?\n\n", b, re.S | re.M)
    if not lim or not ref:
        sys.exit("refused: lanes/EVIDENCE-SCOUT.md has no Limits line or no reference paragraph to replace")
    b = b.replace(ref.group(0), "**This is a continuation.** The reference papers are done; do not read them.\n\n")
    return b.replace(lim.group(0), "**Limits:** work only these classes: " + ", ".join(str(c) for c in classes) + f"; one paper for each, "
                     f"{len(classes)} papers at most; no second papers and no other class. Stop at 300,000 tokens and write the run log.")


def scout_symbols():
    sys.path.insert(0, REPO)
    from engine import sessions
    cost = json.load(open(os.path.join(REPO, "data-checks", "cost-in-R.json")))["symbols"]
    start = lambda s: min(v["first_utc"] for v in cost[s]["timeframes"].values())[:7]
    L = ["# Instruments of interest (dealer-quoted CFDs; 5-minute to daily price bars and tick count)", "",
         "| CFD | class | market it follows | price history from | home cash session (local time) |", "|---|---|---|---|---|"]
    for s, c, m in SCOUT_MARKETS:
        r = sessions.CASH.get(s)
        L.append(f"| {s} | {c} | {m} | {start(s)} | " + (f"{r[-1][2]}–{r[-1][3]} {r[-1][1]}" if r else "none (quoted nearly round the clock)") + " |")
    fx = sorted(s for s in cost if cost[s].get("class") == "fx")
    L += ["", "**Currency pairs (spot; quoted from Sunday evening to Friday evening New York time; history from " + min(start(s) for s in fx) + "):** " + ", ".join(fx) + ".",
          "", "Index, metal and oil CFDs are quoted nearly round the clock on weekdays, with a daily break around 17:00 New York."]
    return "\n".join(L) + "\n"


def scout_reference_copy(text):
    """A reference note as the scout gets it: without the lane's own section on what CFD data can express (it may quote the cost
    table) and without any other sentence that names the cost table. The scout sees no cost figure of ours (A26 section 1)."""
    text = re.sub(r"^## What CFD price data can and cannot express[^\n]*\n.*?(?=^## |\Z)",
                  "## What CFD price data can and cannot express\n(left out of this copy)\n\n", text, flags=re.S | re.M)
    out = []
    for l in text.split("\n"):
        if re.search(r"cost-in-R|cost table", l, re.I):
            l = " ".join(s for s in split_sentences(l) if not re.search(r"cost-in-R|cost table", s, re.I))
        out.append(l)
    return "\n".join(out)


def cmd_scout_inputs(a):
    """A26 section 2 item 4: the scout's isolated folder. The brief, the scale, the note template with the scout block, a symbol
    list with trading hours and the five named reference notes. No ratings table, no reports, no cost table, no card list."""
    if not outside(a.out):
        sys.exit(f"refused: {a.out} is inside {PROJECTS}; the scout works outside it (A23 item 10, A26)")
    if os.path.exists(a.out) and os.listdir(a.out):
        sys.exit(f"refused: {a.out} is not empty")
    cl = [int(x) for x in a.classes.split(",")] if a.classes else None
    brief = scout_brief(cl, a.papers)
    for d in ("notes", "papers") + (() if cl else ("reference-notes",)):
        os.makedirs(os.path.join(a.out, d))
    open(os.path.join(a.out, "BRIEF.md"), "w").write(mask_ids(brief))
    open(os.path.join(a.out, "SCALE.md"), "w").write(scale_text())
    tpl = open(os.path.join(EVIDENCE, "NOTE-TEMPLATE.md")).read().replace(
        'the row of `RATINGS.md` (or "none: proposes a new row: <name>")', 'the reference row\'s number, or "none (scout class n)"')
    tpl += "\n## Scout block (one per tradable rule the paper prints; repeat the block)\n" + "".join(f"- **{x}:**\n" for x in SCOUT_BLOCK)
    open(os.path.join(a.out, "NOTE-TEMPLATE.md"), "w").write(tpl)
    open(os.path.join(a.out, "SYMBOLS.md"), "w").write(scout_symbols())
    if not cl:
        for f in SCOUT_REFERENCE:
            open(os.path.join(a.out, "reference-notes", f), "w").write(scout_reference_copy(open(os.path.join(EVIDENCE, f)).read()))
    for f in ("BLOCKED.md", "RUN-LOG.md"):
        open(os.path.join(a.out, f), "w").write(f"# {f[:-3]}\n")
    bad = [os.path.relpath(os.path.join(r, x), a.out) for r, ds, fs in os.walk(a.out) for x in ds + fs if x in SCOUT_FORBIDDEN]
    if bad:
        sys.exit("refused: forbidden in a scout folder: " + ", ".join(bad))
    manifest(a.out)
    return cmd_grep(argparse.Namespace(path=a.out))


CARD_WORKER_TOPIC = {1: "currencies, and rules that use one market to trade another",
                     2: "indices, gold, silver, oil"}
CARD_WORKER_FORBIDDEN = {"DESIGN.md", "LOG.md", "STATUS.md", "DIGEST.md", "OPERATIONS.md", "CLAUDE.md", "RATINGS.md",
                         "RATINGS-EVIDENCE.md", "TAXONOMY.md", "BRIEF-2026-11-30.md", "slots.json", "EXCLUDED-PAIRS-REASONS.json",
                         "MINING-OVERLAP.json", "EXCLUSION-SUPPLEMENT.json", "NOTES-AFTER-EXCLUSIONS.md", "literature-intake.md",
                         "BOUNCES.md", "SCALE.md", "reports", "ledger", "ledger-mining", "cards", "dossiers"}


def card_worker_conventions():
    """DESIGN A27 section 2 items 1 to 3a (P and A, the primary version, the convention table, the added-assumption labels) and
    the instrument map the convention table points to (MATCH-AND-MAP.md section 2). Rule text only."""
    d = open(os.path.join(REPO, "DESIGN.md"), encoding="utf-8").read()
    a27 = d[d.index("### A27 "):]
    s2 = a27[a27.index("#### 2. From paper to two frozen rules"):a27.index("4. **Fixed rules only.**")]
    s2 = s2.replace("`gatekeeper/intraday-scout/MATCH-AND-MAP.md` section 2", "the instrument map below")
    mm = open(os.path.join(REPO, "gatekeeper", "intraday-scout", "MATCH-AND-MAP.md"), encoding="utf-8").read()
    imap = mm[mm.index("## 2. Instrument map"):mm.index("## 3. Slot definition")]
    imap = imap.replace("## 2. Instrument map", "## Instrument map", 1)
    head = ("# Conventions for both versions (DESIGN A27 section 2, items 1 to 3a; copied by script)\n\n"
            "Where the paper is silent, both P and A follow these. Tags such as [S 8] or [EO 6] point to reviews you do not have; "
            "ignore them.\n\n")
    return head + s2.replace("#### 2. From paper to two frozen rules", "## From paper to two frozen rules", 1).rstrip() + "\n\n" + imap


def cmd_card_worker_inputs(a):
    """DESIGN A27 1.1 item 1: a card worker's isolated folder. The brief, the worker's notes (the imported, checked notes of its
    slice), PDFs we hold for them, the cost table, the card template, the strategy interface, the conventions, the excluded
    list and its intake slice. No ledger, batch report, card, verdict, ratings table, DESIGN text, log, status, digest, taxonomy
    or memory. Refuses a folder inside the project or a non-empty one. Ends with the leak grep (hard hits must be 0)."""
    import literature_intake as LI      # imported here: literature_intake imports this module
    w = int(a.worker)
    if w not in (1, 2):
        sys.exit("refused: --worker is 1 or 2")
    if not outside(a.out):
        sys.exit(f"refused: {a.out} is inside {PROJECTS}; card workers work outside it (A27 1.1 item 1)")
    if os.path.exists(a.out) and os.listdir(a.out):
        sys.exit(f"refused: {a.out} is not empty")
    LI.main(["--check"])                 # the intake list and both slices are current
    import pilot_exclusions as PX
    PX.main(["--check"])                 # the excluded list is current
    rows = [r for r in LI.build() if r["worker"] == w]
    notes = sorted({n for r in rows if r["status"] == "note (checked)" for n in r["notes"]},
                   key=lambda f: (int(f.split("-")[0]), f))
    for d in ("evidence", "papers", "out"):
        os.makedirs(os.path.join(a.out, d))
    brief = (f"> **You are card worker {w}.** Your topic: {CARD_WORKER_TOPIC[w]}. Your papers are in `INTAKE.md`; the other "
             f"worker has its own folder and list, and you never see them.\n\n")
    brief += open(os.path.join(REPO, "lanes", "CARD-WORKER.md"), encoding="utf-8").read()
    open(os.path.join(a.out, "BRIEF.md"), "w").write(mask_ids(brief))
    for n in notes:
        shutil.copy(os.path.join(EVIDENCE, n), os.path.join(a.out, "evidence", n))
    named = "\n".join(open(os.path.join(EVIDENCE, n), encoding="utf-8").read() for n in notes)
    pdfs = [f for f in (sorted(os.listdir(INBOX)) if os.path.isdir(INBOX) else []) if f.lower().endswith(".pdf") and f in named]
    for f in pdfs:
        shutil.copy(os.path.join(INBOX, f), os.path.join(a.out, "papers", f))
    open(os.path.join(a.out, "cost-in-R.md"), "w").write(mask_ids(open(os.path.join(REPO, "data-checks", "cost-in-R.md")).read()))
    open(os.path.join(a.out, "TEMPLATE.md"), "w").write(mask_ids(open(os.path.join(REPO, "ideas", "TEMPLATE.md")).read()))
    open(os.path.join(a.out, "STRATEGY-API.md"), "w").write(mask_ids(open(os.path.join(REPO, "engine", "STRATEGY-API.md")).read()))
    open(os.path.join(a.out, "CONVENTIONS.md"), "w").write(mask_ids(card_worker_conventions()))
    shutil.copy(os.path.join(REPO, "gatekeeper", "literature-pilot", "EXCLUDED-PAIRS.md"), os.path.join(a.out, "EXCLUDED-PAIRS.md"))
    shutil.copy(LI.SLICES[w], os.path.join(a.out, "INTAKE.md"))
    open(os.path.join(a.out, "RUN-LOG.md"), "w").write("# RUN-LOG\n")
    bad = [os.path.relpath(os.path.join(r, x), a.out) for r, ds, fs in os.walk(a.out) for x in ds + fs if x in CARD_WORKER_FORBIDDEN]
    if bad:
        sys.exit("refused: forbidden in a card-worker folder: " + ", ".join(bad))
    manifest(a.out)
    print(f"worker {w}: {len(notes)} notes, {len(pdfs)} PDFs, {len(rows)} intake rows")
    return cmd_grep(argparse.Namespace(path=a.out))


def cmd_route_a_inputs(a):
    """DESIGN A28 section 7: a Route A worker's isolated folder. The brief, its ordered target pairs, the merged repeat list, the
    excluded list, background notes on its target rows (not the notes of papers our cards cite), the cost table, the card
    template, the strategy interface, the conventions, empty logs and `out/`. No triage list. Refuses a folder inside the project
    or a non-empty one. Ends with the leak grep (hard hits must be 0)."""
    import literature_intake as LI      # imported here: they import this module
    import pilot_exclusions as PX
    import route_a_targets as RT
    w = int(a.worker)
    if w not in (1, 2):
        sys.exit("refused: --worker is 1 or 2")
    if not outside(a.out):
        sys.exit(f"refused: {a.out} is inside {PROJECTS}; Route A workers work outside it (A28 section 7)")
    if os.path.exists(a.out) and os.listdir(a.out):
        sys.exit(f"refused: {a.out} is not empty")
    LI.main(["--check"]); PX.main(["--check"]); RT.main(["--check"])      # every list current
    targets = [x for x in RT.build()[0] if x["worker"] == w]
    rows = {x["row"] for x in targets}
    cited = {n for r in LI.build() if r.get("cards") for n in r["notes"]}
    notes = sorted((os.path.basename(p) for p in glob.glob(os.path.join(EVIDENCE, "[0-9]*.md"))
                    if int(os.path.basename(p).split("-")[0]) in rows and os.path.basename(p) not in cited),
                   key=lambda f: (int(f.split("-")[0]), f))
    for d in ("evidence", "papers", "out"):
        os.makedirs(os.path.join(a.out, d))
    brief = (f"> **You are card worker {w}.** Your topic: {CARD_WORKER_TOPIC[w]}. Your target pairs are in `TARGETS.md`; the other "
             f"worker has its own folder and list, and you never see them.\n\n")
    brief += open(os.path.join(REPO, "lanes", "CARD-WORKER.md"), encoding="utf-8").read()
    open(os.path.join(a.out, "BRIEF.md"), "w").write(mask_ids(brief))
    tl = ["# Your target pairs, in the order you search them (DESIGN A28 section 3)", "",
          "Three successful empty searches in a row on a pair close it; then move to the next. The list carries no evidence rating.",
          "", "| # | concept row | concept | market group |", "|---|---|---|---|"]
    tl += [f"| {i} | {x['row']} | {x['concept']} | {x['group']} |" for i, x in enumerate(targets, 1)]
    open(os.path.join(a.out, "TARGETS.md"), "w").write("\n".join(tl) + "\n")
    shutil.copy(LI.REPEATS_MD, os.path.join(a.out, "REPEATS.md"))
    shutil.copy(os.path.join(REPO, "gatekeeper", "literature-pilot", "EXCLUDED-PAIRS.md"), os.path.join(a.out, "EXCLUDED-PAIRS.md"))
    for n in notes:
        shutil.copy(os.path.join(EVIDENCE, n), os.path.join(a.out, "evidence", n))
    open(os.path.join(a.out, "cost-in-R.md"), "w").write(mask_ids(open(os.path.join(REPO, "data-checks", "cost-in-R.md")).read()))
    open(os.path.join(a.out, "TEMPLATE.md"), "w").write(mask_ids(open(os.path.join(REPO, "ideas", "TEMPLATE.md")).read()))
    open(os.path.join(a.out, "STRATEGY-API.md"), "w").write(mask_ids(open(os.path.join(REPO, "engine", "STRATEGY-API.md")).read()))
    conv = card_worker_conventions().replace("(DESIGN A27 section 2, items 1 to 3a; copied by script)",
                                             "(DESIGN A27 section 2, items 1 to 3a, re-enacted by A28; copied by script)")
    conv = conv.replace("cannot be run; the paper is stopped (inputs we do not have) |",
                        "cannot be run; the paper is stopped (inputs we do not have). **A28 exception:** a ranking of the 8 "
                        "currencies may run as one multi-pair currency-index card |")
    assert "A28 exception" in conv
    open(os.path.join(a.out, "CONVENTIONS.md"), "w").write(mask_ids(conv))
    open(os.path.join(a.out, "INTAKE.md"), "w").write(
        "# INTAKE: your triage rows (DESIGN A28)\n\n| key | paper | concept row | market | horizon | sample dates | status | stop reason | card |\n"
        "|---|---|---|---|---|---|---|---|---|\n")
    open(os.path.join(a.out, "SEARCH-LOG.md"), "w").write(
        "# SEARCH-LOG\n\n| time (Amsterdam) | pair # | source | query | ran? | results in order, and what you did with each |\n"
        "|---|---|---|---|---|---|\n")
    open(os.path.join(a.out, "RUN-LOG.md"), "w").write("# RUN-LOG\n")
    bad = [os.path.relpath(os.path.join(r, x), a.out) for r, ds, fs in os.walk(a.out) for x in ds + fs
           if x in CARD_WORKER_FORBIDDEN | {"ROUTE-A-TARGETS.json", "ROUTE-A-TARGETS.md", "PRIOR-PAPER-EXCLUSIONS.md"}]
    if bad:
        sys.exit("refused: forbidden in a Route A folder: " + ", ".join(bad))
    manifest(a.out)
    print(f"worker {w}: {len(targets)} target pairs, {len(notes)} background notes")
    return cmd_grep(argparse.Namespace(path=a.out))


def manifest(folder):
    lines = ["# MANIFEST (sha256 of every file at preparation; made by gatekeeper/basket_prep.py)", ""]
    for root, _, files in sorted(os.walk(folder)):
        for f in sorted(files):
            if f == "MANIFEST.md":
                continue
            p = os.path.join(root, f)
            lines.append(f"- `{os.path.relpath(p, folder)}` {hashlib.sha256(open(p, 'rb').read()).hexdigest()}")
    open(os.path.join(folder, "MANIFEST.md"), "w").write("\n".join(lines) + "\n")
    return 0


def cmd_grep(a):
    """The leak grep (A22 item 5.4). Hard hits: a process-1 card id (IDEA-nnnn, or a bare number that reads as one in prose), and
    "carded" in the reports or the ratings table. Soft hits, listed for judgement: red / green / amber, IDEA- placeholders and
    "carded" in rule text (DESIGN, the brief and the engine docs use these words for rules)."""
    hard, soft = [], []
    for root, _, files in os.walk(a.path):
        for f in files:
            if f in ("MANIFEST.md",) or f.endswith(".json"):
                continue
            p = os.path.join(root, f)
            text = open(p, errors="replace").read()
            pos = 0
            for n, l in enumerate(text.split("\n"), 1):
                rel = f"{os.path.relpath(p, a.path)}:{n}"
                ids = [m.group(1) or m.group(2) for m in re.finditer(r"IDEA-(\d{4})|\bidea_(\d{4})", l) if (m.group(1) or m.group(2)) in P1_IDS]
                bare = [] if f.endswith(".py") else [m.group(1) for m in NUM4.finditer(l) if _bare_id(l, m)]
                if bare and rel.startswith("evidence" + os.sep):
                    # an evidence note is written in an isolated folder that never held a card id (A23 item 10): a bare number
                    # there is a figure from a paper (Russell 1000, a page number). Listed as soft, for the sceptic's eye.
                    soft.append(f"{rel}: [number in a paper note] {l.strip()[:140]}")
                    bare = []
                carded = re.search(r"carded", l, re.I) and (rel.startswith(("reports", "RATINGS")))
                if ids or bare or carded:
                    hard.append(f"{rel}: {l.strip()[:160]}")
                elif ZONE.search(l) or "IDEA-" in l or re.search(r"carded", l, re.I):
                    soft.append(f"{rel}: {l.strip()[:160]}")
    print(f"hard hits {len(hard)} (must be 0), soft hits {len(soft)} (zone words in rule text: judge each)")
    for h in hard:
        print("HARD", h)
    if a.__dict__.get("verbose"):
        for s in soft:
            print("soft", s)
    return 1 if hard else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("reports"); p.add_argument("--out", required=True)
    p = sp.add_parser("classifier"); p.add_argument("--out", required=True)
    p = sp.add_parser("slots"); p.add_argument("--input", required=True, help="the classifier's slots.jsonl")
    slots_default = os.path.join(PREP, "slots.json")
    p = sp.add_parser("writer-inputs"); p.add_argument("--out", required=True); p.add_argument("--mined")
    p.add_argument("--slots", default=slots_default); p.add_argument("--reasons-out")
    p.add_argument("--before-mining-judged", action="store_true")
    p = sp.add_parser("siblings"); p.add_argument("--members", required=True); p.add_argument("--mined")
    p.add_argument("--slots", default=slots_default)
    p = sp.add_parser("workspace"); p.add_argument("--out", required=True); p.add_argument("--writer-inputs", required=True)
    p = sp.add_parser("grep"); p.add_argument("path"); p.add_argument("--verbose", action="store_true")
    p = sp.add_parser("dossier-inputs"); p.add_argument("--out", required=True); p.add_argument("--family", help="card numbers, e.g. 2009,1014,1040")
    p = sp.add_parser("evidence-inputs"); p.add_argument("--out", required=True); p.add_argument("--refresh", action="store_true")
    p = sp.add_parser("evidence-check"); p.add_argument("folder")
    p = sp.add_parser("scout-inputs"); p.add_argument("--out", required=True)
    p.add_argument("--classes", help="continuation only: the classes not reached, e.g. 6,7,8"); p.add_argument("--papers", type=int)
    p = sp.add_parser("card-worker-inputs"); p.add_argument("--out", required=True); p.add_argument("--worker", required=True)
    p = sp.add_parser("route-a-inputs"); p.add_argument("--out", required=True); p.add_argument("--worker", required=True)
    p = sp.add_parser("evidence-papers"); p.add_argument("--to", required=True)
    p = sp.add_parser("checker-inputs"); p.add_argument("--out", required=True); p.add_argument("--notes-from", required=True)
    p = sp.add_parser("evidence-import"); p.add_argument("folder"); p.add_argument("--verdicts", required=True)
    p.add_argument("--hold", help="note files held back by the gatekeeper for a script-level reason (never a rating)")
    p.add_argument("--hold-reason", default="held")
    a = ap.parse_args(argv)
    return {"reports": cmd_reports, "classifier": cmd_classifier, "slots": cmd_slots, "writer-inputs": cmd_writer_inputs,
            "siblings": cmd_siblings, "workspace": cmd_workspace, "grep": cmd_grep, "dossier-inputs": cmd_dossier_inputs, "evidence-inputs": cmd_evidence_inputs,
            "evidence-check": lambda x: cmd_evidence_check(x)[0], "checker-inputs": cmd_checker_inputs,
            "evidence-import": cmd_evidence_import, "evidence-papers": cmd_evidence_papers,
            "scout-inputs": cmd_scout_inputs, "card-worker-inputs": cmd_card_worker_inputs, "route-a-inputs": cmd_route_a_inputs}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
