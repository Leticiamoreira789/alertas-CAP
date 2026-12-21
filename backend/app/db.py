import threading
from typing import Any, Sequence

import duckdb

DDL = """
CREATE TABLE IF NOT EXISTS municipios(
  geocode VARCHAR PRIMARY KEY, nome VARCHAR, uf VARCHAR, populacao INTEGER, monitorado BOOLEAN DEFAULT TRUE);
CREATE TABLE IF NOT EXISTS series_epidemiologicas(
  geocode VARCHAR, disease VARCHAR, se INTEGER, data_ini DATE, casos_est DOUBLE, casos INTEGER,
  rt DOUBLE, nivel INTEGER, tempmed DOUBLE, umidmed DOUBLE, fonte VARCHAR, atualizado_em TIMESTAMP,
  PRIMARY KEY(geocode, disease, se));
CREATE TABLE IF NOT EXISTS alertas_cap(
  identifier VARCHAR PRIMARY KEY, geocode VARCHAR, disease VARCHAR, se INTEGER, nivel INTEGER,
  origem VARCHAR, simulado BOOLEAN, ativo BOOLEAN, sent VARCHAR, headline VARCHAR, mensagem VARCHAR,
  payload_json VARCHAR, payload_xml VARCHAR, criado_em TIMESTAMP);
CREATE TABLE IF NOT EXISTS regras_config(
  id INTEGER PRIMARY KEY, rt_limite DOUBLE, crescimento_pct DOUBLE, semanas_consecutivas INTEGER,
  min_casos DOUBLE, elevacao INTEGER, ativa BOOLEAN);
CREATE TABLE IF NOT EXISTS push_subscriptions(
  id VARCHAR PRIMARY KEY, endpoint VARCHAR UNIQUE, p256dh VARCHAR, auth VARCHAR,
  geocode_opcional VARCHAR, created_at TIMESTAMP);
CREATE TABLE IF NOT EXISTS sync_state(
  geocode VARCHAR, disease VARCHAR, modo VARCHAR, tentativa_em TIMESTAMP, PRIMARY KEY(geocode, disease));
"""


class Database:
    """Conexão DuckDB única protegida por lock (DuckDB não é thread-safe por conexão)."""

    def __init__(self, path: str):
        self._con = duckdb.connect(path)
        self._lock = threading.RLock()
        with self._lock:
            for stmt in filter(None, (s.strip() for s in DDL.split(";"))):
                self._con.execute(stmt)

    def query(self, sql: str, params: Sequence[Any] = ()) -> list[dict]:
        with self._lock:
            cur = self._con.execute(sql, list(params))
            if cur.description is None:
                return []
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]

    def execute(self, sql: str, params: Sequence[Any] = ()) -> None:
        with self._lock:
            self._con.execute(sql, list(params))

    def executemany(self, sql: str, rows: list[Sequence[Any]]) -> None:
        if not rows:
            return
        with self._lock:
            self._con.executemany(sql, [list(r) for r in rows])

    def close(self) -> None:
        with self._lock:
            self._con.close()
