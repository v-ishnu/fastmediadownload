from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Tuple

import httpx

from app.core.errors import SecurityBlockError
from app.core.security import validate_public_url
from app.core.storage import TempStorage
from app.schemas.media import ThumbnailInfo
from app.utils.helpers import sanitize_filename

logger = logging.getLogger(__name__)

_IMAGE_MIME_TO_EXT = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
    "image/avif": "avif",
}


def pick_best_thumbnail(info: Dict[str, Any]) -> Tuple[Optional[str], Optional[int], Optional[int]]:
    """Select the highest-resolution valid thumbnail URL from yt-dlp info dict."""
    thumbnails = info.get("thumbnails") or []
    best_url: Optional[str] = None
    best_w: Optional[int] = None
    best_h: Optional[int] = None
    best_score = -1

    for thumb in thumbnails:
        if not isinstance(thumb, dict):
            continue
        url = thumb.get("url")
        if not url or not isinstance(url, str) or not url.startswith(("https://", "http://")):
            continue
        w = thumb.get("width") or 0
        h = thumb.get("height") or 0
        pref = thumb.get("preference") or 0
        score = (int(w) * int(h)) + (int(pref) * 1000)
        if score > best_score:
            best_score = score
            best_url = url
            best_w = int(w) if w else None
            best_h = int(h) if h else None

    if not best_url:
        fallback = info.get("thumbnail")
        if isinstance(fallback, str) and fallback.startswith(("https://", "http://")):
            return fallback, None, None

    return best_url, best_w, best_h


async def fetch_and_store_thumbnail(
    url: Optional[str],
    storage: TempStorage,
    *,
    title: str = "thumbnail",
    max_bytes: int = 10 * 1024 * 1024,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> Optional[ThumbnailInfo]:
    """
    Safely download a thumbnail from an allowlisted platform CDN with redirect
    re-validation, SSRF/private-IP blocking, size cap, and MIME verification.
    Returns ThumbnailInfo carrying an opaque server-side token URL.
    """
    if not url:
        return None

    current_url = url
    max_redirects = 3

    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(10.0, connect=5.0),
            follow_redirects=False,
            headers={"User-Agent": "Mozilla/5.0 (compatible; fastmediadownload/1.0)"},
        ) as client:
            for _ in range(max_redirects + 1):
                validated_url, _host, _ips = await validate_public_url(
                    current_url,
                    allow_thumbnail_cdn=True,
                )
                async with client.stream("GET", validated_url) as resp:
                    if resp.status_code in {301, 302, 303, 307, 308}:
                        location = resp.headers.get("location")
                        if not location:
                            return None
                        current_url = str(resp.url.join(location))
                        continue

                    if resp.status_code != 200:
                        logger.debug("Thumbnail fetch returned HTTP %s for %s", resp.status_code, validated_url)
                        return None

                    raw_ct = (resp.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
                    if raw_ct not in _IMAGE_MIME_TO_EXT:
                        logger.debug("Rejected non-image thumbnail content-type: %s", raw_ct)
                        return None

                    cl = resp.headers.get("content-length")
                    if cl and cl.isdigit() and int(cl) > max_bytes:
                        logger.debug("Rejected oversized thumbnail (%s bytes)", cl)
                        return None

                    buf = bytearray()
                    async for chunk in resp.aiter_bytes(chunk_size=64 * 1024):
                        buf.extend(chunk)
                        if len(buf) > max_bytes:
                            logger.debug("Thumbnail exceeded max_bytes while streaming.")
                            return None

                    if not buf:
                        return None

                    ext = _IMAGE_MIME_TO_EXT[raw_ct]
                    safe_name = sanitize_filename(f"{title} thumbnail")
                    artifact = await storage.register_thumbnail(
                        bytes(buf),
                        ext=ext,
                        mime_type=raw_ct,
                        filename=safe_name,
                    )
                    return ThumbnailInfo(
                        url=f"/api/media/thumbnail/{artifact.token}",
                        token=artifact.token,
                        width=width,
                        height=height,
                    )
    except SecurityBlockError as exc:
        logger.warning("Blocked thumbnail fetch by security policy: %s", exc.message)
        return None
    except Exception as exc:  # noqa: BLE001
        logger.debug("Could not cache thumbnail locally: %s", exc)
        return None

    return None
