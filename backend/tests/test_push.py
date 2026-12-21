import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from py_vapid import Vapid
from pywebpush import WebPushException

from app import push
from app.config import Settings
from app.main import create_app

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from generate_vapid import generate  # noqa: E402

KEYS = generate("teste@example.org")
SUB = {"endpoint": "https://push.example/abc", "keys": {"p256dh": "BPubKeyPubKeyPubKey", "auth": "authsecret"}}


def make_client(tmp_path, configured=True):
    kw = dict(vapid_public_key=KEYS["VAPID_PUBLIC_KEY"], vapid_private_key=KEYS["VAPID_PRIVATE_KEY"],
              vapid_claim_email=KEYS["VAPID_CLAIM_EMAIL"]) if configured else {}
    s = Settings(db_path=str(tmp_path / "p.duckdb"), sync_on_start=False,
                 infodengue_url="http://infodengue.invalid/x", infodengue_timeout=0.5, **kw)
    return TestClient(create_app(s))


@pytest.fixture
def pc(tmp_path):
    with make_client(tmp_path) as c:
        yield c


@pytest.fixture
def sent(monkeypatch):
    calls = []
    monkeypatch.setattr(push, "webpush", lambda **kw: calls.append(kw) or object())
    return calls


def test_generated_keys_are_usable_by_pywebpush():
    v = Vapid.from_string(KEYS["VAPID_PRIVATE_KEY"])
    assert v.sign({"sub": "mailto:a@b.c", "aud": "https://push.example"})
    assert len(KEYS["VAPID_PUBLIC_KEY"]) == 87


def test_public_key_ok(pc):
    r = pc.get("/api/push/public-key")
    assert r.status_code == 200 and r.json() == {"publicKey": KEYS["VAPID_PUBLIC_KEY"]}


def test_public_key_503_without_config(tmp_path):
    with make_client(tmp_path, configured=False) as c:
        r = c.get("/api/push/public-key")
        assert r.status_code == 503 and "VAPID" in r.json()["detail"]
        assert c.post("/api/push/subscribe", json=SUB).status_code == 503


def test_subscribe_and_duplicate_upsert(pc):
    assert pc.post("/api/push/subscribe", json=SUB).json() == {"ok": True, "inscritos": 1}
    again = {**SUB, "keys": {"p256dh": "BNewKeyNewKeyNewKey", "auth": "newauth"}}
    assert pc.post("/api/push/subscribe", json=again).json()["inscritos"] == 1
    row = pc.app.state.db.query("SELECT * FROM push_subscriptions")[0]
    assert row["p256dh"] == "BNewKeyNewKeyNewKey"


def test_subscribe_validation(pc):
    assert pc.post("/api/push/subscribe", json={**SUB, "endpoint": "http://insecure"}).status_code == 422
    assert pc.post("/api/push/subscribe", json={"endpoint": "https://x.y"}).status_code == 422
    assert pc.post("/api/push/subscribe", json={**SUB, "geocode": "12"}).status_code == 422


def test_push_test_endpoint_sends(pc, sent):
    pc.post("/api/push/subscribe", json=SUB)
    r = pc.post("/api/push/test").json()
    assert r["enviados"] == 1 and len(sent) == 1
    assert sent[0]["subscription_info"]["endpoint"] == SUB["endpoint"]
    assert sent[0]["vapid_claims"]["sub"] == "mailto:teste@example.org"


def test_simulate_triggers_push_with_exercise_prefix(pc, sent):
    pc.post("/api/push/subscribe", json=SUB)
    a = pc.post("/api/simulate/3550308").json()
    assert a["push"]["enviados"] == 1
    import json
    body = json.loads(sent[0]["data"])
    assert body["title"].startswith("[EXERCÍCIO]") and "Disque Saúde" in body["body"]


def test_geocode_filter(pc, sent):
    pc.post("/api/push/subscribe", json={**SUB, "geocode": "3106200"})
    pc.post("/api/push/subscribe", json={**SUB, "endpoint": "https://push.example/other", "geocode": None})
    pc.post("/api/simulate/3550308")
    assert len(sent) == 1 and sent[0]["subscription_info"]["endpoint"] == "https://push.example/other"


class _Resp:
    def __init__(self, code): self.status_code = code


@pytest.mark.parametrize("code,removed", [(410, 1), (404, 1), (500, 0)])
def test_expired_endpoint_removed(pc, monkeypatch, code, removed):
    def boom(**kw):
        raise WebPushException("x", response=_Resp(code))
    monkeypatch.setattr(push, "webpush", boom)
    pc.post("/api/push/subscribe", json=SUB)
    r = pc.post("/api/push/test").json()
    assert r["removidos"] == removed and push.count(pc.app.state.db) == 1 - removed


def test_sync_new_alert_notifies(pc, sent, monkeypatch):
    from app import service
    from tests.test_api import fake_fetch, rows_orange
    monkeypatch.setattr(service, "fetch_alertcity", fake_fetch(rows_orange()))
    pc.post("/api/push/subscribe", json=SUB)
    r = pc.post("/api/sync/3106200").json()
    assert r["alertas_novos"] and r["push"]["enviados"] == 1
    sent.clear()
    assert "push" not in pc.post("/api/sync/3106200").json() and not sent  # idempotente: sem novo alerta, sem push
