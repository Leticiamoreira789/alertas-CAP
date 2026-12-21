import asyncio
from datetime import date

import httpx
import pytest

from app.infodengue import InfoDengueError, NotFoundError, fetch_alertcity, parse_rows, week_range

SAMPLE = [
    {"data_iniSE": 1766275200000, "SE": 202552, "casos_est": 6.0, "casos": 6, "Rt": 1.26, "nivel": 2,
     "municipio_nome": "Poços de Caldas", "pop": "172869", "tempmed": "22.19", "umidmed": "71.3"},
    {"data_iniSE": 1765670400000, "SE": 202551, "casos_est": 4.0, "casos": 3, "Rt": None, "nivel": 1,
     "municipio_nome": "Poços de Caldas", "pop": "172869", "tempmed": None, "umidmed": None},
    {"lixo": True},
]


def run(handler, **kw):
    return asyncio.run(fetch_alertcity("3151800", "dengue", base_url="http://x/api", retries=kw.pop("retries", 0),
                                       transport=httpx.MockTransport(handler), today=date(2026, 12, 21), **kw))


def test_parse_rows_sorted_and_typed():
    rows = parse_rows(SAMPLE)
    assert [r["se"] for r in rows] == [202551, 202552]
    assert rows[1]["rt"] == pytest.approx(1.26) and rows[1]["pop"] == 172869
    assert rows[0]["rt"] is None and rows[0]["data_ini"].year == 2025


def test_success_sends_expected_params():
    seen = {}

    def h(req):
        seen.update(dict(req.url.params))
        return httpx.Response(200, json=SAMPLE)

    rows = run(h)
    assert len(rows) == 2
    assert seen["geocode"] == "3151800" and seen["disease"] == "dengue" and seen["format"] == "json"
    assert {"ew_start", "ew_end", "ey_start", "ey_end"} <= seen.keys()


def test_http_500_raises():
    with pytest.raises(InfoDengueError):
        run(lambda r: httpx.Response(500))


def test_timeout_raises_after_retry():
    calls = []

    def h(req):
        calls.append(1)
        raise httpx.ReadTimeout("lento", request=req)

    with pytest.raises(InfoDengueError):
        run(h, retries=1)
    assert len(calls) == 2


def test_empty_is_not_found():
    with pytest.raises(NotFoundError):
        run(lambda r: httpx.Response(200, json=[]))


def test_invalid_json_shape():
    with pytest.raises(InfoDengueError):
        run(lambda r: httpx.Response(200, json={"erro": "x"}))


def test_week_range_crosses_year():
    r = week_range(date(2026, 1, 10), 52)
    assert r["ey_start"] == 2025 and r["ey_end"] == 2026
