"""Mining null, SPEC section 9: 60 sign-flipped replicates over the sweep's 50,000 compact files. Run from the PINNED checkout."""
import sys, os, json, glob, time, hashlib
from datetime import datetime, timezone
sys.path.insert(0, ".")
from engine import mining as MN
from engine import hash as H

if __name__ == "__main__":
    main = os.environ["EDGE_DATA_REPO"]
    b = json.load(open("mining/BOUND.json"))                       # the pin's own bound file
    assert json.load(open(os.path.join(main, "mining/BOUND.json"))) == b, "BOUND.json differs between pin and main"
    paths = sorted(glob.glob(os.path.join(main, "runs/mining/2026-11-*/M*/compact.npz")))
    ids = [os.path.basename(os.path.dirname(p)) for p in paths]
    assert len(paths) == 50000 and len(set(ids)) == 50000, len(paths)
    eh = H.engine_hash() if hasattr(H, "engine_hash") else None
    assert eh in (None, b["engine_hash"]), (eh, b["engine_hash"])
    t = time.time()
    out = MN.null_run(paths, b["null_seed"], b["null_symbols"], replicates=60, workers=12)
    out.update({"spec": "mining/SPEC.md section 9; DESIGN A15 section 5", "engine_hash": b["engine_hash"], "engine_hash_computed": eh,
                "pin_commit": json.load(open(os.path.join(main, "mining/PIN.json")))["commit"],
                "compact_files": len(paths), "first_id": ids[0], "last_id": ids[-1],
                "ids_sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest(), "null_symbols": len(b["null_symbols"]),
                "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "seconds": round(time.time() - t)})
    dst = os.path.join(main, "mining/NULL-SWEEP1.json")
    assert not os.path.exists(dst), "output exists: refusing to overwrite"
    json.dump(out, open(dst, "w"), indent=1)
    print("written", dst, out["seconds"], "s")
