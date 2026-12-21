"""Web Push (VAPID) sem serviços externos além do push service do próprio navegador."""
import json
import logging
import uuid
from datetime import datetime, timezone

from pywebpush import WebPushException, webpush

from .config import Settings, vapid_configured
from .db import Database

log = logging.getLogger("sentinela.push")


def save_subscription(db: Database, endpoint: str, p256dh: str, auth: str, geocode: str | None) -> None:
    db.execute("DELETE FROM push_subscriptions WHERE endpoint=?", [endpoint])
    db.execute("INSERT INTO push_subscriptions VALUES (?,?,?,?,?,?)",
               [str(uuid.uuid4()), endpoint, p256dh, auth, geocode,
                datetime.now(timezone.utc).replace(tzinfo=None)])


def count(db: Database) -> int:
    return db.query("SELECT count(*) AS n FROM push_subscriptions")[0]["n"]


def _send_one(sub: dict, payload: str, s: Settings) -> bool:
    """True se entregue; remove a inscrição quando o endpoint expirou (404/410)."""
    return webpush(
        subscription_info={"endpoint": sub["endpoint"], "keys": {"p256dh": sub["p256dh"], "auth": sub["auth"]}},
        data=payload,
        vapid_private_key=s.vapid_private_key,
        vapid_claims={"sub": f"mailto:{s.vapid_claim_email}"},
        ttl=3600,
    ) is not None


def notify_all(db: Database, s: Settings, title: str, body: str, *, geocode: str | None = None,
               tag: str = "sentinela", url: str = "/") -> dict:
    """Envia a todos os inscritos (ou aos do município/sem filtro). Nunca levanta exceção."""
    result = {"enviados": 0, "removidos": 0, "falhas": 0}
    if not vapid_configured(s):
        return result
    if geocode:
        subs = db.query("SELECT * FROM push_subscriptions WHERE geocode_opcional IS NULL OR geocode_opcional=?", [geocode])
    else:
        subs = db.query("SELECT * FROM push_subscriptions")
    payload = json.dumps({"title": title, "body": body, "url": url, "tag": tag}, ensure_ascii=False)
    for sub in subs:
        try:
            _send_one(sub, payload, s)
            result["enviados"] += 1
        except WebPushException as e:
            status = getattr(e.response, "status_code", None)
            if status in (404, 410):
                db.execute("DELETE FROM push_subscriptions WHERE endpoint=?", [sub["endpoint"]])
                result["removidos"] += 1
            else:
                log.warning("push falhou (%s): %s", status, e)
                result["falhas"] += 1
        except Exception as e:  # noqa: BLE001
            log.warning("push erro inesperado: %s", e)
            result["falhas"] += 1
    return result


def notify_alert(db: Database, s: Settings, alert_id: str) -> dict:
    """Dispara o push com headline + instruction do CAP do alerta."""
    r = db.query("SELECT geocode, payload_json FROM alertas_cap WHERE identifier=?", [alert_id])
    if not r:
        return {"enviados": 0, "removidos": 0, "falhas": 0}
    info = json.loads(r[0]["payload_json"])["alert"]["info"][0]
    return notify_all(db, s, info["headline"], info["instruction"], geocode=r[0]["geocode"], tag=alert_id)
