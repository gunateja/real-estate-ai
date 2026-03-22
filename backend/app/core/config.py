import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ENVIRONMENT: str = "production"
    PORT: int = 8000
    SECRET_KEY: str = "change-me-in-railway-env-vars-minimum-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Railway auto-injects DATABASE_URL from PostgreSQL plugin
    DATABASE_URL: str = ""
    # Railway auto-injects REDIS_URL from Redis plugin (optional)
    REDIS_URL: Optional[str] = None

    CORS_ORIGINS: List[str] = ["*"]
    ADMIN_EMAIL: str = "admin@reai.in"
    ADMIN_PASSWORD: str = "Admin@12345!"
    ML_MODELS_PATH: str = "/app/ml_models"
    SUPPORTED_CITIES: List[str] = ["Hyderabad", "Bangalore", "Tirupati"]
    OPENAI_API_KEY: str = ""
    ML_SERVICE_URL: str = ""

    def get_async_db_url(self) -> str:
        url = self.DATABASE_URL
        if not url:
            return "sqlite+aiosqlite:///./reai.db"
        # Railway gives postgres:// — convert to asyncpg driver
        url = url.replace("postgres://", "postgresql+asyncpg://")
        url = url.replace("postgresql://", "postgresql+asyncpg://")
        return url

    def get_sync_db_url(self) -> str:
        url = self.DATABASE_URL
        if not url:
            return "sqlite:///./reai.db"
        url = url.replace("postgres://", "postgresql://")
        return url

settings = Settings()
