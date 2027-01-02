from __future__ import annotations

import importlib.util
import logging
from typing import TYPE_CHECKING, Any, Dict, Optional
from urllib.parse import urlparse

from app.core.errors import AccessRestrictedError, AppError, ExtractionError
from app.extractors.base import BasePlatformExtractor
from app.schemas.media import ContentType, Platform
from app.utils.validators import PLATFORM_ALLOWED_HOSTS

if TYPE_CHECKING:
    from app.services.youtube_cookies import YouTubeCookieManager

logger = logging.getLogger(__name__)


class YouTubeExtractor(BasePlatformExtractor):
    """
    Platform adapter for public YouTube videos, Shorts, and music tracks.

    Uses yt-dlp defaults without hardcoded player_client overrides.
    When an administrator uploads and enables YouTube cookies via the admin
    panel, the active Netscape cookie file is resolved dynamically per
    extraction/download operation via YouTubeCookieManager and passed via
    yt-dlp's supported `cookiefile` option.
    """

    platform = Platform.YOUTUBE

    def __init__(
        self,
        *,
        max_file_size_bytes: int,
        max_duration_seconds: int,
        ffmpeg_bin: Optional[str] = None,
        deno_bin: Optional[str] = None,
        cookie_manager: Optional["YouTubeCookieManager"] = None,
    ) -> None:
        super().__init__(
            max_file_size_bytes=max_file_size_bytes,
            max_duration_seconds=max_duration_seconds,
            ffmpeg_bin=ffmpeg_bin,
            deno_bin=deno_bin,
        )
        self._cookie_manager = cookie_manager

    def can_handle(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
        return host in PLATFORM_ALLOWED_HOSTS["youtube"]

    def _allowed_extractors(self) -> list[str]:
        return [r"(?i)^youtube(:.*)?$"]

    def detect_content_type(self, url: str, info: Optional[Dict[str, Any]] = None) -> ContentType:
        if "/shorts/" in (urlparse(url).path or "").lower():
            return ContentType.SHORTS
        if info:
            width = info.get("width") or 0
            height = info.get("height") or 0
            duration = info.get("duration") or 0
            if height > width > 0 and 0 < float(duration) <= 180 and "short" in str(info.get("webpage_url") or "").lower():
                return ContentType.SHORTS
        return super().detect_content_type(url, info)

    def _base_ydl_opts(self, *, socket_timeout: int = 20) -> Dict[str, Any]:
        opts = super()._base_ydl_opts(socket_timeout=socket_timeout)
        opts["extractor_args"] = {"youtube": {"skip": ["translated_subs"]}}

        if self._cookie_manager is not None:
            cookie_file = self._cookie_manager.resolve_active_cookiefile()
            if cookie_file:
                opts["cookiefile"] = cookie_file

        if self.deno_bin:
            opts["js_runtimes"] = {"deno": {"path": self.deno_bin}}
        else:
            logger.warning(
                "Deno JS runtime was not found on PATH or DENO_BIN; YouTube EJS challenge solving may fail."
            )

        if importlib.util.find_spec("yt_dlp_ejs") is None:
            logger.warning(
                "yt-dlp-ejs package is not installed; install yt-dlp[default] for full YouTube EJS support."
            )
        return opts

    def _translate_error(self, exc: Exception) -> AppError:
        raw = str(exc) or ""
        low = raw.lower().replace("\u2019", "'")
        cookies_active = bool(
            self._cookie_manager is not None
            and self._cookie_manager.resolve_active_cookiefile() is not None
        )

        if cookies_active and any(
            phrase in low
            for phrase in (
                "cookies are no longer valid",
                "cookie has expired",
                "cookies have expired",
                "have been rotated",
                "cookie file",
            )
        ):
            self._cookie_manager.record_error_category("expired_cookies")
            return ExtractionError(
                "The configured YouTube cookies appear to be expired or invalid. "
                "Please upload a fresh cookies.txt file in the admin panel.",
                status_code=502,
                code="youtube_cookies_expired",
            )

        translated = super()._translate_error(exc)

        if self._cookie_manager is not None and cookies_active:
            if translated.code == "platform_bot_verification":
                self._cookie_manager.record_error_category("bot_verification")
            elif isinstance(translated, AccessRestrictedError):
                self._cookie_manager.record_error_category("access_restricted")
            else:
                self._cookie_manager.record_error_category(translated.code)

        return translated
