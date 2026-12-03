"""2025+ spread statistics for cost measurement only (DESIGN addendum A2). Engine owner only.

Reads FTMO and IC ticks for XAGUSD, EU50 / STOXX50, JP225, Brent and WTI over 2025-07-01 -> 2026-10-31 (FTMO's history for them starts
2025-06) and keeps **only spreads**: each chunk is reduced to (spread in bp of mid, spread in points, New York hour) at once and its prices
are discarded. Output: data-checks/spreads-2025-26.json with medians and percentiles, overall and per New York hour, and tick counts.
Never outputs prices, returns, ranges, volatility or charts.

  ~/.venvs/fastbt/bin/python -m engine.spread_2025
"""
import json
import os
from datetime import datetime, timezone

import numpy as np

from engine.timeutil import ny_offset_ms

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "data-checks", "spreads-2025-26.json")
IC_RAW = os.path.expanduser("~/cAlgo/Exports/fastbt-ic-tick")
FTMO_RAW = (os.path.expanduser("~/cAlgo/Exports/fastbt-ftmo-tick"), os.path.expanduser("~/cAlgo/Exports/fastbt"))
PAIRS = {"XAGUSD": "XAGUSD", "STOXX50": "EU50.cash", "JP225": "JP225.cash", "XBRUSD": "UKOIL.cash", "XTIUSD": "USOIL.cash"}
START = int(datetime(2025, 7, 1, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp() * 1000)     # exclusive
QS = (0.25, 0.5, 0.75, 0.95)


def _folder(roots, symbol):
    """The export folder of `symbol` with the most ticks (several may exist, e.g. a thin 2020 UKOIL export next to the
    2025 tick export); folders marked _broken are skipped."""
    best = None
    for root in roots:
        if not os.path.isdir(root):
            continue
        for d in sorted(os.listdir(root)):
            p = os.path.join(root, d)
            mp = os.path.join(p, "meta.json")
            if d.endswith("_broken") or not os.path.isfile(mp):
                continue
            m = json.load(open(mp, encoding="utf-8-sig"))
            if m["symbol"] == symbol and (best is None or int(m["tick_count"]) > best[0]):
                best = (int(m["tick_count"]), p)
    if best is None:
        raise FileNotFoundError(symbol)
    return best[1]


def spreads_only(folder, chunksize=10_000_000):
    """(spread bp, spread points, NY hour) for ticks in [START, END); prices never leave this function."""
    import pandas as pd
    meta = json.load(open(os.path.join(folder, "meta.json"), encoding="utf-8-sig"))
    point = float(meta["tick_size"])
    bp, pts, hr, crossed = [], [], [], 0
    for c in pd.read_csv(os.path.join(folder, "ticks.csv.gz"), compression="gzip", comment="B", usecols=["time_ms", "bid", "ask"],
                         dtype={"time_ms": np.int64, "bid": float, "ask": float}, chunksize=chunksize):
        t = c["time_ms"].values
        k = (t >= START) & (t < END)
        if k.any():
            b, a, tk = c["bid"].values[k], c["ask"].values[k], t[k]
            ok = a >= b
            crossed += int((~ok).sum())
            sp = (a - b)[ok]
            bp.append((sp / ((a + b) / 2)[ok] * 1e4).astype(np.float32))
            pts.append(np.rint(sp / point).astype(np.int32))
            hr.append((((tk + ny_offset_ms(tk)) // 3_600_000) % 24)[ok].astype(np.int8))
            del b, a
        if len(t) and t[-1] >= END:
            break
    if not bp:
        return None
    return np.concatenate(bp), np.concatenate(pts), np.concatenate(hr), crossed


def stats(bp, pts, hr):
    def q(x):
        return [round(float(v), 4) for v in np.quantile(x, QS)] if len(x) else None
    return {"n": int(len(bp)), "bp_q25_50_75_95": q(bp), "points_q25_50_75_95": q(pts),
            "by_ny_hour": [{"h": h, "n": int((hr == h).sum()), "bp_q25_50_75_95": q(bp[hr == h]),
                            "points_q25_50_75_95": q(pts[hr == h])} for h in range(24)]}


def main():
    out = {"_about": "DESIGN A2: spread statistics only, 2025-07-01 -> 2026-10-31, crossed ticks left out. bp = spread / mid x 1e4; "
                     "points = spread / the symbol's tick size. No prices, returns or ranges.",
           "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "symbols": {}}
    for ic_sym, ft_sym in PAIRS.items():
        row = {}
        for venue, folder in (("ic", _folder([IC_RAW], ic_sym)), ("ftmo", _folder(FTMO_RAW, ft_sym))):
            r = spreads_only(folder)
            if r is None:
                row[venue] = {"status": "no ticks in window", "folder": os.path.basename(folder)}
                continue
            bp, pts, hr, crossed = r
            row[venue] = dict(stats(bp, pts, hr), folder=os.path.basename(folder), crossed_dropped=crossed)
            del bp, pts, hr
        out["symbols"][ic_sym] = row
        print(ic_sym, {v: row[v].get("bp_q25_50_75_95") for v in row}, flush=True)
    json.dump(out, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
