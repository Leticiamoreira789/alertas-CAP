import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    s = Settings(db_path=str(tmp_path / "t.duckdb"), sync_on_start=False,
                 infodengue_url="http://infodengue.invalid/api/alertcity", infodengue_timeout=0.5)
    with TestClient(create_app(s)) as c:
        yield c


def mk(se, casos, rt=1.0, nivel=1):
    return {"se": se, "data_ini": None, "casos_est": casos, "casos": int(casos), "rt": rt, "nivel": nivel,
            "tempmed": 22.0, "umidmed": 70.0}
