from __future__ import annotations

import mimetypes
import re
import unicodedata
from pathlib import Path
from typing import Optional
from urllib.parse import quote

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_INVALID_FILENAME_CHARS_RE = re.compile(r'[<>:"/\\|?*]+')
_MULTISPACE_RE = re.compile(r"\s+")
_SAFE_FORMAT_ID_RE = re.compile(r"^[A-Za-z0-9_.+\-/]{1,128}$")
_SAFE_TOKEN_RE = re.compile(r"^[A-Za-z0-9_\-]{16,128}$")


def sanitize_filename(name: str, ext: str | None = None, max_length: int = 120) -> str:
    """Create a safe, cross-platform download filename without path traversal chars."""
    normalized = unicodedata.normalize("NFKD", name or "media")
    cleaned = _CONTROL_CHARS_RE.sub("", normalized)
    cleaned = _INVALID_FILENAME_CHARS_RE.sub(" ", cleaned)
    cleaned = cleaned.replace("..", " ")
    cleaned = _MULTISPACE_RE.sub(" ", cleaned).strip(" .-_")
    if not cleaned:
        cleaned = "media"

    suffix = ""
    if ext:
        clean_ext = re.sub(r"[^A-Za-z0-9]", "", ext.lower())
        if clean_ext:
            suffix = f".{clean_ext}"

    stem_budget = max(16, max_length - len(suffix))
    stem = cleaned[:stem_budget].rstrip(" .-_") or "media"
    return f"{stem}{suffix}"


def build_content_disposition(filename: str) -> str:
    """Build an RFC 5987 safe Content-Disposition attachment header."""
    ascii_fallback = (
        unicodedata.normalize("NFKD", filename)
        .encode("ascii", "ignore")
        .decode("ascii")
        .replace('"', "")
        .replace("\\", "")
        .strip()
        or "media.bin"
    )
    encoded = quote(filename, safe="")
    return f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{encoded}"


def guess_mime_type(path: Path, fallback: str = "application/octet-stream") -> str:
    ext = path.suffix.lower()
    explicit = {
        ".mp4": "video/mp4",
        ".webm": "video/webm",
        ".mkv": "video/x-matroska",
        ".mov": "video/quicktime",
        ".mp3": "audio/mpeg",
        ".m4a": "audio/mp4",
        ".aac": "audio/aac",
        ".opus": "audio/opus",
        ".ogg": "audio/ogg",
        ".wav": "audio/wav",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
        ".avif": "image/avif",
        ".zip": "application/zip",
    }
    if ext in explicit:
        return explicit[ext]
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or fallback


def is_safe_format_id(format_id: Optional[str]) -> bool:
    if format_id is None:
        return True
    return bool(_SAFE_FORMAT_ID_RE.match(format_id))


def is_safe_token(token: str) -> bool:
    return bool(_SAFE_TOKEN_RE.match(token))


def format_duration(seconds: Optional[float]) -> Optional[str]:
    if seconds is None or seconds < 0:
        return None
    total = int(round(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"
