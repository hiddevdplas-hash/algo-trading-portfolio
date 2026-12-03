"""DESIGN A15 mining sweep 1: the sampler (mining/SPEC.md §3-§6, §8). Seeded, non-adaptive: it reads nothing but this code, its
seed and the spec's constants below, and is run ONCE (SPEC §8.4) after the gatekeeper's go, to write mining/rules-sweep1.jsonl.

    ~/.venvs/fastbt/bin/python -m mining.sampler --out mining/rules-sweep1.jsonl      # the one draw (only on the gatekeeper's go)

Draw order per rule (SPEC §8.3): family (seeded permutation of 8 x 6,250 quota slots) -> block parameters -> timeframe -> symbol set
(mode, k, bloc, symbols) -> context symbol (CTX) -> number and types of filters -> filter values -> stop -> exit type and value ->
class. A duplicate definition is discarded and redrawn within the same family slot.
"""
import argparse
import hashlib
import json
import sys
from fractions import Fraction

import numpy as np

from engine.mining import canonical, def_hash

NUMPY = "2.0.2"
SAMPLER_SEED = 7029058316196824278          # SHA-256("Edge Research A15 mining sweep 1: sampler")[:8], big-endian (SPEC §8.1)
N_RULES = 50_000
FAMILIES = ("BRK", "PULL", "TOD", "MAX", "OSC", "BAND", "CTX", "COT")
PER_FAMILY = N_RULES // len(FAMILIES)       # 6,250

# SPEC §6.1: the 39 firm symbols (store names) and their blocs (engine/context.py bloc; "none" = crosses)
FX = ("AUDCAD", "AUDCHF", "AUDJPY", "AUDNZD", "AUDUSD", "CADCHF", "CADJPY", "CHFJPY", "EURAUD", "EURCAD", "EURCHF", "EURGBP",
      "EURJPY", "EURNZD", "EURUSD", "GBPAUD", "GBPCAD", "GBPCHF", "GBPJPY", "GBPNZD", "GBPUSD", "NZDCAD", "NZDCHF", "NZDJPY",
      "NZDUSD", "USDCAD", "USDCHF", "USDJPY")
INDICES = ("DE40", "JP225", "STOXX50", "UK100", "US30", "US500", "USTEC")
METALS = ("XAGUSD", "XAUUSD")
OIL = ("XBRUSD", "XTIUSD")
UNIVERSE = tuple(sorted(FX + INDICES + METALS + OIL))
COT_UNIVERSE = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD", "US30", "US500", "USDCAD", "USDCHF", "USDJPY", "USTEC", "XAGUSD",
                "XAUUSD", "XTIUSD")


def bloc(s):
    if s in INDICES:
        return "equities"
    if s in METALS:
        return "metals"
    if s in OIL:
        return "oil"
    return "usd" if "USD" in s else "none"


BLOCS = ("equities", "usd", "metals", "oil", "none")

# SPEC §3 parameter lists (ordered)
BLOCK = {
    "BRK": {"n": (10, 20, 55, 100), "mode": ("follow", "fade")},
    "PULL": {"t": (50, 100, 200), "p": (3, 5, 10)},
    "TOD": {"H": tuple(range(1, 23)), "m": (1, 4, 12), "mode": ("follow", "fade")},
    "MAX": {"fast": (5, 10, 20), "slow": (50, 100, 200), "mode": ("follow", "fade")},
    "OSC": {"n": (2, 5, 14), "T": (10, 20, 30), "mode": ("revert", "momentum")},
    "BAND": {"t": (20, 50, 100), "w": (1, 2, 3), "mode": ("follow", "fade")},
    "CTX": {"n": (10, 20, 55), "relation": ("same", "opposite")},
    "COT": {"T": (70, 80, 90), "mode": ("follow", "fade")},
}
TIMEFRAMES = {"TOD": ("m15", "h1"), "CTX": ("m15", "h1")}            # others: m15, h1, h4
FILTERS = {"session": ("asia", "london", "ny"), "vol": ("low", "mid", "high"), "regime": ("trend", "range")}
N_FILTERS_P = (0.4, 0.4, 0.2)
STOPS = (1.0, 1.5, 2.0, 2.5, 3.0)
EXITS = ("tp", "time", "none")
TARGETS = (1.0, 1.5, 2.0, 3.0)
HOLD_BARS = (3, 6, 12, 24)
CLASSES = ("A", "B", "C")
K_SIZES = (1, 2, 3, 4)
INT_KEYS = ("n", "t", "p", "H", "m", "fast", "slow", "w", "T", "b")
FLOAT_KEYS = ("stop_atr", "r")


def cot_series(symbol):
    from mining.composer import cot_series as cs
    return cs(symbol)


def pick(rng, seq):
    return seq[int(rng.integers(len(seq)))]


def bloc_probs(universe):
    """SPEC §6.2: bloc b drawn with probability proportional to m_b / E[min(k, m_b)], k uniform on {1..4}: every symbol is equally
    likely to be in the set. Exact fractions, converted once."""
    sizes = {b: sum(1 for s in universe if bloc(s) == b) for b in BLOCS}
    sizes = {b: m for b, m in sizes.items() if m > 0}
    w = {b: Fraction(m) / (Fraction(sum(min(k, m) for k in K_SIZES), len(K_SIZES))) for b, m in sizes.items()}
    tot = sum(w.values())
    names = tuple(sizes)
    return names, np.array([float(w[b] / tot) for b in names])


BLOC_P = {"all": bloc_probs(UNIVERSE), "cot": bloc_probs(COT_UNIVERSE)}


def draw_symbols(rng, fam):
    universe = COT_UNIVERSE if fam == "COT" else UNIVERSE
    mode = pick(rng, ("bloc", "any"))
    k = pick(rng, K_SIZES)
    if mode == "any":
        idx = rng.choice(len(universe), size=k, replace=False)
        return sorted(universe[int(i)] for i in idx)
    names, p = BLOC_P["cot" if fam == "COT" else "all"]
    b = names[int(rng.choice(len(names), p=p))]
    members = tuple(s for s in universe if bloc(s) == b)
    idx = rng.choice(len(members), size=min(k, len(members)), replace=False)
    return sorted(members[int(i)] for i in idx)


def draw_rule(rng, fam):
    blk = {key: pick(rng, vals) for key, vals in BLOCK[fam].items()}
    tf = pick(rng, TIMEFRAMES.get(fam, ("m15", "h1", "h4")))
    symbols = draw_symbols(rng, fam)
    context = []
    if fam == "CTX":
        context = [pick(rng, tuple(s for s in UNIVERSE if s not in symbols))]
    nf = int(rng.choice(3, p=N_FILTERS_P))
    types = ("vol", "regime") if fam == "TOD" else ("session", "vol", "regime")
    chosen = [types[int(i)] for i in rng.choice(len(types), size=nf, replace=False)] if nf else []
    filters = {t: pick(rng, FILTERS[t]) for t in chosen}
    stop = pick(rng, STOPS)
    et = pick(rng, EXITS)
    ex = {"type": et}
    if et == "tp":
        ex["r"] = pick(rng, TARGETS)
    elif et == "time":
        ex["b"] = pick(rng, HOLD_BARS)
    cls = pick(rng, CLASSES)
    series = sorted(n for s in symbols for n in cot_series(s)) if fam == "COT" else []
    d = {"family": fam, "block": blk, "filters": filters, "stop_atr": stop, "exit": ex, "symbols": symbols, "timeframe": tf,
         "class": cls, "context": sorted(context), "series": series}
    return normalise(d)


def normalise(d):
    """Python types per the schema (SPEC §8.2): ints, floats with a decimal point, strings; then a schema check."""
    def conv(k, v):
        if isinstance(v, dict):
            return {kk: conv(kk, vv) for kk, vv in v.items()}
        if isinstance(v, (list, tuple)):
            return [str(x) for x in v]
        if k in INT_KEYS:
            return int(v)
        if k in FLOAT_KEYS:
            return float(v)
        return str(v)
    d = {k: conv(k, v) for k, v in d.items()}
    check_schema(d)
    return d


def _req(ok, what):
    if not ok:
        raise ValueError(f"rule schema (SPEC §8.2): {what}")


def check_schema(d):
    """Raises ValueError unless d is a valid rule of SPEC §3-§6 in canonical types (not `assert`: it must hold under python -O)."""
    _req(isinstance(d, dict) and set(d) == {"family", "block", "filters", "stop_atr", "exit", "symbols", "timeframe", "class",
                                            "context", "series"}, f"keys {sorted(d) if isinstance(d, dict) else d}")
    fam = d["family"]
    _req(fam in FAMILIES, f"family {fam!r}")
    blk = d["block"]
    _req(isinstance(blk, dict) and set(blk) == set(BLOCK[fam]), f"block keys {blk}")
    for k, vals in BLOCK[fam].items():
        v = blk[k]
        _req(v in vals and type(v) is type(vals[0]), f"block {k}={v!r}")
    _req(d["timeframe"] in TIMEFRAMES.get(fam, ("m15", "h1", "h4")), f"timeframe {d['timeframe']!r} for {fam}")
    for key in ("symbols", "context", "series"):
        v = d[key]
        _req(isinstance(v, list) and all(isinstance(x, str) for x in v), f"{key} not a list of strings")
        _req(v == sorted(v) and len(set(v)) == len(v), f"{key} not sorted / distinct: {v}")
    universe = COT_UNIVERSE if fam == "COT" else UNIVERSE
    _req(1 <= len(d["symbols"]) <= 4 and set(d["symbols"]) <= set(universe), f"symbols {d['symbols']}")
    if fam == "CTX":
        _req(len(d["context"]) == 1 and d["context"][0] in UNIVERSE and d["context"][0] not in d["symbols"],
             f"context {d['context']}")
    else:
        _req(d["context"] == [], f"context {d['context']} on {fam}")
    want_series = sorted(n for s in d["symbols"] for n in cot_series(s)) if fam == "COT" else []
    _req(d["series"] == want_series, f"series {d['series']}")
    f = d["filters"]
    _req(isinstance(f, dict) and len(f) <= 2 and all(k in FILTERS and v in FILTERS[k] for k, v in f.items()), f"filters {f}")
    _req(not (fam == "TOD" and "session" in f), "TOD with a session filter")
    _req(type(d["stop_atr"]) is float and d["stop_atr"] in STOPS, f"stop_atr {d['stop_atr']!r}")
    ex = d["exit"]
    _req(isinstance(ex, dict) and ex.get("type") in EXITS, f"exit {ex}")
    if ex["type"] == "tp":
        _req(set(ex) == {"type", "r"} and type(ex["r"]) is float and ex["r"] in TARGETS, f"exit {ex}")
    elif ex["type"] == "time":
        _req(set(ex) == {"type", "b"} and type(ex["b"]) is int and ex["b"] in HOLD_BARS, f"exit {ex}")
    else:
        _req(ex == {"type": "none"}, f"exit {ex}")
    _req(d["class"] in CLASSES, f"class {d['class']!r}")
    _req(json.loads(canonical(d)) == d, "canonical round-trip")


def draw(seed=SAMPLER_SEED, n_rules=N_RULES):
    """The list: [(rule_id, def_hash, def)] in draw order, exactly n_rules distinct definitions in equal family quotas."""
    if np.__version__ != NUMPY:
        raise SystemExit(f"numpy {np.__version__}: the sampler runs only under numpy {NUMPY} (SPEC §8.1)")
    if n_rules % len(FAMILIES):
        raise ValueError("n_rules must split into equal family quotas")
    rng = np.random.Generator(np.random.PCG64(seed))
    slots = rng.permutation(np.repeat(np.arange(len(FAMILIES)), n_rules // len(FAMILIES)))
    seen, out = set(), []
    for i, f in enumerate(slots):
        while True:
            d = draw_rule(rng, FAMILIES[int(f)])
            h = def_hash(d)
            if h not in seen:
                break
        seen.add(h)
        out.append((f"M{i + 1:05d}", h, d))
    return out


def lines(rules):
    return "".join(json.dumps({"rule_id": r, "def_hash": h, "def": d}, sort_keys=True, separators=(",", ":")) + "\n"
                   for r, h, d in rules)


def file_sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def report(rules, text):
    """SPEC §6.2 / §10.4: the checks reported with the list (not choices)."""
    fams = {f: 0 for f in FAMILIES}
    incl = {s: 0 for s in UNIVERSE}
    n_non_cot = 0
    roundtrip = True
    for rid, h, d in rules:
        fams[d["family"]] += 1
        if d["family"] != "COT":
            n_non_cot += 1
            for s in d["symbols"]:
                incl[s] += 1
        check_schema(d)
        roundtrip &= def_hash(json.loads(canonical(d))) == h and canonical(json.loads(canonical(d))) == canonical(d)
    lines_ = text.splitlines()
    roundtrip &= all(json.loads(x)["def_hash"] == rules[i][1] for i, x in enumerate(lines_))
    shares = {s: round(c / max(n_non_cot, 1), 5) for s, c in incl.items()}
    return {"n_rules": len(rules), "distinct_def_hashes": len({h for _, h, _ in rules}), "family_quotas": fams,
            "canonical_round_trip": bool(roundtrip), "symbol_inclusion_non_cot_rules": {"rules": n_non_cot, "count": incl,
            "share": shares, "expected_share": round((0.0614 + 0.0641) / 2, 5),
            "min_share": min(shares.values()), "max_share": max(shares.values())},
            "list_sha256": hashlib.sha256(text.encode()).hexdigest(), "seed": SAMPLER_SEED, "numpy": np.__version__}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rules = draw()
    text = lines(rules)
    with open(a.out, "w") as f:
        f.write(text)
    rep = dict(report(rules, text), list_file=a.out)
    if rep["distinct_def_hashes"] != N_RULES or set(rep["family_quotas"].values()) != {PER_FAMILY} or not rep["canonical_round_trip"]:
        raise SystemExit(f"sampler report failed: {json.dumps(rep)[:500]}")
    with open(a.out + ".report.json", "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
    print(json.dumps(rep, indent=1, sort_keys=True))


if __name__ == "__main__":
    sys.exit(main())
