from __future__ import annotations

import html as html_lib
import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.core.errors import AccessRestrictedError, ExtractionError
from app.core.image_extractor import (
    dedupe_image_urls,
    extract_json_ld_blocks,
    extract_meta_tags,
    fetch_public_html,
    upgrade_image_url_ext,
)
from app.core.metadata import pick_best_thumbnail
from app.core.security import resolve_safe_share_redirect, validate_public_url
from app.extractors.base import BasePlatformExtractor, ExtractedImageCollection
from app.schemas.media import ContentType, ImageAsset, Platform, ProfileInfo
from app.utils.helpers import sanitize_filename
from app.utils.validators import PLATFORM_ALLOWED_HOSTS

logger = logging.getLogger(__name__)

_IMAGE_EXTS = {"jpg", "jpeg", "png", "webp", "gif", "avif"}
_IG_SHORTCODE_RE = re.compile(r"^/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", re.IGNORECASE)
_IG_PROFILE_RE = re.compile(r"^/([A-Za-z0-9._]{1,64})/?$")
_IG_PROFILE_PIC_HD_RE = re.compile(r'"profile_pic_url_hd"\s*:\s*"([^"]+)"')
_IG_PROFILE_PIC_RE = re.compile(r'"profile_pic_url"\s*:\s*"([^"]+)"')
_IG_HD_PIC_INFO_RE = re.compile(r'"hd_profile_pic_url_info"\s*:\s*\{[^}]*"url"\s*:\s*"([^"]+)"')
_IG_HD_PIC_VERSIONS_RE = re.compile(r'"hd_profile_pic_versions"\s*:\s*(\[[^\]]+\])')
_IG_PRIVATE_RE = re.compile(r'"is_private"\s*:\s*true', re.IGNORECASE)
_IG_WEB_APP_ID = "936619743392459"  # Public anonymous Instagram web-app identifier (not a credential)
_IG_OG_USER_AGENT = "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"
_IG_GENERIC_ASSET_MARKERS = ("static.cdninstagram.com", "/rsrc.php", "/static/images/", "ig_logo", "instagram-logo")


class InstagramExtractor(BasePlatformExtractor):
    """
    Platform adapter for publicly accessible Instagram Reels, posts, IGTV,
    and share links. Never uses authentication cookies or bypasses login/private
    restrictions.
    """

    platform = Platform.INSTAGRAM
    allow_multiple_entries = True

    def can_handle(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
        return host in PLATFORM_ALLOWED_HOSTS["instagram"]

    def _allowed_extractors(self) -> list[str]:
        # Real yt-dlp 2026.12.12 IE_NAME keys (excludes story/tag/user scraping)
        return [r"(?i)^Instagram$", r"(?i)^InstagramIOS$"]

    def _is_audio_page(self, url: str) -> bool:
        return "/reels/audio/" in (urlparse(url).path or "").lower()

    def _needs_redirect_resolution(self, url: str) -> bool:
        path = (urlparse(url).path or "").lower()
        return path.startswith(("/share/reel/", "/share/p/"))

    async def resolve_url(self, url: str, timeout: int = 10) -> str:
        normalized = self.normalize_url(url)
        if self._is_audio_page(normalized):
            raise ExtractionError(
                "Instagram audio-page URLs (/reels/audio/...) cannot be downloaded directly because "
                "no standalone public media stream is exposed by the extractor. Paste a public Instagram "
                "Reel URL instead and choose the MP3 Audio tab.",
                status_code=400,
                code="instagram_audio_page_unsupported",
            )
        if not self._needs_redirect_resolution(normalized):
            return normalized
        resolved = await resolve_safe_share_redirect(
            normalized,
            allowed_hosts=PLATFORM_ALLOWED_HOSTS["instagram"],
            max_redirects=5,
            timeout=min(float(timeout), 12.0),
        )
        logger.debug("Resolved Instagram share URL %s -> %s", normalized, resolved)
        return resolved

    def detect_content_type(self, url: str, info: Optional[Dict[str, Any]] = None) -> ContentType:
        path = (urlparse(url).path or "").lower()
        if "/reels/audio/" in path:
            return ContentType.AUDIO
        if "/reel/" in path or "/reels/" in path or path.startswith("/share/reel/"):
            return ContentType.REEL
        if info:
            ext = str(info.get("ext") or "").lower()
            if ext in _IMAGE_EXTS and not info.get("duration") and info.get("vcodec") in (None, "none"):
                return ContentType.IMAGE
            if info.get("vcodec") == "none" and info.get("acodec") not in (None, "none"):
                return ContentType.AUDIO
        return super().detect_content_type(url, info)

    def _translate_error(self, exc: Exception):
        msg = str(exc)
        low = msg.lower()
        if "no video formats found" in low:
            return ExtractionError(
                "This Instagram post does not expose downloadable video formats. "
                "Image-only posts are processed through the image pipeline when public image candidates are available.",
                status_code=400,
                code="instagram_no_video_formats",
                details=msg[:300] if msg else None,
            )
        if any(k in low for k in ("429", "rate limit", "too many requests", "please wait a few minutes")):
            return ExtractionError(
                "Instagram temporarily rate-limited this request. Please try again shortly.",
                status_code=429,
                code="rate_limited",
                details=msg[:300] if msg else None,
            )
        translated = super()._translate_error(exc)
        if translated.code == "unsupported_media_url":
            return ExtractionError(
                "This Instagram URL is not currently supported or does not expose publicly accessible media. "
                "Audio-page URLs and unresolved share links are not directly downloadable.",
                status_code=400,
                code="instagram_unsupported_url",
                details=translated.details,
            )
        return translated

    def _base_ydl_opts(self, *, socket_timeout: int = 20) -> Dict[str, Any]:
        opts = super()._base_ydl_opts(socket_timeout=socket_timeout)
        # Allow yt-dlp to return metadata (including image_versions2.candidates mapped
        # to thumbnails) for image-only posts and image slides inside carousels instead
        # of aborting with "No video formats found!".
        opts["ignore_no_formats_error"] = True
        return opts

    def _entry_has_video_or_audio(self, entry: Dict[str, Any]) -> bool:
        """Return True strictly when an entry exposes real video or audio streams."""
        formats = entry.get("formats") or []
        for fmt in formats:
            if not isinstance(fmt, dict):
                continue
            vcodec = fmt.get("vcodec")
            acodec = fmt.get("acodec")
            ext = str(fmt.get("ext") or "").lower()
            if (vcodec and vcodec != "none") or (acodec and acodec != "none"):
                return True
            if ext in {"mp4", "webm", "m4a", "mp3", "mov", "mkv", "opus", "ogg"} and fmt.get("url"):
                return True
        if entry.get("url") and str(entry.get("ext") or "").lower() not in _IMAGE_EXTS:
            return True
        if entry.get("duration") not in (None, 0, 0.0):
            return True
        return False

    def extract_entry_image_asset(
        self,
        entry: Dict[str, Any],
        *,
        fallback_title: str,
        index: int,
    ) -> Optional[ImageAsset]:
        """
        Build an ImageAsset for an image-only Instagram yt-dlp entry.
        Never treats a video entry's thumbnail as a post image.
        """
        if self._entry_has_video_or_audio(entry):
            return None

        best_url: Optional[str] = None
        width: Optional[int] = None
        height: Optional[int] = None

        raw_url = entry.get("url")
        raw_ext = str(entry.get("ext") or "").lower()
        if isinstance(raw_url, str) and raw_url.startswith(("http://", "https://")) and raw_ext in _IMAGE_EXTS:
            best_url = raw_url
            width = int(entry["width"]) if entry.get("width") else None
            height = int(entry["height"]) if entry.get("height") else None
        else:
            best_url, width, height = pick_best_thumbnail(entry)

        if not best_url:
            return None

        ext = raw_ext if raw_ext in _IMAGE_EXTS else upgrade_image_url_ext(best_url, "jpg")
        entry_id = str(entry.get("id") or f"item_{index + 1}")
        return ImageAsset(
            index=index,
            media_id=entry_id,
            url=best_url,
            filename=sanitize_filename(f"instagram_{entry_id}_{index + 1:02d}", ext=ext),
            ext=ext,
            width=width,
            height=height,
            resolution_note="Highest available image candidate returned by Instagram metadata.",
        )

    def build_image_collection_from_info(
        self,
        source_url: str,
        raw_info: Dict[str, Any],
        entries: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[ExtractedImageCollection]:
        """
        Convert yt-dlp Instagram metadata into an ExtractedImageCollection when ALL
        returned entries are image-only (single photo or photo carousel).
        Returns None for video posts, Reels, or mixed image/video carousels.
        """
        items = entries if entries else [raw_info]
        if any(self._entry_has_video_or_audio(item) for item in items):
            return None

        assets: List[ImageAsset] = []
        seen_urls: set[str] = set()
        title = str(raw_info.get("title") or raw_info.get("description") or "Instagram Post").strip()[:200]
        for idx, item in enumerate(items):
            asset = self.extract_entry_image_asset(item, fallback_title=title, index=len(assets))
            if asset and asset.url not in seen_urls:
                seen_urls.add(asset.url)
                assets.append(asset)

        if not assets:
            return None

        shortcode_match = _IG_SHORTCODE_RE.match(urlparse(source_url).path or "")
        media_id = str(raw_info.get("id") or (shortcode_match.group(1) if shortcode_match else "instagram_post"))
        uploader = str(raw_info.get("uploader") or raw_info.get("channel") or "").strip() or None
        caption = str(raw_info.get("description") or "").strip() or None
        content_type = ContentType.CAROUSEL if len(assets) > 1 else ContentType.IMAGE

        return ExtractedImageCollection(
            platform=Platform.INSTAGRAM,
            content_type=content_type,
            source_url=source_url,
            media_id=media_id,
            title=title,
            uploader=uploader,
            caption=caption,
            images=assets,
            warnings=[
                "Extracted from Instagram's highest available public image candidates (no video format present)."
            ],
        )

    def _unescape_json_url(self, raw: str) -> str:
        unescaped = html_lib.unescape(raw)
        unescaped = (
            unescaped.replace("\\\\/", "/")
            .replace("\\/", "/")
            .replace("\\u0026", "&")
            .replace("\\u003d", "=")
            .replace("\\u003D", "=")
            .replace("\\u0025", "%")
        )
        return unescaped.strip()

    def _is_valid_profile_image_url(self, url: Optional[str]) -> bool:
        if not url or not isinstance(url, str):
            return False
        low = url.lower()
        if not low.startswith(("http://", "https://")):
            return False
        return not any(marker in low for marker in _IG_GENERIC_ASSET_MARKERS)

    def _extract_best_profile_pic_from_html(
        self,
        html_text: str,
        meta: Dict[str, List[str]],
    ) -> Tuple[Optional[str], str, str, Optional[int], Optional[int]]:
        """
        Parse publicly exposed profile picture URLs from Instagram HTML without
        mistaking generic static/logo assets for profile pictures.
        Returns (url, resolution_tier, extraction_method, width, height).
        """
        # Decode HTML-escaped quotes (e.g. &quot;profile_pic_url_hd&quot;) for regex/JSON matching
        decoded_html = html_lib.unescape(html_text)
        # Also normalize double-escaped JSON quotes inside script strings
        normalized_blob = decoded_html.replace('\\"', '"')

        # 1. hd_profile_pic_versions (pick largest width * height)
        best_ver_url: Optional[str] = None
        best_ver_score = -1
        best_w: Optional[int] = None
        best_h: Optional[int] = None
        for match in _IG_HD_PIC_VERSIONS_RE.finditer(normalized_blob):
            try:
                versions = json.loads(match.group(1))
            except (ValueError, TypeError):
                continue
            if not isinstance(versions, list):
                continue
            for item in versions:
                if not isinstance(item, dict):
                    continue
                candidate = self._unescape_json_url(str(item.get("url") or ""))
                if not self._is_valid_profile_image_url(candidate):
                    continue
                w = int(item["width"]) if str(item.get("width") or "").isdigit() else 0
                h = int(item["height"]) if str(item.get("height") or "").isdigit() else 0
                score = w * h
                if score > best_ver_score:
                    best_ver_score = score
                    best_ver_url = candidate
                    best_w = w or None
                    best_h = h or None
        if best_ver_url:
            return best_ver_url, "high", "public_html_json", best_w, best_h

        # 2. hd_profile_pic_url_info
        for match in _IG_HD_PIC_INFO_RE.finditer(normalized_blob):
            candidate = self._unescape_json_url(match.group(1))
            if self._is_valid_profile_image_url(candidate):
                return candidate, "high", "public_html_json", None, None

        # 3. profile_pic_url_hd
        for match in _IG_PROFILE_PIC_HD_RE.finditer(normalized_blob):
            candidate = self._unescape_json_url(match.group(1))
            if self._is_valid_profile_image_url(candidate):
                return candidate, "high", "public_html_json", None, None

        # 4. profile_pic_url
        for match in _IG_PROFILE_PIC_RE.finditer(normalized_blob):
            candidate = self._unescape_json_url(match.group(1))
            if self._is_valid_profile_image_url(candidate):
                return candidate, "standard", "public_html_json", None, None

        # 5. JSON-LD Person / ProfilePage
        for block in extract_json_ld_blocks(html_text):
            btype = str(block.get("@type") or "").lower()
            if btype not in {"person", "profilepage"}:
                continue
            img_field = block.get("image")
            if isinstance(img_field, str):
                candidate = self._unescape_json_url(img_field)
                if self._is_valid_profile_image_url(candidate):
                    return candidate, "unknown", "public_html_jsonld", None, None
            elif isinstance(block.get("mainEntity"), dict):
                me_img = block["mainEntity"].get("image")
                if isinstance(me_img, str):
                    candidate = self._unescape_json_url(me_img)
                    if self._is_valid_profile_image_url(candidate):
                        return candidate, "unknown", "public_html_jsonld", None, None

        # 6. OpenGraph / Twitter image (strictly filtered against generic IG logos)
        for candidate_raw in (meta.get("og:image") or []) + (meta.get("twitter:image") or []):
            candidate = self._unescape_json_url(candidate_raw)
            if self._is_valid_profile_image_url(candidate):
                return candidate, "unknown", "public_html_og", None, None

        return None, "unknown", "public_html_none", None, None

    def _log_profile_diagnostics(
        self,
        *,
        input_url: str,
        detected_type: ContentType,
        canonical_url: str,
        method: str,
        result_type: str,
        has_metadata: bool,
        has_picture: bool,
        exc: Optional[BaseException] = None,
    ) -> None:
        logger.info(
            "instagram_profile_diag input_url=%s detected_type=%s canonical_url=%s adapter=%s "
            "method=%s result_type=%s has_profile_metadata=%s has_profile_picture=%s",
            input_url,
            detected_type.value,
            canonical_url,
            self.platform.value,
            method,
            result_type,
            has_metadata,
            has_picture,
            exc_info=exc is not None,
        )

    async def _fetch_web_profile_info(self, username: str, timeout: float) -> Optional[Dict[str, Any]]:
        """
        Query Instagram's unauthenticated public web_profile_info endpoint.
        Never uses cookies, session tokens, or login bypasses.
        Returns the user dict when publicly available, None when inconclusive,
        or raises structured ExtractionError for definitive states.
        """
        api_url = f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}"
        validated_url, _host, _ips = await validate_public_url(api_url, allow_thumbnail_cdn=False)
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
            "X-IG-App-ID": _IG_WEB_APP_ID,
            "Referer": f"https://www.instagram.com/{username}/",
        }
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(timeout, connect=5.0),
                follow_redirects=False,
                headers=headers,
            ) as client:
                resp = await client.get(validated_url)
        except httpx.TimeoutException as exc:
            raise ExtractionError(
                "Timed out while inspecting the Instagram profile.",
                status_code=504,
                code="extraction_timeout",
            ) from exc
        except httpx.HTTPError:
            return None

        if resp.status_code == 404:
            # Instagram's undocumented internal web_profile_info endpoint frequently
            # returns HTTP 404 for valid public profiles when accessed anonymously.
            # Treat it as inconclusive so we fall back to independent public HTML inspection.
            logger.info(
                "instagram_profile_diag method=web_profile_info username=%s status=404 "
                "result_type=inconclusive_404 action=fallback_public_html",
                username,
            )
            return None
        if resp.status_code == 429:
            raise ExtractionError(
                "Instagram temporarily rate-limited profile inspection. Please try again later.",
                status_code=429,
                code="rate_limited",
            )
        if resp.status_code in {401, 403}:
            try:
                body = resp.json()
                if isinstance(body, dict) and body.get("require_login"):
                    raise ExtractionError(
                        "Instagram requires logging in to view this profile.",
                        status_code=403,
                        code="login_required",
                    )
            except ExtractionError:
                raise
            except Exception:  # noqa: BLE001
                pass
            return None
        if resp.status_code != 200:
            return None

        try:
            payload = resp.json()
        except ValueError:
            return None
        if not isinstance(payload, dict):
            return None
        data = payload.get("data")
        if not isinstance(data, dict):
            return None
        user = data.get("user")
        if user is None:
            # Do not treat an empty internal API payload as proof the profile does not exist.
            logger.info(
                "instagram_profile_diag method=web_profile_info username=%s "
                "result_type=inconclusive_empty_user action=fallback_public_html",
                username,
            )
            return None
        return user if isinstance(user, dict) else None

    async def _inspect_instagram_profile(
        self,
        normalized_url: str,
        username: str,
        timeout: int,
    ) -> ExtractedImageCollection:
        canonical_url = normalized_url
        req_timeout = min(float(timeout), 15.0)

        # Stage 1: Fetch Instagram's standard SSR OpenGraph profile HTML
        # (desktop Chrome UAs receive an empty SPA shell without og:image/is_private).
        final_url = normalized_url
        html_text = ""
        try:
            final_url, html_text = await fetch_public_html(
                normalized_url,
                allowed_hosts=PLATFORM_ALLOWED_HOSTS["instagram"],
                timeout=req_timeout,
                user_agent=_IG_OG_USER_AGENT,
            )
        except ExtractionError as exc:
            self._log_profile_diagnostics(
                input_url=normalized_url,
                detected_type=ContentType.PROFILE,
                canonical_url=canonical_url,
                method="public_html",
                result_type=exc.code,
                has_metadata=False,
                has_picture=False,
                exc=exc,
            )
            if exc.status_code == 404:
                raise ExtractionError(
                    "This Instagram profile could not be found.",
                    status_code=404,
                    code="profile_not_found",
                ) from exc
            if exc.status_code == 403 and exc.code == "access_restricted":
                raise ExtractionError(
                    "Instagram requires logging in or denied unauthenticated access to this profile.",
                    status_code=403,
                    code="login_required",
                ) from exc
            if exc.code in {"rate_limited", "extraction_timeout", "login_required"}:
                raise

        canonical_url = final_url
        low_html = html_text.lower()
        meta, _page_title = extract_meta_tags(html_text)
        avatar_url, res_tier, extraction_method, pic_w, pic_h = self._extract_best_profile_pic_from_html(
            html_text, meta
        )

        if "sorry, this page isn't available" in low_html or "page isn&#039;t available" in low_html:
            self._log_profile_diagnostics(
                input_url=normalized_url,
                detected_type=ContentType.PROFILE,
                canonical_url=canonical_url,
                method="public_html",
                result_type="profile_not_found",
                has_metadata=False,
                has_picture=False,
            )
            raise ExtractionError(
                "This Instagram profile could not be found or is no longer available.",
                status_code=404,
                code="profile_not_found",
            )

        if _IG_PRIVATE_RE.search(html_text) or "this account is private" in low_html or "account is private" in low_html:
            self._log_profile_diagnostics(
                input_url=normalized_url,
                detected_type=ContentType.PROFILE,
                canonical_url=canonical_url,
                method="public_html",
                result_type="private_profile",
                has_metadata=True,
                has_picture=bool(avatar_url),
            )
            raise ExtractionError(
                "This Instagram profile is private. Private profiles cannot be downloaded.",
                status_code=403,
                code="private_profile",
            )

        # If SSR HTML succeeded and exposed a valid profile picture, return immediately
        # without calling the flaky internal web_profile_info endpoint.
        if avatar_url:
            resolution_note = (
                "High-resolution profile picture URL provided by Instagram public metadata."
                if res_tier == "high"
                else "Publicly available resolution (Instagram may serve a resized image without authentication)."
            )
            ext = upgrade_image_url_ext(avatar_url, "jpg")
            display_name = (meta.get("og:title") or [None])[0]
            if display_name:
                display_name = display_name.split("•")[0].strip() or username
            avatar_asset = ImageAsset(
                index=0,
                media_id=username,
                url=avatar_url,
                filename=sanitize_filename(f"{username}_profile", ext=ext),
                ext=ext,
                width=pic_w,
                height=pic_h,
                is_profile_picture=True,
                resolution_note=resolution_note,
                resolution_tier=res_tier,
                extraction_method=extraction_method,
            )
            self._log_profile_diagnostics(
                input_url=normalized_url,
                detected_type=ContentType.PROFILE,
                canonical_url=canonical_url,
                method=extraction_method,
                result_type="profile_picture",
                has_metadata=True,
                has_picture=True,
            )
            return ExtractedImageCollection(
                platform=Platform.INSTAGRAM,
                content_type=ContentType.PROFILE_PICTURE,
                source_url=canonical_url,
                media_id=username,
                title=f"{display_name or username} — Profile Picture",
                uploader=username,
                images=[avatar_asset],
                profile=ProfileInfo(
                    username=username,
                    display_name=display_name or username,
                    profile_url=canonical_url,
                    avatar=avatar_asset,
                    resolution_note=resolution_note,
                    profile_status="public",
                    extraction_available=True,
                    resolution_tier=res_tier,
                    extraction_method=extraction_method,
                ),
                warnings=[resolution_note],
            )

        # Stage 2 (Fallback): Single optional attempt against public web_profile_info
        # only when Stage 1 HTML did not yield a profile picture.
        user_data: Optional[Dict[str, Any]] = None
        try:
            user_data = await self._fetch_web_profile_info(username, req_timeout)
        except ExtractionError as exc:
            self._log_profile_diagnostics(
                input_url=normalized_url,
                detected_type=ContentType.PROFILE,
                canonical_url=canonical_url,
                method="web_profile_info",
                result_type=exc.code,
                has_metadata=False,
                has_picture=False,
                exc=exc,
            )
            if exc.code in {"rate_limited", "extraction_timeout", "login_required"}:
                raise

        if user_data is not None:
            if user_data.get("is_private") is True:
                self._log_profile_diagnostics(
                    input_url=normalized_url,
                    detected_type=ContentType.PROFILE,
                    canonical_url=canonical_url,
                    method="web_profile_info",
                    result_type="private_profile",
                    has_metadata=True,
                    has_picture=bool(user_data.get("profile_pic_url_hd") or user_data.get("profile_pic_url")),
                )
                raise ExtractionError(
                    "This Instagram profile is private. Private profiles cannot be downloaded.",
                    status_code=403,
                    code="private_profile",
                )

            api_avatar_url = user_data.get("profile_pic_url_hd") or user_data.get("profile_pic_url")
            display_name = str(user_data.get("full_name") or user_data.get("username") or username).strip() or username
            if self._is_valid_profile_image_url(api_avatar_url):
                ext = upgrade_image_url_ext(api_avatar_url, "jpg")
                res_tier = "high" if user_data.get("profile_pic_url_hd") else "standard"
                note = (
                    "High-resolution profile picture URL provided by Instagram public metadata."
                    if res_tier == "high"
                    else "Publicly available profile picture resolution."
                )
                avatar_asset = ImageAsset(
                    index=0,
                    media_id=username,
                    url=api_avatar_url,
                    filename=sanitize_filename(f"{username}_profile", ext=ext),
                    ext=ext,
                    is_profile_picture=True,
                    resolution_note=note,
                    resolution_tier=res_tier,
                    extraction_method="web_profile_info",
                )
                self._log_profile_diagnostics(
                    input_url=normalized_url,
                    detected_type=ContentType.PROFILE,
                    canonical_url=canonical_url,
                    method="web_profile_info",
                    result_type="profile_picture",
                    has_metadata=True,
                    has_picture=True,
                )
                return ExtractedImageCollection(
                    platform=Platform.INSTAGRAM,
                    content_type=ContentType.PROFILE_PICTURE,
                    source_url=canonical_url,
                    media_id=username,
                    title=f"{display_name} — Profile Picture",
                    uploader=username,
                    images=[avatar_asset],
                    profile=ProfileInfo(
                        username=username,
                        display_name=display_name,
                        profile_url=canonical_url,
                        avatar=avatar_asset,
                        resolution_note=note,
                        profile_status="public",
                        extraction_available=True,
                        resolution_tier=res_tier,
                        extraction_method="web_profile_info",
                    ),
                    warnings=[note],
                )

        if "/accounts/login" in low_html or '"loginpage"' in low_html or "login required" in low_html:
            self._log_profile_diagnostics(
                input_url=normalized_url,
                detected_type=ContentType.PROFILE,
                canonical_url=canonical_url,
                method="public_html",
                result_type="login_required",
                has_metadata=False,
                has_picture=False,
            )
            raise ExtractionError(
                "Instagram requires logging in to view this profile. Only publicly accessible content is supported.",
                status_code=403,
                code="login_required",
            )

        self._log_profile_diagnostics(
            input_url=normalized_url,
            detected_type=ContentType.PROFILE,
            canonical_url=canonical_url,
            method="public_html",
            result_type="profile_picture_unavailable",
            has_metadata=False,
            has_picture=False,
        )
        raise ExtractionError(
            "Instagram did not expose a publicly downloadable profile picture for this URL without authentication. "
            "This does not mean the profile is private or missing.",
            status_code=502,
            code="profile_picture_unavailable",
        )

    async def extract_images(self, url: str, timeout: int = 15) -> Optional[ExtractedImageCollection]:
        normalized = self.normalize_url(url)
        detected = self.detect_content_type(normalized)
        parsed = urlparse(normalized)
        path = parsed.path or "/"

        # 1. Dedicated Instagram profile inspection workflow
        if detected == ContentType.PROFILE:
            m = _IG_PROFILE_RE.match(path)
            if not m:
                raise ExtractionError(
                    "Unsupported Instagram profile URL format.",
                    status_code=422,
                    code="unsupported_content",
                )
            username = m.group(1)
            return await self._inspect_instagram_profile(normalized, username, timeout)

        # 2. Public Instagram single-photo / carousel post fallback (when called directly for /p/ or /share/p/)
        if detected == ContentType.POST and (path.startswith("/p/") or path.startswith("/share/p/")):
            final_url, html_text = await fetch_public_html(
                normalized,
                allowed_hosts=PLATFORM_ALLOWED_HOSTS["instagram"],
                timeout=min(float(timeout), 15.0),
            )
            meta, page_title = extract_meta_tags(html_text)
            urls: List[str] = []
            for block in extract_json_ld_blocks(html_text):
                img_field = block.get("image")
                if isinstance(img_field, str):
                    urls.append(img_field)
                elif isinstance(img_field, list):
                    for entry in img_field:
                        if isinstance(entry, str):
                            urls.append(entry)
                        elif isinstance(entry, dict) and isinstance(entry.get("url"), str):
                            urls.append(entry["url"])
                elif isinstance(img_field, dict) and isinstance(img_field.get("url"), str):
                    urls.append(img_field["url"])
            urls.extend(meta.get("og:image") or [])
            urls.extend(meta.get("twitter:image") or [])
            deduped = dedupe_image_urls(urls)
            if not deduped:
                return None

            shortcode_match = _IG_SHORTCODE_RE.match(urlparse(final_url).path or "")
            shortcode = shortcode_match.group(1) if shortcode_match else "instagram_post"
            caption = (meta.get("og:description") or [None])[0]
            title = (meta.get("og:title") or [page_title or f"Instagram Post {shortcode}"])[0]
            assets = [
                ImageAsset(
                    index=idx,
                    media_id=f"{shortcode}_{idx + 1}",
                    url=img_url,
                    filename=sanitize_filename(f"instagram_{shortcode}_{idx + 1:02d}", ext=upgrade_image_url_ext(img_url, "jpg")),
                    ext=upgrade_image_url_ext(img_url, "jpg"),
                    resolution_note="Original publicly accessible image quality.",
                )
                for idx, img_url in enumerate(deduped)
            ]
            content_type = ContentType.CAROUSEL if len(assets) > 1 else ContentType.IMAGE
            return ExtractedImageCollection(
                platform=Platform.INSTAGRAM,
                content_type=content_type,
                source_url=final_url,
                media_id=shortcode,
                title=str(title)[:200],
                caption=caption,
                images=assets,
                warnings=(
                    [
                        "Extracted via public OpenGraph metadata. Instagram may require login for full carousel items beyond the cover image."
                    ]
                    if len(assets) == 1
                    else []
                ),
            )

        return None
