import os

import pytest
from fastapi.testclient import TestClient

from app.db.session import check_database_and_postgis
from app.main import app

client = TestClient(app)


def test_liveness_endpoint_returns_ok() -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "RuralFreight API"
    assert body["version"] == "0.1.0"


def test_cors_headers_for_frontend_origin() -> None:
    res = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"


def test_readiness_endpoint_returns_503_when_db_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.check_database_and_postgis",
        lambda: (False, None, "connection refused"),
    )
    res = client.get("/api/v1/ready")
    assert res.status_code == 503
    body = res.json()
    assert body["status"] == "unavailable"
    assert body["databaseConnected"] is False


def test_readiness_endpoint_returns_200_when_db_and_postgis_mocked_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.check_database_and_postgis",
        lambda: (True, "3.4 USE_GEOS=1", None),
    )
    res = client.get("/api/v1/ready")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ready"
    assert body["databaseConnected"] is True
    assert body["postgisVersion"] == "3.4 USE_GEOS=1"


@pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1",
    reason="Live PostgreSQL/PostGIS instance not running (set RUN_DB_TESTS=1 to run).",
)
def test_live_postgresql_and_postgis_connectivity() -> None:
    ok, postgis_version, err = check_database_and_postgis()
    assert ok is True, f"Live DB check failed: {err}"
    assert postgis_version is not None
