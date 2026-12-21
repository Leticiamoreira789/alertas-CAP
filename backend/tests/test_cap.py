import xml.etree.ElementTree as ET
from datetime import datetime

from app.cap import BRT, build_cap, to_xml

CTX = {"identifier": "SENTINELA-3106200-DENGUE-202649-N3", "geocode": "3106200", "nome": "Belo Horizonte",
       "uf": "MG", "disease": "dengue", "se": 202649, "nivel": 3, "rt": 1.3, "casos_est": 900.0,
       "variacao_pct": 12.0, "origem": "infodengue", "regras": ["RT_ACIMA_LIMITE"], "simulado": False}
NOW = datetime(2026, 12, 21, 17, 0, tzinfo=BRT)
NS = {"c": "urn:oasis:names:tc:emergency:cap:1.2"}


def test_json_required_fields():
    a = build_cap(CTX, "x@y.z", "Sentinela", NOW)["alert"]
    for k in ("identifier", "sender", "sent", "status", "msgType", "scope", "info"):
        assert k in a
    i = a["info"][0]
    assert i["category"] == "Health"
    assert (i["urgency"], i["severity"], i["certainty"]) == ("Expected", "Severe", "Likely")
    for k in ("headline", "instruction", "description", "event", "area"):
        assert i[k]
    assert i["area"][0]["geocode"][0] == {"valueName": "IBGE", "value": "3106200"}
    assert a["status"] == "Actual" and a["sent"] == "2026-12-21T17:00:00-03:00"


def test_red_maps_to_extreme_immediate():
    i = build_cap({**CTX, "nivel": 4}, "x", "y", NOW)["alert"]["info"][0]
    assert (i["urgency"], i["severity"]) == ("Immediate", "Extreme")


def test_xml_valid_and_namespaced():
    root = ET.fromstring(to_xml(build_cap(CTX, "x@y.z", "Sentinela", NOW)))
    assert root.tag == "{urn:oasis:names:tc:emergency:cap:1.2}alert"
    assert root.findtext("c:info/c:category", namespaces=NS) == "Health"
    assert root.findtext("c:identifier", namespaces=NS) == CTX["identifier"]
    assert root.findtext("c:info/c:area/c:geocode/c:value", namespaces=NS) == "3106200"
    order = [e.tag.split("}")[1] for e in root]
    assert order[:6] == ["identifier", "sender", "sent", "status", "msgType", "scope"]


def test_xml_escapes_special_chars():
    ctx = {**CTX, "nome": "A & B <C>"}
    root = ET.fromstring(to_xml(build_cap(ctx, "x", "y", NOW)))
    assert "A & B <C>" in root.findtext("c:info/c:headline", namespaces=NS)


def test_simulated_is_exercise():
    a = build_cap({**CTX, "simulado": True}, "x", "y", NOW)["alert"]
    assert a["status"] == "Exercise" and "EXERCÍCIO" in a["info"][0]["headline"] and "note" in a
