"""The literature pilot's exclusion list (draft LIT-PILOT-DRAFT-v3 1.1 item 3; user 2026-11-30: "Exclude concept-and-market
combinations with an earlier screened or closed card").

Reads gatekeeper/basket-prep/slots.json (the slot classifier's concept rows and market groups per process-1 card, plus the market
groups of each card's traded symbols) and gatekeeper/literature-pilot/EXCLUSION-SUPPLEMENT.json. Writes, in
gatekeeper/literature-pilot/: EXCLUDED-PAIRS.md (for the workers: no card id, no result), EXCLUDED-PAIRS-REASONS.json (card ids
per pair; stays in the project) and NOTES-AFTER-EXCLUSIONS.md (how many imported notes sit on rows still open).
No ledger, verdict or result is read. Run: ~/.venvs/fastbt/bin/python gatekeeper/pilot_exclusions.py [--check]"""
import collections, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import basket_prep as BP  # noqa: E402

OUT = os.path.join(HERE, "literature-pilot")
GROUPS = [g for g in BP.MARKET_GROUPS if "data-only" not in g]
TOPIC = {"USD majors": 1, "JPY crosses": 1, "other FX crosses": 1, "US indices": 2, "EU indices": 2, "JP225": 2,
         "gold / silver": 2, "oil": 2}
WORDS = {"US indices": r"US500|USTEC|US30|S&P|Nasdaq|Dow\b|US ind|US equit|US stock",
         "EU indices": r"DE40|STOXX50|UK100|F40|DAX|FTSE|Euro ?Stoxx|European ind|EU ind",
         "JP225": r"JP225|Nikkei", "USD majors": r"EURUSD|GBPUSD|USDJPY|AUDUSD|NZDUSD|USDCAD|USDCHF|majors|G10|USD pairs|dollar",
         "JPY crosses": r"[A-Z]{3}JPY|JPY cross|yen cross", "other FX crosses": r"EURGBP|AUDNZD|EURCHF|crosses",
         "gold / silver": r"XAUUSD|XAGUSD|gold|silver|metals", "oil": r"XTIUSD|XBRUSD|WTI|Brent|crude|oil"}
LEFTOVER = {"JP225", "JPY crosses", "other FX crosses"}
LEAK = r"IDEA-\d|\b[0-3]\d{3}\b|green|amber|\bred\b|Sharpe|positive after|carded"
ANY = {"indices": ["US indices", "EU indices", "JP225"], "index CFD": ["US indices", "EU indices", "JP225"],
       "FX": ["USD majors", "JPY crosses", "other FX crosses"], "currenc": ["USD majors", "JPY crosses", "other FX crosses"]}


def rows():
    out = {}
    for line in open(os.path.join(REPO, "concepts", "RATINGS-EVIDENCE.md"), encoding="utf-8"):
        m = re.match(r"\|\s*(\d+)\s*\|\s*([^|]+)\|", line)
        if m:
            out[int(m.group(1))] = m.group(2).strip()
    return out


def pairs():
    """{(row, market group): sorted card ids} for every process-1 card, screened or closed."""
    R = rows()
    by_name = {v: k for k, v in R.items()}
    slots = json.load(open(os.path.join(HERE, "basket-prep", "slots.json"), encoding="utf-8"))
    sup = json.load(open(os.path.join(OUT, "EXCLUSION-SUPPLEMENT.json"), encoding="utf-8"))
    out = collections.defaultdict(set)
    def add(r, g, cid):
        # fail loudly (sceptic 2026-12-01, finding 9): an unknown row, symbol or group, or a data-only group, is an error
        if r not in R or g not in GROUPS:
            raise SystemExit(f"{cid}: row {r} or market group {g!r} is not on the list")
        out[(r, g)].add(cid)

    dropped = {(d["card"], r) for d in sup["dropped_rows_for_cards"] for r in d["rows"]}
    for cid, s in slots.items():
        unknown = [x for x in s["traded_symbols"] if x not in BP.SYMBOL_GROUP]
        if unknown:
            raise SystemExit(f"{cid}: traded symbols without a market group: {unknown}")
        groups = set(s["market_groups"]) | {BP.SYMBOL_GROUP[x] for x in s["traded_symbols"]}
        for c in s["concepts"]:
            if (cid, by_name[c]) in dropped:      # user 2026-12-01, choice 5: a forced mapping replaced by the right rows
                continue
            for g in groups:
                add(by_name[c], g, cid)
    for cid, s in sup["cards_missing_from_slots"].items():
        for r in s["rows"]:
            for g in s["market_groups"]:
                add(r, g, cid)
    for s in sup["extra_rows_for_cards"]:
        for r in s["rows"]:
            for g in s["market_groups"]:
                add(r, g, s["card"])
    for s in sup["other_projects"]:                # user 2026-12-01, choice 3: tested in an earlier project, not a card
        for r in s["rows"]:
            for g in s["market_groups"]:
                add(r, g, s["label"])
    cards = {os.path.basename(p)[:9] for p in glob.glob(os.path.join(REPO, "ideas", "cards", "IDEA-*.md"))}
    seen = set(slots) | set(sup["cards_missing_from_slots"])
    if cards != seen:
        raise SystemExit(f"cards without a slot or a supplement entry: {sorted(cards ^ seen)}")
    return R, {k: sorted(v) for k, v in out.items()}


def mining_pairs():
    """{(row, market group): number of mined rules} for the A15 sweep (ledger-mining/, the variant's entry family and traded
    symbols only; no metric is read). Information only: these pairs are not closed (user 2026-12-01, choice 4)."""
    fam_row = json.load(open(os.path.join(OUT, "EXCLUSION-SUPPLEMENT.json"), encoding="utf-8"))["mining_sweep"]["family_rows"]
    out = collections.Counter()
    files = sorted(glob.glob(os.path.join(REPO, "ledger-mining", "*.jsonl")))
    if not files:
        raise SystemExit("ledger-mining/ is empty: the mining overlap cannot be computed")
    for f in files:
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            row = fam_row[r["variant"]["family"]]
            for sym in r["symbols"]:
                g = BP.SYMBOL_GROUP[sym]
                if g in GROUPS:
                    out[(row, g)] += 1
    return dict(out)


def note_groups(path):
    """Market groups a note says the rule can be expressed on (its 'What CFD price data can and cannot express' section; the
    whole note when that names none). A word match, for a count only."""
    text = open(path, encoding="utf-8").read()
    m = re.search(r"## What CFD price data can and cannot express(.*?)(?:\n## |\Z)", text, re.S)
    for part in ([m.group(1)] if m else []) + [text]:
        got = {g for g, w in WORDS.items() if re.search(w, part)}
        for w, gs in ANY.items():
            if re.search(w, part):
                got |= set(gs)
        if got:
            return got
    return set(GROUPS)


def build():
    R, P = pairs()
    lines = ["# Concept × market-group pairs closed to the literature pilot", "",
             "A paper whose rule falls on a listed pair is stopped at triage (reason: closed to the pilot). Where a rule fits",
             "two concept rows, either listed pair excludes it.", "",
             "**Row names are labels.** A row covers any rule of that kind on the listed market, whatever the name says (the",
             "reversal rows cover FX, metals and oil as well as indices; the fix row covers benchmark auctions and settlement",
             "windows; a drift row covers any session or overnight drift). **If you are unsure whether a rule fits a listed row,",
             "stop the paper** and log why.", "",
             "**A paper that covers several market groups:** card it only on a group where the paper prints its own headline",
             "result and the pair is not listed here. If its headline market is listed, or you cannot tell which market the",
             "headline result is on, stop the paper. Never move a paper to a market it did not test.", "",
             "Market groups and their symbols:", ""]
    lines += [f"- **{g}:** {', '.join(BP.MARKET_GROUPS[g])}" for g in GROUPS]
    lines += ["", "| row | concept | closed market groups |", "|---|---|---|"]
    for r in sorted(R):
        gs = [g for g in GROUPS if (r, g) in P]
        if gs:
            lines.append(f"| {r} | {R[r]} | {' · '.join(gs)} |")
    worker = "\n".join(lines) + "\n"
    reasons = {f"{r} × {g}": P[(r, g)] for (r, g) in sorted(P)}
    notes = sorted(glob.glob(os.path.join(REPO, "concepts", "evidence", "[0-9]*.md")))
    stat = collections.Counter()
    per = []
    for p in notes:
        r = int(re.match(r"(\d+)-", os.path.basename(p)).group(1))
        ng = note_groups(p)
        open_g = sorted(g for g in ng if (r, g) not in P)
        row_closed = [g for g in GROUPS if (r, g) in P]
        kind = "row untouched" if not row_closed else ("some of its markets open" if open_g else "all of its markets closed")
        stat[kind] += 1
        if set(open_g) - LEFTOVER:
            stat["open beyond the leftover groups"] += 1
        for t in {TOPIC[g] for g in open_g}:
            stat[f"worker {t}"] += 1
        per.append((os.path.basename(p), r, kind, open_g))
    md = ["# The 123 imported notes after the exclusions", "",
          f"Pairs closed: {len(P)} of {len(R) * len(GROUPS)} (rows × the {len(GROUPS)} market groups); rows with a closed pair: "
          f"{len({r for r, _ in P})} of {len(R)}.", "",
          "A note's markets are read by word match from its own 'What CFD price data can and cannot express' section: a count, not",
          "a judgement. Usable here means only: on a pair with no earlier card. It says nothing about a tradable rule, the cost",
          "requirement or the trade count.", "", "| | notes |", "|---|---|",
          f"| All imported notes | {len(notes)} |",
          f"| On a row no card has touched | {stat['row untouched']} |",
          f"| On a touched row, with at least one of the note's markets still open | {stat['some of its markets open']} |",
          f"| Every market the note names is closed | {stat['all of its markets closed']} |",
          f"| With an open market other than JP225, JPY crosses or other FX crosses (the words 'indices' and 'FX' open all "
          f"groups of their kind, so these three are often open by default) | {stat['open beyond the leftover groups']} |",
          f"| With an open market in worker 1's topic (currencies) | {stat['worker 1']} |",
          f"| With an open market in worker 2's topic (indices, metals, oil) | {stat['worker 2']} |", "",
          "| note | row | state | open markets |", "|---|---|---|---|"]
    md += [f"| {n} | {r} | {k} | {' · '.join(o) or '—'} |" for n, r, k, o in per]
    M = mining_pairs()
    mining = {"_about": "A15 mining sweep: concept row x market group pairs its rules traded, with the number of mined rules; "
                        "'closed' says whether the pilot's list closes the pair anyway. Information for the card rows 'mining "
                        "sweep overlap' (A27); gatekeeper only, never in a worker's folder.",
              "pairs": {f"{r} × {g}": {"rules": n, "closed": (r, g) in P} for (r, g), n in sorted(M.items())}}
    return {"EXCLUDED-PAIRS.md": worker, "EXCLUDED-PAIRS-REASONS.json": json.dumps(reasons, indent=1, ensure_ascii=False) + "\n",
            "MINING-OVERLAP.json": json.dumps(mining, indent=1, ensure_ascii=False) + "\n",
            "NOTES-AFTER-EXCLUSIONS.md": "\n".join(md) + "\n"}, stat, len(P)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    files, stat, n = build()
    if re.search(LEAK, files["EXCLUDED-PAIRS.md"]):
        raise SystemExit("the workers' list names a card or a result")
    for name, text in files.items():
        path = os.path.join(OUT, name)
        if "--check" in argv:
            if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
                raise SystemExit(f"{name} is not up to date")
        else:
            open(path, "w", encoding="utf-8").write(text)
    print(f"pairs closed {n}; notes: {dict(stat)}")


if __name__ == "__main__":
    main()
