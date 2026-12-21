import asyncio
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from . import push, service
from .config import Settings, vapid_configured
from .db import Database
from .infodengue import InfoDengueError, NotFoundError
from .rules import RuleConfig, status_of

log = logging.getLogger("sentinela")
Disease = Literal["dengue", "chikungunya", "zika"]
Geocode = Path(pattern=r"^\d{7}$", description="Código IBGE de 7 dígitos")


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=10)
    auth: str = Field(min_length=4)


class PushSubscription(BaseModel):
    endpoint: str = Field(pattern=r"^https://\S+$")
    keys: PushKeys
    geocode: str | None = Field(default=None, pattern=r"^\d{7}$")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database(settings.db_path)
        app.state.db, app.state.settings = db, settings
        service.init_data(db)
        task = asyncio.create_task(_warmup(app)) if settings.sync_on_start else None
        yield
        if task:
            task.cancel()
        db.close()

    app = FastAPI(title="Sentinela CAP", version="1.0.0", lifespan=lifespan)
    origins = [o.strip() for o in settings.cors_origins.split(",")]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

    def db_of(request: Request) -> Database:
        return request.app.state.db

    @app.get("/api/health")
    def health(request: Request):
        n = db_of(request).query("SELECT count(*) AS n FROM series_epidemiologicas")[0]["n"]
        return {"status": "ok", "db": "duckdb", "linhas_serie": n, "version": app.version,
                "time": datetime.now(timezone.utc).isoformat()}

    @app.get("/api/municipalities")
    def municipalities(request: Request, disease: Disease = "dengue"):
        db = db_of(request)
        out = []
        for m in db.query("SELECT geocode, nome, uf, populacao FROM municipios WHERE monitorado ORDER BY nome"):
            meta = service.series_meta(db, m["geocode"], disease)
            st = status_of(service.evaluated(db, m["geocode"], disease))
            out.append({**m, "disease": disease, "modo": meta["modo"], "atualizado_em": meta["atualizado_em"], "status": st})
        return out

    @app.post("/api/sync/{geocode}")
    async def sync(request: Request, geocode: str = Geocode, disease: Disease = "dengue"):
        try:
            res = await service.sync(db_of(request), request.app.state.settings, geocode, disease)
            for aid in res["alertas_novos"]:
                res["push"] = await asyncio.to_thread(push.notify_alert, db_of(request), request.app.state.settings, aid)
            return res
        except NotFoundError as e:
            raise HTTPException(404, str(e))
        except InfoDengueError as e:
            raise HTTPException(502, f"InfoDengue indisponível e sem cache/seed para {geocode}: {e}")

    @app.get("/api/timeseries/{geocode}")
    def timeseries(request: Request, geocode: str = Geocode, disease: Disease = "dengue"):
        db = db_of(request)
        mun = service.get_municipio(db, geocode)
        ev = service.evaluated(db, geocode, disease)
        if not mun or not ev:
            raise HTTPException(404, "Sem dados para este município. Use POST /api/sync/{geocode}.")
        series = [{**{k: r[k] for k in ("se", "casos_est", "casos", "rt", "tempmed", "umidmed", "nivel", "nivel_final", "regras")},
                   "data_ini": r["data_ini"].isoformat() if r["data_ini"] else None} for r in ev]
        meta = service.series_meta(db, geocode, disease)
        return {"municipio": mun, "disease": disease, "modo": meta["modo"], "atualizado_em": meta["atualizado_em"],
                "regras": service.get_rules(db).model_dump(), "status": status_of(ev), "series": series}

    @app.get("/api/alerts")
    def alerts(request: Request, ativos: bool = True):
        return service.list_alerts(db_of(request), ativos)

    @app.get("/api/alerts/{alert_id}/cap")
    def cap(request: Request, alert_id: str, format: Literal["json", "xml"] = "json"):
        p = service.alert_payload(db_of(request), alert_id)
        if not p:
            raise HTTPException(404, "Alerta não encontrado")
        if format == "xml":
            return Response(p["payload_xml"], media_type="application/cap+xml")
        return Response(p["payload_json"], media_type="application/json")

    @app.get("/api/rules", response_model=RuleConfig)
    def get_rules(request: Request):
        return service.get_rules(db_of(request))

    @app.put("/api/rules", response_model=RuleConfig)
    def put_rules(request: Request, cfg: RuleConfig):
        service.save_rules(db_of(request), cfg, request.app.state.settings)
        return cfg

    @app.post("/api/simulate/{geocode}")
    def simulate(request: Request, geocode: str = Geocode, disease: Disease = "dengue"):
        if not service.get_municipio(db_of(request), geocode):
            raise HTTPException(404, "Município não monitorado. Sincronize antes.")
        a = service.simulate(db_of(request), request.app.state.settings, geocode, disease)
        a["push"] = push.notify_alert(db_of(request), request.app.state.settings, a["id"])
        return a

    def _require_vapid(request: Request) -> None:
        if not vapid_configured(request.app.state.settings):
            raise HTTPException(503, "Web Push não configurado: defina VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY e "
                                     "VAPID_CLAIM_EMAIL no .env (use backend/scripts/generate_vapid.py).")

    @app.get("/api/push/public-key")
    def push_key(request: Request):
        _require_vapid(request)
        return {"publicKey": request.app.state.settings.vapid_public_key}

    @app.post("/api/push/subscribe")
    def push_subscribe(request: Request, sub: PushSubscription):
        _require_vapid(request)
        push.save_subscription(db_of(request), sub.endpoint, sub.keys.p256dh, sub.keys.auth, sub.geocode)
        return {"ok": True, "inscritos": push.count(db_of(request))}

    @app.post("/api/push/test")
    def push_test(request: Request):
        _require_vapid(request)
        r = push.notify_all(db_of(request), request.app.state.settings, "[TESTE] Sentinela CAP",
                            "Notificação de teste: seu dispositivo receberá alertas de saúde.", tag="teste")
        return r

    return app


async def _warmup(app: FastAPI) -> None:
    """Best-effort: tenta atualizar os municípios de demonstração com dados reais ao subir."""
    db, st = app.state.db, app.state.settings
    for g in ("3151800", "3106200", "3550308", "3304557"):
        try:
            await service.sync(db, st, g, "dengue")
        except Exception as e:  # nunca derruba o boot
            log.warning("warmup %s falhou: %s", g, e)

