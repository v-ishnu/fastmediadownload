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

_PIN_ID_RE = re.compile(r"/pin/(\d+)", re.IGNORECASE)
_PINIMG_RE = re.compile(r'https://i\.pinimg\.com/(?:originals|\d+x)/[A-Za-z0-9/_\-]+\.(?:jpg|jpeg|png|webp|gif)', re.IGNORECASE)
_PIN_OG_UA = "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"


class PinterestExtractor(BasePlatformExtractor):
    """
    Platform adapter for publicly accessible Pinterest image pins, video pins,
    and pin.it short URLs. Never bypasses login or private board restrictions.
    """

    platform = Platform.PINTEREST

    def can_handle(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
        return host in PLATFORM_ALLOWED_HOSTS["pinterest"]

    def _allowed_extractors(self) -> list[str]:
        return [r"(?i)^Pinterest$", r"(?i)^PinterestCollection$"]

    def _base_ydl_opts(self, *, socket_timeout: int = 20) -> Dict[str, Any]:
        opts = super()._base_ydl_opts(socket_timeout=socket_timeout)
        opts["ignore_no_formats_error"] = True
        return opts

    async def resolve_url(self, url: str, timeout: int = 10) -> str:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if host == "pin.it":
            resolved = await resolve_safe_share_redirect(
                url,
                allowed_hosts=PLATFORM_ALLOWED_HOSTS["pinterest"],
                max_redirects=5,
                timeout=min(float(timeout), 12.0),
            )
            r_parsed = urlparse(resolved)
            return urlunparse((r_parsed.scheme, r_parsed.netloc, r_parsed.path or "/", "", "", ""))
        return url

    def detect_content_type(self, url: str, info: Optional[Dict[str, Any]] = None) -> ContentType:
        if info:
            formats = info.get("formats") or []
            if any(
                isinstance(f, dict) and f.get("vcodec") not in (None, "none")
                for f in formats
            ):
                return ContentType.VIDEO
        return ContentType.POST

    def _has_video_formats(self, item: Dict[str, Any]) -> bool:
        formats = item.get("formats") or []
        return any(
            isinstance(f, dict) and f.get("vcodec") not in (None, "none")
            for f in formats
        )

    def _is_valid_pinimg_url(self, url: Optional[str]) -> bool:
        if not url or not isinstance(url, str):
            return False
        parsed = urlparse(url.strip())
        if parsed.scheme != "https":
            return False
        host = (parsed.hostname or "").lower().rstrip(".")
        return host == "i.pinimg.com"

    def build_image_collection_from_info(
        self,
        source_url: str,
        raw_info: Dict[str, Any],
        entries: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[ExtractedImageCollection]:
        """
        Convert yt-dlp Pinterest image-pin metadata into an ExtractedImageCollection
        when no video formats are present. Returns None for video pins so they stay
        on the video download pipeline. Never fabricates /originals/ URLs.
        """
        items = entries if entries else [raw_info]
        if any(self._has_video_formats(item) for item in items):
            return None

        best_url: Optional[str] = None
        best_is_original = False
        best_w: Optional[int] = None
        best_h: Optional[int] = None
        best_score = -1

        for item in items:
            thumbnails = item.get("thumbnails") or []
            for thumb in thumbnails:
                if not isinstance(thumb, dict):
                    continue
                url = str(thumb.get("url") or "").strip()
                if not self._is_valid_pinimg_url(url):
                    continue
                is_orig = "/originals/" in url
                w_raw = thumb.get("width")
                h_raw = thumb.get("height")
                w = int(w_raw) if isinstance(w_raw, (int, float)) and w_raw > 0 else None
                h = int(h_raw) if isinstance(h_raw, (int, float)) and h_raw > 0 else None
                area = (w * h) if (w and h) else 0
                # Strictly prefer verified /originals/ entries, then largest reported area
                if (is_orig and not best_is_original) or (is_orig == best_is_original and area > best_score):
                    best_url = url
                    best_is_original = is_orig
                    best_w = w
                    best_h = h
                    best_score = area

        if not best_url:
            return None

        pin_match = _PIN_ID_RE.search(urlparse(source_url).path or "")
        pin_id = str(raw_info.get("id") or (pin_match.group(1) if pin_match else "pin"))
        title = str(raw_info.get("title") or raw_info.get("description") or f"Pinterest Pin {pin_id}").strip()[:200]
        uploader = str(raw_info.get("uploader") or raw_info.get("channel") or "").strip() or None
        caption = str(raw_info.get("description") or "").strip() or None
        ext = upgrade_image_url_ext(best_url, "jpg")

        resolution_tier = "high" if best_is_original else ("standard" if (best_w and best_h) else "unknown")
        resolution_note = (
            "Original quality image exposed by Pinterest."
            if best_is_original
            else "Highest publicly available Pinterest image resolution."
        )

        return ExtractedImageCollection(
            platform=Platform.PINTEREST,
            content_type=ContentType.IMAGE,
            source_url=source_url,
            media_id=pin_id,
            title=title,
            uploader=uploader,
            caption=caption,
            images=[
                ImageAsset(
                    index=0,
                    media_id=pin_id,
                    url=best_url,
                    filename=sanitize_filename(f"pinterest_{pin_id}", ext=ext),
                    ext=ext,
                    width=best_w,
                    height=best_h,
                    resolution_note=resolution_note,
                    resolution_tier=resolution_tier,
                    extraction_method="yt_dlp_thumbnails",
                )
            ],
        )

    async def extract_images(self, url: str, timeout: int = 15) -> Optional[ExtractedImageCollection]:
        final_url, html_text = await fetch_public_html(
            url,
            allowed_hosts=PLATFORM_ALLOWED_HOSTS["pinterest"],
            timeout=min(float(timeout), 15.0),
            user_agent=_PIN_OG_UA,
        )
        meta, page_title = extract_meta_tags(html_text)
        og_imgs = meta.get("og:image") or meta.get("twitter:image") or []
        html_originals: List[str] = []
        html_others: List[str] = []

        for m in _PINIMG_RE.finditer(html_text):
            u = m.group(0)
            if "/originals/" in u:
                html_originals.append(u)
            else:
                html_others.append(u)

        # If og:image exists, prefer an /originals/ URL from the HTML ONLY if its
        # filename hash actually matches the pin's og:image (avoids grabbing unrelated UI assets).
        matched_originals: List[str] = []
        if og_imgs:
            og_basenames = {urlparse(u).path.rsplit("/", 1)[-1].lower() for u in og_imgs if u}
            matched_originals = [
                u for u in html_originals
                if urlparse(u).path.rsplit("/", 1)[-1].lower() in og_basenames
            ]

        deduped = dedupe_image_urls(matched_originals + og_imgs + html_originals + html_others)
        if not deduped:
            raise ExtractionError(
                "Pinterest did not expose a publicly accessible image or video for this pin without authentication.",
                status_code=502,
                code="extraction_failed",
            )

        best_url = deduped[0]
        is_orig = "/originals/" in best_url
        pin_match = _PIN_ID_RE.search(urlparse(final_url).path or "")
        pin_id = pin_match.group(1) if pin_match else "pin"
        title = (meta.get("og:title") or [page_title or f"Pinterest Pin {pin_id}"])[0]
        caption = (meta.get("og:description") or [None])[0]
        ext = upgrade_image_url_ext(best_url, "jpg")

        return ExtractedImageCollection(
            platform=Platform.PINTEREST,
            content_type=ContentType.IMAGE,
            source_url=final_url,
            media_id=pin_id,
            title=str(title)[:200],
            caption=caption,
            images=[
                ImageAsset(
                    index=0,
                    media_id=pin_id,
                    url=best_url,
                    filename=sanitize_filename(f"pinterest_{pin_id}", ext=ext),
                    ext=ext,
                    resolution_note=(
                        "Original quality image exposed by Pinterest."
                        if is_orig
                        else "Highest publicly available Pinterest image resolution."
                    ),
                    resolution_tier="high" if is_orig else "unknown",
                    extraction_method="public_html_og",
                )
            ],
        )
