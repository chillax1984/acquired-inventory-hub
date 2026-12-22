"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the acquired inventory API."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_version: str = "0.1.0"
    log_level: str = "INFO"
    fx_base_url: str = "https://api.frankfurter.dev"
    fx_connect_timeout_seconds: float = Field(default=2.0, gt=0)
    fx_read_timeout_seconds: float = Field(default=5.0, gt=0)


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings."""

    return Settings()
