from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "KaushalVision AI"
    app_version: str = "1.0.0"
    app_env: str = "development"
    secret_key: str = "kaushalvision-ai-dev-secret-key-2026-change-in-prod"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    database_url: str = "sqlite:///./kaushalvision.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    tesseract_cmd: str = ""
    upload_dir: str = "./uploads"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
