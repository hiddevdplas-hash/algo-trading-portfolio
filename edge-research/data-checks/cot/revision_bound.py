"""DESIGN A14 §2.3(a): bound the COT revision size. CFTC's archived weekly report pages (Historical Viewable) whose Last-Modified is
within 7 days of the release are point-in-time copies; compare their legacy futures-only commitments with the stored history
(current vintage). One page at a time, 3 s apart. Usage: python revbound.py <worktree> <out.json>"""
import datetime as dt, email.utils, json, re, subprocess, sys, time
import numpy as np
W, OUT = sys.argv[1:3]
sys.path.insert(0, W)
from engine import series as S

z = S._load("cot", "legacy")
cols = list(z["cols"])
WANT = ["Open Interest (All)", "Noncommercial Positions-Long (All)", "Noncommercial Positions-Short (All)",
        "Noncommercial Positions-Spreading (All)", "Commercial Positions-Long (All)", "Commercial Positions-Short (All)",
        " Total Reportable Positions-Long (All)", "Total Reportable Positions-Short (All)",
        "Nonreportable Positions-Long (All)", "Nonreportable Positions-Short (All)"]
WANT = [next(c for c in cols if c.strip() == w.strip()) for w in WANT]
PAGES = {"deacmesf": ["099741", "097741", "13874A", "096742", "232741"], "deanymesf": ["067651"], "deacmxsf": ["088691"]}
asofs = sorted({int(d) for d in z["asof_day"]})
pick = []
for y in range(2014, 2025):
    for m in (2, 6, 10):
        t = (dt.date(y, m, 1) - dt.date(1970, 1, 1)).days
        pick.append(min(a for a in asofs if a >= t))
plan = [("deacmesf", a) for a in pick] + [(p, a) for p in ("deanymesf", "deacmxsf") for a in pick[1::6]]


def fetch(prefix, d):
    url = f"https://www.cftc.gov/sites/default/files/files/dea/cotarchives/{d.year}/futures/{prefix}{d:%m%d%y}.htm"
    r = subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "--max-time", "40", "-D", "-", url], capture_output=True, text=True,
                       encoding="latin-1")
    head, _, body = r.stdout.rpartition("\r\n\r\n") if "\r\n\r\n" in r.stdout else ("", "", r.stdout)
    lm = re.findall(r"(?im)^last-modified:\s*(.+?)\s*$", r.stdout)
    code = re.findall(r"(?im)^HTTP/\S+\s+(\d+)", r.stdout)
    return url, (code[-1] if code else None), (lm[-1] if lm else None), r.stdout


def parse(text, code):
    i = text.find(f"Code-{code}")
    if i < 0:
        return None
    blk = text[i:i + 2500]
    oi = re.search(r"OPEN INTEREST:\s*([\d,]+)", blk)
    com = re.search(r"COMMITMENTS\s*\n\s*([-\d,\s]+?)\n", blk)
    if not oi or not com:
        return None
    nums = [int(x.replace(",", "")) for x in com.group(1).split()]
    return [int(oi.group(1).replace(",", ""))] + nums[:9] if len(nums) >= 9 else None


res = []
for prefix, a in plan:
    d = dt.date(1970, 1, 1) + dt.timedelta(days=a)
    url, code, lm, text = fetch(prefix, d)
    rel = dt.datetime.fromtimestamp(S.cot_release_ms(d) / 1000, dt.timezone.utc)
    lmd = email.utils.parsedate_to_datetime(lm) if lm else None
    pit = lmd is not None and abs((lmd - rel).total_seconds()) <= 7 * 86400
    for c in PAGES[prefix]:
        page = parse(text, c)
        m = (z["code"] == c) & (z["asof_day"] == a)
        hist = [float(x) for x in z["values"][m][0][[cols.index(w) for w in WANT]]] if m.any() else None
        diff = None if page is None or hist is None else [int(h - p) for h, p in zip(hist, page)]
        rel_err = None if diff is None else max(abs(x) / max(1.0, p) for x, p in zip(diff, page))
        res.append({"page": prefix, "asof": str(d), "code": c, "http": code, "last_modified": lm, "point_in_time": pit,
                    "page_values": page, "history_values": hist, "diff": diff, "max_rel_diff": rel_err})
    print(prefix, d, code, lm, pit, [r["max_rel_diff"] for r in res[-len(PAGES[prefix]):]], flush=True)
    time.sleep(3)
pit = [r for r in res if r["point_in_time"] and r["diff"] is not None]
summary = {"pages": len(plan), "comparisons": len(res), "point_in_time_comparisons": len(pit),
           "identical": sum(1 for r in pit if not any(r["diff"])),
           "max_abs_rel_diff": max((r["max_rel_diff"] for r in pit), default=None),
           "fields": [w.strip() for w in WANT]}
json.dump({"summary": summary, "rows": res}, open(OUT, "w"), indent=1)
print(json.dumps(summary, indent=1))
