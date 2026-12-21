"""Motor de regras híbrido: nível oficial do InfoDengue + regras do gestor."""
from dataclasses import asdict, dataclass

from pydantic import BaseModel, Field


class RuleConfig(BaseModel):
    rt_limite: float = Field(1.2, ge=0, le=10)
    crescimento_pct: float = Field(30.0, ge=0, le=1000)
    semanas_consecutivas: int = Field(2, ge=1, le=8)
    min_casos: float = Field(5.0, ge=0, description="Piso de casos estimados p/ evitar ruído em números pequenos")
    elevacao: int = Field(1, ge=0, le=3)
    ativa: bool = True


def evaluate(rows: list[dict], cfg: RuleConfig) -> list[dict]:
    """rows em ordem crescente de SE. Devolve cópias com `nivel_final` e `regras`."""
    out, streak = [], 0
    for i, r in enumerate(rows):
        base = int(r.get("nivel") or 1)
        fired: list[str] = []
        if i > 0:
            prev = rows[i - 1]["casos_est"] or 0.0
            cur = r["casos_est"] or 0.0
            growing = prev >= cfg.min_casos and cur > prev * (1 + cfg.crescimento_pct / 100)
            streak = streak + 1 if growing else 0
        if cfg.ativa:
            if r.get("rt") is not None and r["rt"] > cfg.rt_limite and (r["casos_est"] or 0) >= cfg.min_casos:
                fired.append("RT_ACIMA_LIMITE")
            if streak >= cfg.semanas_consecutivas:
                fired.append("CRESCIMENTO_ACELERADO")
        final = min(4, base + cfg.elevacao) if fired else base
        out.append({**r, "nivel_final": final, "regras": fired})
    return out


def variacao_pct(rows: list[dict]) -> float | None:
    if len(rows) < 2 or not rows[-2]["casos_est"]:
        return None
    return round((rows[-1]["casos_est"] / rows[-2]["casos_est"] - 1) * 100, 1)


def status_of(evaluated: list[dict]) -> dict | None:
    if not evaluated:
        return None
    last = evaluated[-1]
    return {
        "se": last["se"],
        "data_ini": last["data_ini"].isoformat() if last["data_ini"] else None,
        "nivel_oficial": last["nivel"],
        "nivel_final": last["nivel_final"],
        "rt": last["rt"],
        "casos_est": last["casos_est"],
        "variacao_pct": variacao_pct(evaluated),
        "regras": last["regras"],
    }


DEFAULT_RULES = RuleConfig()
__all__ = ["RuleConfig", "evaluate", "status_of", "variacao_pct", "DEFAULT_RULES", "asdict"]
