"""IC watch list (DESIGN A12): real screen / amber rows that would be green on IC's costs but are not on FTMO's.
Information only: reads existing trade files, writes gatekeeper/IC-WATCH.md; no runner job, no ledger row, nothing counts toward k.

  ~/.venvs/fastbt/bin/python gatekeeper/ic_watch.py
"""
import os
import sys
from datetime import datetime, timezone
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import pipeline as P, ideas

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "gatekeeper", "IC-WATCH.md")


def ic_check(row):
    log = ideas.load_row(row, ["M0"])["M0"]
    ftmo, ic = log["r_net_ftmo"].astype(float), log["r_net_ic"].astype(float)
    z = {"trades": len(ftmo), "ftmo_r": float(ftmo.mean()) if len(ftmo) else None, "ftmo_t": P.tstat(ftmo),
         "ic_r": float(ic.mean()) if len(ic) else None, "ic_t": P.tstat(ic), "ftmo_green": P.is_green(ftmo), "ic_green": P.is_green(ic)}
    sl = P.slices(log) if len(ic) else {}
    z["ic_only_slices"] = [k for k, m in sl.items() if P.is_green(ic[m]) and not P.is_green(ftmo[m])]
    return z


def main():
    rows = [r for r in P.read_ledger() if P.is_real(r) and (r.get("stage") == "screen" or str(r.get("stage", "")).startswith("amber-V"))]
    lines = ["# IC watch list (DESIGN A12): information only", "",
             "Real screen and amber rows that would be **green on IC's costs but not on FTMO's** (the §6.3 green test: ≥ +0.05 R a trade, "
             "t ≥ 2.0, ≥ 150 trades, M0). Note on every entry: *edge in the market, not deployable at FTMO costs.* Nothing here advances, "
             "and nothing here counts toward k. IC numbers are approximate (trades simulated with FTMO's spread).", "",
             f"Built {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC from {len(rows)} real screen / amber rows.", "",
             "| idea | stage / route | test | trades | FTMO R / trade | FTMO t | IC R / trade | IC t | IC-only green slices |",
             "|---|---|---|---|---|---|---|---|---|"]
    n = 0
    for r in sorted(rows, key=lambda r: r["test_id"]):
        z = ic_check(r)
        whole = z["ic_green"] and not z["ftmo_green"]
        if not (whole or (not z["ftmo_green"] and z["ic_only_slices"])):
            continue
        n += 1
        lines.append(f"| {r['idea_id']} | {r['stage']} / {P.route_of(r)} | {r['test_id']} | {z['trades']} | {z['ftmo_r']:+.4f} | "
                     f"{z['ftmo_t']:.2f} | {z['ic_r']:+.4f} | {z['ic_t']:.2f}{' (green)' if whole else ''} | "
                     f"{', '.join(z['ic_only_slices']) or '—'} |")
    if not n:
        lines.append("| — | | | | | | | | |")
    open(OUT, "w").write("\n".join(lines) + "\n")
    print(f"{n} entries -> {OUT}")


if __name__ == "__main__":
    main()
