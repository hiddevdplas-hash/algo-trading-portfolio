"""Route A's target list in fixed order (DESIGN A28 section 3; sceptic 2026-12-01 on A28 v2, condition 1; user 2026-12-01: "Use the
fixed search order").

The stated rule, applied by script (no hand cut):
  1. the concept rows of concepts/RATINGS-EVIDENCE.md whose rating **for a trading rule on our CFDs** is moderate or strong: the
     first rating word of the cell, except where the cell gives a separate rating for the strategy, the price path, a single market
     or a market group (QUALIFIERS below, each matched in the cell's own words);
  2. × the market groups the row applies to: a row whose name names a market (index, FX, currency) applies to those groups only;
  3. minus the pairs on the excluded list (gatekeeper/literature-pilot/EXCLUDED-PAIRS-REASONS.json, 112 pairs);
  4. minus the rows whose defining signal the engine cannot compute (NOT_COMPUTABLE, with the reason).
Order: row number, then the market-group order of the excluded list. Worker: A27's topic rule (rows 28, 31, 57 and currency groups
to worker 1; the rest to worker 2). Writes gatekeeper/literature-pilot/ROUTE-A-TARGETS.md (for the workers: no rating) and
ROUTE-A-TARGETS.json. Run: ~/.venvs/fastbt/bin/python gatekeeper/route_a_targets.py [--check]"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pilot_exclusions as PX  # noqa: E402

OUT_MD = os.path.join(PX.OUT, "ROUTE-A-TARGETS.md")
OUT_JSON = os.path.join(PX.OUT, "ROUTE-A-TARGETS.json")
INDEX = ["US indices", "EU indices", "JP225"]
FX = ["USD majors", "JPY crosses", "other FX crosses"]
CROSS_ROWS = {28, 31, 57}
WORDS = r"\b(strong|moderate|weak|none)\b"
# a separate rating for the strategy, the price path, a single market or a group, in the cell's own words -> (rating, groups)
QUALIFIERS = [
    (r"weak\W+per (single )?market", "weak", None),
    (r"price-path part\W+weak", "weak", None),
    (r"weak for direction", "weak", None),
    (r"\bweak\W+(as a\s+)?strategy", "weak", None),
    (r"moderate\W+for equity indices", "moderate", INDEX),
]
NOT_COMPUTABLE = {
    3: "a ranking of more than one traded index symbol plus 3 context symbols (A27 convention table, rankings row)",
    11: "real exchange rates need CPI, not a supported input; the nominal part gives too few bets (A28 section 0)",
    56: "FOMC dates are not a supported input (the news calendar may not be used as a signal)",
}


def cells():
    out = {}
    for line in open(os.path.join(PX.REPO, "concepts", "RATINGS-EVIDENCE.md"), encoding="utf-8"):
        c = [x.strip() for x in line.split("|")]
        if len(c) > 3 and re.fullmatch(r"\d+", c[1]):
            out[int(c[1])] = (c[2], c[3])
    return out


def rating(cell):
    """(rating, groups or None for all) for a trading rule, by the stated rule. The cell's current statement is the text before
    "⟵" (what follows is the earlier proposal it points to, and the history of replaced proposals); when the current statement
    says the row's level is unchanged ("level unchanged", or a statement that opens with "unchanged"), or names no rating word,
    the text after "⟵" gives the rating (user 2026-12-01, the correction to 26 pairs: row 12's "weak" is about one note)."""
    cur, _, prior = cell.partition("⟵")
    c = cur.lower().replace("**", "").strip()
    if "level unchanged" in c or c.startswith("unchanged") or not re.search(WORDS, c):
        cur = prior
    low = re.sub(r"\(replaces[^)]*\)", "", cur.lower().replace("**", ""))
    for pat, r, groups in QUALIFIERS:
        if re.search(pat, low):
            return r, groups
    m = re.search(WORDS, low)
    return (m.group(1) if m else "none"), None


def applies_to(name):
    """The groups a row applies to: the markets its name names (index, FX or currency, metal, gold, silver, oil, crude), or every
    group when it names none (user 2026-12-01, the correction to 26 pairs: row 31 names index, metal and FX pairs, not oil)."""
    n = name.lower()
    out = []
    if re.search(r"\bindex\b|\bindices\b", n):
        out += INDEX
    if re.search(r"\bfx\b|currenc", n):
        out += FX
    if re.search(r"\bmetals?\b|\bgold\b|\bsilver\b", n):
        out.append("gold / silver")
    if re.search(r"\boil\b|\bcrude\b", n):
        out.append("oil")
    return [g for g in PX.GROUPS if g in out] or list(PX.GROUPS)


def worker(row, group):
    return 1 if row in CROSS_ROWS or PX.TOPIC[group] == 1 else 2


def build():
    _, P = PX.pairs()
    rows, dropped = [], {}
    for r, (name, cell) in sorted(cells().items()):
        rt, qual = rating(cell)
        if rt not in ("moderate", "strong"):
            continue
        if r in NOT_COMPUTABLE:
            dropped[r] = NOT_COMPUTABLE[r]
            continue
        groups = [g for g in applies_to(name) if qual is None or g in qual]
        for g in PX.GROUPS:
            if g in groups and (r, g) not in P:
                rows.append({"row": r, "concept": name, "group": g, "worker": worker(r, g)})
    return rows, dropped


def render(rows):
    md = ["# Route A: target pairs in fixed order (DESIGN A28 section 3)", "",
          "Made by `gatekeeper/route_a_targets.py` from a stated rule (the ratings table's own words, the market each row names,",
          "the excluded list, and the signals the engine can compute). Search your pairs **in this order**; log every query, its",
          "source and its results in `SEARCH-LOG.md`, and any departure from the order with its reason. Three successful empty",
          "searches in a row close a pair; then move to the next one. The list carries no evidence rating.", ""]
    for w in (1, 2):
        mine = [x for x in rows if x["worker"] == w]
        md += [f"## Worker {w} ({len(mine)} pairs)", "", "| # | concept row | concept | market group |", "|---|---|---|---|"]
        md += [f"| {i} | {x['row']} | {x['concept']} | {x['group']} |" for i, x in enumerate(mine, 1)]
        md.append("")
    return "\n".join(md)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    rows, dropped = build()
    files = {OUT_MD: render(rows), OUT_JSON: json.dumps({"pairs": rows, "dropped_rows": dropped}, indent=1, ensure_ascii=False) + "\n"}
    if re.search(r"\b(strong|moderate|weak)\b|IDEA-\d", files[OUT_MD], re.I):
        raise SystemExit("the workers' target list carries a rating word or a card id")
    for path, text in files.items():
        if "--check" in argv:
            if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
                raise SystemExit(f"{os.path.relpath(path, PX.REPO)} is not up to date")
        else:
            open(path, "w", encoding="utf-8").write(text)
    print(f"{len(rows)} pairs on {len({x['row'] for x in rows})} rows; worker 1 {sum(x['worker'] == 1 for x in rows)}, "
          f"worker 2 {sum(x['worker'] == 2 for x in rows)}; rows dropped as not computable: {sorted(dropped)}")
    return rows


if __name__ == "__main__":
    main()
