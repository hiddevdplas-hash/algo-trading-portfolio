"""The way mining rows are written from now on (sweep 1's judge-full and G2 rows): the pinned runner's mining batches, then one
line per ledger-mining file in MAIN's `mining/LEDGER-HASHES.md` (DESIGN A15 §2; the sceptic's condition 1 of 2026-11-23: no hash
line was written during the sweep, 17-23 Nov, because nothing called `mining.ledger_hashes`). Engine owner.

Run from the PINNED checkout (engine and runner code from the pin; queue, ledgers, runs and the hash record in main):

  cd "<pin>" && EDGE_DATA_REPO="<main Edge Research folder>" ~/.venvs/fastbt/bin/python "<main>/mining/run_mining.py"
  ... "<main>/mining/run_mining.py" --hashes-only        (no batch: audit and record only, e.g. once a day)

Before a batch and again after it, the record is audited: every recorded (bytes, SHA-256) must still equal the file cut to that
length (append-only). The hashes are recorded even when a batch stops with an error. Prints counts only.
"""
import argparse
import os
import sys
from datetime import datetime

if os.getcwd() not in sys.path:
    sys.path.insert(0, os.getcwd())                                   # engine/ comes from the checkout this is run in

from engine import mining as MN                                       # noqa: E402


def record_hashes(main):
    """Audit the existing record, then append one line per ledger-mining file. Returns the number of lines written."""
    ledger, out = os.path.join(main, "ledger-mining"), os.path.join(main, "mining", "LEDGER-HASHES.md")
    if os.path.isfile(out):
        bad = MN.audit_hashes(ledger, out)
        if bad:
            raise ValueError(f"ledger-mining no longer matches LEDGER-HASHES.md: {bad}")
    return len(MN.ledger_hashes(ledger, out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--hashes-only", action="store_true")
    a = ap.parse_args()
    main = os.environ["EDGE_DATA_REPO"]
    done = 0
    try:
        if not a.hashes_only:
            from engine import runner as R
            if os.path.realpath(R.DATA) != os.path.realpath(main):
                raise ValueError("the runner's data folder is not EDGE_DATA_REPO")
            record_hashes(main)                                       # the state before the batch is on record first
            while True:
                n = R.run_batch(a.workers, log=lambda s: None, mining=True)
                if not n:
                    break
                done += n
    finally:
        lines = record_hashes(main)
        print(datetime.now().strftime("%H:%M:%S"), f"mining rows written: {done}; ledger hash lines recorded: {lines}")
