from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RuralFreight API"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://127.0.0.1:5173", "http://localhost:5173"]
    )
    database_url: str = (
        "postgresql+psycopg://ruralfreight:ruralfreight@localhost:5432/ruralfreight"
    )
    storage_backend: str = "local"
    local_storage_path: str = "./uploads"

    # Routing provider
    routing_provider: str = "haversine"
    routing_provider_url: str | None = None

    # Tracking
    tracking_rate_limit_seconds: int = 5

    # Authentication & JWT
    jwt_secret_key: str = "dev-only-change-in-production-min-32-chars-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    refresh_cookie_name: str = "rf_refresh_token"
    cookie_secure: bool = False

    @property
    def effective_cookie_secure(self) -> bool:
        return self.cookie_secure or self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
