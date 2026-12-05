from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite+aiosqlite:///./career_match.db"
    auto_create_schema: bool = True
    seed_sample_jobs: bool = True
    ingest_api_key: SecretStr | None = None
    max_search_limit: int = 50


@lru_cache
def get_settings() -> Settings:
    return Settings()
