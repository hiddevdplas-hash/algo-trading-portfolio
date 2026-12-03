"""Completeness check of FTMO FastBtExport folders, **timestamps only** (no prices are parsed: most of these files are 2025+).

Per folder: tick rows vs meta.json tick_count, ticks per month, bar-close markers vs bar_close_count, time order, first / last tick, holes over 4 days,
and the files present. Output: data-checks/ftmo-exports.json.

  ~/.venvs/fastbt/bin/python -m tools.datacheck.ftmo_export_check [folders ...]     (default: every folder in ~/cAlgo/Exports/fastbt/)
"""
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "data-checks", "ftmo-exports.json")
FILES = {"ticks.csv.gz", "meta.json", "bars_m1.csv.gz", "bars_m5.csv.gz", "bars_m10.csv.gz", "bars_m15.csv.gz", "bars_m30.csv.gz",
         "bars_h1.csv.gz", "bars_h2.csv.gz", "bars_h4.csv.gz"}


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")


def check(folder):
    meta = json.load(open(os.path.join(folder, "meta.json"), encoding="utf-8-sig"))
    rows = markers = backwards = 0
    first = last = None
    holes = []
    prev = None
    per_month = {}
    for c in pd.read_csv(os.path.join(folder, "ticks.csv.gz"), compression="gzip", usecols=[0], names=["t"], header=0,
                         dtype=str, chunksize=10_000_000):
        s = c["t"].values
        mk = s == "B"
        markers += int(mk.sum())
        t = s[~mk].astype(np.int64)
        if not len(t):
            continue
        rows += len(t)
        ym, cnt = np.unique(t.astype("datetime64[ms]").astype("datetime64[M]").astype(str), return_counts=True)
        for k, v in zip(ym, cnt):
            per_month[k] = per_month.get(k, 0) + int(v)
        if prev is not None:
            t_all = np.concatenate([[prev], t])
        else:
            t_all = t
            first = int(t[0])
        d = np.diff(t_all)
        backwards += int((d < 0).sum())
        for i in np.flatnonzero(d > 4 * 86_400_000):
            holes.append([utc(int(t_all[i])), utc(int(t_all[i + 1])), round(float(d[i]) / 3_600_000, 1)])
        prev = int(t[-1])
        last = prev
    present = set(os.listdir(folder))
    return {"folder": os.path.basename(folder), "symbol": meta["symbol"], "rows": rows, "meta_ticks": int(meta["tick_count"]),
            "markers": markers, "meta_bars": int(meta["bar_close_count"]), "backwards": backwards,
            "first": utc(first) if first else None, "last": utc(last) if last else None, "holes_over_4_days": holes,
            "ticks_per_month": per_month,
            "missing_files": sorted(FILES - present) + ([] if any(f.startswith("chart_") for f in present) else ["chart_*"]),
            "ok": rows == int(meta["tick_count"]) and backwards == 0 and not (FILES - present),
            "checked_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")}


def main(argv):
    root = os.path.expanduser("~/cAlgo/Exports/fastbt")
    folders = argv or [os.path.join(root, d) for d in sorted(os.listdir(root))
                       if os.path.isfile(os.path.join(root, d, "meta.json"))]
    res = [check(f) for f in folders]
    json.dump(res, open(OUT, "w"), indent=1)
    for r in res:
        print(("OK  " if r["ok"] else "BAD ") + f"{r['folder']}: {r['rows']:,} / {r['meta_ticks']:,} ticks, {r['first']} -> {r['last']}, "
              f"backwards {r['backwards']}, holes {len(r['holes_over_4_days'])}, missing {r['missing_files']}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
