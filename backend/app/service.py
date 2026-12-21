"""Regras de aplicação: sync com fallback, alertas CAP, consultas."""
from datetime import datetime, timezone

from . import seed
from .cap import BRT, build_cap, make_identifier, mensagem_populacao, severity_of, to_xml
from .config import Settings
from .db import Database
from .infodengue import InfoDengueError, NotFoundError, fetch_alertcity
from .rules import RuleConfig, evaluate, status_of

import json


def _now() -> datetime:
    return datetime.now(BRT)


def _utc_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------- inicialização ----------
def init_data(db: Database) -> None:
    if not db.query("SELECT 1 FROM regras_config WHERE id=1"):
        c = RuleConfig()
        db.execute("INSERT INTO regras_config VALUES (1,?,?,?,?,?,?)",
                   [c.rt_limite, c.crescimento_pct, c.semanas_consecutivas, c.min_casos, c.elevacao, c.ativa])
    for g, nome, uf, pop in seed.MUNICIPIOS:
        if not db.query("SELECT 1 FROM municipios WHERE geocode=?", [g]):
            db.execute("INSERT INTO municipios VALUES (?,?,?,?,TRUE)", [g, nome, uf, pop])
        for d in seed.FATOR:
            if not db.query("SELECT 1 FROM series_epidemiologicas WHERE geocode=? AND disease=? LIMIT 1", [g, d]):
                _store_series(db, g, d, seed.generate(g, d, pop), "seed")
                _set_modo(db, g, d, "contingencia")
            refresh_alerts(db, g, d, Settings())


# ---------- regras ----------
def get_rules(db: Database) -> RuleConfig:
    r = db.query("SELECT * FROM regras_config WHERE id=1")[0]
    r.pop("id")
    return RuleConfig(**r)


def save_rules(db: Database, c: RuleConfig, settings: Settings) -> None:
    db.execute("UPDATE regras_config SET rt_limite=?, crescimento_pct=?, semanas_consecutivas=?, min_casos=?, "
               "elevacao=?, ativa=? WHERE id=1",
               [c.rt_limite, c.crescimento_pct, c.semanas_consecutivas, c.min_casos, c.elevacao, c.ativa])
    for r in db.query("SELECT DISTINCT geocode, disease FROM series_epidemiologicas"):
        refresh_alerts(db, r["geocode"], r["disease"], settings)


# ---------- séries ----------
def _store_series(db: Database, geocode: str, disease: str, rows: list[dict], fonte: str) -> None:
    db.execute("DELETE FROM series_epidemiologicas WHERE geocode=? AND disease=?", [geocode, disease])
    now = _utc_naive()
    db.executemany(
        "INSERT INTO series_epidemiologicas VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [[geocode, disease, r["se"], r["data_ini"], r["casos_est"], r["casos"], r["rt"], r["nivel"],
          r["tempmed"], r["umidmed"], fonte, now] for r in rows],
    )


def _set_modo(db: Database, geocode: str, disease: str, modo: str) -> None:
    db.execute("DELETE FROM sync_state WHERE geocode=? AND disease=?", [geocode, disease])
    db.execute("INSERT INTO sync_state VALUES (?,?,?,?)", [geocode, disease, modo, _utc_naive()])


def get_series(db: Database, geocode: str, disease: str) -> list[dict]:
    return db.query("SELECT * FROM series_epidemiologicas WHERE geocode=? AND disease=? ORDER BY se", [geocode, disease])


def get_municipio(db: Database, geocode: str) -> dict | None:
    r = db.query("SELECT geocode, nome, uf, populacao FROM municipios WHERE geocode=?", [geocode])
    return r[0] if r else None


def series_meta(db: Database, geocode: str, disease: str) -> dict:
    rows = get_series(db, geocode, disease)
    if not rows:
        return {"modo": None, "atualizado_em": None, "fonte": None}
    fonte = rows[0]["fonte"]
    st = db.query("SELECT modo FROM sync_state WHERE geocode=? AND disease=?", [geocode, disease])
    modo = st[0]["modo"] if st else ("cache" if fonte == "live" else "contingencia")
    ts = rows[0]["atualizado_em"]
    return {"modo": modo, "fonte": fonte, "atualizado_em": ts.isoformat() + "Z" if ts else None}


def evaluated(db: Database, geocode: str, disease: str) -> list[dict]:
    return evaluate(get_series(db, geocode, disease), get_rules(db))


# ---------- sync ----------
async def sync(db: Database, settings: Settings, geocode: str, disease: str, *, transport=None, fetcher=None) -> dict:
    fetch = fetcher or fetch_alertcity
    mun = get_municipio(db, geocode)
    try:
        rows = await fetch(geocode, disease, base_url=settings.infodengue_url,
                           timeout=settings.infodengue_timeout, transport=transport)
        modo, msg = "live", "Dados ao vivo do InfoDengue."
        if not mun:
            first = rows[-1]
            db.execute("INSERT INTO municipios VALUES (?,?,?,?,TRUE)",
                       [geocode, first["municipio_nome"] or f"Município {geocode}", "", first["pop"] or 0])
        elif rows[-1]["pop"] and not mun["populacao"]:
            db.execute("UPDATE municipios SET populacao=? WHERE geocode=?", [rows[-1]["pop"], geocode])
        _store_series(db, geocode, disease, rows, "live")
    except NotFoundError:
        raise
    except InfoDengueError as exc:
        existing = get_series(db, geocode, disease)
        if existing:
            modo = "cache" if existing[0]["fonte"] == "live" else "contingencia"
            msg = f"InfoDengue indisponível; usando {'último dado em cache' if modo == 'cache' else 'seed de contingência'}."
        elif mun:
            _store_series(db, geocode, disease, seed.generate(geocode, disease, mun["populacao"] or 100000), "seed")
            modo, msg = "contingencia", "InfoDengue indisponível; seed de contingência carregado."
        else:
            raise InfoDengueError(str(exc))
    _set_modo(db, geocode, disease, modo)
    novos: list[str] = []
    ids = refresh_alerts(db, geocode, disease, settings, novos)
    ev = evaluated(db, geocode, disease)
    meta = series_meta(db, geocode, disease)
    return {"geocode": geocode, "disease": disease, "modo": modo, "fonte": meta["fonte"], "semanas": len(ev),
            "atualizado_em": meta["atualizado_em"], "mensagem": msg, "alertas_ativos": ids, "alertas_novos": novos, "status": status_of(ev)}


# ---------- alertas ----------
def _ctx(db: Database, geocode: str, disease: str, st: dict, simulado: bool, origem: str, now: datetime) -> dict:
    mun = get_municipio(db, geocode)
    ctx = {"geocode": geocode, "nome": mun["nome"], "uf": mun["uf"], "disease": disease, "se": st["se"],
           "nivel": st["nivel_final"], "rt": st["rt"], "casos_est": st["casos_est"],
           "variacao_pct": st["variacao_pct"], "origem": origem, "regras": st["regras"], "simulado": simulado}
    ctx["identifier"] = make_identifier(geocode, disease, st["se"], ctx["nivel"], simulado, now)
    return ctx


def _insert_alert(db: Database, ctx: dict, settings: Settings, now: datetime) -> str:
    cap = build_cap(ctx, settings.cap_sender, settings.cap_sender_name, now)
    info = cap["alert"]["info"][0]
    db.execute("INSERT INTO alertas_cap VALUES (?,?,?,?,?,?,?,TRUE,?,?,?,?,?,?)",
               [ctx["identifier"], ctx["geocode"], ctx["disease"], ctx["se"], ctx["nivel"], ctx["origem"],
                ctx["simulado"], cap["alert"]["sent"], info["headline"],
                mensagem_populacao(ctx["nome"], ctx["disease"], ctx["nivel"], ctx["simulado"]),
                json.dumps(cap, ensure_ascii=False), to_xml(cap), _utc_naive()])
    return ctx["identifier"]


def refresh_alerts(db: Database, geocode: str, disease: str, settings: Settings, created: list[str] | None = None) -> list[str]:
    ev = evaluated(db, geocode, disease)
    st = status_of(ev)
    keep = None
    if st and st["nivel_final"] >= 3:
        now = _now()
        origem = "regra_gestor" if st["regras"] else "infodengue"
        ctx = _ctx(db, geocode, disease, st, False, origem, now)
        keep = ctx["identifier"]
        if not db.query("SELECT 1 FROM alertas_cap WHERE identifier=?", [keep]):
            _insert_alert(db, ctx, settings, now)
            if created is not None:
                created.append(keep)
    db.execute("UPDATE alertas_cap SET ativo=(identifier=?) WHERE geocode=? AND disease=? AND ativo",
               [keep or "", geocode, disease])
    return [keep] if keep else []


def simulate(db: Database, settings: Settings, geocode: str, disease: str) -> dict:
    ev = evaluated(db, geocode, disease)
    st = status_of(ev) or {"se": int(_now().strftime("%G%V")), "rt": None, "casos_est": 0, "variacao_pct": None,
                           "regras": []}
    st = {**st, "nivel_final": 4, "rt": max(st["rt"] or 0, 1.9), "casos_est": max(st["casos_est"] * 2.5, 120.0),
          "variacao_pct": 62.0, "regras": ["SIMULACAO"]}
    now = _now()
    ctx = _ctx(db, geocode, disease, st, True, "simulacao", now)
    _insert_alert(db, ctx, settings, now)
    return alert_summary(db, ctx["identifier"])


ALERT_SQL = """SELECT a.identifier, a.geocode, m.nome AS municipio, m.uf, a.disease, a.se, a.nivel, a.origem,
  a.simulado, a.ativo, a.sent, a.headline, a.mensagem FROM alertas_cap a JOIN municipios m USING(geocode)"""


def _summ(r: dict) -> dict:
    r["id"] = r.pop("identifier")
    r["severity"] = severity_of(r["nivel"])
    return r


def list_alerts(db: Database, only_active: bool = True) -> list[dict]:
    where = "WHERE a.ativo" if only_active else ""
    return [_summ(r) for r in db.query(f"{ALERT_SQL} {where} ORDER BY a.criado_em DESC")]


def alert_summary(db: Database, alert_id: str) -> dict | None:
    r = db.query(f"{ALERT_SQL} WHERE a.identifier=?", [alert_id])
    return _summ(r[0]) if r else None


def alert_payload(db: Database, alert_id: str) -> dict | None:
    r = db.query("SELECT payload_json, payload_xml FROM alertas_cap WHERE identifier=?", [alert_id])
    return r[0] if r else None
