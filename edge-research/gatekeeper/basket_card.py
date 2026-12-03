#!/usr/bin/env python3
"""The gatekeeper's basket-card scripts (DESIGN A22 items 1-5, A23 items 5-7, A24 part A, A25 items 1-3 and 12).

Nothing here is typed by hand and nothing here judges a result (none exists when these run):

  build     copies the basket card's "## Member table" into baskets/BASKET-NN.json, the engine's input file (no weights: the
            runner computes them), and has the engine's own loader check it
  check     the mechanical check of A22 item 5.1 with A23 / A24 / A25: counts, timeframe, trades, parameters, look-back, ratings,
            slots, barred pairs (members AND their added conditions, A24 item 3), copies of process-1 cards, the ten-before-twelve
            rule. Prints one line per finding; exit 1 if any FAIL
  register  writes the basket's entry into baskets/REGISTRY.json: status, counts_in_k_b, thresholds_sha256, public_key_sha256
  stamp     after the card's commit: fills the entry's "commit" (the registry is then committed again)
  discard   a draft set aside: an entry that counts in k_b (A22 item 4) unless --mechanical names the item the writer could not repair

Usage: ~/.venvs/fastbt/bin/python gatekeeper/basket_card.py <command> baskets/BASKET-NN.md [options]
"""
import argparse, glob, json, os, re, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "gatekeeper"))
PREP = os.path.join(REPO, "gatekeeper", "basket-prep")
REGISTRY = os.path.join(REPO, "baskets", "REGISTRY.json")
RATINGS = os.path.join(REPO, "concepts", "RATINGS-EVIDENCE.md")
ORDER = {"strong": 3, "moderate": 2, "weak": 1, "none": 0}
JSON_COLS = ("params", "param_steps")
ENGINE_COLS = ("idea_id", "card", "strategy", "params", "param_steps", "symbols", "timeframe", "class", "expected_trades_per_year")
OPTIONAL = ("context", "series", "fx_index")
NULL_COLS = ("stop_atr", "target_r", "hold_h", "long_share")
SLOT_COLS = ("concept_row", "market_group", "mechanism", "direction", "hold_bucket", "lookback_months", "added_conditions")
COLUMNS = ENGINE_COLS + OPTIONAL + NULL_COLS + SLOT_COLS
DIRECTIONS = ["two-sided", "long-biased", "short-biased"]
HOLDS = ["2 h – 1 day", "1–5 days", "1–4 weeks"]
FIRST_BASKET = (10, 12)        # A23 item 5
LATER_BASKET = (10, 20)
MAX_LOOKBACK = 24              # A25 item 3
MAX_ADDED = 2                  # A24 item 3


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def unq(s):
    return s.strip().strip("`").strip()


def member_table(card_path):
    """The rows of the card's "## Member table", as dicts keyed by column name. Exact columns, or the script refuses."""
    lines = open(card_path).read().split("\n")
    try:
        a = next(i for i, l in enumerate(lines) if l.strip().lower() == "## member table")
    except StopIteration:
        sys.exit("refused: the card has no '## Member table' heading")
    tab = []
    for l in lines[a + 1:]:
        if l.startswith("## "):
            break
        if l.startswith("|"):
            tab.append(l)
    if len(tab) < 3:
        sys.exit("refused: the member table is empty")
    head = [unq(h) for h in cells(tab[0])]
    if head != list(COLUMNS):
        sys.exit("refused: member table columns must be exactly, in this order:\n  " + " | ".join(COLUMNS)
                 + "\nfound:\n  " + " | ".join(head))
    rows = []
    for l in tab[2:]:
        # a JSON cell may hold "|" only inside strings, which the brief does not allow; split is safe on the fixed column count
        c = cells(l)
        if len(c) != len(COLUMNS):
            sys.exit(f"refused: a member row has {len(c)} cells, not {len(COLUMNS)}: {l[:80]}")
        rows.append({k: unq(v) for k, v in zip(COLUMNS, c)})
    return rows


def approx(v):
    """A null-profile number; the writer marks a nearest equivalent with ≈ (the mark is kept on the card, dropped in the file)."""
    return float(v.replace("≈", "").strip())


def basket_json(card_path, rows):
    bid = os.path.basename(card_path)[:-3]
    from engine import portfolio as PF
    members = []
    for r in rows:
        m = {"idea_id": r["idea_id"], "card": r["card"], "strategy": r["strategy"]}
        for k in JSON_COLS:
            try:
                m[k] = json.loads(r[k])
            except Exception as e:
                sys.exit(f"refused: {r['idea_id']}: {k} is not valid JSON ({e})")
        m["symbols"] = [s.strip() for s in r["symbols"].split(",") if s.strip()]
        m["timeframe"], m["class"] = r["timeframe"], r["class"]
        m["expected_trades_per_year"] = float(r["expected_trades_per_year"])
        for k in OPTIONAL:
            if r[k].lower() != "none":
                try:
                    m[k] = json.loads(r[k])
                except Exception:
                    m[k] = [s.strip() for s in r[k].split(",") if s.strip()] if k != "fx_index" else r[k]
        m["null_profile"] = {k: approx(r[k]) for k in NULL_COLS}
        members.append(m)
    top = max((m["class"] for m in members), key=PF.CLASS_RANK.get)
    return {"basket_id": bid, "class": top, "named_modes": PF.NAMED_MODES[top], "members": members}


def registry():
    return json.load(open(REGISTRY)) if os.path.isfile(REGISTRY) else []


def is_first(bid):
    return not [e for e in registry() if e["basket_id"] != bid and e.get("counts_in_k_b")]


def cmd_build(a):
    rows = member_table(a.card)
    d = basket_json(a.card, rows)
    out = a.card[:-3] + ".json"
    open(out, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    from engine import portfolio as PF
    PF.load_basket(out, FIRST_BASKET if is_first(d["basket_id"]) else LATER_BASKET)      # the engine's own check
    print(f"written {os.path.relpath(out, REPO)}: {len(d['members'])} members, class {d['class']}, modes {d['named_modes']}")
    return 0


# ------------------------------------------------------------------ the mechanical check
def ratings():
    """{row number: (concept, the lane's rating text, first rating word, locked-period mark)} from concepts/RATINGS-EVIDENCE.md."""
    out = {}
    for l in open(RATINGS):
        c = cells(l)
        if l.startswith("|") and c[0].isdigit():
            m = re.search(r"\b(strong|moderate|weak|none)\b", c[2].split(" ⟵ the earlier proposal it points to: ")[-1], re.I)
            # the row's imported notes with their own rating and locked-period mark: [(stem, rating, locked)]
            notes = [(x.group(1), x.group(2), bool(x.group(3))) for x in
                     re.finditer(r"(\d+-[\w-]+) \((strong|moderate|weak|none|\?)(, locked period seen)?\)", c[4])]
            out[int(c[0])] = (c[1], c[2] + (" — the lane's reason: " + c[3] if c[3] != "—" else ""), m.group(1).lower() if m else "?",
                              "locked period" in c[6], notes, "above its notes" in c[6])
    return out


def barred_and_cards():
    """The barred (concept, market group) pairs and the process-1 cards' (symbols, timeframe, concept), from the committed slot list
    and the ledger's screen verdicts, as basket_prep.py writer-inputs computes them (regenerated at every check: A22 item 3)."""
    import basket_prep as BP
    slots = json.load(open(os.path.join(PREP, "slots.json")))
    mined = json.load(open(os.path.join(PREP, "mined-judged.json")))       # the judged A15 list: rules that reached G1 (0)
    bar = BP.barred_pairs(slots, BP.screen_verdicts(BP.real_rows()), mined)
    cards = [(set(v["traded_symbols"]), v["timeframe"], c) for v in slots.values() for c in v["concepts"]]
    return bar, cards, BP


def added(r):
    """[(concept row, sentence)] of a member's added conditions."""
    t = r["added_conditions"]
    if t.lower() == "none":
        return []
    out = []
    for part in t.split(";;"):
        m = re.match(r"\s*(\d+)\s*:\s*(.+)", part)
        if not m:
            sys.exit(f"refused: {r['idea_id']}: an added condition must read '<concept row>: <sentence>', got {part.strip()[:60]!r}")
        out.append((int(m.group(1)), m.group(2).strip()))
    return out


def cmd_check(a):
    rows = member_table(a.card)
    bid = os.path.basename(a.card)[:-3]
    rat = ratings()
    bar, p1cards, BP = barred_and_cards()
    lo, hi = FIRST_BASKET if is_first(bid) else LATER_BASKET
    fails, notes = [], []
    F, N = fails.append, notes.append
    if not lo <= len(rows) <= hi:
        F(f"{len(rows)} members; this basket takes {lo}–{hi} (A23 item 5)")
    total = sum(float(r["expected_trades_per_year"]) for r in rows)
    if total < 200:
        F(f"expected basket trades a year {total:.0f} < 200 (A22 item 9)")
    seen_slots, trend_groups, levels = {}, {}, []
    for i, r in enumerate(rows, 1):
        who = f"member {i} ({r['idea_id']})"
        if not re.fullmatch(r"IDEA-4\d{3}", r["idea_id"]):
            F(f"{who}: member ids are IDEA-4000 to IDEA-4999")
        if r["timeframe"] not in ("h1", "h4"):
            F(f"{who}: timeframe {r['timeframe']} (A23 item 6: h1 or slower; the engine runs h1 and h4)")
        if float(r["expected_trades_per_year"]) < 10:
            F(f"{who}: {r['expected_trades_per_year']} expected trades a year < 10 (A22 item 2)")
        try:
            params, steps = json.loads(r["params"]), json.loads(r["param_steps"])
        except Exception:
            F(f"{who}: params / param_steps are not valid JSON")
            params, steps = {}, {}
        adds = added(r)
        if len(adds) > MAX_ADDED:
            F(f"{who}: {len(adds)} added conditions (A24 item 3: at most {MAX_ADDED})")
        if len(params) > 2 + len(adds):
            F(f"{who}: {len(params)} parameters; at most 2 for the base and 1 per added condition = {2 + len(adds)} (A24 items 1, 3)")
        if set(steps) != set(params):
            F(f"{who}: every parameter needs one declared step each way (param_steps keys ≠ params keys)")
        try:
            if float(r["lookback_months"]) > MAX_LOOKBACK:
                F(f"{who}: look-back {r['lookback_months']} months > {MAX_LOOKBACK} (A25 item 3)")
        except ValueError:
            F(f"{who}: lookback_months is not a number (a window that grows with all history counts as more than 24: A25 item 3)")
        g, mech = r["market_group"], r["mechanism"]
        if g not in BP.MARKET_GROUPS or "data-only" in g:
            F(f"{who}: market group {g!r} is not in the slot vocabulary")
        else:
            off = [s for s in r["symbols"].split(",") if s.strip() and s.strip() not in BP.MARKET_GROUPS[g]]
            if off:
                F(f"{who}: symbols {off} are not in market group {g!r}")
        if mech not in BP.MECHANISMS:
            F(f"{who}: mechanism {mech!r} is not in the slot vocabulary")
        if r["direction"] not in DIRECTIONS:
            F(f"{who}: direction {r['direction']!r} is not one of {DIRECTIONS}")
        if r["hold_bucket"] not in HOLDS:
            F(f"{who}: hold {r['hold_bucket']!r} is not one of {HOLDS}")
        try:                                                   # direction against the stated share of long trades
            ls = float(r["long_share"])
            if not 0 < ls < 1:
                F(f"{who}: long_share {ls} is one-sided only; long-only or short-only as the main logic is excluded (A22 item 2)")
            elif (r["direction"] == "two-sided" and not 0.35 <= ls <= 0.65) or (r["direction"] == "long-biased" and ls <= 0.5) \
                    or (r["direction"] == "short-biased" and ls >= 0.5):
                F(f"{who}: direction {r['direction']!r} does not match long_share {ls}")
            hh = approx(r["hold_h"])
            lo_h, hi_h = {"2 h – 1 day": (2, 24), "1–5 days": (24, 120), "1–4 weeks": (120, 672)}.get(r["hold_bucket"], (2, 672))
            if hh < 2:
                F(f"{who}: hold {hh} h is under the 2 h floor")
            elif not lo_h <= hh <= hi_h:
                F(f"{who}: hold_h {hh} is outside its hold bucket {r['hold_bucket']!r}")
        except ValueError:
            F(f"{who}: long_share and hold_h must be numbers")
        for k, v in params.items():                            # one declared step each way, around the value
            st = steps.get(k)
            if isinstance(v, (int, float)) and isinstance(st, list) and len(st) == 2 and \
                    all(isinstance(x, (int, float)) for x in st) and not st[0] < v < st[1]:
                F(f"{who}: param_steps for {k!r} must be [one step down, one step up] around {v}, got {st}")
        ctx = [x for x in re.split(r"[,\s]+", r["context"].strip("[]").replace('"', "")) if x and x.lower() != "none"]
        if len(ctx) > 3:
            F(f"{who}: {len(ctx)} context symbols; at most 3")
        slot = (g, mech, r["direction"], r["hold_bucket"])
        if slot in seen_slots:
            F(f"{who}: same slot as member {seen_slots[slot]} (A22 item 3: each member in its own slot)")
        seen_slots.setdefault(slot, i)
        if mech == "trend":
            if g in trend_groups:
                F(f"{who}: trend twice in market group {g!r} (also member {trend_groups[g]})")
            trend_groups.setdefault(g, i)
        row = int(r["concept_row"]) if r["concept_row"].isdigit() else None
        if row not in rat:
            F(f"{who}: concept row {r['concept_row']!r} is not a row of the ratings table")
            continue
        concept, text, word, locked, rnotes, above = rat[row]
        levels.append((i, ORDER.get(word, -1)))
        if word == "none":
            F(f"{who}: row {row} ({concept}) is rated 'none': no costed published test; excluded (A22 item 2)")
        elif ORDER.get(word, -1) < ORDER["moderate"]:
            N(f"{who}: row {row} ({concept}) is rated {word!r} in the table; the member needs a source the card cites and reads in "
              f"full (A22 item 2). This route passes neither the evidence lane nor the blind checker — for the sceptic")
        if above:
            N(f"{who}: row {row}'s rating is flagged 'above its notes' in the ratings table")
        good = [n for n in rnotes if ORDER.get(n[1], -1) >= ORDER["moderate"]]
        if ORDER.get(word, -1) >= ORDER["moderate"] and good and all(n[2] for n in good):
            # A23 item 7, the strict reading (sceptic 2026-11-29): every note that lifts the row to moderate saw the locked period
            F(f"{who}: row {row} reaches 'moderate' only through notes marked 'locked period seen' "
              f"({', '.join(n[0] for n in good)}); it cannot carry a member (A23 item 7)")
        N(f"{who}: row {row} ({concept}), look-back {r['lookback_months']} months. The rating in full, for the sceptic to hold the "
          f"card against: {text[:700]}")
        for crow, sentence, kind in [(row, "", "the member")] + [(c, s, "an added condition") for c, s in adds]:
            if crow not in rat:
                F(f"{who}: {kind} names concept row {crow}, which is not in the ratings table")
                continue
            cname = rat[crow][0]
            if (cname, g) in bar:
                F(f"{who}: {kind} sits on a barred concept × market-group pair ({cname} × {g}); back to the writer (A22 item 3"
                  + ("; A24 item 3)" if kind != "the member" else ")"))
        syms = {s.strip() for s in r["symbols"].split(",") if s.strip()}
        for ps, ptf, pc in p1cards:
            if pc == concept and ptf == r["timeframe"] and syms & ps:
                F(f"{who}: shares traded symbol, timeframe and concept with a process-1 card (A22: no copies)")
                break
    if len(levels) > 10:                # A25 item 2, independent of the order on the card: nobody is below the tenth-best rating
        tenth = sorted((l for _, l in levels), reverse=True)[9]
        for i, l in levels:
            if l < tenth:
                F(f"member {i}: its concept's rating is below the lowest among the ten best-supported members (A25 item 2)")
    for e in registry():                                       # earlier baskets' members: no copies
        p = os.path.join(REPO, "baskets", e["basket_id"] + ".md")
        if e["basket_id"] != bid and os.path.isfile(p):
            for o in member_table(p):
                for r in rows:
                    if o["concept_row"] == r["concept_row"] and o["timeframe"] == r["timeframe"] and \
                            set(o["symbols"].replace(" ", "").split(",")) & set(r["symbols"].replace(" ", "").split(",")):
                        F(f"{r['idea_id']}: shares traded symbol, timeframe and concept with {o['idea_id']} of {e['basket_id']}")
    for r in rows:                                             # files the runner will want
        for rel in (r["card"], os.path.join("strategies", r["strategy"] + ".py")):
            if not os.path.isfile(os.path.join(REPO, rel)):
                F(f"{r['idea_id']}: {rel} not found")
        p = os.path.join(REPO, r["card"])
        if os.path.isfile(p):
            ct = open(p).read()
            if "What differs from the published rule" not in ct:
                F(f"{r['idea_id']}: the card has no row 'What differs from the published rule, and why' (A24 item 2)")
            if not re.search(r"locked period seen\W{0,12}no\b", ct, re.I):
                F(f"{r['idea_id']}: the card does not state 'locked period seen: no' (A1.5)")
            if not re.search(r"\bcost", ct, re.I) or not re.search(r"market order|stop level|limit level|stop / limit", ct, re.I):
                F(f"{r['idea_id']}: the card does not state its cost against its expected edge, or its entry type (A22 items 3, 5.1)")
    print(f"{bid}: {len(rows)} members, {total:.0f} expected trades a year; {len(fails)} FAIL, {len(notes)} for the sceptic")
    for f in fails:
        print("FAIL", f)
    for n in notes:
        print("note", n)
    conds = [(r["idea_id"], r["market_group"], c, s) for r in rows for c, s in added(r)]
    if conds:
        print(f"{len(conds)} added conditions were checked on the concept the WRITER declared; the classifier's own reading (A24 "
              f"item 3) is still to come for:")
        for iid, g, c, s in conds:
            print(f"  {iid} | {g} | declared row {c} | {s[:90]}")
    return 1 if fails else 0


# ------------------------------------------------------------------ the registry
def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True).stdout.strip()


def cmd_register(a):
    from engine import portfolio as PF
    bid = os.path.basename(a.card)[:-3]
    reg = registry()
    if any(e["basket_id"] == bid for e in reg):
        sys.exit(f"refused: {bid} is already in the registry (an entry is written once)")
    reg.append({"basket_id": bid, "commit": None, "counts_in_k_b": True, "status": "committed",
                "thresholds_sha256": PF.thresholds_sha(),
                "public_key_sha256": PF.file_sha(os.path.join(REPO, "engine", "seal", "public.pem"))})
    os.makedirs(os.path.dirname(REGISTRY), exist_ok=True)
    open(REGISTRY, "w").write(json.dumps(reg, indent=1) + "\n")
    print(f"registered {bid}: k_b = {PF.k_b_of(bid, reg)}; commit the card, the basket file and the registry together, then 'stamp'")
    return 0


def cmd_stamp(a):
    bid = os.path.basename(a.card)[:-3]
    reg = registry()
    e = next((e for e in reg if e["basket_id"] == bid), None)
    if e is None:
        sys.exit(f"refused: {bid} is not in the registry")
    if e.get("commit"):
        sys.exit(f"refused: {bid} already carries commit {e['commit']}")
    c = git("log", "-1", "--format=%H", "--", os.path.relpath(a.card, REPO))
    if not c or git("status", "--porcelain", "--", os.path.relpath(a.card, REPO)):
        sys.exit("refused: the basket card is not committed, or has uncommitted changes")
    e["commit"] = c
    open(REGISTRY, "w").write(json.dumps(reg, indent=1) + "\n")
    print(f"{bid}: commit {c[:12]} written; commit the registry again")
    return 0


def cmd_discard(a):
    bid = os.path.basename(a.card)[:-3]
    reg = registry()
    if any(e["basket_id"] == bid for e in reg):
        sys.exit(f"refused: {bid} is already in the registry; a committed basket is not discarded here")
    counts = not a.mechanical
    reg.append({"basket_id": bid, "commit": None, "counts_in_k_b": counts,
                "status": "discarded, counted" if counts else "discarded on mechanical-check item: " + a.mechanical,
                "log": a.log})
    os.makedirs(os.path.dirname(REGISTRY), exist_ok=True)
    open(REGISTRY, "w").write(json.dumps(reg, indent=1) + "\n")
    print(f"{bid}: discarded, counts_in_k_b = {counts}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "check", "register", "stamp"):
        sp.add_parser(name).add_argument("card")
    p = sp.add_parser("discard"); p.add_argument("card"); p.add_argument("--log", required=True, help="the LOG.md entry's heading")
    p.add_argument("--mechanical", help="the mechanical-check item the writer could not repair (then it does not count in k_b)")
    a = ap.parse_args()
    a.card = os.path.abspath(a.card)
    return {"build": cmd_build, "check": cmd_check, "register": cmd_register, "stamp": cmd_stamp, "discard": cmd_discard}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
