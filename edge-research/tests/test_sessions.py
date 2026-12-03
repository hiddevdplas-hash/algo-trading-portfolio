"""Dated cash sessions (engine/sessions.py; gatekeeper 2026-11-17: JP225 close 15:00 -> 15:30 Tokyo from 2024-11-05)."""
import datetime as dt

import numpy as np
import pytest

from engine import mining as MI, sessions as SS


def _utc_ms(y, m, d, hh, mm, zone):
    from zoneinfo import ZoneInfo
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=ZoneInfo(zone)).timestamp() * 1000)


def test_jp225_close_switch():
    assert SS.session("JP225", "2024-11-01") == ("Asia/Tokyo", 540, 900)
    assert SS.session("JP225", "2024-11-04") == ("Asia/Tokyo", 540, 900)
    assert SS.session("JP225", dt.date(2024, 11, 5)) == ("Asia/Tokyo", 540, 930)
    assert SS.session("JP225", "2014-11-03")[2] == 900


def test_local_and_in_cash():
    t = np.array([_utc_ms(2024, 11, 1, 14, 59, "Asia/Tokyo"), _utc_ms(2024, 11, 1, 15, 0, "Asia/Tokyo"),
                  _utc_ms(2024, 11, 5, 15, 0, "Asia/Tokyo"), _utc_ms(2024, 11, 5, 15, 29, "Asia/Tokyo"),
                  _utc_ms(2024, 11, 5, 15, 30, "Asia/Tokyo"), _utc_ms(2024, 11, 9, 10, 0, "Asia/Tokyo")])   # 9 Nov: Saturday
    x = SS.local("JP225", t)
    assert x["close_min"].tolist() == [900, 900, 930, 930, 930, 930]
    assert x["minute"].tolist() == [899, 900, 900, 929, 930, 600]
    assert x["weekday"].tolist() == [4, 4, 1, 1, 1, 5]
    assert SS.in_cash("JP225", t).tolist() == [True, False, True, True, False, False]


def test_local_day_is_the_exchange_day():
    t = np.array([_utc_ms(2024, 11, 5, 0, 30, "Asia/Tokyo")])              # 4 Nov 15:30 UTC: already 5 Nov in Tokyo
    assert SS.local("JP225", t)["close_min"].tolist() == [930]


def test_us_dst_follows_new_york():
    t = np.array([_utc_ms(2024, 3, 8, 9, 30, "America/New_York"), _utc_ms(2024, 3, 11, 9, 30, "America/New_York")])
    assert SS.in_cash("US500", t).tolist() == [True, True]
    assert SS.local("US500", t)["minute"].tolist() == [570, 570]


def test_matches_spec_cash_sessions():
    for s, (z, a, b) in MI.CASH.items():
        if s in SS.CASH:
            assert SS.CASH[s] == (("2000-01-01", z, a, b),)


def test_rows_dated_and_unknown_symbol():
    for s, rows in SS.CASH.items():
        days = [r[0] for r in rows]
        assert days == sorted(days) and len(set(days)) == len(days) and len({r[1] for r in rows}) == 1
    with pytest.raises(KeyError):
        SS.session("EURUSD", "2020-01-02")
    with pytest.raises(ValueError):
        SS.session("JP225", "1999-12-31")
