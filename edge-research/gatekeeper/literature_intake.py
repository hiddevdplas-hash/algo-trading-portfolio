"""The literature pilot's intake list (DESIGN A27 1.1 item 4), seeded by script.

One row per paper, keyed by an identifier (DOI, arXiv, SSRN, NBER) or else by first author and year. Seeded with every paper we
hold: the imported evidence notes (concepts/evidence/), the bounced or withdrawn notes still in the evidence lanes' folders, the
sources of our cards, lanes/literature-shortlist.md, concepts/PAPERS-WANTED.md and both evidence lanes' BLOCKED.md.
(lanes/literature-backlog.md lists venues and cursors, not papers: nothing to seed from it.)

Each paper goes to exactly one worker (A27 1.1 item 4): a paper on a cross-market row (28, 31, 57), or whose open markets are all
currency groups, to worker 1; all index, metal or oil groups, to worker 2; open in both, to the worker whose topic holds the first
open market its text names. A paper with every market closed, and every source of a card of ours, is in neither slice (status
`closed to the pilot`, in the project's list only). A paper whose text names no market is in neither slice (`unassigned`).

Writes lanes/literature-intake.md (the project's list, with card ids) and gatekeeper/literature-pilot/INTAKE-W1.md, INTAKE-W2.md
(the workers' slices: no card id, no result). Reads no ledger, verdict or result.
Run: ~/.venvs/fastbt/bin/python gatekeeper/literature_intake.py [--check]"""
import glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import basket_prep as BP  # noqa: E402
import pilot_exclusions as PX  # noqa: E402

LIST_MD = os.path.join(REPO, "lanes", "literature-intake.md")
PRIOR_MD = os.path.join(PX.OUT, "PRIOR-PAPER-EXCLUSIONS.md")
REPEATS_MD = os.path.join(PX.OUT, "REPEATS.md")                    # DESIGN A28 4.2: the merged repeat list for the workers
RETURNED = [os.path.join(PX.OUT, "returned", f"INTAKE-W{w}-returned.md") for w in (1, 2)]
SEEN, LISTED = "seen, skip", "listed, not yet triaged"
# Card sources seeded only by an identifier: their bibliography as the cards give it (sceptic 2026-12-01 on the A28 folders,
# finding 1), so every row of the repeat list carries authors and a title where the cards have one, and versions can be matched.
CARD_SOURCE_BIB = {
    "doi:10.1016/j.finmar.2014.11.001": ("Melvin & Prins (2015), \"Equity hedging and exchange rates at the London 4 p.m. fix\"",
                                          "Melvin", "2015"),
    "nber:w22820": ("Ito & Yamada (2016), NBER Working Paper 22820", "Ito", "2016"),
    "doi:10.2469/faj.v64.n2.11": ("Xu & McConnell (2008), \"Equity Returns at the Turn of the Month\"", "Xu", "2008"),
    "doi:10.1017/s0022109022000783": ("Bondarenko & Muravyev (2023), \"Market Return around the Clock: A Puzzle\"", "Bondarenko",
                                      "2023"),
    "arxiv:2607.19497": ("Sepp & Lucic, arXiv 2607.19497", "Sepp", None),
    "arxiv:2611.04533": ("arXiv 2611.04533 (title not recorded)", None, None),
    "arxiv:2605.04004": ("arXiv 2605.04004 (title not recorded)", None, None),
    "arxiv:2306.12434": ("Pandey & Joshi (2023), arXiv 2306.12434", "Pandey", "2023"),
    "doi:10.1080/10293523.2017.1333563": ("Caporale & Plastun (2017), \"Price gaps: Another market anomaly?\"", "Caporale", "2017"),
    "doi:10.3386/w33554": ("Harvey, Mazzoleni & Melone (2025), \"The Unintended Consequences of Rebalancing\", NBER Working Paper "
                           "33554", "Harvey", "2025"),
}
NOTE_WORDS = re.compile(r",?\s*\bvia (alphaXiv|OpenAlex|Quantocracy)\b[^|,;]*|\bnot confirmed( by me)?\b[^|,;]*|"
                        r"\(?\bper EconPapers\b.*$|\(result \d+\)", re.I)
SCRUB = re.compile(r"\s+[—–]\s+.*$|\s*\((?:[^()]*\b(?:row|session|candidate|card|lane|via|locator|per)\b[^()]*)\)", re.I)
SLICES = {w: os.path.join(PX.OUT, f"INTAKE-W{w}.md") for w in (1, 2)}
LANE_FOLDERS = [os.path.expanduser("~/Projects/Evidence-Lane"), os.path.expanduser("~/Projects/Evidence-Lane-B")]
CROSS_ROWS = {28, 31, 57}
CROSS_WORDS = re.compile(r"\brow (28|31|57)\b|cointegrat|\bpairs?\b|lead[- ]lag|intermarket|cross-market|\bspread\b|"
                         r"(oil|commodit\w*|gold)[^|]{0,40}\b(stock|equit)\w*|(stock|equit)\w*[^|]{0,40}\b(oil|commodit\w*)", re.I)
NOTE_SECTION = re.compile(r"## What CFD price data can and cannot express(.*?)(?:\n## |\Z)", re.S)
CLOSED, UNASSIGNED = "closed to the pilot", "unassigned"
LEAK = re.compile(r"IDEA-\d|\bcarded\b|\b(green|amber)\b|\bscreened\b|ledger")


# ---------------------------------------------------------------------------------------------------------------- identifiers
def ids(text):
    """Identifiers in a piece of text, normalised: doi:, arxiv:, ssrn:, nber:."""
    out = []
    for m in re.finditer(r"\b(10\.\d{4,9}/[^\s|)\]>\"'*]+)", text):
        out.append("doi:" + m.group(1).rstrip(".,;:").lower())
    for m in re.finditer(r"arxiv(?:\.org/(?:abs|pdf)/|[: ]+)(\d{4}\.\d{4,5})", text, re.I):
        out.append("arxiv:" + m.group(1))
    for m in re.finditer(r"(?:abstract_?id=|ssrn\.com/abstract=)(\d{5,8})", text, re.I):
        out.append("ssrn:" + m.group(1))
    for m in re.finditer(r"nber\.org/(?:papers|system/files/working_papers)/w(\d{3,6})|\bNBER[^|\n]{0,25}?\bw(\d{4,6})\b", text):
        out.append("nber:w" + (m.group(1) or m.group(2)))
    return list(dict.fromkeys(out))


def title_key(text, surname, quoted=True):
    """A title as an identifier, with the first author: the title cut at its first comma, dash or bracket (lists add 'JFE 122',
    '(CBS postprint copy)', '— row 25 candidate'), first eight words, lowercased. From the first quoted string when `quoted`."""
    if quoted:
        m = re.search(r'["“]([^"”]{8,})["”]', text)
        if not m:
            return None
        text = m.group(1)
    text = re.split(r",\s| [—–-] | \(|\s·\s", text, maxsplit=1)[0]
    words = re.findall(r"[a-z0-9]+", text.lower())
    sur = re.sub(r"[^a-z]", "", (surname or "").lower())
    return f"title:{sur}:" + " ".join(words[:8]) if len(words) >= 2 and sur else None


def author_year(surname, year):
    s = re.sub(r"[^a-z]", "", surname.lower())
    return f"{s}-{year}" if s and year else None


def first_surname(authors):
    """'Cherry Yi Zhang, Ben Jacobsen' -> 'Zhang'; 'Sullivan, Timmermann' -> 'Sullivan'; 'Lucca & Moench' -> 'Lucca'."""
    first = re.split(r",|&| and ", authors.strip(), maxsplit=1)[0].strip()
    words = [w for w in re.findall(r"[A-Za-zÀ-ÿ'\-]+", first) if w[0].isupper() or "-" in w]
    return words[-1] if words else ""


# ---------------------------------------------------------------------------------------------------------------- markets
EXTRA_WORDS = {"exchange rates?|foreign exchange|forex|carry trade|currenc": ["USD majors", "JPY crosses", "other FX crosses"],
               "commodit": ["gold / silver", "oil"],
               "stock markets?|equity (index|indices|markets?)|index futures|stock index": ["US indices", "EU indices", "JP225"]}


def named_groups(text, extra=False):
    """Market groups the text names, with the position of the first mention (a word match, as pilot_exclusions counts; with
    `extra`, also the broader words of EXTRA_WORDS, for papers that have no note)."""
    pos = {}
    for w, gs in (EXTRA_WORDS.items() if extra else []):
        m = re.search(w, text, re.I)
        if m:
            for g in gs:
                pos[g] = min(pos.get(g, m.start()), m.start())
    for g, w in PX.WORDS.items():
        m = re.search(w, text)
        if m:
            pos[g] = m.start()
    for w, gs in PX.ANY.items():
        m = re.search(w, text)
        if m:
            for g in gs:
                pos[g] = min(pos.get(g, m.start()), m.start())
    return pos


def assign(rows, open_pos, text=""):
    """A27 1.1 item 4: the one worker a paper goes to, from its rows and its open markets with their first positions. A paper
    without a concept row counts as cross-market when its own text says so (CROSS_WORDS)."""
    if not open_pos:
        return None
    if set(rows) & CROSS_ROWS or (not rows and CROSS_WORDS.search(text or "")):
        return 1
    topics = {PX.TOPIC[g] for g in open_pos}
    if len(topics) == 1:
        return topics.pop()
    return PX.TOPIC[min(open_pos, key=lambda g: (open_pos[g], g))]


def note_markets(text, row, P):
    """Open market groups of a note on `row`, with first positions, read from its CFD section (or the whole note)."""
    m = NOTE_SECTION.search(text)
    for part in ([m.group(1)] if m else []) + [text]:
        pos = named_groups(part)
        if pos:
            break
    else:
        pos = {g: 0 for g in PX.GROUPS}
    return {g: p for g, p in pos.items() if (row, g) not in P}, sorted(pos)


# ---------------------------------------------------------------------------------------------------------------- tables
def table_rows(path):
    """Rows of the first markdown table in a file, as lists of cells (header and rule lines dropped)."""
    out, header = [], None
    for line in open(path, encoding="utf-8"):
        if not line.startswith("|"):
            if header:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif not set("".join(cells)) <= set("-: "):
            out.append(dict(zip(header, cells)))
    return out


def note_source(text):
    m = re.search(r"^\|\s*source\s*\|(.+)\|\s*$", text, re.M)
    return m.group(1).strip() if m else ""


def short(text, n=170):
    text = re.sub(r"\s+", " ", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)).strip()
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


# ---------------------------------------------------------------------------------------------------------------- build
class Papers:
    """Rows merge on a shared identifier. First author and year merge only a row that has no identifier, and only into a single
    candidate: two papers by one author in one year (Menkhoff 2012, Baltussen 2021) stay apart when their identifiers differ."""

    def __init__(self):
        self.rows, self.by_id, self.by_ay = [], {}, {}

    def add(self, keys, **row):
        keys = [k for k in keys if k]
        idk = [k for k in keys if ":" in k]
        ay = [k for k in keys if ":" not in k]
        hit = next((self.by_id[k] for k in idk if k in self.by_id), None)
        if hit is None and ay:
            cands = self.by_ay.get(ay[0], [])
            if idk:
                cands = [c for c in cands if not c["ids"]]          # an id-less earlier row of the same author and year
            if len(cands) == 1:
                hit = cands[0]
        if hit is None:
            for f in ("from", "rows", "notes", "ids", "ay"):
                row.setdefault(f, [])
            self.rows.append(row)
            hit = row
        else:
            for f in ("from", "rows", "notes"):
                hit[f] = hit[f] + [x for x in row.get(f, []) if x not in hit[f]]
            for f in ("paper", "named", "text"):
                if not hit.get(f) and row.get(f):
                    hit[f] = row[f]
            if row.get("status_rank", 9) < hit.get("status_rank", 9):
                hit["status"], hit["status_rank"] = row["status"], row["status_rank"]
            hit["open"] = {**(row.get("open") or {}), **(hit.get("open") or {})}
            hit["note_open"] = hit.get("note_open") or row.get("note_open")
            hit["noteinfo"] = hit.get("noteinfo", []) + row.get("noteinfo", [])
        hit["ids"] += [k for k in idk if k not in hit["ids"]]
        hit["ay"] += [k for k in ay if k not in hit["ay"]]
        hit["keys"] = hit["ids"] + hit["ay"]
        for k in idk:
            self.by_id[k] = hit
        for k in ay:
            if hit not in self.by_ay.setdefault(k, []):
                self.by_ay[k].append(hit)
        return hit


def cards_text():
    out = {}
    for p in sorted(glob.glob(os.path.join(REPO, "ideas", "cards", "IDEA-*.md"))):
        out[os.path.basename(p)[:9]] = open(p, encoding="utf-8").read()
    return out


def build():
    _, P = PX.pairs()
    pp = Papers()
    # 1. imported notes (checked)
    for path in sorted(glob.glob(os.path.join(REPO, "concepts", "evidence", "[0-9]*.md"))):
        f = os.path.basename(path)
        row, au, yr = re.match(r"(\d+)-(.+)-(\d{4})", f).groups()
        row = int(row)
        text = open(path, encoding="utf-8").read()
        src = note_source(text)
        open_pos, named = note_markets(text, row, P)
        pp.add(ids(src) + [title_key(src, au), author_year(au, yr)], paper=short(src) or f, rows=[row], open=open_pos,
               named=named, note_open=bool(open_pos), noteinfo=[(row, open_pos)], status="note (checked)" if open_pos else CLOSED, status_rank=2 if open_pos else 8, notes=[f],
               **{"from": [f"note {f}"]})
    imported = {os.path.basename(p) for p in glob.glob(os.path.join(REPO, "concepts", "evidence", "[0-9]*.md"))}
    # 2. bounced or withdrawn notes still in the lanes' folders (not imported; their notes never go to a worker)
    for lane in LANE_FOLDERS:
        for sub, what in (("notes", "note bounced (unchecked): read the paper itself"),
                          ("notes-withdrawn", "note withdrawn (unchecked): read the paper itself")):
            for path in sorted(glob.glob(os.path.join(lane, sub, "[0-9]*.md"))):
                f = os.path.basename(path)
                if f in imported:
                    continue
                row, au, yr = re.match(r"(\d+)-(.+)-(\d{4})", f).groups()
                row = int(row)
                text = open(path, encoding="utf-8").read()
                src = note_source(text)
                open_pos, named = note_markets(text, row, P)
                pp.add(ids(src) + [title_key(src, au), author_year(au, yr)], paper=short(src) or f, rows=[row],
                       open=open_pos, named=named, noteinfo=[(row, open_pos)],
                       status=what if open_pos else CLOSED, status_rank=3 if open_pos else 8,
                       **{"from": [f"{os.path.basename(lane)}/{sub}/{f}"]})
    # 3. the old lane's shortlist
    for r in table_rows(os.path.join(REPO, "lanes", "literature-shortlist.md")):
        src = r.get("source (authors, year, title)", "")
        st = r.get("status", "")
        yr = re.search(r"\b(19|20)\d{2}\b", src)
        txt = r.get("market / symbols of ours", "") + " " + src
        pos = named_groups(txt, extra=True)
        carded = re.findall(r"IDEA-(\d{4})", st)
        pp.add(ids(src + " " + r.get("full-text link", "")) + [title_key(src, first_surname(src)), author_year(first_surname(src), yr and yr.group(0))],
               paper=short(src), open=pos, named=sorted(pos), text=txt,
               status=CLOSED if carded else "known (old shortlist)", status_rank=1 if carded else 4,
               cards=[f"IDEA-{c}" for c in carded], **{"from": ["literature-shortlist"]})
    # 4. PDFs wanted from the user
    for r in table_rows(os.path.join(REPO, "concepts", "PAPERS-WANTED.md")):
        src = r.get("paper", "")
        yr = re.search(r"\b(19|20)\d{2}\b", src)
        txt = src + " " + r.get("why", "")
        pos = named_groups(txt, extra=True)
        if not re.search(r"[A-Za-z]{3}", src.split("—")[0]):
            continue                                  # a continuation line ("— same paper, author page"), not a paper
        tm = re.search(r"\(\d{4}[^)]*\),?\s*(.+)$", src)
        pp.add(ids(src + " " + r.get("where", "")) + [title_key(tm.group(1), first_surname(src), quoted=False) if tm else None,
                                                    author_year(first_surname(src), yr and yr.group(0))],
               paper=short(src), open=pos, named=sorted(pos), text=txt,
               status="PDF wanted from the user (not delivered)", status_rank=5, **{"from": ["PAPERS-WANTED"]})
    # 5. both evidence lanes' blocked lists
    for lane in LANE_FOLDERS:
        path = os.path.join(lane, "BLOCKED.md")
        if not os.path.exists(path):
            continue
        for r in table_rows(path):
            title, authors, year = r.get("title", ""), r.get("authors", ""), r.get("year", "")
            if not re.search(r"[A-Za-z]{3}", title.split("—")[0]):
                continue                              # a continuation line ("— same paper, author page"), not a paper
            txt = title + " " + r.get("why blocked", "")
            pos = named_groups(txt, extra=True)
            pp.add(ids(r.get("URL tried", "") + " " + title) + [title_key(title, first_surname(authors), quoted=False),
                                                                author_year(first_surname(authors), year[:4])],
                   paper=short(f"{authors} ({year}), {title}"), open=pos, named=sorted(pos), text=txt,
                   status="blocked for the evidence lane: " + short(r.get("why blocked", ""), 80), status_rank=6,
                   **{"from": [f"{os.path.basename(lane)}/BLOCKED"]})
    # 6. sources of our cards: closed to the pilot; matched by identifier, or by first author and year near each other
    cards = cards_text()
    for cid, text in cards.items():
        for k in ids(text):
            if k in pp.by_id:
                r = pp.by_id[k]
            else:
                r = pp.add([k], paper=k, status=CLOSED, status_rank=1, **{"from": ["card source"]})
            r.setdefault("cards", [])
            if cid not in r["cards"]:
                r["cards"].append(cid)
    for r in pp.rows:
        for k in r["ay"]:
            m = re.fullmatch(r"([a-z]+)-(\d{4})", k)
            if not m or len(m.group(1)) < 3:
                continue
            # the year must not be the start of a date such as 2016-11 (a sample month, not a citation)
            pat = re.compile(rf"\b{m.group(1)}\b[^\n]{{0,60}}?\b{m.group(2)}\b(?![-–]\d)", re.I)
            for cid, text in cards.items():
                if pat.search(text) and cid not in r.setdefault("cards", []):
                    r["cards"].append(cid)
    for r in pp.rows:
        markets_closed = bool(r["notes"]) and not r.get("note_open")
        if r.get("noteinfo"):
            # a paper with a note: its open markets are those of its notes, each filtered by the note's own row; the first
            # position comes from the note on the lowest concept row that has an open market (positions of two notes are
            # not comparable)
            r["open"] = {}
            for _, op in r["noteinfo"]:
                r["open"].update({g: p for g, p in op.items() if g not in r["open"]})
            first = sorted((rw, op) for rw, op in r["noteinfo"] if op)
            pos = first[0][1] if first else {}
            r["open"] = {g: pos.get(g, 10 ** 6) for g in r["open"]}
        if r.get("cards"):
            # the prior-paper exclusion (A27 1.1 item 4; user 2026-12-01: kept for this pilot only, to be revisited after it):
            # record the worker the paper would have gone to without it
            r["worker_without_rule"] = None if markets_closed else assign(r["rows"], r.get("open") or {}, r.get("text", ""))
            r["status"], r["status_rank"] = CLOSED, 1
        elif markets_closed:
            # a checked note is the careful source: when every market its notes name is closed, other lists do not reopen it
            r["status"], r["status_rank"] = CLOSED, 1
        r["worker"] = None if r["status"] == CLOSED else assign(r["rows"], r.get("open") or {}, r.get("text", ""))
        if r["worker"] is None and r["status"] != CLOSED:
            r["status"] = UNASSIGNED
    return pp.rows


def key_of(r):
    return next((k for k in r["keys"] if ":" in k), r["keys"][0] if r["keys"] else "?")


def render(rows):
    def sort_key(r):
        return (r["worker"] or 9, 0 if r.get("notes") else 1, min(r["rows"]) if r["rows"] else 999, key_of(r))
    rows = sorted(rows, key=sort_key)
    full = ["# Literature intake list (DESIGN A27 1.1 item 4)", "",
            "Seeded by `gatekeeper/literature_intake.py` (do not edit the seeded rows by hand; the workers' slices come back by "
            "script). One row per paper. Status `closed to the pilot` = every market closed, or a source of a card of ours: in "
            "no slice. `unassigned` = the paper's text names no market: in no slice.", "",
            "| key | paper | concept rows | worker | open markets (word match) | horizon | sample dates | status | stop reason "
            "| card | seeded from |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        full.append(f"| {key_of(r)} | {r['paper']} | {', '.join(map(str, sorted(r['rows']))) or '—'} | {r['worker'] or '—'} | "
                    f"{' · '.join(sorted(r.get('open') or {})) or '—'} | | | {r['status']} | | {', '.join(r.get('cards', []))} | "
                    f"{'; '.join(r['from'])} |")
    counts = {}
    for r in rows:
        k = (r["worker"], r["status"].split(":")[0]); counts[k] = counts.get(k, 0) + 1
    slices = {}
    for w in (1, 2):
        mine = [r for r in rows if r["worker"] == w]
        lines = [f"# Intake list: worker {w}'s slice (DESIGN A27 1.1 item 4)", "",
                 "Your papers. Triage the `note (checked)` rows first, in concept-row order (as listed), then new papers in the",
                 "order your searches return them. The other rows are papers we already know of: if a search returns one, use",
                 "its row. Add new papers at the bottom. Fill horizon, sample dates, status and stop reason as you go; the",
                 "`open markets` column is a word match from the note, not a check: apply `EXCLUDED-PAIRS.md` yourself.", "",
                 "| key | paper | concept rows | open markets (word match) | horizon | sample dates | status | stop reason | "
                 "card |", "|---|---|---|---|---|---|---|---|---|"]
        for r in mine:
            lines.append(f"| {key_of(r)} | {r['paper']} | {', '.join(map(str, sorted(r['rows']))) or '—'} | "
                         f"{' · '.join(sorted(r.get('open') or {})) or '—'} | | | {r['status']} | | |")
        slices[w] = BP.mask_ids("\n".join(lines) + "\n")
    return "\n".join(full) + "\n", slices, counts


def prior_report(rows):
    """The papers the prior-paper exclusion keeps from a worker (user 2026-12-01: "Report how many papers were excluded by this
    rule so we can revisit it after the pilot"). Project only: it names our cards."""
    ex = sorted((r for r in rows if r.get("worker_without_rule")), key=lambda r: (r["worker_without_rule"],
                                                                                   min(r["rows"]) if r["rows"] else 999, key_of(r)))
    by = {w: [r for r in ex if r["worker_without_rule"] == w] for w in (1, 2)}
    lines = ["# Papers kept from the workers by the prior-paper exclusion (A27 1.1 item 4)", "",
             "User, 2026-12-01: \"Keep the prior-paper exclusion for this pilot only … Report how many papers were excluded by this",
             "rule so we can revisit it after the pilot.\" A paper cited by a card of ours (or marked carded on the old shortlist) is in",
             "no worker's slice. Listed here: only the papers that would otherwise have reached a worker (an open market by the same",
             "rules as the slices). Made by `gatekeeper/literature_intake.py`; project only.", "",
             f"**{len(ex)} papers** ({sum(1 for r in ex if r['notes'])} with an imported note, "
             f"{sum(len(r['notes']) for r in ex)} notes; {sum(1 for r in ex if not r['notes'])} from the old lists): "
             f"worker 1 {len(by[1])}, worker 2 {len(by[2])}. Card sources in all: {sum(1 for r in rows if r.get('cards'))}.", "",
             "| would have gone to | key | paper | concept rows | notes | open markets | cited by |", "|---|---|---|---|---|---|---|"]
    for r in ex:
        lines.append(f"| worker {r['worker_without_rule']} | {key_of(r)} | {r['paper']} | "
                     f"{', '.join(map(str, sorted(r['rows']))) or '—'} | {', '.join(r['notes']) or '—'} | "
                     f"{' · '.join(sorted(r.get('open') or {}))} | {', '.join(r['cards'])} |")
    return "\n".join(lines) + "\n"


def returned_rows():
    """The A27 workers' returned intake lists (copies in gatekeeper/literature-pilot/returned/): {key: (worker, paper, stop)}."""
    out = {}
    for w, path in enumerate(RETURNED, 1):
        for line in open(path, encoding="utf-8"):
            if not line.startswith("| ") or line.startswith("| key"):
                continue
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 8 and not set(c[0]) <= set("-: "):
                out[c[0]] = (w, c[1], c[7])
    return out


def build_merged(rows=None):
    """DESIGN A28 4.2: the seeded rows plus the papers the pilot's workers added, with `pilot_triaged` marked on every paper the
    pilot triaged (a stop reason in a returned list). Versions merge on the title key (first author and title)."""
    rows = [dict(r) for r in (build() if rows is None else rows)]
    by_key = {}
    for r in rows:
        for k in r["keys"] + [key_of(r)]:
            by_key.setdefault(k, r)
    for key, (w, paper, stop) in returned_rows().items():
        # the workers wrote "First Last · date · "Title"": the first author is read up to the first separator
        tk = title_key(paper, first_surname(re.split(r"·|\(", paper, maxsplit=1)[0]))
        r = by_key.get(key) or (by_key.get(tk) if tk else None)
        if r is None:
            r = {"keys": [key] + ([tk] if tk else []), "ids": [key], "ay": [], "paper": short(paper), "rows": [], "notes": [],
                 "from": [f"pilot worker {w}"], "status": "triaged in the pilot", "worker": None, "open": {}}
            rows.append(r)
            for k in r["keys"]:
                by_key[k] = r
        if stop:
            r["pilot_triaged"] = True
    # card sources seeded by identifier only get their bibliography; an NBER DOI and the NBER number are one paper
    for r in rows:
        bib = CARD_SOURCE_BIB.get(key_of(r))
        if bib and r["paper"] == key_of(r):
            r["paper"] = bib[0]
            extra = [title_key(bib[0], bib[1]) if bib[1] else None, author_year(bib[1], bib[2]) if bib[1] and bib[2] else None]
            r["keys"] = r["keys"] + [k for k in extra if k and k not in r["keys"]]
            r["ay"] = r.get("ay", []) + [k for k in extra[1:] if k]
    nber = {}
    for r in list(rows):
        for k in list(r["keys"]):
            m = re.fullmatch(r"doi:10\.3386/w(\d+)|nber:w(\d+)", k)
            if m:
                n = m.group(1) or m.group(2)
                if n in nber and nber[n] is not r:
                    keep = nber[n]
                    keep["keys"] += [x for x in r["keys"] if x not in keep["keys"]]
                    keep["cards"] = sorted(set(keep.get("cards", [])) | set(r.get("cards", [])))
                    keep["pilot_triaged"] = keep.get("pilot_triaged") or r.get("pilot_triaged")
                    if keep["paper"].startswith(("nber:", "doi:")):
                        keep["paper"] = r["paper"]
                    rows.remove(r)
                    break
                nber[n] = r
    return rows


def label(r):
    return SEEN if (r.get("pilot_triaged") or r["status"] == CLOSED or r.get("cards")) else LISTED


def worker_paper(text):
    """The paper as the workers see it: bibliographic text only (notes such as '— row 25 candidate' or '(via alphaXiv)' cut)."""
    out = NOTE_WORDS.sub("", SCRUB.sub("", text)).strip().rstrip(",;").strip()
    return out or text


def repeats_md(merged):
    n_seen = sum(label(r) == SEEN for r in merged)
    lines = ["# Papers we already hold (DESIGN A28 4.2)", "",
             f"{len(merged)} papers. **seen, skip** ({n_seen}): skip it, in any version (working paper, preprint or published "
             "article of the same study: same authors, same subject); it uses no triage place. **listed, not yet triaged** "
             f"({len(merged) - n_seen}): you may triage it if a search returns it, at most 5 such papers.", "",
             "| key | paper | label |", "|---|---|---|"]
    for r in sorted(merged, key=lambda r: (label(r), key_of(r))):
        lines.append(f"| {key_of(r)} | {worker_paper(r['paper'])} | {label(r)} |")
    return BP.mask_ids("\n".join(lines) + "\n")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    rows = build()
    merged = build_merged(rows)
    full, _, _ = render(merged)
    _, slices, counts = render(rows)
    for w, text in slices.items():
        bad = [l for l in text.split("\n") if LEAK.search(l)]
        if bad:
            raise SystemExit(f"worker {w}'s slice carries a card or result word: {bad[:3]}")
    rep = repeats_md(merged)
    bad = [l for l in rep.split("\n") if LEAK.search(l) or re.search(r"\brow \d+|\bsession\b|\bcarded\b", l, re.I)]
    if bad:
        raise SystemExit(f"the repeat list carries a card, row or result word: {bad[:3]}")
    files = {LIST_MD: full, SLICES[1]: slices[1], SLICES[2]: slices[2], PRIOR_MD: prior_report(rows), REPEATS_MD: rep}
    for path, text in files.items():
        if "--check" in argv:
            if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
                raise SystemExit(f"{os.path.relpath(path, REPO)} is not up to date")
        else:
            open(path, "w", encoding="utf-8").write(text)
    print(f"seeded {len(rows)}, merged {len(merged)} ({sum(label(r) == SEEN for r in merged)} seen); A27 slices by worker and status: " +
          "; ".join(f"{w or '-'} {s}: {n}" for (w, s), n in sorted(counts.items(), key=lambda x: (str(x[0][0]), x[0][1]))))
    return rows


if __name__ == "__main__":
    main()
