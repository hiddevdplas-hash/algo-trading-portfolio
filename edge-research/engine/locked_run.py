"""The locked run of one basket, as its own process (DESIGN A22 item 13, A23 item 7). Started only by
engine.portfolio.locked_open, which sets EDGE_LOCKED after its guards have passed; this module refuses to do anything when the
locked mode is off.

  EDGE_LOCKED='{...}' python -m engine.locked_run baskets/BASKET-NN.json [--workers N]

It validates the job (portfolio.check_locked_job: the guards again, the judged row, G2, one open, the engine hash, the locked
rate and news files), runs every member on the locked store through the runner's own work units, in memory, and appends one
'locked' row to ledger-portfolio/. It prints that row without its sealed-file list: basket-level figures only.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from engine import locked as LK, portfolio as PF, runner as R  # noqa: E402


def main(argv=None, require_committed=True):
    if not LK.active():
        raise SystemExit("the locked run mode is off: this runs only from engine.portfolio.locked_open")
    ap = argparse.ArgumentParser()
    ap.add_argument("basket_file")
    ap.add_argument("--workers", type=int, default=R.WORKERS)
    a = ap.parse_args(argv)
    job = R.validate({"lane": PF.LANE, "stage": PF.STAGE_LOCKED, "basket_file": a.basket_file}, require_committed)
    job["job_id"] = "JL" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    d = os.path.join(R.QUEUE, "running")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, job["job_id"] + ".json")
    json.dump(job, open(path, "w"), indent=1)
    done = R._run_claimed([(path, job)], a.workers, lambda s: print(s, file=sys.stderr, flush=True))
    row = next((r for r in PF.read() if r.get("job_id") == job["job_id"]), None)
    if not done or row is None:
        raise SystemExit("the locked run failed: no row was written (see queue/failed)")
    print(json.dumps({k: v for k, v in row.items() if k != "sealed"}, sort_keys=True))
    return row


if __name__ == "__main__":
    main()
