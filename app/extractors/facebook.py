from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from app.core.errors import AccessRestrictedError, ExtractionError
from app.core.image_extractor import (
    dedupe_image_urls,
    extract_meta_tags,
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
_FB_CDN_IMG_RE = re.compile(r'https://scontent[^"\'\\<>\s]+fbcdn\.net/[^"\'\\<>\s]+')
_FB_COVER_RE = re.compile(r'"coverPhoto"\s*:\s*\{[^}]*"uri"\s*:\s*"([^"]+)"')
_FB_PROFILE_PIC_RE = re.compile(r'"profilePicLarge"\s*:\s*\{[^}]*"uri"\s*:\s*"([^"]+)"')
_FB_OG_USER_AGENT = "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"


def get_curl_cffi_diagnostics() -> Dict[str, Any]:
    """Programmatically report curl_cffi installation status without failing."""
    try:
        import curl_cffi  # type: ignore[import-not-found]

        return {
            "curl_cffi_installed": True,
            "curl_cffi_version": getattr(curl_cffi, "__version__", "unknown"),
        }
    except ImportError:
        return {
            "curl_cffi_installed": False,
            "curl_cffi_version": None,
        }


class FacebookExtractor(BasePlatformExtractor):
    """
    Platform adapter for publicly accessible Facebook videos, Reels, share links,
    and post media. Safely resolves permitted public share redirects without
    bypassing login, privacy, or DRM controls.
    """

    platform = Platform.FACEBOOK
    allow_multiple_entries = True

    def can_handle(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
        return host in PLATFORM_ALLOWED_HOSTS["facebook"]

    def _allowed_extractors(self) -> list[str]:
        # Real yt-dlp 2026.12.12 IE_NAME keys (excludes facebook:ads)
        return [
            r"(?i)^facebook$",
            r"(?i)^facebook:reel$",
            r"(?i)^FacebookRedirectURL$",
            r"(?i)^FacebookPluginsVideo$",
        ]

    def _needs_redirect_resolution(self, url: str) -> bool:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        path = (parsed.path or "").lower()
        return host in {"fb.watch", "fb.com", "www.fb.com"} or path.startswith(
            ("/share/r/", "/share/v/", "/share/p/")
        )

    async def resolve_url(self, url: str, timeout: int = 10) -> str:
        normalized = self.normalize_url(url)
        if not self._needs_redirect_resolution(normalized):
            return normalized
        resolved = await resolve_safe_share_redirect(
            normalized,
            allowed_hosts=PLATFORM_ALLOWED_HOSTS["facebook"],
            max_redirects=5,
            timeout=min(float(timeout), 12.0),
        )
        logger.debug("Resolved Facebook share URL %s -> %s", normalized, resolved)
        return resolved

    def detect_content_type(self, url: str, info: Optional[Dict[str, Any]] = None) -> ContentType:
        path = (urlparse(url).path or "").lower()
        if "/reel/" in path or "/reels/" in path or path.startswith("/share/r/"):
            return ContentType.REEL
        if info:
            ext = str(info.get("ext") or "").lower()
            if ext in _IMAGE_EXTS and not info.get("duration") and info.get("vcodec") in (None, "none"):
                return ContentType.IMAGE
            if "reel" in str(info.get("webpage_url") or "").lower():
                return ContentType.REEL
        return super().detect_content_type(url, info)

    def _translate_error(self, exc: Exception):
        msg = str(exc)
        low = msg.lower()
        cffi_diag = get_curl_cffi_diagnostics()
        if not cffi_diag["curl_cffi_installed"] and "impersonat" in low:
            logger.warning(
                "Facebook impersonation target unavailable (curl_cffi_installed=%s); proceeding with fallback.",
                cffi_diag["curl_cffi_installed"],
            )
        if any(k in low for k in ("429", "rate limit", "too many requests")):
            return ExtractionError(
                "Facebook temporarily rate-limited this request. Please try again later.",
                status_code=429,
                code="rate_limited",
                details=msg[:300] if msg else None,
            )
        translated = super()._translate_error(exc)
        if translated.code == "unsupported_media_url":
            return ExtractionError(
                "This Facebook URL does not point to a publicly downloadable video or supported post media. "
                "Static Facebook image-only posts and unresolved share links are not supported by the current extractor.",
                status_code=400,
                code="facebook_unsupported_url",
                details=translated.details,
            )
        return translated

    def _base_ydl_opts(self, *, socket_timeout: int = 20) -> Dict[str, Any]:
        opts = super()._base_ydl_opts(socket_timeout=socket_timeout)
        cffi_diag = get_curl_cffi_diagnostics()
        if not cffi_diag["curl_cffi_installed"]:
            logger.debug(
                "facebook_diag curl_cffi_installed=False note=using_standard_ytdlp_handler"
            )
        return opts

    def _unescape_fb_url(self, raw: str) -> str:
        return raw.replace("\\u0026", "&").replace("\\/", "/").replace("&amp;", "&")

    async def extract_images(self, url: str, timeout: int = 15) -> Optional[ExtractedImageCollection]:
        normalized = self.normalize_url(url)
        detected = self.detect_content_type(normalized)
        if detected not in {
            ContentType.IMAGE,
            ContentType.ALBUM,
            ContentType.POST,
            ContentType.PROFILE,
            ContentType.PROFILE_PICTURE,
            ContentType.COVER_PHOTO,
        }:
            return None

        cffi_diag = get_curl_cffi_diagnostics()
        logger.info(
            "facebook_extract_images input_url=%s detected_type=%s curl_cffi_installed=%s curl_cffi_version=%s",
            normalized,
            detected.value,
            cffi_diag["curl_cffi_installed"],
            cffi_diag["curl_cffi_version"],
        )

        final_url, html_text = await fetch_public_html(
            normalized,
            allowed_hosts=PLATFORM_ALLOWED_HOSTS["facebook"],
            timeout=min(float(timeout), 15.0),
            user_agent=_FB_OG_USER_AGENT,
        )
        meta, page_title = extract_meta_tags(html_text)
        parsed = urlparse(final_url)
        query = parse_qs(parsed.query)
        slug = (parsed.path or "/").strip("/").split("/")[0] or query.get("id", ["facebook"])[0]
        caption = (meta.get("og:description") or [None])[0]
        title = (meta.get("og:title") or [page_title or f"Facebook {slug}"])[0]
        og_images = dedupe_image_urls((meta.get("og:image") or []) + (meta.get("twitter:image") or []))

        # Profile / Page profile picture and cover photo workflow
        if detected in {ContentType.PROFILE, ContentType.PROFILE_PICTURE, ContentType.COVER_PHOTO}:
            cover_match = _FB_COVER_RE.search(html_text)
            pic_match = _FB_PROFILE_PIC_RE.search(html_text)
            cover_url = self._unescape_fb_url(cover_match.group(1)) if cover_match else None
            avatar_url = self._unescape_fb_url(pic_match.group(1)) if pic_match else (og_images[0] if og_images else None)

            if detected == ContentType.COVER_PHOTO:
                target_cover = cover_url or (og_images[0] if og_images else None)
                if not target_cover:
                    raise AccessRestrictedError(
                        "Facebook did not expose a publicly accessible cover photo for this URL."
                    )
                ext = upgrade_image_url_ext(target_cover, "jpg")
                cover_asset = ImageAsset(
                    index=0,
                    media_id=f"{slug}_cover",
                    url=target_cover,
                    filename=sanitize_filename(f"{slug}_cover_photo", ext=ext),
                    ext=ext,
                    is_cover_photo=True,
                    resolution_note="Publicly available cover photo quality.",
                )
                return ExtractedImageCollection(
                    platform=Platform.FACEBOOK,
                    content_type=ContentType.COVER_PHOTO,
                    source_url=final_url,
                    media_id=slug,
                    title=f"{title} — Cover Photo"[:200],
                    uploader=slug,
                    caption=caption,
                    images=[cover_asset],
                    profile=ProfileInfo(username=slug, display_name=str(title)[:120], profile_url=final_url, cover_photo=cover_asset),
                )

            if not avatar_url and not cover_url:
                low_html = html_text.lower()
                if "/login" in low_html or "login_form" in low_html or "you must log in" in low_html:
                    raise ExtractionError(
                        "Facebook requires logging in to view this profile. Only publicly accessible content is supported.",
                        status_code=403,
                        code="login_required",
                    )
                raise ExtractionError(
                    "Facebook returned HTTP 200 but did not expose a publicly accessible profile picture or cover photo without authentication.",
                    status_code=502,
                    code="profile_picture_unavailable",
                )

            assets: List[ImageAsset] = []
            avatar_asset: Optional[ImageAsset] = None
            cover_asset: Optional[ImageAsset] = None
            if avatar_url:
                ext = upgrade_image_url_ext(avatar_url, "jpg")
                avatar_asset = ImageAsset(
                    index=len(assets),
                    media_id=f"{slug}_avatar",
                    url=avatar_url,
                    filename=sanitize_filename(f"{slug}_profile_picture", ext=ext),
                    ext=ext,
                    is_profile_picture=True,
                    resolution_note="Publicly available profile picture resolution.",
                )
                assets.append(avatar_asset)
            if cover_url and cover_url != avatar_url:
                ext = upgrade_image_url_ext(cover_url, "jpg")
                cover_asset = ImageAsset(
                    index=len(assets),
                    media_id=f"{slug}_cover",
                    url=cover_url,
                    filename=sanitize_filename(f"{slug}_cover_photo", ext=ext),
                    ext=ext,
                    is_cover_photo=True,
                    resolution_note="Publicly available cover photo quality.",
                )
                assets.append(cover_asset)

            return ExtractedImageCollection(
                platform=Platform.FACEBOOK,
                content_type=ContentType.PROFILE_PICTURE if not cover_asset else ContentType.PROFILE,
                source_url=final_url,
                media_id=slug,
                title=f"{title} — Profile Media"[:200],
                uploader=slug,
                caption=caption,
                images=assets,
                profile=ProfileInfo(
                    username=slug,
                    display_name=str(title)[:120],
                    profile_url=final_url,
                    avatar=avatar_asset,
                    cover_photo=cover_asset,
                    resolution_note="Publicly available resolution from Facebook metadata.",
                ),
            )

        # Single-photo post, album, or /posts/ OpenGraph fallback
        fb_urls: List[str] = list(og_images)
        if detected in {ContentType.ALBUM, ContentType.POST}:
            for match in _FB_CDN_IMG_RE.finditer(html_text):
                fb_urls.append(self._unescape_fb_url(match.group(0)))
        deduped = [
            u
            for u in dedupe_image_urls(fb_urls)
            if "lookaside.fbsbx.com/lookaside/crawler/" not in u.lower()
        ]
        if not deduped:
            low_html = html_text.lower()
            if "login_form" in low_html or "you must log in" in low_html or "/login/" in low_html:
                raise ExtractionError(
                    "Facebook requires logging in to view this post. Only publicly accessible content is supported.",
                    status_code=403,
                    code="login_required",
                )
            if "this content isn't available" in low_html or "content isn&#039;t available" in low_html:
                raise ExtractionError(
                    "This Facebook post is restricted or not publicly accessible without authentication.",
                    status_code=403,
                    code="restricted_content",
                )
            raise ExtractionError(
                "Facebook did not expose any publicly downloadable image or video streams for this URL without authentication. "
                "The upstream response only contained a non-image HTML interstitial or omitted media URLs.",
                status_code=502,
                code="extraction_failed",
            )

        media_id = query.get("fbid", [None])[0] or query.get("set", [None])[0] or slug
        assets = [
            ImageAsset(
                index=idx,
                media_id=f"{media_id}_{idx + 1}",
                url=img_url,
                filename=sanitize_filename(f"facebook_{media_id}_{idx + 1:02d}", ext=upgrade_image_url_ext(img_url, "jpg")),
                ext=upgrade_image_url_ext(img_url, "jpg"),
                resolution_note="Publicly available image quality.",
            )
            for idx, img_url in enumerate(deduped[:30])
        ]
        result_type = ContentType.ALBUM if detected == ContentType.ALBUM and len(assets) > 1 else (
            ContentType.CAROUSEL if len(assets) > 1 else ContentType.IMAGE
        )
        warnings: List[str] = []
        if detected == ContentType.POST:
            warnings.append(
                "Extracted publicly exposed OpenGraph image metadata (no standalone video format was returned by yt-dlp)."
            )
        return ExtractedImageCollection(
            platform=Platform.FACEBOOK,
            content_type=result_type,
            source_url=final_url,
            media_id=str(media_id),
            title=str(title)[:200],
            caption=caption,
            images=assets,
            warnings=warnings,
        )
