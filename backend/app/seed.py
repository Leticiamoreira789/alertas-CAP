"""Seed realista (determinístico) usado quando o InfoDengue está fora e não há cache."""
import math
from datetime import date, timedelta

MUNICIPIOS = [
    ("3151800", "Poços de Caldas", "MG", 169838),
    ("3106200", "Belo Horizonte", "MG", 2315560),
    ("3550308", "São Paulo", "SP", 11451999),
    ("3304557", "Rio de Janeiro", "RJ", 6211223),
    ("3509502", "Campinas", "SP", 1139047),
    ("4106902", "Curitiba", "PR", 1773718),
    ("2927408", "Salvador", "BA", 2417678),
    ("2304400", "Fortaleza", "CE", 2428678),
]

# (incidência-base/100k, amplitude/100k, semanas até o pico a partir de hoje (negativo = passado), largura)
PERFIS = {
    "3151800": (4, 38, 2, 7),
    "3106200": (6, 70, 1, 6),
    "3550308": (1.5, 8, -6, 8),
    "3304557": (5, 22, 3, 7),
    "3509502": (3, 30, 0, 7),
    "4106902": (1, 6, -8, 8),
    "2927408": (4, 28, 1, 8),
    "2304400": (3, 20, -2, 8),
}
FATOR = {"dengue": 1.0, "chikungunya": 0.18, "zika": 0.05}


def _nivel(inc: float, rt: float) -> int:
    if inc >= 50 and rt > 1.0:
        return 4
    if inc >= 25 and rt > 1.0:
        return 3
    if inc >= 8 or rt > 1.2:
        return 2
    return 1


def generate(geocode: str, disease: str, pop: int, today: date | None = None, weeks: int = 52) -> list[dict]:
    today = today or date.today()
    base, amp, peak, width = PERFIS.get(geocode, (3, 15, 0, 8))
    f = FATOR[disease]
    seed = sum(int(c) for c in geocode) % 7
    vals = []
    for k in range(weeks):
        off = k - (weeks - 1)  # 0 = semana atual
        wave = math.exp(-(((off - peak) / width) ** 2))
        noise = 1 + 0.08 * math.sin(k * 1.7 + seed)
        inc = (base + amp * wave) * f * noise
        vals.append(inc * pop / 100000)
    rows = []
    monday = today - timedelta(days=today.weekday())
    for k, casos in enumerate(vals):
        prev = vals[k - 1] if k else casos
        rt = max(0.5, min(2.2, 1 + 1.6 * ((casos / max(prev, 0.5)) - 1) + 0.05))
        d = monday - timedelta(weeks=(weeks - 1 - k))
        iso = d.isocalendar()
        inc = casos / pop * 100000
        rows.append(
            {
                "se": iso[0] * 100 + iso[1],
                "data_ini": d,
                "casos_est": round(casos, 1),
                "casos": int(round(casos * 0.85)),
                "rt": round(rt, 3),
                "nivel": _nivel(inc / max(f, 0.05) if f < 1 else inc, rt),
                "tempmed": round(23 + 4 * math.sin((d.timetuple().tm_yday - 30) / 365 * 2 * math.pi), 1),
                "umidmed": round(70 + 8 * math.sin((d.timetuple().tm_yday + 20) / 365 * 2 * math.pi), 1),
            }
        )
    return rows
