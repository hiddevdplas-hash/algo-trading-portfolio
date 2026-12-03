"""DESIGN A16 §2 (user approval 2026-11-17, "Approve the set"): daily 2y / 10y government bond yields -> research series store
(../data/series-2014-2024/rates/<CC>_<tenor>.npz: day, release_ms, value in percent). Raw files: ../data/rates/ (outside the store).

Release rule (gatekeeper 2026-11-17, A16 §2): a day's value is visible from the source's next business day at the source's time:
JP MoF 09:30 Tokyo; UK BoE 12:00 London; CA, DE, CH 23:59 local (time not stated: the later candidate). The source's next business
day = the date of the file's next observation with a value (each source's own holidays, exactly; a missing day only delays).
The last observation of a file (no next one in it) is never stored. Values released at or after 2025-01-01 00:00 UTC are cut.
Levels only. UK curves are revisable: current vintage (A14 §2.3 exception accepted by the user 2026-11-17).

  ~/.venvs/fastbt/bin/python -m tools.series.build_rates
"""
import csv, datetime as dt, hashlib, io, json, os, re, sys, zipfile
from zoneinfo import ZoneInfo

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from engine import series as S  # noqa: E402

RAW = os.path.expanduser("~/Projects/Algo Trading/data/rates")
SOURCES = {   # country: (raw file(s), zone, release hour, minute, note)
    "JP": ("jgbcme_all.csv", "Asia/Tokyo", 9, 30, "MoF JGB constant-maturity rates; 'released at 9:30 a.m. on the next business day'"),
    "UK": ("glcnominalddata.zip", "Europe/London", 12, 0, "BoE nominal spot curve (zero-coupon), 'by noon on the following business day'; revisable: current vintage"),
    "CA": ("boc_valet_2y_10y.csv", "America/Toronto", 23, 59, "Bank of Canada benchmark bond yields (Valet BD.CDN.2YR/10YR.DQ.YLD); time not stated"),
    "DE": (("bbk_bbsis_zst_r02xx.csv", "bbk_bbsis_zst_r10xx.csv"), "Europe/Berlin", 23, 59, "Bundesbank Svensson zero-coupon term structure; time not stated"),
    "CH": ("snb_rendoblid_2j_10j0.csv", "Europe/Zurich", 23, 59, "SNB Confederation spot rates (rendoblid 2J / 10J0); time not stated"),
    "AU": ("f02d.xlsx", "Australia/Sydney", 23, 59, "RBA F2 Australian Government 2 / 10 year bond (FCMYGBAG2D / FCMYGBAG10D), "
           "saved by hand by the user (RBA refuses automated requests); time not stated"),
}


def _jp(raw):
    out = {"2y": [], "10y": []}
    rows = list(csv.reader(open(os.path.join(raw, "jgbcme_all.csv"), encoding="latin-1")))
    head = rows[1]
    i2, i10 = head.index("2Y"), head.index("10Y")
    for r in rows[2:]:
        if not r or not re.match(r"\d{4}/\d{1,2}/\d{1,2}$", r[0]):
            continue
        y, m, d = map(int, r[0].split("/"))
        for k, i in (("2y", i2), ("10y", i10)):
            v = r[i].strip()
            if v not in ("", "-"):
                out[k].append((dt.date(y, m, d), float(v)))
    return out


def _xlsx_rows(blob, sheet_xml):
    x = zipfile.ZipFile(io.BytesIO(blob))
    ss = [re.sub("<[^>]+>", "", s) for s in re.findall(r"<si>(.*?)</si>", x.read("xl/sharedStrings.xml").decode(), re.S)]
    for _, body in re.findall(r'<row [^>]*r="(\d+)"[^>]*>(.*?)</row>', x.read(sheet_xml).decode(), re.S):
        row = {}
        for col, attrs, v in re.findall(r'<c r="([A-Z]+)\d+"([^>]*)>(?:<f>.*?</f>)?(?:<v>([^<]*)</v>)?', body):
            row[col] = ss[int(v)] if ('t="s"' in attrs and v) else v
        yield row


def _uk(raw):
    """Spot curve sheet ('4. spot curve') of the 2005-2015 and 2016-2024 workbooks only (the 2025+ workbook is never opened)."""
    z = zipfile.ZipFile(os.path.join(raw, "glcnominalddata.zip"))
    out = {"2y": [], "10y": []}
    for name in ("GLC Nominal daily data_2005 to 2015.xlsx", "GLC Nominal daily data_2016 to 2024.xlsx"):
        blob = z.read(name)
        x = zipfile.ZipFile(io.BytesIO(blob))
        wb = x.read("xl/workbook.xml").decode()
        rid = dict(re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wb))["4. spot curve"]
        target = dict(re.findall(r'Id="([^"]+)"[^>]*Target="([^"]+)"', x.read("xl/_rels/workbook.xml.rels").decode()))[rid]
        cols = None
        for row in _xlsx_rows(blob, "xl/" + target):
            if row.get("A") == "years:":
                cols = {k: c for c, k in row.items() if k in ("2", "10")}
                continue
            if cols is None or not re.fullmatch(r"\d+(\.0)?", row.get("A") or ""):
                continue
            d = dt.date(1899, 12, 30) + dt.timedelta(days=int(float(row["A"])))
            for k, c in (("2y", cols["2"]), ("10y", cols["10"])):
                v = (row.get(c) or "").strip()
                if v:
                    out[k].append((d, float(v)))
    return out


def _ca(raw):
    out = {"2y": [], "10y": []}
    lines = open(os.path.join(raw, "boc_valet_2y_10y.csv"), encoding="utf-8-sig").read().splitlines()
    i = lines.index('"OBSERVATIONS"')
    rd = list(csv.reader(lines[i + 1:]))
    head = rd[0]
    for r in rd[1:]:
        if len(r) < 3 or not re.match(r"\d{4}-\d{2}-\d{2}$", r[0]):
            continue
        for k, name in (("2y", "BD.CDN.2YR.DQ.YLD"), ("10y", "BD.CDN.10YR.DQ.YLD")):
            v = r[head.index(name)].strip()
            if v:
                out[k].append((dt.date.fromisoformat(r[0]), float(v)))
    return out


def _de(raw):
    out = {}
    for k, f in (("2y", "bbk_bbsis_zst_r02xx.csv"), ("10y", "bbk_bbsis_zst_r10xx.csv")):
        out[k] = []
        for line in open(os.path.join(raw, f), encoding="utf-8-sig"):
            p = line.rstrip("\n").split(",")
            if re.match(r"\d{4}-\d{2}-\d{2}$", p[0]) and p[1].strip() not in ("", "."):
                out[k].append((dt.date.fromisoformat(p[0]), float(p[1])))
    return out


def _ch(raw):
    out = {"2y": [], "10y": []}
    for r in csv.reader(open(os.path.join(raw, "snb_rendoblid_2j_10j0.csv"), encoding="utf-8-sig"), delimiter=";"):
        if len(r) == 3 and re.match(r"\d{4}-\d{2}-\d{2}$", r[0]) and r[2].strip():
            out[{"2J": "2y", "10J0": "10y"}[r[1]]].append((dt.date.fromisoformat(r[0]), float(r[2])))
    return out


def _au(raw):
    """RBA F2 'Data' sheet: series ids in the 'Series ID' row, Excel serial dates in column A."""
    x = zipfile.ZipFile(os.path.join(raw, "f02d.xlsx"))
    wb = x.read("xl/workbook.xml").decode()
    rid = dict(re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wb))["Data"]
    target = dict(re.findall(r'Id="([^"]+)"[^>]*Target="([^"]+)"', x.read("xl/_rels/workbook.xml.rels").decode()))[rid]
    out, cols = {"2y": [], "10y": []}, None
    for row in _xlsx_rows(open(os.path.join(raw, "f02d.xlsx"), "rb").read(), "xl/" + target):
        if row.get("A") == "Series ID":
            cols = {v: c for c, v in row.items() if v in ("FCMYGBAG2D", "FCMYGBAG10D")}
            continue
        if cols is None or not re.fullmatch(r"\d+(\.0)?", row.get("A") or ""):
            continue
        d = dt.date(1899, 12, 30) + dt.timedelta(days=int(float(row["A"])))
        for k, sid in (("2y", "FCMYGBAG2D"), ("10y", "FCMYGBAG10D")):
            v = (row.get(cols[sid]) or "").strip()
            if v:
                out[k].append((d, float(v)))
    return out


PARSE = {"JP": _jp, "UK": _uk, "CA": _ca, "DE": _de, "CH": _ch, "AU": _au}


def build(cc, raw=RAW, out=None):
    out = out or os.path.join(S.SERIES_ROOT, "rates")
    files, zone, hh, mm, note = SOURCES[cc]
    files = files if isinstance(files, tuple) else (files,)
    obs = PARSE[cc](raw)
    metas = []
    for tenor, rows in obs.items():
        rows = sorted(rows)
        if len({d for d, _ in rows}) != len(rows):
            raise ValueError(f"{cc} {tenor}: a day appears twice")
        keep, cut = [], 0
        for (d, v), (d_next, _) in zip(rows[:-1], rows[1:]):             # released on the next observation's date
            rel = int(dt.datetime(d_next.year, d_next.month, d_next.day, hh, mm, tzinfo=ZoneInfo(zone)).timestamp() * 1000)
            if rel >= S.RESEARCH_END_MS:
                cut += 1
                continue
            keep.append(((d - dt.date(1970, 1, 1)).days, rel, v))
        a = np.array(keep)
        os.makedirs(out, exist_ok=True)
        name = f"{cc}_{tenor}"
        np.savez_compressed(os.path.join(out, name + ".npz"), day=a[:, 0].astype(np.int32), release_ms=a[:, 1].astype(np.int64),
                            value=a[:, 2])
        meta = {"series": f"rates:{cc}:{tenor}", "source_files": [{"file": f, "bytes": os.path.getsize(os.path.join(raw, f)),
                "sha256": hashlib.sha256(open(os.path.join(raw, f), "rb").read()).hexdigest()} for f in files],
                "note": note, "release_rule": f"next observation's date {hh:02d}:{mm:02d} {zone}", "rows_read": len(rows),
                "rows_stored": len(keep), "rows_cut": cut + 1, "first_day": str(dt.date(1970, 1, 1) + dt.timedelta(days=int(a[0, 0]))),
                "last_day": str(dt.date(1970, 1, 1) + dt.timedelta(days=int(a[-1, 0]))),
                "max_release_utc": dt.datetime.fromtimestamp(int(a[:, 1].max()) / 1000, dt.timezone.utc).isoformat(),
                "vintage": "current (revisable)" if cc == "UK" else "as published (not revised by the source)"}
        json.dump(meta, open(os.path.join(out, name + ".json"), "w"), indent=1)
        metas.append(meta)
    return metas


if __name__ == "__main__":
    for c in SOURCES:
        for m in build(c):
            print(m["series"], m["rows_read"], m["rows_stored"], m["rows_cut"], m["first_day"], m["last_day"], m["max_release_utc"])
