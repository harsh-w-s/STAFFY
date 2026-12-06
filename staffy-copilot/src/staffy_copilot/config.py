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

    # LLM: any OpenAI-compatible endpoint. Default is the Google Gemini free tier.
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    # Comma-separated models tried in order when the main one is overloaded (429/503).
    llm_fallback_models: str = "gemini-3.1-flash-lite"
    llm_timeout_seconds: float = 60.0
    # Max model round-trips (tool calls) per user message, to bound cost and latency.
    llm_max_steps: int = 5
    # Only the most recent messages are sent to the model.
    llm_history_messages: int = 30

    # Per-user chat messages allowed per hour (protects the free LLM quota).
    chat_rate_limit_per_hour: int = 30
    # Chat messages per day across ALL users (protects the free LLM quota); 0 = no cap.
    chat_daily_limit: int = 500
    # Minutes a proposed write stays confirmable.
    pending_action_ttl_minutes: int = 15

    @property
    def cors_origin_list(self) -> list[str]:
        return _split(self.cors_origins)

    @property
    def llm_models(self) -> list[str]:
        return [self.llm_model, *_split(self.llm_fallback_models)]


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # values come from the environment
