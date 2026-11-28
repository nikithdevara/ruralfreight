from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_and_postgis() -> tuple[bool, str | None, str | None]:
    """Verify PostgreSQL connectivity and installed PostGIS extension version."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            postgis_version = conn.execute(
                text("SELECT PostGIS_Version()")
            ).scalar_one_or_none()
        return True, str(postgis_version) if postgis_version else None, None
    except Exception as exc:
        return False, None, str(exc)
