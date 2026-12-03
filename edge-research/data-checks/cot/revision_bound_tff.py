"""DESIGN A30 item 4 (A14 §2.3(a) for TFF): bound the revision size of the CFTC Traders in Financial Futures report, futures only,
for the three columns IDEA-0003 uses (Asset_Mgr_Positions_Long_All, Asset_Mgr_Positions_Short_All, Open_Interest_All) on the five
markets 099741 (Euro FX), 096742 (British pound), 232741 (Australian dollar), 097741 (Japanese yen), 090741 (Canadian dollar).
Method = the Legacy check's (revision_bound.py): CFTC's Historical Viewable archive pages (TFF futures only = financial_lf<mmddyy>.htm,
as listed on CFTC's per-date Historical Viewable pages) are point-in-time copies when their Last-Modified is within 7 days of the
release (engine.series rule); compare their values with the stored history (current vintage). One page at a time, 3 s apart.
Sample (fixed before any comparison): the Legacy check's Feb / Jun / Oct grid (first as-of on or after the 1st), 2018-06 -> 2023-10,
every other date = 9 pages x 5 markets = 45 market-weeks.
Usage: python -I revision_bound_tff.py <worktree> <out.json>"""
import datetime as dt, email.utils, json, re, subprocess, sys, time
W, OUT = sys.argv[1:3]
sys.path.insert(0, W)
from engine import series as S

z = S._load("cot", "tff")
cols = list(z["cols"])
WANT = ["Asset_Mgr_Positions_Long_All", "Asset_Mgr_Positions_Short_All", "Open_Interest_All"]
MARKETS = {"099741": "Euro FX", "096742": "British pound", "232741": "Australian dollar", "097741": "Japanese yen",
           "090741": "Canadian dollar"}
PREFIX = "financial_lf"
# page "Positions" line: Dealer L S Spr, Asset Mgr L S Spr, Lev Money L S Spr, Other Rept L S Spr, Nonreportable L S
POS_AM_LONG, POS_AM_SHORT = 3, 4
asofs = sorted({int(d) for d in z["asof_day"][z["code"] == "099741"]})
grid = [(y, m) for y in range(2018, 2024) for m in (2, 6, 10) if (2018, 6) <= (y, m) <= (2023, 10)]
pick = []
for y, m in grid[::2]:
    t = (dt.date(y, m, 1) - dt.date(1970, 1, 1)).days
    pick.append(min(a for a in asofs if a >= t))
D0 = dt.date(1970, 1, 1)


def fetch(d):
    url = f"https://www.cftc.gov/sites/default/files/files/dea/cotarchives/{d.year}/futures/{PREFIX}{d:%m%d%y}.htm"
    r = subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "--max-time", "40", "-D", "-", url], capture_output=True, text=True,
                       encoding="latin-1")
    lm = re.findall(r"(?im)^last-modified:\s*(.+?)\s*$", r.stdout)
    code = re.findall(r"(?im)^HTTP/\S+\s+(\d+)", r.stdout)
    return url, (code[-1] if code else None), (lm[-1] if lm else None), r.stdout


def page_asof(text):
    m = re.search(r"Futures Only Positions as of\s+([A-Za-z]+ \d{1,2}, \d{4})", text)
    return dt.datetime.strptime(m.group(1), "%B %d, %Y").date() if m else None


def parse(text, code):
    """(14 position numbers, open interest) of one market's block, or None."""
    i = text.find(f"CFTC Code #{code}")
    if i < 0:
        return None
    blk = text[i:i + 1500]
    oi = re.search(r"Open Interest is\s+([\d,]+)", blk)
    pos = re.search(r"Positions\s*\n\s*([-\d,.\s]+?)\n", blk)
    if not oi or not pos:
        return None
    nums = [0 if x == "." else int(x.replace(",", "")) for x in pos.group(1).split()]
    return (nums, int(oi.group(1).replace(",", ""))) if len(nums) == 14 else None


res = []
for a in pick:
    d = D0 + dt.timedelta(days=a)
    url, http, lm, text = fetch(d)
    rel = dt.datetime.fromtimestamp(S.cot_release_ms(d) / 1000, dt.timezone.utc)
    lmd = email.utils.parsedate_to_datetime(lm) if lm else None
    lag = None if lmd is None else (lmd - rel).total_seconds() / 86400
    pit = lag is not None and abs(lag) <= 7
    pa = page_asof(text)
    for c in MARKETS:
        p = parse(text, c)
        page = None if p is None else [p[0][POS_AM_LONG], p[0][POS_AM_SHORT], p[1]]
        # parse integrity: open interest = longs + spreads of the four reportable groups + nonreportable long
        oi_identity = None if p is None else sum(p[0][k] for k in (0, 2, 3, 5, 6, 8, 9, 11, 12)) == p[1]
        m = (z["code"] == c) & (z["asof_day"] == a)
        hist = [float(x) for x in z["values"][m][0][[cols.index(w) for w in WANT]]] if m.any() else None
        diff = None if page is None or hist is None else [int(h - q) for h, q in zip(hist, page)]
        rel_f = None if diff is None else [abs(x) / max(1.0, q) for x, q in zip(diff, page)]
        res.append({"market": MARKETS[c], "code": c, "asof": str(d), "page_asof": None if pa is None else str(pa),
                    "url": url, "http": http, "last_modified": lm, "release_utc": rel.strftime("%Y-%m-%d %H:%M"),
                    "lm_minus_release_days": None if lag is None else round(lag, 3), "point_in_time": pit,
                    "page_positions_line": None if p is None else p[0], "oi_identity_ok": oi_identity,
                    "fields": WANT, "page_values": page, "history_values": hist, "diff": diff, "rel_diff": rel_f,
                    "max_rel_diff": None if rel_f is None else max(rel_f)})
    print(d, http, lm, pit, pa == d, [r["diff"] for r in res[-len(MARKETS):]], flush=True)
    time.sleep(3)

ok = [r for r in res if r["diff"] is not None and r["page_asof"] == r["asof"] and r["oi_identity_ok"]]
pit = [r for r in ok if r["point_in_time"]]
markets = sorted({r["code"] for r in pit})
usable = len(pit) >= 30 and len(markets) >= 4
max_f = {w: max((r["rel_diff"][j] for r in pit), default=None) for j, w in enumerate(WANT)}
largest = max((v for v in max_f.values() if v is not None), default=None)
summary = {"pages": len(pick), "comparisons": len(res), "parsed_and_checked": len(ok), "point_in_time_comparisons": len(pit),
           "point_in_time_markets": markets, "with_any_difference": sum(1 for r in pit if any(r["diff"])),
           "max_rel_diff_per_field": max_f, "fields": WANT,
           "rule": "A30 item 4: usable if >= 30 point-in-time market-week comparisons across >= 4 of the 5 markets",
           "verdict": "usable" if usable else "not usable", "bound": (largest if usable else None)}
json.dump({"summary": summary, "rows": res}, open(OUT, "w"), indent=1)
print(json.dumps(summary, indent=1))
