"""Package a clean GeoShield source-code ZIP archive excluding build, venv, and runtime DB files."""

from __future__ import annotations

import zipfile
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_ZIP = PROJECT_DIR.parent / "GeoShield_Source_Code.zip"

EXCLUDE_DIRS = {
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    ".git",
}
EXCLUDE_SUFFIXES = {".db", ".db-wal", ".db-shm", ".pyc", ".pyo", ".log"}


def main() -> None:
    if OUTPUT_ZIP.exists():
        OUTPUT_ZIP.unlink()
    file_count = 0
    with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(PROJECT_DIR.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(PROJECT_DIR)
            if any(part in EXCLUDE_DIRS for part in rel.parts):
                continue
            if path.suffix.lower() in EXCLUDE_SUFFIXES:
                continue
            zf.write(path, arcname=str(Path("GeoShield") / rel))
            file_count += 1
    size_mb = OUTPUT_ZIP.stat().st_size / (1024 * 1024)
    print(f"Created {OUTPUT_ZIP} ({file_count} files, {size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
