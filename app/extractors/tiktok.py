from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, urlunparse

from app.core.errors import AccessRestrictedError, ExtractionError
from app.core.image_extractor import (
    dedupe_image_urls,
    extract_meta_tags,
    extract_script_json_by_id,
    fetch_public_html,
    upgrade_image_url_ext,
)
from app.core.security import resolve_safe_share_redirect
from app.extractors.base import BasePlatformExtractor, ExtractedImageCollection
from app.schemas.media import ContentType, ImageAsset, Platform, ProfileInfo
from app.utils.helpers import sanitize_filename
from app.utils.validators import PLATFORM_ALLOWED_HOSTS

logger = logging.getLogger(__name__)

_IMAGE_EXTS = {"jpg", "jpeg", "png", "webp", "gif", "avif"}
_TT_PROFILE_RE = re.compile(r"^/@([A-Za-z0-9._]{1,64})/?$")
_TT_PHOTO_ID_RE = re.compile(r"^/(?:@[^/]+/)?photo/(\d+)", re.IGNORECASE)


class TikTokExtractor(BasePlatformExtractor):
    """
    Platform adapter for publicly accessible TikTok videos, short/share links,
    and audio extraction via the shared yt-dlp + FFmpeg pipeline.

    Does not claim watermark-free downloads unless the source stream explicitly
    identifies itself as non-watermarked. Does not bypass login, private, or DRM
    restrictions.
    """

    platform = Platform.TIKTOK
    allow_multiple_entries = True

    def can_handle(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
        return host in PLATFORM_ALLOWED_HOSTS["tiktok"]

    def _allowed_extractors(self) -> list[str]:
        # Real yt-dlp 2026.12.12 IE_NAME keys (excludes user/tag/effect/live/collection)
        return [
            r"(?i)^TikTok$",
            r"(?i)^vm\.tiktok$",
            r"(?i)^tiktok:sound$",
        ]

    def normalize_url(self, url: str) -> str:
        """
        yt-dlp's TikTokIE regex requires the www. subdomain on tiktok.com URLs.
        Safely normalize bare tiktok.com URLs to www.tiktok.com.
        """
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if host == "tiktok.com":
            return urlunparse(parsed._replace(netloc="www.tiktok.com"))
        return url

    def _is_photo_post(self, url: str) -> bool:
        path = (urlparse(url).path or "").lower()
        return "/photo/" in path

    def _needs_redirect_resolution(self, url: str) -> bool:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        path = (parsed.path or "").lower()
        return host in {"vm.tiktok.com", "vt.tiktok.com", "m.tiktok.com"} or path.startswith("/t/")

    async def resolve_url(self, url: str, timeout: int = 10) -> str:
        normalized = self.normalize_url(url)
        if self._needs_redirect_resolution(normalized):
            resolved = await resolve_safe_share_redirect(
                normalized,
                allowed_hosts=PLATFORM_ALLOWED_HOSTS["tiktok"],
                max_redirects=5,
                timeout=min(float(timeout), 12.0),
            )
            normalized = self.normalize_url(resolved)
            logger.debug("Resolved TikTok short/share URL %s -> %s", url, normalized)

        if self._is_photo_post(normalized):
            return normalized
        return normalized

    def detect_content_type(self, url: str, info: Optional[Dict[str, Any]] = None) -> ContentType:
        path = (urlparse(url).path or "").lower()
        if "/photo/" in path:
            return ContentType.IMAGE
        if "/music/" in path:
            return ContentType.AUDIO
        if info:
            ext = str(info.get("ext") or "").lower()
            if ext in _IMAGE_EXTS and not info.get("duration") and info.get("vcodec") in (None, "none"):
                return ContentType.IMAGE
            if info.get("vcodec") == "none" and info.get("acodec") not in (None, "none"):
                return ContentType.AUDIO
        return super().detect_content_type(url, info)

    def _translate_error(self, exc: Exception):
        translated = super()._translate_error(exc)
        if translated.code == "unsupported_media_url":
            return ExtractionError(
                "This TikTok URL format is not supported or does not point to a publicly accessible video.",
                status_code=400,
                code="tiktok_unsupported_url",
                details=translated.details,
            )
        return translated

    def _base_ydl_opts(self, *, socket_timeout: int = 20) -> Dict[str, Any]:
        return super()._base_ydl_opts(socket_timeout=socket_timeout)

    def _extract_photo_urls_from_rehydration(self, data: Dict[str, Any]) -> tuple[List[Dict[str, Any]], Optional[str], Optional[str]]:
        """Extract actual photo-mode imagePost slides (never video thumbnails) from TikTok rehydration JSON."""
        default_scope = data.get("__DEFAULT_SCOPE__") or {}
        video_detail = default_scope.get("webapp.video-detail") or {}
        item_struct = (video_detail.get("itemInfo") or {}).get("itemStruct") or {}
        image_post = item_struct.get("imagePost") or {}
        images_raw = image_post.get("images") or []
        slides: List[Dict[str, Any]] = []
        for img in images_raw:
            if not isinstance(img, dict):
                continue
            img_url_obj = img.get("imageURL") or {}
            url_list = img_url_obj.get("urlList") or []
            if not url_list:
                continue
            best_url = next((u for u in url_list if isinstance(u, str) and u.startswith("http")), None)
            if not best_url:
                continue
            slides.append(
                {
                    "url": best_url,
                    "width": img.get("imageWidth"),
                    "height": img.get("imageHeight"),
                }
            )
        desc = item_struct.get("desc")
        author = (item_struct.get("author") or {}).get("uniqueId")
        return slides, (str(desc).strip() if desc else None), (str(author).strip() if author else None)

    async def extract_images(self, url: str, timeout: int = 15) -> Optional[ExtractedImageCollection]:
        normalized = self.normalize_url(url)
        detected = self.detect_content_type(normalized)
        parsed = urlparse(normalized)
        path = parsed.path or "/"

        if detected == ContentType.PROFILE:
            m = _TT_PROFILE_RE.match(path)
            username = m.group(1) if m else "tiktok_user"
            final_url, html_text = await fetch_public_html(
                normalized,
                allowed_hosts=PLATFORM_ALLOWED_HOSTS["tiktok"],
                timeout=min(float(timeout), 15.0),
            )
            rehydration = extract_script_json_by_id(html_text, "__UNIVERSAL_DATA_FOR_REHYDRATION__")
            avatar_url: Optional[str] = None
            display_name: Optional[str] = None
            if rehydration:
                scope = rehydration.get("__DEFAULT_SCOPE__") or {}
                user_detail = scope.get("webapp.user-detail") or {}
                user_info = (user_detail.get("userInfo") or {}).get("user") or {}
                avatar_url = (
                    user_info.get("avatarLarger")
                    or user_info.get("avatarMedium")
                    or user_info.get("avatarThumb")
                )
                display_name = user_info.get("nickname") or user_info.get("uniqueId")

            if not avatar_url:
                meta, _page_title = extract_meta_tags(html_text)
                og_images = meta.get("og:image") or meta.get("twitter:image") or []
                avatar_url = og_images[0] if og_images else None
                display_name = display_name or (meta.get("og:title") or [None])[0]

            if not avatar_url:
                raise AccessRestrictedError(
                    "TikTok did not expose a publicly accessible profile picture for this creator."
                )

            ext = upgrade_image_url_ext(avatar_url, "jpg")
            avatar_asset = ImageAsset(
                index=0,
                media_id=username,
                url=avatar_url,
                filename=sanitize_filename(f"{username}_profile_picture", ext=ext),
                ext=ext,
                is_profile_picture=True,
                resolution_note="Largest publicly available avatar URL provided by TikTok.",
            )
            return ExtractedImageCollection(
                platform=Platform.TIKTOK,
                content_type=ContentType.PROFILE_PICTURE,
                source_url=final_url,
                media_id=username,
                title=f"{display_name or username} (@{username}) — Profile Picture",
                uploader=username,
                images=[avatar_asset],
                profile=ProfileInfo(
                    username=username,
                    display_name=display_name or username,
                    profile_url=final_url,
                    avatar=avatar_asset,
                    resolution_note=avatar_asset.resolution_note,
                ),
            )

        if detected == ContentType.IMAGE or self._is_photo_post(normalized):
            final_url, html_text = await fetch_public_html(
                normalized,
                allowed_hosts=PLATFORM_ALLOWED_HOSTS["tiktok"],
                timeout=min(float(timeout), 15.0),
            )
            photo_id_match = _TT_PHOTO_ID_RE.match(urlparse(final_url).path or "")
            photo_id = photo_id_match.group(1) if photo_id_match else "tiktok_photo"
            rehydration = extract_script_json_by_id(html_text, "__UNIVERSAL_DATA_FOR_REHYDRATION__")

            slides: List[Dict[str, Any]] = []
            caption: Optional[str] = None
            author: Optional[str] = None
            if rehydration:
                slides, caption, author = self._extract_photo_urls_from_rehydration(rehydration)

            if not slides:
                raise ExtractionError(
                    "TikTok did not expose public photo-mode image slides for this URL. "
                    "Video thumbnails are intentionally not treated as photo-post images.",
                    status_code=400,
                    code="tiktok_photo_unavailable",
                )

            deduped_urls = dedupe_image_urls(s["url"] for s in slides)
            slide_by_url = {s["url"]: s for s in slides}
            assets: List[ImageAsset] = []
            for idx, img_url in enumerate(deduped_urls[:30]):
                meta_slide = slide_by_url.get(img_url, {})
                ext = upgrade_image_url_ext(img_url, "jpg")
                w = int(meta_slide["width"]) if str(meta_slide.get("width") or "").isdigit() else None
                h = int(meta_slide["height"]) if str(meta_slide.get("height") or "").isdigit() else None
                assets.append(
                    ImageAsset(
                        index=idx,
                        media_id=f"{photo_id}_{idx + 1}",
                        url=img_url,
                        filename=sanitize_filename(f"tiktok_{photo_id}_{idx + 1:02d}", ext=ext),
                        ext=ext,
                        width=w,
                        height=h,
                        resolution_note="Original publicly accessible TikTok photo-mode image.",
                    )
                )

            content_type = ContentType.CAROUSEL if len(assets) > 1 else ContentType.IMAGE
            return ExtractedImageCollection(
                platform=Platform.TIKTOK,
                content_type=content_type,
                source_url=final_url,
                media_id=photo_id,
                title=(caption or f"TikTok Photo Post {photo_id}")[:200],
                uploader=author,
                caption=caption,
                images=assets,
            )

        return None
