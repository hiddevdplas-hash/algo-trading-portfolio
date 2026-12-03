"""DESIGN A15 §1.4, mining/SPEC.md §10.1: the seeded sample of 50 compiled rules for the look-ahead reviewer, drawn from the bound list.

    ~/.venvs/fastbt/bin/python -m mining.review_sample          # writes mining/review-sample.json

Seed 9375309906280918020 = first 8 bytes (big-endian) of SHA-256("Edge Research A15 mining sweep 1: review sample").
Method: numpy Generator(PCG64(seed)).choice(50000, 50, replace=False) over the list's draw order (index 0 = M00001). Each sampled
rule is given with its exact job (engine.mining.job_for, stage screen), i.e. what the runner will run.
"""
import hashlib
import json

import numpy as np

from engine import mining as MI

REVIEW_SEED = 9375309906280918020
N_SAMPLE = 50


def main():
    assert REVIEW_SEED == int.from_bytes(hashlib.sha256(b"Edge Research A15 mining sweep 1: review sample").digest()[:8], "big")
    meta, rules = MI.bound()
    ids = sorted(rules)                                  # M00001 ... M50000 = draw order
    idx = np.random.Generator(np.random.PCG64(REVIEW_SEED)).choice(len(ids), N_SAMPLE, replace=False)
    picked = [ids[int(i)] for i in idx]
    out = {"seed": REVIEW_SEED, "method": "numpy Generator(PCG64(seed)).choice(50000, 50, replace=False) over M00001..M50000",
           "numpy": np.__version__, "list_sha256": meta["list_sha256"], "ids_in_draw_order_of_the_sample": picked,
           "rules": [{"rule_id": r, "def_hash": rules[r][0], "job": MI.job_for(r, rules[r][1])} for r in sorted(picked)]}
    with open("mining/review-sample.json", "w") as f:
        json.dump(out, f, indent=1)
    fams = {}
    for r in picked:
        fams[rules[r][1]["family"]] = fams.get(rules[r][1]["family"], 0) + 1
    print(json.dumps({"ids": sorted(picked), "families": fams}))


if __name__ == "__main__":
    main()
