from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "KESTREL"
    secret_key: str = Field(
        default="kestrel-dev-secret-key-change-in-production-7c4a9e2b",
        validation_alias=AliasChoices("SECRET_KEY", "JWT_SECRET_KEY"),
    )
    access_token_expire_minutes: int = 120
    refresh_token_expire_days: int = 7

    database_url: str = "postgresql+asyncpg://kestrel:kestrel_dev@localhost:5432/kestrel"
    database_url_sync: str = ""
    redis_url: str = "redis://localhost:6379/0"

    cors_origins: str = "http://localhost:5173,http://localhost:3000,https://kestrel.patbots.com"

    # Seeded demo user
    demo_user_email: str = "demo@kestrel.ai"
    demo_user_password: str = "kestrel-demo-2026"

    # Market data provider: simulated | alpaca | polygon
    market_data_provider: str = "simulated"
    alpaca_api_key: str = ""
    alpaca_api_secret: str = ""
    polygon_api_key: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def async_database_url(self) -> str:
        url = self.database_url
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://") and "+asyncpg" not in url:
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    @property
    def sync_database_url(self) -> str:
        url = self.database_url_sync or self.database_url
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if "+asyncpg" in url:
            return url.replace("+asyncpg", "+psycopg", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def is_simulated_mode(self) -> bool:
        return self.market_data_provider.lower() == "simulated"


@lru_cache
def get_settings() -> Settings:
    return Settings()
