"""Application configuration via Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "RetainIQ"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "retainiq-dev-secret-key-change-in-production"

    # Default to SQLite locally so the platform runs immediately without Docker;
    # Docker Compose sets DATABASE_URL to PostgreSQL.
    DATABASE_URL: str = f"sqlite:///{(ROOT_DIR / 'data' / 'retainiq.db').as_posix()}"

    DATA_PATH: str = str(ROOT_DIR / "data" / "sample.parquet")
    MODEL_PATH: str = str(ROOT_DIR / "models" / "churn_model.joblib")
    REPORTS_DIR: str = str(ROOT_DIR / "reports")
    CHURN_HORIZON_DAYS: int = 90

    # Optional BigQuery settings
    BIGQUERY_PROJECT_ID: str = ""
    BIGQUERY_DATASET: str = ""
    BIGQUERY_TABLE: str = ""

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    def resolve_path(self, path_str: str) -> Path:
        p = Path(path_str)
        if p.is_absolute():
            return p
        return (ROOT_DIR / p).resolve()


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
