"""Currency-strength indices (DESIGN A16 §1): a derived input built from the 28 FX pairs of the store.

  level_c(t) = (1/7) * sum over the 7 pairs with c of  sign * log(close of that pair's last bar with close_ms <= t)
  sign = +1 when c is the pair's base (the pair rises when c strengthens), -1 when c is its quote. Bars of the job's timeframe, bid
  closes. It needs no start date: the same formula from any start (a cBot reproduces it from its own feed).

ctx["fx_index"][CCY] = {"level", "close_ms", "age_ms", "n_fresh", "segment_start"} (arrays of len(bars["c"])), declared currencies only.
  - fresh: a constituent whose last close_ms equals the traded bar's close. Fewer than 5 of 7 fresh -> level NaN for that bar. Stale
    constituents otherwise count at their last close (no hole-NaN for constituents, as live).
  - NaN also before every constituent has a first bar, and for every currency on bars whose close falls in the FX quarantine
    (May-Jul 2015, DESIGN §3.3.2, A14 §1.4).
  - close_ms: the traded bar's close where the level is valid, else -1; age_ms: the oldest constituent's age (bar close - its close).
  - segment_start[i]: the first bar index after the last quarantine before bar i (0 before it). A lookback level[i] - level[i-j] is
    allowed only when i - j >= segment_start[i] (A16 §1.2: lookbacks across the quarantine are NaN). No nan-skipping reductions.
The module may use only level[i] - level[i-j] for j up to the lookback its card states (A16 §1.1).
"""
import re
from functools import lru_cache

import numpy as np

from engine import data

CURRENCIES = ("USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD")
PAIRS = ("AUDCAD", "AUDCHF", "AUDJPY", "AUDNZD", "AUDUSD", "CADCHF", "CADJPY", "CHFJPY", "EURAUD", "EURCAD", "EURCHF", "EURGBP",
         "EURJPY", "EURNZD", "EURUSD", "GBPAUD", "GBPCAD", "GBPCHF", "GBPJPY", "GBPNZD", "GBPUSD", "NZDCAD", "NZDCHF", "NZDJPY",
         "NZDUSD", "USDCAD", "USDCHF", "USDJPY")
CARD_ROW = "currency indices"
MIN_FRESH = 5


def constituents(c):
    """[(pair, sign)] of a currency: the 7 pairs with c, +1 if c is the base."""
    out = [(p, 1.0 if p[:3] == c else -1.0) for p in PAIRS if c in (p[:3], p[3:])]
    assert len(out) == 7, c
    return out


def card_indices(text):
    """The card's declared currencies: None without a `| currency indices |` row, [] for `none`, all 8 for `all`, else the list
    (in CURRENCIES order). A row given twice or an unknown currency is refused."""
    found = None
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 2:
            continue
        key = cells[0].lower()
        if key != CARD_ROW and not key.startswith(CARD_ROW + " ("):
            continue
        if found is not None:
            raise ValueError(f"card: '{CARD_ROW}' is given twice")
        v = cells[1].strip()
        if v.lower() == "none":
            found = []
        elif v.lower() == "all":
            found = list(CURRENCIES)
        else:
            found = [x.upper() for x in re.split(r"[,\s]+", v) if x]
    if found:
        check(found)
        found = [c for c in CURRENCIES if c in found]
    return found


def check(currencies):
    if not isinstance(currencies, list) or not currencies:
        raise ValueError(f"currency indices must be a non-empty list, not {currencies!r}")
    bad = [c for c in currencies if c not in CURRENCIES]
    if bad or len(set(currencies)) != len(currencies):
        raise ValueError(f"currency indices {currencies}: each one of {CURRENCIES}, once")
    return [c for c in CURRENCIES if c in currencies]


@lru_cache(maxsize=4)
def _pair_bars(tf, end_ms):
    out = {}
    for p in PAIRS:
        b = data.bars(p, tf)
        k = b["close_ms"] <= end_ms
        out[p] = (np.asarray(b["close_ms"][k], np.int64), np.log(np.asarray(b["c"][k], float)))
    return out


def fx_index(currencies, tf, close_ms, end_ms):
    """{CCY: {"level", "close_ms", "age_ms", "n_fresh", "segment_start"}} aligned to the traded bars' closes."""
    t = np.asarray(close_ms, np.int64)
    bars = _pair_bars(tf, int(end_ms))
    aligned = {}
    for p, (cc, lc) in bars.items():
        idx = np.searchsorted(cc, t, side="right") - 1
        ok = idx >= 0
        j = np.where(ok, idx, 0)
        aligned[p] = (np.where(ok, lc[j], np.nan), np.where(ok, cc[j], -1))
    q = data.quarantine_mask("EURUSD", t)
    seg = np.zeros(len(t), np.int64)
    if q.any():
        after = np.flatnonzero(~q[1:] & q[:-1]) + 1                    # first bar after each quarantine stretch
        for a in after:
            seg[a:] = a
    out = {}
    for c in currencies:
        cons = constituents(c)
        lv = np.zeros(len(t))
        fresh = np.zeros(len(t), np.int64)
        oldest = np.full(len(t), -1, np.int64)
        have = np.ones(len(t), bool)
        for p, sg in cons:
            lc, cm = aligned[p]
            have &= cm >= 0
            lv += sg * np.nan_to_num(lc)
            fresh += (cm == t).astype(np.int64)
            oldest = np.maximum(oldest, np.where(cm >= 0, t - cm, -1))
        valid = have & (fresh >= MIN_FRESH) & ~q
        out[c] = {"level": np.where(valid, lv / 7.0, np.nan), "close_ms": np.where(valid, t, -1).astype(np.int64),
                  "age_ms": np.where(valid, oldest, -1).astype(np.int64), "n_fresh": fresh, "segment_start": seg.copy()}
    return out
