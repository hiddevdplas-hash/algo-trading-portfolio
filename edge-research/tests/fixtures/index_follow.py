"""Test strategy (tests/test_fxindex.py): long EURUSD when EUR's index rose over 3 bars more than USD's, short when the reverse;
checks it sees only the declared currencies."""
import numpy as np


def intents(bars, params, ctx):
    fx = ctx["fx_index"]
    assert sorted(fx) == sorted(params["declared"])
    n = len(bars["c"])
    e, u = fx["EUR"]["level"], fx["USD"]["level"]
    i = np.arange(n)
    ok = (i - 3 >= np.maximum(fx["EUR"]["segment_start"], fx["USD"]["segment_start"])) & (i >= 3)
    de = np.full(n, np.nan)
    du = np.full(n, np.nan)
    de[3:], du[3:] = e[3:] - e[:-3], u[3:] - u[:-3]
    diff = np.where(ok, de - du, np.nan)
    side = np.where(diff > 0.002, 1, np.where(diff < -0.002, -1, 0))          # NaN compares False: no entry
    rng = np.abs(bars["h"] - bars["l"])
    return {"side": side.astype(np.int64), "sl_dist": np.maximum(rng * 1.5, ctx["tick"] * 10), "hold_ms": np.full(n, 3_600_000.0)}
