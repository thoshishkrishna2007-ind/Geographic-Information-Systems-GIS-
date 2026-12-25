"""Standalone database initialization and demonstration seeding utility."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
PY_EXE = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from app.core.database import SessionLocal, init_db
    from app.services.seed_service import seed_database
except ModuleNotFoundError as exc:
    if PY_EXE.exists() and Path(sys.executable).resolve() != PY_EXE.resolve():
        raise SystemExit(subprocess.call([str(PY_EXE), *sys.argv])) from exc
    raise SystemExit(
        f"Missing backend dependency ({exc.name}). Run using: {PY_EXE}"
    ) from exc


def main() -> None:
    init_db()
    with SessionLocal() as db:
        counts = seed_database(db, force=True)
    print("GeoShield database initialized & seeded:", counts)


if __name__ == "__main__":
    main()
