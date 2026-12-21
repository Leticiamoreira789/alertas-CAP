"""Cliente assíncrono do InfoDengue (Fiocruz/FGV) com timeout e retry."""
from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx

DISEASES = ("dengue", "chikungunya", "zika")


class InfoDengueError(Exception):
    """API indisponível, lenta ou com resposta inválida."""


class NotFoundError(InfoDengueError):
    """Geocode sem dados no InfoDengue."""


def _f(v: Any) -> float | None:
    try:
        return None if v is None or v == "" else float(v)
    except (TypeError, ValueError):
        return None


def parse_rows(data: Any) -> list[dict]:
    if not isinstance(data, list):
        raise InfoDengueError("Resposta inesperada do InfoDengue (não é uma lista)")
    rows = []
    for r in data:
        try:
            se = int(r["SE"])
            ms = r.get("data_iniSE")
            d = datetime.fromtimestamp(ms / 1000, timezone.utc).date() if ms else None
        except (KeyError, TypeError, ValueError):
            continue
        nivel = r.get("nivel")
        rows.append(
            {
                "se": se,
                "data_ini": d,
                "casos_est": _f(r.get("casos_est")) or 0.0,
                "casos": int(_f(r.get("casos")) or 0),
                "rt": _f(r.get("Rt")),
                "nivel": int(nivel) if nivel in (1, 2, 3, 4) else 1,
                "tempmed": _f(r.get("tempmed")),
                "umidmed": _f(r.get("umidmed")),
                "municipio_nome": r.get("municipio_nome"),
                "pop": int(_f(r.get("pop")) or 0),
            }
        )
    rows.sort(key=lambda x: x["se"])
    return rows


def week_range(today: date, weeks: int = 52) -> dict[str, int]:
    start = today - timedelta(weeks=weeks)
    s, e = start.isocalendar(), today.isocalendar()
    return {"ew_start": s[1], "ew_end": e[1], "ey_start": s[0], "ey_end": e[0]}


async def fetch_alertcity(
    geocode: str,
    disease: str,
    *,
    base_url: str,
    timeout: float = 8.0,
    weeks: int = 52,
    retries: int = 1,
    transport: httpx.AsyncBaseTransport | None = None,
    today: date | None = None,
) -> list[dict]:
    params = {"geocode": geocode, "disease": disease, "format": "json", **week_range(today or date.today(), weeks)}
    last: Exception | None = None
    for _ in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout, transport=transport) as c:
                resp = await c.get(base_url, params=params)
            if resp.status_code == 404:
                raise NotFoundError(f"Geocode {geocode} não encontrado")
            resp.raise_for_status()
            rows = parse_rows(resp.json())
            if not rows:
                raise NotFoundError(f"Sem dados do InfoDengue para o geocode {geocode}")
            return rows
        except NotFoundError:
            raise
        except (httpx.HTTPError, ValueError, InfoDengueError) as exc:
            last = exc
    raise InfoDengueError(f"InfoDengue indisponível: {last!r}")
