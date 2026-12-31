from __future__ import annotations

import importlib.util
import logging
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from app.extractors.base import BasePlatformExtractor
from app.schemas.media import ContentType, Platform
from app.utils.validators import PLATFORM_ALLOWED_HOSTS

logger = logging.getLogger(__name__)


class YouTubeExtractor(BasePlatformExtractor):
    """
    Platform adapter for public YouTube videos, Shorts, and music tracks.

    Uses yt-dlp defaults without hardcoded player_client overrides or cookie
    authentication. When Deno is installed, yt-dlp is configured to use Deno
    for EJS challenge solving alongside the bundled yt-dlp-ejs scripts from
    yt-dlp[default].
    """

    platform = Platform.YOUTUBE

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
        # Avoid hardcoded player_client overrides so yt-dlp negotiates current
        # supported clients cleanly. Only skip translated subtitle metadata.
        opts["extractor_args"] = {"youtube": {"skip": ["translated_subs"]}}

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
