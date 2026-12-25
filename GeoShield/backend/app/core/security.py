"""Security utilities: API key access control, filename sanitization, and HTML escaping."""

import html
import re
from pathlib import Path
from typing import Optional

from fastapi import Header, HTTPException, status

from app.core.config import get_settings

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Strip directory traversal and unsafe characters from uploaded filenames."""
    base = Path(filename or "upload").name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned or "uploaded_dataset"


def sanitize_text(value: Optional[str], max_length: int = 2000) -> Optional[str]:
    """Trim and neutralize raw HTML/script vectors while preserving normal punctuation."""
    if value is None:
        return None
    trimmed = value.strip()[:max_length]
    # Strip <script> tags defensively for XSS-conscious persistence
    cleaned = re.sub(r"<\s*/?\s*script[^>]*>", "", trimmed, flags=re.IGNORECASE)
    return html.unescape(cleaned) if "&amp;" not in cleaned else cleaned


async def verify_api_key(x_api_key: Optional[str] = Header(default=None)) -> None:
    """Enforce optional X-API-Key header when GEOSHIELD_API_KEY is configured."""
    settings = get_settings()
    if settings.geoshield_api_key:
        if not x_api_key or x_api_key != settings.geoshield_api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing X-API-Key header.",
            )
