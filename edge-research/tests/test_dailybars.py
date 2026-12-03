"""Unit tests of the daily-bar helper (engine/dailybars.py). Synthetic h4 / h1 bars only: nothing here reads the store.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_dailybars.py -q
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from engine import dailybars as DB

NY, AMS = ZoneInfo("America/New_York"), ZoneInfo("Europe/Amsterdam")
HOUR = 3_600_000


def ny(y, mo, d, h=0):
    return int(datetime(y, mo, d, h, tzinfo=NY).timestamp() * 1000)


def make(start, end, tf_h=4, seed=1, skip=()):
    """Bars of tf_h hours on the New York clock from Sunday 17:00 to Friday 17:00 each week (clock changes followed), random walk.
    skip: New York (y, m, d, h) opens left out."""
    t, opens = datetime(*start), []                                   # the New York wall clock: bars stay anchored at 17:00
    while t < datetime(*end):
        wd, h = t.weekday(), t.hour
        shut = (wd == 4 and h >= 17) or wd == 5 or (wd == 6 and h < 17)
        if not shut and (t.year, t.month, t.day, t.hour) not in skip:
            opens.append(int(t.replace(tzinfo=NY).timestamp() * 1000))
        t += timedelta(hours=tf_h)
    o = np.array(opens, np.int64)
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.1, len(o)))
    op = np.r_[100.0, c[:-1]]
    return {"open_ms": o, "close_ms": o + tf_h * HOUR, "o": op, "c": c, "h": np.maximum(op, c) + rng.random(len(o)) * 0.05,
            "l": np.minimum(op, c) - rng.random(len(o)) * 0.05, "vol": rng.integers(1, 100, len(o)).astype(float)}


@pytest.fixture(scope="module")
def h4():
    return make((2024, 2, 25, 17), (2024, 4, 13, 0))                   # spans the US clock change of 10 March 2024


def test_a_day_is_six_h4_bars_to_the_new_york_close(h4):
    d = DB.daily(h4)
    assert (d["n_bars"] == 6).all() and len(d["day"]) == 35            # 7 weeks x 5 days
    assert (np.diff(d["day"]) >= 1).all() and set(((d["day"] + 3) % 7).tolist()) == {0, 1, 2, 3, 4}   # Monday .. Friday ends
    for k in range(len(d["day"])):
        end = datetime.fromtimestamp(d["end_ms"][k] / 1000, NY)
        first = datetime.fromtimestamp(d["open_ms"][k] / 1000, NY)
        assert end.hour == 17 and first.hour == 17                     # 17:00 New York on both sides of the clock change
        m = (h4["open_ms"] >= d["open_ms"][k]) & (h4["close_ms"] <= d["end_ms"][k])
        assert m.sum() == 6
        assert d["o"][k] == h4["o"][m][0] and d["c"][k] == h4["c"][m][-1]
        assert d["h"][k] == h4["h"][m].max() and d["l"][k] == h4["l"][m].min() and d["vol"][k] == h4["vol"][m].sum()
    mon = d["open_ms"][0]
    assert datetime.fromtimestamp(mon / 1000, NY).weekday() == 6       # Monday's day starts Sunday 17:00 New York


def test_weekend_bars_belong_to_mondays_day():
    b = make((2024, 5, 5, 17), (2024, 5, 18, 0))
    extra = np.array([ny(2024, 5, 10, 17), ny(2024, 5, 12, 13)], np.int64)        # a Friday 17:00 bar and a Sunday 13:00 bar
    o = np.sort(np.r_[b["open_ms"], extra])
    b2 = {"open_ms": o, "close_ms": o + 4 * HOUR, **{k: np.full(len(o), 100.0) for k in ("o", "h", "l", "c", "vol")}}
    d, d0 = DB.daily(b2), DB.daily(b)
    assert (d["day"] == d0["day"]).all() and d["n_bars"].tolist() == [6] * 5 + [8] + [6] * 4
    assert d["open_ms"][5] == extra[0]


def test_aligned_shows_only_a_completed_day(h4):
    d, a = DB.daily(h4), DB.aligned(h4)
    n = len(h4["c"])
    assert (a["d_index"][:5] == -1).all() and np.isnan(a["d_c"][:5]).all() and (a["bars_since_close"][:5] == -1).all()
    for i in range(n):
        k = a["d_index"][i]
        if k < 0:
            continue
        assert d["end_ms"][k] <= h4["close_ms"][i]                      # completed at this bar's close
        assert k == len(d["day"]) - 1 or d["end_ms"][k + 1] > h4["close_ms"][i]     # and it is the latest such day
        assert a["d_c"][i] == d["c"][k] and a["d_h"][i] == d["h"][k] and a["d_end_ms"][i] == d["end_ms"][k]
    done = np.flatnonzero(a["bars_since_close"] == 0)
    assert all(datetime.fromtimestamp(h4["open_ms"][i] / 1000, NY).hour == 13 for i in done)      # the bar closing 17:00 New York
    assert all(a["d_c"][i] == h4["c"][i] for i in done)                # the day's close is that bar's close
    nxt = np.flatnonzero(a["bars_since_close"] == 1)
    assert all(datetime.fromtimestamp(h4["open_ms"][i] / 1000, NY).hour == 17 for i in nxt)
    assert a["bars_since_close"].max() == 5


def test_no_look_ahead_when_later_bars_change(h4):
    a = DB.aligned(h4)
    cut = 100
    part = {k: v[:cut] for k, v in h4.items()}
    b = DB.aligned(part)
    for k in a:
        assert np.array_equal(a[k][:cut], b[k], equal_nan=True)        # values up to bar i never depend on bars after i
    later = {k: v.copy() for k, v in h4.items()}
    later["c"][cut:] += 50
    later["h"][cut:] += 50
    c = DB.aligned(later)
    assert np.array_equal(a["d_c"][:cut], c["d_c"][:cut], equal_nan=True) and np.array_equal(a["d_h"][:cut], c["d_h"][:cut], equal_nan=True)


def test_the_bar_after_the_close_clears_the_entry_block(h4):
    """bars_since_close == 0 goes live at 17:00 New York (23:00 Amsterdam, inside the 22:45 -> 00:15 block, except in the weeks
    when only one side has changed its clocks); == 1 goes live at 21:00 New York, which is never inside it."""
    a = DB.aligned(h4)
    for i in np.flatnonzero(a["bars_since_close"] == 1):
        t = datetime.fromtimestamp(h4["close_ms"][i] / 1000, AMS)
        assert (t.hour, t.minute) in ((3, 0), (2, 0))                  # 02:00 in the weeks between the US and EU clock changes
        assert h4["close_ms"][i] - h4["open_ms"][i] == 4 * HOUR
    live0 = {datetime.fromtimestamp(h4["close_ms"][i] / 1000, AMS).hour for i in np.flatnonzero(a["bars_since_close"] == 0)}
    assert live0 == {23, 22}


def test_a_short_day_and_h1_bars():
    b = make((2024, 6, 2, 17), (2024, 6, 15, 0), skip=((2024, 6, 5, 9), (2024, 6, 5, 13)))      # Wednesday closes early
    d, a = DB.daily(b), DB.aligned(b)
    assert d["n_bars"].tolist() == [6, 6, 4, 6, 6, 6, 6, 6, 6, 6]
    i = int(np.flatnonzero(a["d_index"] == 2)[0])                      # first bar that sees Wednesday as completed
    assert datetime.fromtimestamp(b["open_ms"][i] / 1000, NY).hour == 17 and a["d_n_bars"][i] == 4 and a["bars_since_close"][i] == 0
    h1 = make((2024, 6, 2, 17), (2024, 6, 15, 0), tf_h=1)
    d1, a1 = DB.daily(h1), DB.aligned(h1)
    assert (d1["n_bars"] == 24).all() and (d1["end_ms"] == d["end_ms"]).all() and a1["bars_since_close"].max() == 23
    two = {datetime.fromtimestamp(h1["close_ms"][i] / 1000, AMS).hour for i in np.flatnonzero(a1["bars_since_close"] == 2)}
    one = {datetime.fromtimestamp(h1["close_ms"][i] / 1000, AMS).hour for i in np.flatnonzero(a1["bars_since_close"] == 1)}
    assert two == {1} and one == {0}                                   # on h1 the second bar after the close clears 00:15 Amsterdam
    with pytest.raises(ValueError):
        DB.daily({k: v[::-1] for k, v in h1.items()})
    e = DB.aligned({k: v[:0] for k, v in h1.items()})
    assert len(e["d_c"]) == 0 and len(e["bars_since_close"]) == 0
