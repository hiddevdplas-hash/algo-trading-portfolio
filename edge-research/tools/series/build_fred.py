"""DESIGN A14 §2 / A16 §2 (user approval 2026-11-17; files saved by hand from FRED): FRED series -> research series store
(../data/series-2014-2024/fred/<ID>.npz: day, release_ms, value). Raw files: ../data/rates/<ID>.csv (outside the store).

Release rules (gatekeeper 2026-11-17; the later candidate where unsure; US federal holidays and closures as engine.series.closed):
  DFII10, T10YIE   daily (H.15): the next US business day 16:30 New York (as dgs:)
  DTWEXBGS         daily values published weekly (H.10, Mondays): the first US business day after the value's Mon-Fri week,
                   16:30 New York. Current vintage (revisable).
  WALCL            weekly Wednesday level (H.4.1, Thursdays): the next US business day after the Wednesday, 16:30 New York.
                   Current vintage.
Blank values are skipped. Values released at or after 2025-01-01 00:00 UTC are cut. Levels only.
BAMLH0A0HYM2 is not built: FRED serves it from 2023-11-20 only (ICE licensing), so it can't cover 2014-11 -> 2024-12.

  ~/.venvs/fastbt/bin/python -m tools.series.build_fred
"""
import csv, datetime as dt, hashlib, json, os, sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from engine import series as S  # noqa: E402

RAW = os.path.expanduser("~/Projects/Algo Trading/data/rates")


def _daily(d):
    return S.ny_ms(S.next_business(d), 16, 30)


def _h10(d):
    fri = d + dt.timedelta(days=(4 - d.weekday()) % 7)
    return S.ny_ms(S.next_business(fri), 16, 30)


def _h41(d):
    return S.ny_ms(S.next_business(d), 16, 30)


RULES = {"DFII10": (_daily, "next US business day 16:30 New York (H.15)", "as published"),
         "T10YIE": (_daily, "next US business day 16:30 New York (H.15)", "as published"),
         "DTWEXBGS": (_h10, "first US business day after the value's week, 16:30 New York (H.10 Mondays)", "current (revisable)"),
         "WALCL": (_h41, "next US business day after the Wednesday, 16:30 New York (H.4.1 Thursdays)", "current (revisable)")}


def build(sid, raw=RAW, out=None):
    out = out or os.path.join(S.SERIES_ROOT, "fred")
    rule, text, vintage = RULES[sid]
    p = os.path.join(raw, f"{sid}.csv")
    rows, n, blank, cut = [], 0, 0, 0
    with open(p, newline="", encoding="utf-8-sig") as fh:
        rd = csv.reader(fh)
        header = [h.strip() for h in next(rd)]
        if header != ["observation_date", sid] and header != ["DATE", sid]:
            raise ValueError(f"{p}: columns {header}")
        for r in rd:
            if not r:
                continue
            n += 1
            d = dt.date.fromisoformat(r[0].strip())
            v = r[1].strip()
            if v in ("", "."):
                blank += 1
                continue
            rel = rule(d)
            if rel >= S.RESEARCH_END_MS:
                cut += 1
                continue
            rows.append(((d - dt.date(1970, 1, 1)).days, rel, float(v)))
    rows.sort()
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError(f"{sid}: a day appears twice")
    a = np.array(rows)
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(os.path.join(out, sid + ".npz"), day=a[:, 0].astype(np.int32), release_ms=a[:, 1].astype(np.int64),
                        value=a[:, 2])
    meta = {"series": f"fred:{sid}", "source": os.path.basename(p), "bytes": os.path.getsize(p),
            "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(), "rows_read": n, "rows_stored": len(rows),
            "rows_blank": blank, "rows_cut": cut, "release_rule": text, "vintage": vintage,
            "first_day": str(dt.date(1970, 1, 1) + dt.timedelta(days=int(a[0, 0]))),
            "last_day": str(dt.date(1970, 1, 1) + dt.timedelta(days=int(a[-1, 0]))),
            "max_release_utc": dt.datetime.fromtimestamp(int(a[:, 1].max()) / 1000, dt.timezone.utc).isoformat()}
    json.dump(meta, open(os.path.join(out, sid + ".json"), "w"), indent=1)
    return meta


if __name__ == "__main__":
    for s in RULES:
        m = build(s)
        print(m["series"], m["bytes"], m["rows_read"], m["rows_stored"], m["rows_blank"], m["rows_cut"], m["first_day"],
              m["last_day"], m["max_release_utc"])
