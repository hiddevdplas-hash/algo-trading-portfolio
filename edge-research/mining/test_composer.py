"""Unit tests of the mining composer and sampler (mining/SPEC.md §10.2-10.4). Synthetic bars only: no store data is read.

    ~/.venvs/fastbt/bin/python -m pytest mining/test_composer.py -q
"""
import numpy as np
import pytest

from mining import composer as C

M15 = 900_000
T0 = 1_388_534_400_000                       # 2014-01-01 00:00 UTC
FAMILIES = ("BRK", "PULL", "TOD", "MAX", "OSC", "BAND", "CTX", "COT")
BLOCKS = {                                   # a few parameter sets per family (values from SPEC §3)
    "BRK": [{"n": 20, "mode": "follow"}, {"n": 10, "mode": "fade"}, {"n": 55, "mode": "follow"}],
    "PULL": [{"t": 50, "p": 3}, {"t": 100, "p": 5}, {"t": 200, "p": 10}],
    "TOD": [{"H": 10, "m": 4, "mode": "follow"}, {"H": 15, "m": 1, "mode": "fade"}, {"H": 3, "m": 12, "mode": "follow"}],
    "MAX": [{"fast": 5, "slow": 50, "mode": "follow"}, {"fast": 20, "slow": 100, "mode": "fade"}],
    "OSC": [{"n": 2, "T": 10, "mode": "revert"}, {"n": 14, "T": 30, "mode": "momentum"}, {"n": 5, "T": 20, "mode": "revert"}],
    "BAND": [{"t": 20, "w": 1, "mode": "follow"}, {"t": 50, "w": 2, "mode": "fade"}],
    "CTX": [{"n": 10, "relation": "same"}, {"n": 20, "relation": "opposite"}],
    "COT": [{"T": 70, "mode": "follow"}, {"T": 90, "mode": "fade"}],
}
EXITS = [{"type": "tp", "r": 1.5}, {"type": "time", "b": 6}, {"type": "none"}]
CTX_SYM = "US500"


def rule(fam, blk, ex=None, symbol="EURUSD", tf="m15"):
    return {"family": fam, "block": blk, "filters": {}, "stop_atr": 2.0, "exit": ex or {"type": "tp", "r": 1.5},
            "symbols": [symbol], "timeframe": tf, "class": "B", "context": [CTX_SYM] if fam == "CTX" else [],
            "series": C.cot_series(symbol) if fam == "COT" else []}


def walk(n, seed, start=1.1, step=0.0008):
    rng = np.random.default_rng(seed)
    c = start + np.cumsum(rng.normal(0, step, n))
    o = np.r_[start, c[:-1]]
    w = np.abs(rng.normal(0, step, n))
    return o, np.maximum(o, c) + w, np.minimum(o, c) - w, c


def make(n=6000, seed=1, tf_ms=M15, symbol="EURUSD", prices=None, ctx_prices=None):
    om = T0 + np.arange(n, dtype=np.int64) * tf_ms
    o, h, l, c = prices if prices is not None else walk(n, seed)
    bars = {"open_ms": om, "close_ms": om + tf_ms, "o": o, "h": h, "l": l, "c": c, "vol": np.full(n, 100.0)}
    xo, xh, xl, xc = ctx_prices if ctx_prices is not None else walk(n, seed + 100, start=2000.0, step=1.5)
    cm = om + tf_ms
    context = {CTX_SYM: {"open_ms": om.copy(), "close_ms": cm.copy(), "age_ms": np.zeros(n, np.int64),
                         "o": xo, "h": xh, "l": xl, "c": xc}}
    # COT: synthetic releases every 50 bars (so that 52 releases fit in a short test series), values a random walk on each side
    rng = np.random.default_rng(seed + 200)
    k = np.arange(n) // 50
    nrel = int(k.max()) + 1
    lv, sv = 1e5 + np.cumsum(rng.normal(0, 5e3, nrel)), 1e5 + np.cumsum(rng.normal(0, 5e3, nrel))
    rel = (om[k * 50] + 1).astype(np.int64)                  # released just after the open of the release's first bar
    lo_name, sh_name = C.cot_series(symbol) if symbol in C.COT else ("x", "y")
    series = {lo_name: {"value": lv[k], "release_ms": rel, "age_ms": cm - rel},
              sh_name: {"value": sv[k], "release_ms": rel.copy(), "age_ms": cm - rel}}
    ctx = {"symbol": symbol, "timeframe": "m15" if tf_ms == M15 else "h1", "tick": 1e-5, "digits": 5,
           "first_ms": int(om[min(300, n - 1)]), "end_ms": int(om[-1] + tf_ms), "context": context, "series": series}
    return bars, ctx


def mirror(bars, ctx):
    b = dict(bars, o=-bars["o"], h=-bars["l"], l=-bars["h"], c=-bars["c"])
    x = ctx["context"][CTX_SYM]
    cx = {CTX_SYM: dict(x, o=-x["o"], h=-x["l"], l=-x["h"], c=-x["c"])}
    names = list(ctx["series"])
    s = {names[0]: ctx["series"][names[1]], names[1]: ctx["series"][names[0]]}       # long <-> short: net -> -net
    return b, dict(ctx, context=cx, series=s)


def cases():
    for fam in FAMILIES:
        for blk in BLOCKS[fam]:
            for ex in EXITS:
                yield fam, blk, ex


# ------------------------------------------------------------------ SPEC §10.2
@pytest.mark.parametrize("fam,blk,ex", list(cases()))
def test_mirror_gives_the_opposite_side(fam, blk, ex):
    bars, ctx = make(seed=3)
    d = rule(fam, blk, ex)
    a = C.intents(bars, d, ctx)
    mb, mc = mirror(bars, ctx)
    m = C.intents(mb, d, mc)
    assert np.array_equal(m["side"], -a["side"])
    assert np.array_equal(m["exit_long"], a["exit_short"]) and np.array_equal(m["exit_short"], a["exit_long"])
    for k in ("sl_dist", "tp_dist", "hold_ms"):
        assert np.array_equal(m[k], a[k], equal_nan=True)


@pytest.mark.parametrize("fam", FAMILIES)
def test_no_future_prefix_invariance(fam):
    bars, ctx = make(n=5000, seed=5)
    rng = np.random.default_rng(9)
    for blk in BLOCKS[fam]:
        d = rule(fam, blk, {"type": "none"})
        full = C.intents(bars, d, ctx)
        for j in rng.integers(400, 4999, 4):
            j = int(j)
            cut = lambda a: a[:j + 1]
            b2 = {k: cut(v) for k, v in bars.items()}
            c2 = dict(ctx, context={s: {k: cut(v) for k, v in x.items()} for s, x in ctx["context"].items()},
                      series={s: {k: cut(v) for k, v in x.items()} for s, x in ctx["series"].items()})
            part = C.intents(b2, d, c2)
            for k in ("side", "sl_dist", "tp_dist", "hold_ms", "exit_long", "exit_short"):
                assert np.array_equal(part[k], full[k][:j + 1], equal_nan=True), (fam, blk, j, k)


def ramp(n, slope=0.001):
    c = 1.0 + slope * np.arange(n)
    return c.copy(), c.copy(), c.copy(), c.copy()


@pytest.mark.parametrize("fam,blk", [("BRK", {"n": 20, "mode": "follow"}), ("MAX", {"fast": 5, "slow": 50, "mode": "follow"}),
                                     ("BAND", {"t": 20, "w": 1, "mode": "follow"}),
                                     ("OSC", {"n": 14, "T": 30, "mode": "momentum"})])
def test_no_event_when_the_condition_holds_from_the_first_defined_bar(fam, blk):
    """SPEC §2 (finding 6): a condition true from the end of warm-up on is not a fresh cross."""
    bars, ctx = make(n=2000, prices=ramp(2000))
    ctx["first_ms"] = int(bars["open_ms"][0])
    s = C.intents(bars, rule(fam, blk), ctx)["side"]
    assert not s.any()


def test_no_event_on_the_first_bar_after_a_context_hole():
    n = 3000
    xr = ramp(n, slope=1.0)
    xr = tuple(x + 2000 for x in xr)
    bars, ctx = make(n=n, ctx_prices=xr)
    x = ctx["context"][CTX_SYM]
    hole = slice(1500, 1600)
    for k in ("o", "h", "l", "c"):
        x[k] = x[k].copy()
        x[k][hole] = np.nan
    x["age_ms"] = x["age_ms"].copy()
    x["age_ms"][hole] = -1
    s = C.intents(bars, rule("CTX", {"n": 10, "relation": "same"}), ctx)["side"]
    assert not s[300:].any()                 # the rising context breaks up on every bar: never a fresh event, before or after
    # control: without the definedness rule the first defined bar after the hole would be an event
    lc, ld = C._long_CTX(None, C._inputs("CTX", rule("CTX", {"n": 10, "relation": "same"}), bars, ctx, None),
                         {"n": 10}, ctx)
    first = 1600 + 10
    assert lc[first] and ld[first] and not ld[first - 1]


def test_cot_state_needs_52_releases():
    bars, ctx = make(n=6000)
    d = rule("COT", {"T": 70, "mode": "follow"})
    side = C.intents(dict(bars), d, dict(ctx, first_ms=int(bars["open_ms"][0])))["side"]
    rel = ctx["series"][C.cot_series("EURUSD")[0]]["release_ms"]
    k52 = np.flatnonzero(np.r_[True, rel[1:] != rel[:-1]])[51]
    assert not side[:k52].any() and side[k52:].any()


def test_cot_long_short_release_mismatch_is_refused():
    bars, ctx = make()
    a, b = C.cot_series("EURUSD")
    ctx["series"][b] = dict(ctx["series"][b], release_ms=ctx["series"][b]["release_ms"] + 1)
    with pytest.raises(ValueError):
        C.intents(bars, rule("COT", {"T": 70, "mode": "follow"}), ctx)


def test_cot_sign_follows_the_contract():
    """USDJPY: a long yen future is short USDJPY, so the same positions give the opposite side to a +1 symbol."""
    bars, ctx = make(symbol="EURUSD")
    e = C.intents(bars, rule("COT", {"T": 70, "mode": "follow"}, symbol="EURUSD"), ctx)["side"]
    s_e = ctx["series"]
    bars2, ctx2 = make(symbol="USDJPY")
    a, b = C.cot_series("USDJPY")
    ea, eb = C.cot_series("EURUSD")
    ctx2["series"] = {a: s_e[ea], b: s_e[eb]}
    j = C.intents(bars2, rule("COT", {"T": 70, "mode": "follow"}, symbol="USDJPY"), ctx2)["side"]
    assert e.any() and np.array_equal(j, -e)


@pytest.mark.parametrize("fam", FAMILIES)
def test_tick_volume_is_never_read(fam):
    bars, ctx = make(seed=7)
    for blk in BLOCKS[fam]:
        d = rule(fam, blk)
        a = C.intents(bars, d, ctx)
        b = C.intents(dict(bars, vol=np.full(len(bars["c"]), np.nan)), d, ctx)
        assert np.array_equal(a["side"], b["side"])


@pytest.mark.parametrize("fam", FAMILIES)
def test_decision_window_and_stop(fam):
    bars, ctx = make(seed=11)
    ctx["first_ms"] = int(bars["open_ms"][2000])
    ctx["end_ms"] = int(bars["open_ms"][5000])
    for blk in BLOCKS[fam]:
        for ex in EXITS:
            out = C.intents(bars, rule(fam, blk, ex), ctx)
            s = out["side"]
            assert not s[:2000].any() and not s[5000:].any()
            assert np.all(np.isfinite(out["sl_dist"][s != 0])) and np.all(out["sl_dist"][s != 0] > 0)
            if ex["type"] == "tp":
                assert np.allclose(out["tp_dist"][s != 0], 1.5 * out["sl_dist"][s != 0])
            if ex["type"] == "time":
                assert np.all(out["hold_ms"] == 6 * M15)


@pytest.mark.parametrize("fam", FAMILIES)
def test_every_family_fires_both_ways(fam):
    """SPEC §10.3: no structurally dead block."""
    tot_l = tot_s = 0
    for seed in range(3):
        bars, ctx = make(n=8000, seed=20 + seed)
        for blk in BLOCKS[fam]:
            s = C.intents(bars, rule(fam, blk), ctx)["side"]
            tot_l += int((s == 1).sum())
            tot_s += int((s == -1).sum())
    assert tot_l > 0 and tot_s > 0, (fam, tot_l, tot_s)


def test_tod_fires_only_at_its_hour():
    bars, ctx = make(seed=2)
    d = rule("TOD", {"H": 10, "m": 4, "mode": "follow"})
    s = C.intents(bars, d, ctx)["side"]
    from engine.timeutil import ams_offset_ms
    cm = bars["close_ms"][s != 0]
    loc = cm + ams_offset_ms(cm)
    assert len(cm) and np.all(loc % 3_600_000 == 0) and np.all((loc // 3_600_000) % 24 == 10)


def test_none_exit_is_the_opposite_signal():
    bars, ctx = make(seed=4)
    out = C.intents(bars, rule("BRK", {"n": 20, "mode": "follow"}, {"type": "none"}), ctx)
    lo, sh, _ = C.signals(rule("BRK", {"n": 20, "mode": "follow"}), bars, ctx)
    assert np.array_equal(out["exit_long"], sh) and np.array_equal(out["exit_short"], lo)
    assert np.isnan(out["tp_dist"]).all() and np.isnan(out["hold_ms"]).all()


def test_fade_is_follow_negated():
    bars, ctx = make(seed=6)
    for fam, key in (("BRK", {"n": 20}), ("MAX", {"fast": 5, "slow": 50}), ("BAND", {"t": 20, "w": 1}),
                     ("TOD", {"H": 10, "m": 4}), ("COT", {"T": 70})):
        f = C.intents(bars, rule(fam, dict(key, mode="follow")), ctx)["side"]
        g = C.intents(bars, rule(fam, dict(key, mode="fade")), ctx)["side"]
        assert np.array_equal(f, -g), fam
    f = C.intents(bars, rule("CTX", {"n": 20, "relation": "same"}), ctx)["side"]
    g = C.intents(bars, rule("CTX", {"n": 20, "relation": "opposite"}), ctx)["side"]
    assert np.array_equal(f, -g)


def test_indicators_are_causal_and_seeded_as_stated():
    x = np.arange(1.0, 31.0)
    assert np.isnan(C.sma(x, 5)[:4]).all() and C.sma(x, 5)[4] == 3.0
    e = C.ema(x, 5)
    assert np.isnan(e[:4]).all() and e[4] == 3.0 and e[5] == 3.0 + (6 - 3.0) / 3
    hh = C.prev_max(x, 3)
    assert np.isnan(hh[:3]).all() and hh[3] == 3.0 and hh[10] == 10.0
    r = C.rsi(x, 14)
    assert np.isnan(r[:14]).all() and (r[14:] == 100.0).all()
    r2 = C.rsi(-x, 14)
    assert (r2[14:] == 0.0).all()


def test_pull_no_event_when_true_at_the_first_defined_bar():
    """SPEC §10.2: PULL (t 50, p 3) is defined from bar 49; built so its condition already holds there."""
    c = np.r_[np.ones(47), 3.0, 2.5, 2.0 - 0.01 * np.arange(60)]
    bars, ctx = make(n=len(c), prices=(c.copy(), c + 0.001, c - 0.001, c))
    ctx["first_ms"] = int(bars["open_ms"][0])
    d = rule("PULL", {"t": 50, "p": 3})
    P = tuple(np.asarray(bars[k], float) for k in ("o", "h", "l", "c"))
    lc, ld = C._long_PULL(P, None, d["block"], ctx)
    assert lc[49] and ld[49] and not ld[48]
    assert not C.intents(bars, d, ctx)["side"][:60].any()


def test_tod_no_event_when_true_at_the_first_defined_bar():
    """SPEC §10.2: TOD (H 10, m 4) is defined from bar 4; bar 4 closes at 10:00 Amsterdam with a rising move."""
    n = 200
    target = 1_388_566_800_000                          # 2014-01-01 09:00 UTC = 10:00 Amsterdam
    c = 1.0 + 0.001 * np.arange(n)
    bars, ctx = make(n=n, prices=(c.copy(), c + 0.0001, c - 0.0001, c))
    om = target - 5 * M15 + np.arange(n, dtype=np.int64) * M15
    bars["open_ms"], bars["close_ms"] = om, om + M15
    ctx["first_ms"], ctx["end_ms"] = int(om[0]), int(om[-1] + M15)
    d = rule("TOD", {"H": 10, "m": 4, "mode": "follow"})
    P = tuple(np.asarray(bars[k], float) for k in ("o", "h", "l", "c"))
    X = C._inputs("TOD", d, bars, ctx, None)
    lc, ld = C._long_TOD(P, X, d["block"], ctx)
    assert lc[4] and ld[4] and not ld[3]
    s = C.intents(bars, d, ctx)["side"]
    assert s[4] == 0 and s[4 + 96] == 1                 # the next day's 10:00 bar is a genuine event


def test_cot_nan_stretch_stops_the_state():
    """SPEC §10.2: three NaN releases blank the 52-release percentile until the window holds 52 finite releases again."""
    n = 6500
    bars, ctx = make(n=n, seed=8)
    ctx["first_ms"] = int(bars["open_ms"][0])
    a, b = C.cot_series("EURUSD")
    v = ctx["series"][a]["value"].copy()
    k = np.arange(n) // 50
    v[(k >= 60) & (k <= 62)] = np.nan
    ctx["series"][a] = dict(ctx["series"][a], value=v)
    s = C.intents(bars, rule("COT", {"T": 70, "mode": "follow"}), ctx)["side"]
    blank = (k >= 60) & (k < 60 + 52 + 2)               # releases 60..113 have a NaN inside their 52-release window
    assert not s[blank].any()
    assert s[(k >= 51) & (k < 60)].any() or s[k >= 114].any()
