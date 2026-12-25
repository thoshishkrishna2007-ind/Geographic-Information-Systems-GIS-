"""Standalone database initialization and demonstration seeding utility."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal, init_db  # noqa: E402
from app.services.seed_service import seed_database  # noqa: E402


def main() -> None:
    init_db()
    with SessionLocal() as db:
        counts = seed_database(db, force=True)
    print("GeoShield database initialized & seeded:", counts)


if __name__ == "__main__":
    main()
