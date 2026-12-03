#!/usr/bin/env python3
"""A23 item 11: the ratings table grows only from evidence notes. This script COPIES; it never rates.

For every concept row it takes the evidence lane's latest proposal for that row (the last table line for the row in the lane's
`RATINGS-PROPOSED.md`, lane A = odd rows, lane B = even rows) and writes it, verbatim, into `concepts/RATINGS-EVIDENCE.md`, with the
notes it cites and three script-level flags:

  notes imported   every cited note has passed the blind checker and is in `concepts/evidence/` (else the old rating stands)
  above its notes  the proposal's first rating word is higher than the highest rating of the row's imported notes
  locked period    an imported note of the row says "locked period seen: yes" (A23 item 9: such a row is marked)

A note the lane has withdrawn is no longer cited: one whose file sits in the lane's `notes-withdrawn/` and not in its `notes/`, or
one the lane's latest line for the row names as "<note> withdrawn". It is dropped from the list a proposal rests on, also when an
"unchanged" line carries earlier citations along (sceptic, 2026-11-30: row 1 kept 1-Hurst-2017 and lost the lane's wording).

A row whose proposal fails "notes imported", or that has no proposal, keeps the rating of the 2026-11-20 table, said so in the row.

Rows above the 2026-11-20 table (38 and up, the lanes' "Rows I would add") are listed after it when the lane has a proposal or an
imported note for them. Their concept name is the lane's own (its NEW-ROWS-CANDIDATES file, else its proposal line). They have no
2026-11-20 rating: without a usable proposal the row reads "no rating", never a word of the scale.
Usage: evidence_ratings.py --lane-a <folder> --lane-b <folder> [--check]   (--check prints, writes nothing)
"""
import argparse, glob, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVID = os.path.join(REPO, "concepts", "evidence")
OUT = os.path.join(REPO, "concepts", "RATINGS-EVIDENCE.md")
ORDER = {"strong": 3, "moderate": 2, "weak": 1, "none": 0}
WORD = re.compile(r"\b(strong|moderate|weak|none)\b", re.I)
NOTE = re.compile(r"\b(\d{1,2}-[A-Za-z][A-Za-z-]*-\d{4}[a-z]?(?:-[A-Za-z]+)*)(?:\.md)?")   # also 23-Evans-2018b-FCA


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table_rows(lane_folder):
    """The 2026-11-20 table as the lane has it: [(row number, concept, old rating)] in table order."""
    out = []
    for line in open(os.path.join(lane_folder, "RATINGS.md")):
        if line.startswith("|") and not line.startswith("|---") and not line.lower().startswith("| concept"):
            c = cells(line)
            out.append((len(out) + 1, c[0].replace("**", ""), c[1].replace("**", "")))
    return out


def new_row_names(lane_folder):
    """{row: concept} for rows the lane lists in its NEW-ROWS-CANDIDATES-*.md (first table cell = the row number)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(lane_folder, "NEW-ROWS-CANDIDATES-*.md"))):
        for line in open(p):
            c = cells(line) if line.startswith("|") else []
            if len(c) > 1 and c[0].isdigit():
                out.setdefault(int(c[0]), c[1].replace("**", ""))
    return out


def withdrawn_notes(lane_folder):
    """Note stems (lower) the lane has withdrawn: in notes-withdrawn/ and not (again) in notes/."""
    stems = lambda d: {os.path.basename(p)[:-3].lower() for p in glob.glob(os.path.join(lane_folder, d, "*.md"))}
    return stems("notes-withdrawn") - stems("notes")


def old_first(old):
    """Highest rating word of a 2026-11-20 rating, read before any bracket: "weak to moderate" is moderate,
    "moderate (strong only as a 50+ market portfolio)" is moderate (the bracket is a qualifier, not the rating)."""
    return max((ORDER[w.lower()] for w in WORD.findall(old.split("(")[0])), default=-1)


NO_OLD = "no rating (new row: not in the 2026-11-20 table)"


def proposals(lane_folder, names=None):
    """{row: (proposed text, cited notes, section heading)}: the LAST table line for each row wins.
    `names`, when given, collects {row: concept} from the proposal lines (first seen wins)."""
    out, head, section = {}, None, ""
    gone = withdrawn_notes(lane_folder)
    for line in open(os.path.join(lane_folder, "RATINGS-PROPOSED.md")):
        if line.startswith("#"):
            section = line.strip("# \n")
        if not line.startswith("|") or line.startswith("|---"):
            continue
        c = cells(line)
        if c[0].lower() in ("row", "no."):
            head = [h.lower() for h in c]
            continue
        if not c[0].isdigit() or head is None:
            continue
        prop = next((i for i, h in enumerate(head) if "proposed" in h), None)
        rests = next((i for i, h in enumerate(head) if "rests" in h), None)
        if prop is None or prop >= len(c):       # a "would not change" table: a wording note, no proposal
            continue
        cited = sorted(set(NOTE.findall(c[rests]))) if rests is not None and rests < len(c) else []
        text, row = c[prop], int(c[0])
        if names is not None and len(c) > 1:
            names.setdefault(row, c[1].replace("**", ""))
        why = c[-1] if len(c) - 1 not in (prop, rests) else ""            # the lane's own reason, verbatim (it holds the qualifiers)
        if re.search(r"unchanged", text, re.I) and row in out and " ⟵ " not in text:
            # the lane points back at its earlier wording: carry that wording along, verbatim, and all notes cited so far
            text = text + " ⟵ the earlier proposal it points to: " + out[row][0].split(" ⟵ the earlier proposal it points to: ")[-1]
            cited = sorted(set(cited) | set(out[row][1]))
        # the lane's own withdrawals: its notes-withdrawn/ folder, or "<note> withdrawn" in this line
        said = {m.lower() for m in re.findall(NOTE.pattern + r"\W{0,4}withdrawn", line, re.I)}
        cited = [n for n in cited if n.lower() not in gone and n.lower() not in said]
        out[row] = (text, cited, section, why)
    return out


def imported_notes():
    """{note stem (lower): (rating word, locked period seen)} for every imported note."""
    out = {}
    for p in glob.glob(os.path.join(EVID, "*.md")):
        b = os.path.basename(p)[:-3]
        if not re.match(r"\d+-", b):
            continue
        t = open(p).read()
        m = re.search(r"^\|\s*rating\s*\|\s*\**\s*(strong|moderate|weak|none)", t, re.I | re.M)
        lk = re.search(r"^\|\s*locked period seen[^|]*\|\s*\**\s*(yes|no)", t, re.I | re.M)
        out[b.lower()] = (m.group(1).lower() if m else "?", bool(lk and lk.group(1).lower() == "yes"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lane-a", required=True)
    ap.add_argument("--lane-b", required=True)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    rows = table_rows(a.lane_a)
    if rows != table_rows(a.lane_b):
        sys.exit("refused: the two lanes' RATINGS.md differ")
    na, nb = {}, {}
    pa, pb, imp = proposals(a.lane_a, na), proposals(a.lane_b, nb), imported_notes()
    by_row = {}
    for stem, (rating, locked) in imp.items():
        by_row.setdefault(int(stem.split("-")[0]), []).append((stem, rating, locked))
    # rows above the 2026-11-20 table: only those with a proposal or an imported note; the lane's own name for the concept
    last = len(rows)
    ca, cb = new_row_names(a.lane_a), new_row_names(a.lane_b)
    for n in sorted({r for r in list(pa) + list(pb) + list(by_row) if r > last}):
        own, other = ((ca, na), (cb, nb)) if n % 2 else ((cb, nb), (ca, na))
        name = own[0].get(n) or own[1].get(n) or other[0].get(n) or other[1].get(n) or "(concept name not found in the lanes' files)"
        rows.append((n, name, NO_OLD))
    lines, counts = [], {"from notes": 0, "old rating stands": 0, "above its notes": 0, "locked period": 0, "new rows": len(rows) - last}
    for n, concept, old in rows:
        prop = (pa if n % 2 else pb).get(n)
        have = sorted(by_row.get(n, []))
        best = max((ORDER.get(r, -1) for _, r, _ in have), default=-1)
        locked = any(l for _, _, l in have)
        flags = []
        reason = ""
        if prop:
            text, cited, section, reason = prop
            missing = [c for c in cited if c.lower() not in imp]
            first = WORD.search(text.split(" ⟵ the earlier proposal it points to: ")[-1])
            if not cited or missing:
                rating, source = old, ("2026-11-20 table" if n <= last else "new row") + " (proposal not used: " + (
                    "cites no note" if not cited else "not imported: " + ", ".join(missing)) + ")"
                counts["old rating stands"] += 1
                reason = ""
                fo = old_first(old)                                                    # "weak to moderate" counts as moderate
                if have and fo > best:
                    flags.append("above its notes"); counts["above its notes"] += 1
            else:
                rating, source = text, "evidence lane, " + section
                counts["from notes"] += 1
                if first and ORDER[first.group(1).lower()] > best:
                    flags.append("above its notes")
                    counts["above its notes"] += 1
        else:
            rating, source = old, ("2026-11-20 table" if n <= last else "new row") + " (no proposal)"
            counts["old rating stands"] += 1
            fo = old_first(old)
            if have and fo > best:
                flags.append("above its notes"); counts["above its notes"] += 1
        if locked:
            flags.append("locked period seen in a note")
            counts["locked period"] += 1
        notes = ", ".join(f"{s} ({r}{', locked period seen' if l else ''})" for s, r, l in have) or "none imported"
        lines.append(f"| {n} | {concept} | {rating} | {reason or '—'} | {notes} | {source} | {'; '.join(flags) or '—'} |")
    head = [
        "# Ratings from evidence notes (made by `gatekeeper/evidence_ratings.py`; never edited by hand)",
        "",
        "Each rating is the evidence lane's own latest wording for the row, copied verbatim, and used only when every note it cites",
        "has passed the blind checker (A23 items 10–11). The gatekeeper sets no rating. A row without such a proposal keeps the",
        "2026-11-20 table's rating; a row above that table (38 and up) then reads \"no rating\". Flags are script checks: `above its notes` = the proposal's first rating word is higher than the",
        "highest rating among the row's imported notes (also tested on a 2026-11-20 rating that stands);",
        "`locked period seen in a note` = A23 item 9's mark, shown per note. A rating's words and the lane's reason are read together:",
        "the reason carries the limits.",
        "",
        f"Imported notes: {len(imp)}. Rows: {len(rows)}; from notes: {counts['from notes']}; old rating stands: "
        f"{counts['old rating stands']}; above its notes: {counts['above its notes']}; locked-period mark: {counts['locked period']}; "
        f"rows above the 2026-11-20 table: {counts['new rows']}.",
        "",
        "| row | concept | rating (the lane's words) | the lane's reason (verbatim; it holds the qualifiers) | imported notes (their own rating) | source | script flags |",
        "|---|---|---|---|---|---|---|",
    ]
    text = "\n".join(head + lines) + "\n"
    print(next(h for h in head if h.startswith("Imported notes")))
    for l in lines:
        c = cells(l)
        print(f"{c[0]:>2} | {c[2][:70]:70} | {c[6]}")
    if not a.check:
        open(OUT, "w").write(text)
        print("written:", OUT)


if __name__ == "__main__":
    main()
