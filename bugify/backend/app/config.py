"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Store environment-backed settings with safe local defaults."""

    mongodb_uri: str = "mongodb://localhost:27017"
    db_name: str = "bugify"
    jwt_secret: str = "change-me-for-local-development"
    jwt_expire_minutes: int = 480
    llm_provider: str = "gemini"
    llm_api_key: str = ""
    llm_model: str = ""
    embed_model: str = ""
    frontend_url: str = "http://localhost:5173"
    dup_threshold: float = 0.55

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
