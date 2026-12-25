"""Pytest configuration using an isolated temporary SQLite database for GeoShield."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture(scope="session")
def test_client(tmp_path_factory):
    """Run FastAPI TestClient against a fresh temporary SQLite database."""
    db_file = tmp_path_factory.mktemp("geoshield_db") / "test_geoshield.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"

    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.core.database import SessionLocal
    from app.main import app

    with TestClient(app) as client:
        yield client, SessionLocal
