"""Unit tests of the mining sampler (mining/SPEC.md §6, §8, §10.4). Synthetic draws with a TEST seed only: the sweep's list is
drawn once, on the gatekeeper's go. Needs engine.mining (engine-a15).

    ~/.venvs/fastbt/bin/python -m pytest mining/test_sampler.py -q
"""
import zlib

import numpy as np
import pytest

from mining import composer as C
from mining.test_composer import CTX_SYM, M15, make

# ------------------------------------------------------------------ sampler (SPEC §6, §8, §10.4); needs engine.mining (engine-a15)
S = pytest.importorskip("mining.sampler", reason="engine.mining (engine-a15) not importable")
TEST_SEED = 12345                            # NOT the sweep's seed: the sweep is drawn once, on the gatekeeper's go


def test_sampler_constants_match_the_spec_and_composer():
    assert S.SAMPLER_SEED == int.from_bytes(__import__("hashlib").sha256(
        b"Edge Research A15 mining sweep 1: sampler").digest()[:8], "big")
    assert len(S.UNIVERSE) == 39 and set(S.COT_UNIVERSE) == set(C.COT)
    assert not {"AUS200", "F40", "HK50", "US2000"} & set(S.UNIVERSE)
    names, p = S.BLOC_P["all"]
    got = dict(zip(names, np.round(p, 3)))
    assert got == {"equities": 0.172, "usd": 0.172, "metals": 0.070, "oil": 0.070, "none": 0.516}
    names, p = S.BLOC_P["cot"]
    assert dict(zip(names, np.round(p, 3))) == {"equities": 0.212, "usd": 0.446, "metals": 0.182, "oil": 0.159}


def test_sampler_draw_is_deterministic_distinct_and_in_quota():
    a = S.draw(TEST_SEED, 800)
    b = S.draw(TEST_SEED, 800)
    assert S.lines(a) == S.lines(b)
    assert len({h for _, h, _ in a}) == 800
    fams = [d["family"] for _, _, d in a]
    assert all(fams.count(f) == 100 for f in S.FAMILIES)
    import json
    from engine.mining import canonical, def_hash
    for rid, h, d in a:
        S.check_schema(d)
        assert def_hash(json.loads(canonical(d))) == h
    assert [r for r, _, _ in a][:3] == ["M00001", "M00002", "M00003"]


def test_sampler_symbol_inclusion_is_uniform():
    rules = S.draw(TEST_SEED + 1, 16_000)
    cnt = {s: 0 for s in S.UNIVERSE}
    n = 0
    for _, _, d in rules:
        if d["family"] != "COT":
            n += 1
            for s in d["symbols"]:
                cnt[s] += 1
    share = np.array(list(cnt.values())) / n
    expect = (0.0614 + 0.0641) / 2
    se = np.sqrt(expect * (1 - expect) / n)
    assert np.all(np.abs(share - expect) < 5 * se), dict(zip(cnt, np.round(share, 4)))


def test_drawn_rules_compile_on_synthetic_bars():
    rules = S.draw(TEST_SEED + 2, 160)
    for rid, h, d in rules:
        for sym in d["symbols"]:
            tf_ms = {"m15": M15, "h1": 3_600_000, "h4": 14_400_000}[d["timeframe"]]
            bars, ctx = make(n=3000, seed=zlib.crc32(rid.encode()) % 1000, tf_ms=tf_ms, symbol=sym)
            ctx["timeframe"] = d["timeframe"]
            if d["context"]:
                ctx["context"] = {d["context"][0]: ctx["context"][CTX_SYM]}
            out = C.intents(bars, d, ctx)
            assert out["side"].dtype == np.int64 and len(out["side"]) == 3000


def test_schema_refuses_with_valueerror():
    d = S.draw(TEST_SEED + 3, 8)[0][2]
    for bad in (dict(d, stop_atr=2), dict(d, symbols=list(reversed(d["symbols"])) if len(d["symbols"]) > 1 else ["ZZZ"]),
                dict(d, family="XXX"), dict(d, exit={"type": "tp", "r": 4.0}), dict(d, filters={"side": "long"})):
        with pytest.raises(ValueError):
            S.check_schema(bad)


def test_report_on_a_test_draw():
    rules = S.draw(TEST_SEED + 4, 1600)
    rep = S.report(rules, S.lines(rules))
    assert rep["distinct_def_hashes"] == 1600 and set(rep["family_quotas"].values()) == {200}
    assert rep["canonical_round_trip"] and len(rep["symbol_inclusion_non_cot_rules"]["count"]) == 39
