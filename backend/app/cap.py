"""Serializador CAP v1.2 (OASIS) em JSON espelhado e XML oficial."""
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

CAP_NS = "urn:oasis:names:tc:emergency:cap:1.2"
BRT = timezone(timedelta(hours=-3))

NIVEIS = {
    1: ("Verde", "Baixo"),
    2: ("Amarelo", "Atenção"),
    3: ("Laranja", "Alerta"),
    4: ("Vermelho", "Emergência"),
}
# nível -> (urgency, severity, certainty, responseType)
CAP_MAP = {
    1: ("Past", "Minor", "Possible", "None"),
    2: ("Future", "Minor", "Possible", "Monitor"),
    3: ("Expected", "Severe", "Likely", "Prepare"),
    4: ("Immediate", "Extreme", "Observed", "Prepare"),
}
DOENCAS = {"dengue": "Dengue", "chikungunya": "Chikungunya", "zika": "Zika"}


def severity_of(nivel: int) -> str:
    return CAP_MAP[nivel][1]


def make_identifier(geocode: str, disease: str, se: int, nivel: int, simulado: bool, now: datetime) -> str:
    base = f"SENTINELA-{geocode}-{disease.upper()}-{se}-N{nivel}"
    return f"{base}-SIM-{now.strftime('%Y%m%dT%H%M%S')}" if simulado else base


def mensagem_populacao(nome: str, disease: str, nivel: int, simulado: bool) -> str:
    d = DOENCAS[disease]
    cor, rotulo = NIVEIS[nivel]
    pre = "EXERCÍCIO – " if simulado else ""
    return (
        f"{pre}ALERTA DE SAÚDE ({cor.upper()}): nível {rotulo.upper()} de {d.upper()} em {nome}. "
        "Elimine água parada, use repelente e procure a UBS se tiver febre e dores no corpo. Disque Saúde: 136."
    )


def build_cap(ctx: dict, sender: str, sender_name: str, now: datetime | None = None) -> dict:
    """ctx: identifier, geocode, nome, uf, disease, se, nivel, rt, casos_est, variacao_pct, origem, regras, simulado"""
    now = (now or datetime.now(BRT)).astimezone(BRT)
    nivel = ctx["nivel"]
    urgency, severity, certainty, response = CAP_MAP[nivel]
    cor, rotulo = NIVEIS[nivel]
    d = DOENCAS[ctx["disease"]]
    local = f"{ctx['nome']}/{ctx['uf']}" if ctx.get("uf") else ctx["nome"]
    prefix = "[EXERCÍCIO] " if ctx["simulado"] else ""
    var = ctx.get("variacao_pct")
    rt = ctx.get("rt")
    desc = (
        f"Município de {local} em nível {cor} ({rotulo}) para {d} na SE {ctx['se']}. "
        f"Casos estimados: {ctx['casos_est']:.0f}"
        + (f"; variação semanal: {var:+.1f}%" if var is not None else "")
        + (f"; Rt: {rt:.2f}" if rt is not None else "")
        + f". Origem do alerta: {ctx['origem']}."
    )
    params = [
        {"valueName": "InfoDengue.SE", "value": str(ctx["se"])},
        {"valueName": "Sentinela.nivel", "value": f"{nivel} ({cor})"},
        {"valueName": "Sentinela.origem", "value": ctx["origem"]},
    ]
    if rt is not None:
        params.append({"valueName": "Rt", "value": f"{rt:.2f}"})
    for rule in ctx.get("regras", []):
        params.append({"valueName": "Sentinela.regra", "value": rule})
    info = {
        "language": "pt-BR",
        "category": "Health",
        "event": f"Alerta epidemiológico de {d}",
        "responseType": response,
        "urgency": urgency,
        "severity": severity,
        "certainty": certainty,
        "effective": now.isoformat(timespec="seconds"),
        "expires": (now + timedelta(days=7)).isoformat(timespec="seconds"),
        "senderName": sender_name,
        "headline": f"{prefix}Alerta {cor} de {d} em {ctx['nome']}",
        "description": desc,
        "instruction": "Elimine focos de água parada, use repelente, mantenha o esquema de vacinação em dia "
        "e procure a unidade de saúde mais próxima em caso de febre alta, dor no corpo ou manchas. Disque Saúde: 136.",
        "web": "https://info.dengue.mat.br/",
        "parameter": params,
        "area": [{"areaDesc": local, "geocode": [{"valueName": "IBGE", "value": ctx["geocode"]}]}],
    }
    alert = {
        "identifier": ctx["identifier"],
        "sender": sender,
        "sent": now.isoformat(timespec="seconds"),
        "status": "Exercise" if ctx["simulado"] else "Actual",
        "msgType": "Alert",
        "scope": "Public",
        "info": [info],
    }
    if ctx["simulado"]:
        alert["note"] = "Alerta simulado para demonstração. Não representa risco real."
    return {"alert": alert}


def _sub(parent: ET.Element, tag: str, text: str) -> None:
    ET.SubElement(parent, tag).text = text


def to_xml(cap: dict) -> str:
    a = cap["alert"]
    root = ET.Element("alert", xmlns=CAP_NS)
    for k in ("identifier", "sender", "sent", "status", "msgType", "scope", "note"):
        if k in a:
            _sub(root, k, a[k])
    for i in a["info"]:
        el = ET.SubElement(root, "info")
        for k in ("language", "category", "event", "responseType", "urgency", "severity", "certainty",
                  "effective", "expires", "senderName", "headline", "description", "instruction", "web"):
            _sub(el, k, i[k])
        for p in i["parameter"]:
            pe = ET.SubElement(el, "parameter")
            _sub(pe, "valueName", p["valueName"])
            _sub(pe, "value", p["value"])
        for ar in i["area"]:
            ae = ET.SubElement(el, "area")
            _sub(ae, "areaDesc", ar["areaDesc"])
            for g in ar["geocode"]:
                ge = ET.SubElement(ae, "geocode")
                _sub(ge, "valueName", g["valueName"])
                _sub(ge, "value", g["value"])
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")
