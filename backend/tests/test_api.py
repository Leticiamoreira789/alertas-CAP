import xml.etree.ElementTree as ET

import httpx
import pytest

from app import service
from app.infodengue import InfoDengueError, NotFoundError
from tests.conftest import mk


def fake_fetch(rows=None, exc=None):
    async def f(geocode, disease, **kw):
        if exc:
            raise exc
        return rows
    return f


def rows_orange():
    r = [{**mk(202640 + i, 100 + i, rt=1.0, nivel=1), "municipio_nome": "Cidade X", "pop": 50000, "data_ini": None}
         for i in range(10)]
    r[-1].update(nivel=3, rt=1.4, casos_est=300.0)
    return r


def do_sync(client, fetcher, geocode="3106200", disease="dengue"):
    async def go():
        return await service.sync(client.app.state.db, client.app.state.settings, geocode, disease, fetcher=fetcher)
    import asyncio
    return asyncio.run(go())


def test_health(client):
    j = client.get("/api/health").json()
    assert j["status"] == "ok" and j["linhas_serie"] > 0


def test_municipalities_seeded(client):
    j = client.get("/api/municipalities").json()
    codes = {m["geocode"] for m in j}
    assert {"3151800", "3106200", "3550308", "3304557"} <= codes
    assert all(m["status"] and m["modo"] == "contingencia" for m in j)


def test_timeseries_shape_and_validation(client):
    j = client.get("/api/timeseries/3151800?disease=zika").json()
    assert j["municipio"]["nome"] == "Poços de Caldas" and j["modo"] == "contingencia"
    assert {"se", "casos_est", "rt", "tempmed", "nivel", "nivel_final"} <= j["series"][0].keys()
    assert client.get("/api/timeseries/abc").status_code == 422
    assert client.get("/api/timeseries/3151800?disease=gripe").status_code == 422
    assert client.get("/api/timeseries/1234567").status_code == 404


def test_sync_live_via_endpoint(client, monkeypatch):
    monkeypatch.setattr(service, "fetch_alertcity", fake_fetch(rows_orange()))
    r = client.post("/api/sync/3106200?disease=dengue")
    assert r.status_code == 200
    j = r.json()
    assert j["modo"] == "live" and j["status"]["nivel_final"] >= 3 and len(j["alertas_ativos"]) == 1
    assert client.get("/api/timeseries/3106200").json()["modo"] == "live"


def test_sync_fallback_cache_on_500_and_timeout(client):
    do_sync(client, fake_fetch(rows_orange()))
    for exc in (InfoDengueError("500"), InfoDengueError("timeout")):
        j = do_sync(client, fake_fetch(exc=exc))
        assert j["modo"] == "cache" and j["semanas"] == 10
        assert client.get("/api/timeseries/3106200").json()["modo"] == "cache"


def test_sync_fallback_seed_for_preset(client):
    j = do_sync(client, fake_fetch(exc=InfoDengueError("down")))
    assert j["modo"] == "contingencia" and j["semanas"] > 40


def test_sync_unknown_city_offline_is_502(client, monkeypatch):
    # fetch_alertcity real aponta para host inválido -> falha de rede
    r = client.post("/api/sync/9999998")
    assert r.status_code == 502


def test_sync_not_found_404(client, monkeypatch):
    monkeypatch.setattr(service, "fetch_alertcity", fake_fetch(exc=NotFoundError("x")))
    assert client.post("/api/sync/9999999").status_code == 404


def test_sync_new_municipality_gets_registered(client, monkeypatch):
    monkeypatch.setattr(service, "fetch_alertcity", fake_fetch(rows_orange()))
    assert client.post("/api/sync/3170206").status_code == 200
    assert any(m["geocode"] == "3170206" and m["nome"] == "Cidade X" for m in client.get("/api/municipalities").json())


def test_alert_lifecycle_and_cap_endpoints(client, monkeypatch):
    monkeypatch.setattr(service, "fetch_alertcity", fake_fetch(rows_orange()))
    client.post("/api/sync/3106200")
    alerts = [a for a in client.get("/api/alerts").json() if a["geocode"] == "3106200"]
    assert len(alerts) == 1 and alerts[0]["nivel"] >= 3
    aid = alerts[0]["id"]
    j = client.get(f"/api/alerts/{aid}/cap?format=json")
    assert j.status_code == 200 and j.json()["alert"]["info"][0]["category"] == "Health"
    x = client.get(f"/api/alerts/{aid}/cap?format=xml")
    assert x.headers["content-type"].startswith("application/cap+xml")
    assert ET.fromstring(x.text).find("{urn:oasis:names:tc:emergency:cap:1.2}info/{urn:oasis:names:tc:emergency:cap:1.2}category").text == "Health"
    assert client.get("/api/alerts/NAO-EXISTE/cap").status_code == 404
    # idempotente
    client.post("/api/sync/3106200")
    assert len([a for a in client.get("/api/alerts").json() if a["geocode"] == "3106200"]) == 1
    # cai para verde -> alerta desativado
    low = [{**mk(202640 + i, 10), "municipio_nome": "BH", "pop": 1, "data_ini": None} for i in range(5)]
    monkeypatch.setattr(service, "fetch_alertcity", fake_fetch(low))
    client.post("/api/sync/3106200")
    assert not [a for a in client.get("/api/alerts").json() if a["geocode"] == "3106200"]
    assert any(a["id"] == aid for a in client.get("/api/alerts?ativos=false").json())


def test_rules_endpoint_recomputes_alerts(client, monkeypatch):
    low = [{**mk(202640 + i, 50, rt=1.15), "municipio_nome": "X", "pop": 1, "data_ini": None} for i in range(6)]
    low[-1]["nivel"] = 2
    monkeypatch.setattr(service, "fetch_alertcity", fake_fetch(low))
    client.post("/api/sync/3550308")
    assert not [a for a in client.get("/api/alerts").json() if a["geocode"] == "3550308"]
    r = client.put("/api/rules", json={"rt_limite": 1.1, "crescimento_pct": 30, "semanas_consecutivas": 2,
                                       "min_casos": 5, "elevacao": 1, "ativa": True})
    assert r.status_code == 200 and client.get("/api/rules").json()["rt_limite"] == 1.1
    got = [a for a in client.get("/api/alerts").json() if a["geocode"] == "3550308"]
    assert got and got[0]["origem"] == "regra_gestor"
    assert client.put("/api/rules", json={"rt_limite": -1}).status_code == 422


def test_simulate_creates_exercise_cap(client):
    r = client.post("/api/simulate/3550308?disease=dengue")
    assert r.status_code == 200
    a = r.json()
    assert a["simulado"] and a["nivel"] == 4 and a["severity"] == "Extreme"
    cap = client.get(f"/api/alerts/{a['id']}/cap").json()["alert"]
    assert cap["status"] == "Exercise" and cap["info"][0]["category"] == "Health"
    assert any(x["id"] == a["id"] for x in client.get("/api/alerts").json())
    assert client.post("/api/simulate/9999999").status_code == 404
