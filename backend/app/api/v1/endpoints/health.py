from fastapi import APIRouter, Response, status

from app.core.config import get_settings
from app.db.session import check_database_and_postgis
from app.schemas.common import HealthResponse, ReadinessResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def liveness_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
        version="0.1.0",
    )


@router.get("/ready", response_model=ReadinessResponse)
def readiness_check(response: Response) -> ReadinessResponse:
    ok, postgis_version, err = check_database_and_postgis()
    if not ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(
            status="unavailable",
            database_connected=False,
            postgis_version=None,
            detail=err or "Database connection failed.",
        )

    return ReadinessResponse(
        status="ready",
        database_connected=True,
        postgis_version=postgis_version,
        detail=None if postgis_version else "Connected, but PostGIS extension not enabled.",
    )
