"""Exit override (DESIGN A18 items 3 and 6): one job-level change of the exit structure, applied to the module's own intents per symbol.

A job may carry  "exit_override": {"item": "X1" | "X2", "symbols": [<the job's symbols it covers>]}.
  X1  longer hold: every finite hold_ms (> 0) of the module's intents x 3. Exit flags, target and stop untouched; an intent without a
      finite hold keeps none.
  X2  trailing stop: the kernel's trail_close (engine/kernel.py) at the trade's initial stop distance (1 R) behind the best bar close
      since the fill, first tightened at the first bar close after the fill, then only at bar closes, never looser than the initial stop
      (tighten only); no time-exit change; flags and target untouched. The bar close is the job timeframe's bar close (bid).
One code path: the runner calls apply() after the module, its filters, the G2 noise and the period mask, so every grid point, stress
and noise run gets the same override. A symbol not in "symbols" keeps its original exit (A18 item 4, drift limit).
The ledger row carries the override, the symbols it covers and, per news mode, the entries dropped (entries of the same job without
the override that are missing with it: a longer hold blocks later signals, one position per symbol) and gained (X2 can free a slot).
"""
import numpy as np

ITEMS = ("X1", "X2")
HOLD_MULT = 3.0


def check(ov, symbols):
    """Validates a job's exit_override; returns it normalised (None if absent)."""
    if not ov:
        return None
    if not isinstance(ov, dict) or set(ov) - {"item", "symbols"}:
        raise ValueError(f"exit_override {ov!r}: expected {{'item': 'X1' | 'X2', 'symbols': [...]}}")
    if ov.get("item") not in ITEMS:
        raise ValueError(f"exit_override item {ov.get('item')!r}: one of {ITEMS}")
    sy = ov.get("symbols")
    if not isinstance(sy, list) or not sy or len(set(sy)) != len(sy) or not set(sy) <= set(symbols):
        raise ValueError(f"exit_override symbols {sy!r}: a non-empty list of distinct job symbols {symbols}")
    return {"item": ov["item"], "symbols": sorted(sy)}


def covers(ov, symbol):
    return bool(ov) and symbol in ov["symbols"]


def apply(I, ov, symbol, bars):
    """Intents with the override applied for this symbol, and the extra kernel arguments. I is not changed in place."""
    if not covers(ov, symbol):
        return I, {}
    if ov["item"] == "X1":
        out = dict(I)
        if "hold_ms" in I and I["hold_ms"] is not None:
            h = np.asarray(I["hold_ms"], float)
            out["hold_ms"] = np.where(np.isfinite(h) & (h > 0), h * HOLD_MULT, h)
        return out, {}
    return I, {"trail_close": np.asarray(bars["c"], float)}


def entry_change(base_bars, over_bars):
    """(dropped, gained): entries (decision bars) of the run without the override missing with it, and the reverse."""
    a, b = set(np.asarray(base_bars).tolist()), set(np.asarray(over_bars).tolist())
    return len(a - b), len(b - a)
