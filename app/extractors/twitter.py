from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, urlunparse

from app.core.errors import ExtractionError
from app.core.image_extractor import (
    dedupe_image_urls,
    extract_meta_tags,
    fetch_public_html,
    upgrade_image_url_ext,
)
from app.core.security import resolve_safe_share_redirect
from app.extractors.base import BasePlatformExtractor, ExtractedImageCollection
from app.schemas.media import ContentType, ImageAsset, Platform
from app.utils.helpers import sanitize_filename
from app.utils.validators import PLATFORM_ALLOWED_HOSTS

logger = logging.getLogger(__name__)

_TW_STATUS_ID_RE = re.compile(r"/status/(\d+)", re.IGNORECASE)
_TW_IMG_RE = re.compile(r'https://pbs\.twimg\.com/media/[A-Za-z0-9_.\-?=&#;]+')
_TW_OG_UA = "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"


class TwitterExtractor(BasePlatformExtractor):
    """
    Platform adapter for publicly accessible Twitter / X videos, GIFs, images,
    and multi-media status posts. Never uses cookies or bypasses login gates.
    """

    platform = Platform.TWITTER
    allow_multiple_entries = True

    def can_handle(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
        return host in PLATFORM_ALLOWED_HOSTS["twitter"]

    def _allowed_extractors(self) -> list[str]:
        return [
            r"(?i)^twitter$",
            r"(?i)^twitter:amplify$",
            r"(?i)^twitter:card$",
            r"(?i)^twitter:broadcast$",
            r"(?i)^twitter:event$",
            r"(?i)^twitter:shortener$",
        ]

    def _base_ydl_opts(self, *, socket_timeout: int = 20) -> Dict[str, Any]:
        opts = super()._base_ydl_opts(socket_timeout=socket_timeout)
        opts["ignore_no_formats_error"] = True
        return opts

    def normalize_url(self, url: str) -> str:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if host in {"mobile.twitter.com", "www.twitter.com"}:
            return urlunparse(parsed._replace(netloc="twitter.com"))
        if host in {"mobile.x.com", "www.x.com"}:
            return urlunparse(parsed._replace(netloc="x.com"))
        return url

    async def resolve_url(self, url: str, timeout: int = 10) -> str:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if host == "t.co":
            resolved = await resolve_safe_share_redirect(
                url,
                allowed_hosts=PLATFORM_ALLOWED_HOSTS["twitter"],
                max_redirects=5,
                timeout=min(float(timeout), 12.0),
            )
            return self.normalize_url(resolved)
        return self.normalize_url(url)

    def detect_content_type(self, url: str, info: Optional[Dict[str, Any]] = None) -> ContentType:
        if info:
            ext = str(info.get("ext") or "").lower()
            if ext == "gif":
                return ContentType.IMAGE
            formats = info.get("formats") or []
            if any(
                isinstance(f, dict) and f.get("vcodec") not in (None, "none")
                for f in formats
            ):
                return ContentType.VIDEO
            if ext in {"jpg", "jpeg", "png", "webp"}:
                return ContentType.IMAGE
        return ContentType.POST

    async def extract_images(self, url: str, timeout: int = 15) -> Optional[ExtractedImageCollection]:
        normalized = self.normalize_url(url)
        final_url, html_text = await fetch_public_html(
            normalized,
            allowed_hosts=PLATFORM_ALLOWED_HOSTS["twitter"],
            timeout=min(float(timeout), 15.0),
            user_agent=_TW_OG_UA,
        )
        meta, page_title = extract_meta_tags(html_text)
        candidates: List[str] = []
        candidates.extend(meta.get("og:image") or [])
        candidates.extend(meta.get("twitter:image") or [])
        for m in _TW_IMG_RE.finditer(html_text):
            candidates.append(m.group(0))

        deduped = [
            u
            for u in dedupe_image_urls(candidates)
            if "pbs.twimg.com/media/" in u.lower()
        ]
        if not deduped:
            raise ExtractionError(
                "Twitter/X did not expose publicly downloadable images or video streams for this post without authentication.",
                status_code=502,
                code="extraction_failed",
            )

        status_match = _TW_STATUS_ID_RE.search(urlparse(final_url).path or "")
        post_id = status_match.group(1) if status_match else "x_post"
        title = (meta.get("og:title") or [page_title or f"Twitter/X Post {post_id}"])[0]
        caption = (meta.get("og:description") or [None])[0]
        assets = [
            ImageAsset(
                index=idx,
                media_id=f"{post_id}_{idx + 1}",
                url=img_url,
                filename=sanitize_filename(f"twitter_{post_id}_{idx + 1:02d}", ext=upgrade_image_url_ext(img_url, "jpg")),
                ext=upgrade_image_url_ext(img_url, "jpg"),
                resolution_note="Publicly available Twitter/X image quality.",
            )
            for idx, img_url in enumerate(deduped[:20])
        ]
        content_type = ContentType.CAROUSEL if len(assets) > 1 else ContentType.IMAGE
        return ExtractedImageCollection(
            platform=Platform.TWITTER,
            content_type=content_type,
            source_url=final_url,
            media_id=post_id,
            title=str(title)[:200],
            caption=caption,
            images=assets,
        )
