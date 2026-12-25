"""GeoShield application configuration via environment variables."""

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLE_DATA_DIR = DATA_DIR / "sample"
IMPORTED_DATA_DIR = DATA_DIR / "imported"
REPORTS_DIR = PROJECT_ROOT / "reports"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=os.getenv("GEOSHIELD_CONFIG_FILE"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "GeoShield"
    app_version: str = "1.0.0"
    app_env: str = "development"
    app_debug: bool = True
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"

    # Database: PostgreSQL+PostGIS or local SQLite fallback
    database_url: str = f"sqlite:///{(DATA_DIR / 'geoshield.db').as_posix()}"

    # Security & Uploads
    max_upload_size_mb: int = 15
    allowed_upload_extensions: str = ".csv,.geojson,.json,.zip"
    geoshield_api_key: str = ""

    # External Free Data Sources (graceful local fallback if unreachable)
    enable_external_live_feeds: bool = True
    usgs_earthquake_feed_url: str = (
        "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_month.geojson"
    )
    nominatim_user_agent: str = "GeoShield-Academic-GIS/1.0"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {e.strip().lower() for e in self.allowed_upload_extensions.split(",") if e.strip()}

    @property
    def is_postgres(self) -> bool:
        return self.database_url.lower().startswith("postgresql")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    IMPORTED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
