"""DESIGN A14 §2 (user approval 2026-11-17; files saved by hand from FRED): DGS3MO / DGS2 / DGS10 daily yields
(../data/vix-yields/<NAME>.csv, raw) -> research series store (../data/series-2014-2024/dgs/<NAME>.npz): day, release_ms (the next
US business day 16:30 New York: engine.series.dgs_release_ms; later candidate), value (percent). Blank / '.' values (holidays)
are skipped. Values released at or after 2025-01-01 00:00 UTC are never stored. Not revised after publication (H.15).

  ~/.venvs/fastbt/bin/python -m tools.series.build_dgs
"""
import csv, datetime as dt, hashlib, json, os, sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from engine import series as S  # noqa: E402

RAW = os.path.expanduser("~/Projects/Algo Trading/data/vix-yields")


def build(name, raw=RAW, out=None):
    out = out or os.path.join(S.SERIES_ROOT, "dgs")
    p = os.path.join(raw, f"{name}.csv")
    rows, n, cut, blank = [], 0, 0, 0
    with open(p, newline="", encoding="utf-8-sig") as fh:
        rd = csv.reader(fh)
        header = [h.strip() for h in next(rd)]
        if len(header) != 2 or header[1] != name or header[0].lower() not in ("date", "observation_date"):
            raise ValueError(f"{p}: columns {header}")
        for row in rd:
            if not row:
                continue
            n += 1
            d = dt.date.fromisoformat(row[0].strip())
            v = row[1].strip()
            if v in ("", "."):
                blank += 1
                continue
            rel = S.dgs_release_ms(d)
            if rel >= S.RESEARCH_END_MS:
                cut += 1
                continue
            rows.append(((d - dt.date(1970, 1, 1)).days, rel, float(v)))
    rows.sort()
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError(f"{name}: a day appears twice")
    a = np.array(rows)
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(os.path.join(out, name + ".npz"), day=a[:, 0].astype(np.int32), release_ms=a[:, 1].astype(np.int64),
                        value=a[:, 2])
    meta = {"series": name, "source": os.path.basename(p), "bytes": os.path.getsize(p),
            "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(), "rows_read": n, "rows_stored": len(rows),
            "rows_blank": blank, "rows_cut": cut, "cut_rule": "release_ms >= 2025-01-01 00:00 UTC",
            "release_rule": "next US business day 16:30 New York (later candidate)", "revised": "no (H.15)",
            "first_day": str(dt.date(1970, 1, 1) + dt.timedelta(days=int(a[0, 0]))),
            "max_release_utc": dt.datetime.fromtimestamp(int(a[:, 1].max()) / 1000, dt.timezone.utc).isoformat()}
    json.dump(meta, open(os.path.join(out, name + ".json"), "w"), indent=1)
    return meta


if __name__ == "__main__":
    for nm in S.DGS_NAMES:
        m = build(nm)
        print(nm, m["bytes"], m["rows_read"], m["rows_stored"], m["rows_blank"], m["rows_cut"], m["first_day"], m["max_release_utc"])
