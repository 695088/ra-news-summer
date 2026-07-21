from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://news:news@localhost:5432/news"
    redis_url: str = "redis://localhost:6379/0"
    session_secret: str = "dev-session-secret-change-me"
    pipeline_enabled: bool = True
    public_window_days: int = 3
    x_bearer_token: str = ""
    hf_client_id: str = ""
    hf_client_secret: str = ""
    hf_redirect_uri: str = "http://localhost:8000/auth/callback"


@lru_cache
def get_settings() -> Settings:
    return Settings()
