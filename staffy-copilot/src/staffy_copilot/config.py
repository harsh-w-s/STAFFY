"""Settings loaded from environment variables (and a local, gitignored .env file)."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # postgresql+asyncpg://user:password@host:5432/dbname
    database_url: str
    # Must be the same value as the Spring backend's JWT_SECRET.
    jwt_secret: str = Field(min_length=32)
    # Base URL of the Spring backend; the copilot calls it with the user's own token.
    staffy_api_url: str = "http://localhost:8080"
    staffy_api_timeout_seconds: float = 10.0
    # Comma-separated list of browser origins allowed to call the copilot.
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # values come from the environment
