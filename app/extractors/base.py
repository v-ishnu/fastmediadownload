from __future__ import annotations

import asyncio
import importlib.util
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from app.core.errors import AccessRestrictedError, AppError, ExtractionError, FileTooLargeError
from app.core.url_detector import detect_content_type
from app.schemas.media import ContentType, ImageAsset, Platform, ProfileInfo

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float, str], None]


@dataclass
class ExtractedInfo:
    platform: Platform
    content_type: ContentType
    source_url: str
    media_id: Optional[str]
    title: str
    uploader: Optional[str]
    duration_seconds: Optional[float]
    raw_info: Dict[str, Any]
    is_live: bool = False
    entries: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ExtractedImageCollection:
    platform: Platform
    content_type: ContentType
    source_url: str
    media_id: Optional[str]
    title: str
    uploader: Optional[str] = None
    caption: Optional[str] = None
    images: List[ImageAsset] = field(default_factory=list)
    profile: Optional[ProfileInfo] = None
    warnings: List[str] = field(default_factory=list)


class _YtdlpLogger:
    """Routes yt-dlp diagnostic messages to Python logging without leaking them to API clients."""

    def __init__(self, platform: Platform) -> None:
        self._logger = logging.getLogger(f"app.extractors.yt_dlp.{platform.value}")

    def debug(self, msg: str) -> None:
        if msg.startswith("[debug] "):
            self._logger.debug("%s", msg)
        else:
            self._logger.debug("%s", msg)

    def info(self, msg: str) -> None:
        self._logger.info("%s", msg)

    def warning(self, msg: str) -> None:
        self._logger.warning("%s", msg)

    def error(self, msg: str) -> None:
        self._logger.error("%s", msg)


class BasePlatformExtractor(ABC):
    """
    Common interface implemented by every platform adapter inside the single
    unified Python extraction engine.
    """

    platform: Platform
    allow_multiple_entries: bool = False

    def __init__(
        self,
        *,
        max_file_size_bytes: int,
        max_duration_seconds: int,
        ffmpeg_bin: Optional[str] = None,
        deno_bin: Optional[str] = None,
    ) -> None:
        self.max_file_size_bytes = max_file_size_bytes
        self.max_duration_seconds = max_duration_seconds
        self.ffmpeg_bin = ffmpeg_bin
        self.deno_bin = deno_bin

    def extraction_diagnostics(self) -> Dict[str, Any]:
        yt_dlp_version: Optional[str] = None
        try:
            import yt_dlp

            yt_dlp_version = getattr(yt_dlp.version, "__version__", None)
        except Exception:  # noqa: BLE001
            yt_dlp_version = None
        return {
            "platform": self.platform.value,
            "yt_dlp_version": yt_dlp_version,
            "deno_path": self.deno_bin,
            "ejs_available": importlib.util.find_spec("yt_dlp_ejs") is not None,
            "ffmpeg_available": bool(self.ffmpeg_bin),
        }

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """Return True if this adapter supports the given normalized URL."""

    def normalize_url(self, url: str) -> str:
        """Hook for platform-specific canonical URL normalization."""
        return url

    async def resolve_url(self, url: str, timeout: int = 10) -> str:
        """
        Optional hook for safely resolving permitted public short/share redirects.
        Defaults to normalize_url so existing extractors (including YouTube) are unchanged.
        """
        return self.normalize_url(url)

    async def extract_images(self, url: str, timeout: int = 15) -> Optional[ExtractedImageCollection]:
        """
        Optional hook for platforms that support public image posts, carousels,
        albums, profile pictures, or cover photos via HTTP streaming/metadata.
        Returns None when the URL should use the standard yt-dlp video/audio path.
        """
        return None

    def detect_content_type(self, url: str, info: Optional[Dict[str, Any]] = None) -> ContentType:
        return detect_content_type(self.platform, url)

    def _base_ydl_opts(self, *, socket_timeout: int = 20) -> Dict[str, Any]:
        """
        Strict, compliant base options for yt-dlp:
        - No playlists
        - No cookies / authentication / credential extraction
        - No DRM or geo-restriction bypass
        - TLS verification strictly enabled
        - File size cap enforced
        """
        opts: Dict[str, Any] = {
            "quiet": True,
            "no_warnings": False,
            "logger": _YtdlpLogger(self.platform),
            "noplaylist": True,
            "playlist_items": "1",
            "restrictfilenames": True,
            "nocheckcertificate": False,
            "geo_bypass": False,
            "ignoreerrors": False,
            "cachedir": False,
            "socket_timeout": socket_timeout,
            "retries": 1,
            "fragment_retries": 2,
            "extractor_retries": 1,
            "max_filesize": self.max_file_size_bytes,
            "skip_download": True,
            "color": "no_color",
            "allowed_extractors": self._allowed_extractors(),
        }
        if self.ffmpeg_bin:
            opts["ffmpeg_location"] = str(Path(self.ffmpeg_bin).parent)
        if self.deno_bin:
            opts["js_runtimes"] = {"deno": {"path": self.deno_bin}}
        return opts

    @abstractmethod
    def _allowed_extractors(self) -> list[str]:
        """Restrict yt-dlp extractors strictly to the platform's own extractors."""

    def _translate_error(self, exc: Exception) -> AppError:
        msg = str(exc)
        low = msg.lower()
        diagnostics = self.extraction_diagnostics()
        exc_class = type(exc).__name__

        # 1. Explicit bot-verification check (must run BEFORE generic "sign in" / "private" checks)
        if any(
            k in low
            for k in (
                "sign in to confirm you're not a bot",
                "sign in to confirm you\u2019re not a bot",
                "confirm you're not a bot",
                "confirm you\u2019re not a bot",
                "not a bot",
            )
        ):
            logger.warning(
                "Extraction failure [%s] category=platform_bot_verification exc=%s retryable=False "
                "yt_dlp=%s deno=%s ejs=%s ffmpeg=%s error=%s",
                self.platform.value,
                exc_class,
                diagnostics["yt_dlp_version"],
                bool(diagnostics["deno_path"]),
                diagnostics["ejs_available"],
                diagnostics["ffmpeg_available"],
                msg[:300],
            )
            message = (
                "YouTube is requesting additional verification for this video from the current server. "
                "This video cannot be processed automatically right now. Please try again later."
                if self.platform == Platform.YOUTUBE
                else f"{self.platform.value.title()} is requesting additional verification from the current server. Please try again later."
            )
            return ExtractionError(
                message,
                status_code=502,
                code="platform_bot_verification",
                details=msg[:300] if msg else None,
            )

        # 2. Explicit upstream rate limiting
        if any(k in low for k in ("http error 429", "too many requests", "rate limit", "rate-limit")):
            logger.warning(
                "Extraction failure [%s] category=platform_rate_limited exc=%s retryable=True "
                "yt_dlp=%s deno=%s ejs=%s ffmpeg=%s error=%s",
                self.platform.value,
                exc_class,
                diagnostics["yt_dlp_version"],
                bool(diagnostics["deno_path"]),
                diagnostics["ejs_available"],
                diagnostics["ffmpeg_available"],
                msg[:300],
            )
            return ExtractionError(
                f"{self.platform.value.title()} temporarily rate-limited requests from this server. Please try again later.",
                status_code=429,
                code="platform_rate_limited",
                details=msg[:300] if msg else None,
            )

        logger.warning(
            "Extraction failure [%s] exc=%s yt_dlp=%s deno=%s ejs=%s ffmpeg=%s error=%s",
            self.platform.value,
            exc_class,
            diagnostics["yt_dlp_version"],
            bool(diagnostics["deno_path"]),
            diagnostics["ejs_available"],
            diagnostics["ffmpeg_available"],
            msg[:500],
        )

        if any(k in low for k in ("drm", "widevine", "encrypted", "protected")):
            return AccessRestrictedError(
                "This media is protected by DRM or technical access controls and cannot be downloaded.",
                details=msg[:300] if msg else None,
            )
        if any(k in low for k in ("private", "login required", "sign in to confirm", "members-only", "requires authentication", "cookies")):
            return AccessRestrictedError(
                f"This {self.platform.value.title()} media is private or requires authentication. Only publicly accessible content is supported.",
                details=msg[:300] if msg else None,
            )
        if any(k in low for k in ("age-restricted", "inappropriate for some users")):
            return AccessRestrictedError(
                "This media is age-restricted and cannot be accessed without authentication.",
                details=msg[:300] if msg else None,
            )
        if any(k in low for k in ("geo", "not available in your country", "blocked in your country")):
            return AccessRestrictedError(
                "This media is regionally restricted and unavailable from the server location.",
                details=msg[:300] if msg else None,
            )
        if "the page needs to be reloaded" in low or "page needs to be reloaded" in low:
            return ExtractionError(
                f"{self.platform.value.title()} temporarily rejected the extraction request and asked to reload the page. "
                "Please try again or verify the server's yt-dlp and JavaScript runtime setup.",
                status_code=502,
                code="upstream_page_reload",
                details=msg[:300] if msg else None,
            )
        if any(k in low for k in ("video unavailable", "not found", "404", "has been removed", "does not exist")):
            return ExtractionError(
                "The requested media could not be found or is no longer publicly available.",
                status_code=404,
                code="media_unavailable",
                details=msg[:300] if msg else None,
            )
        if "file is larger than max-filesize" in low:
            return FileTooLargeError("This media exceeds the server's maximum permitted file size.")
        if "unsupported url" in low:
            return ExtractionError(
                f"This {self.platform.value.title()} URL format is not supported or does not contain downloadable public media.",
                status_code=400,
                code="unsupported_media_url",
                details=msg[:300] if msg else None,
            )
        if any(k in low for k in ("timed out", "timeout")):
            return ExtractionError(
                "Timed out while contacting the platform. Please try again.",
                status_code=504,
                code="extraction_timeout",
                details=msg[:300] if msg else None,
            )
        return ExtractionError(
            f"Could not extract media from {self.platform.value.title()}. The post may be restricted, removed, or temporarily unavailable.",
            status_code=502,
            code="extraction_failed",
            details=msg[:300] if msg else None,
        )

    def _import_yt_dlp(self) -> Any:
        try:
            import yt_dlp
        except ImportError as exc:
            raise ExtractionError(
                "yt-dlp is not installed on the server.",
                status_code=503,
                code="extractor_unavailable",
            ) from exc
        return yt_dlp

    def _extract_sync(self, url: str, timeout: int) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
        yt_dlp = self._import_yt_dlp()
        opts = self._base_ydl_opts(socket_timeout=min(timeout, 25))
        if self.allow_multiple_entries:
            opts["noplaylist"] = False
            opts.pop("playlist_items", None)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as exc:  # noqa: BLE001
            translated = self._translate_error(exc)
            raise translated from exc

        if not info:
            raise ExtractionError("No publicly accessible media metadata was returned for this URL.")

        all_entries: List[Dict[str, Any]] = []
        # If a playlist/carousel wrapper is returned, keep all valid entries only when
        # the adapter explicitly opts in; otherwise pick the first entry (YouTube default).
        if info.get("_type") == "playlist":
            entries = [e for e in (info.get("entries") or []) if isinstance(e, dict)]
            if not entries:
                raise ExtractionError("No publicly accessible media items were found at this URL.")
            if self.allow_multiple_entries:
                all_entries = entries
            info = entries[0]

        if info.get("is_live"):
            raise ExtractionError(
                "Ongoing live streams are not supported. Try again after the stream ends.",
                status_code=400,
                code="live_stream_unsupported",
            )

        duration = info.get("duration")
        if duration is not None:
            try:
                if float(duration) > self.max_duration_seconds:
                    raise ExtractionError(
                        f"Media exceeds the maximum supported duration of {self.max_duration_seconds // 60} minutes.",
                        status_code=400,
                        code="duration_exceeded",
                    )
            except (TypeError, ValueError):
                pass

        return info, all_entries

    async def extract_info(self, url: str, timeout: int) -> ExtractedInfo:
        normalized = self.normalize_url(url)
        try:
            raw, entries = await asyncio.wait_for(
                asyncio.to_thread(self._extract_sync, normalized, timeout),
                timeout=timeout + 5,
            )
        except asyncio.TimeoutError as exc:
            raise ExtractionError(
                "Timed out while inspecting the URL. Please try again.",
                status_code=504,
                code="inspect_timeout",
            ) from exc

        content_type = self.detect_content_type(normalized, raw)
        if len(entries) > 1:
            content_type = ContentType.CAROUSEL
        duration = raw.get("duration")
        try:
            duration_val = float(duration) if duration is not None else None
        except (TypeError, ValueError):
            duration_val = None

        return ExtractedInfo(
            platform=self.platform,
            content_type=content_type,
            source_url=normalized,
            media_id=str(raw.get("id")) if raw.get("id") is not None else None,
            title=str(raw.get("title") or raw.get("description") or f"{self.platform.value.title()} Media").strip()[:200],
            uploader=str(raw.get("uploader") or raw.get("channel") or raw.get("creator") or "").strip() or None,
            duration_seconds=duration_val,
            raw_info=raw,
            is_live=bool(raw.get("is_live")),
            entries=entries,
        )

    def _download_sync(
        self,
        url: str,
        format_selector: str,
        target_dir: Path,
        output_template: str,
        timeout: int,
        progress_cb: Optional[ProgressCallback] = None,
        item_index: Optional[int] = None,
    ) -> Path:
        yt_dlp = self._import_yt_dlp()

        def hook(d: Dict[str, Any]) -> None:
            if not progress_cb:
                return
            status = d.get("status")
            if status == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                downloaded = d.get("downloaded_bytes") or 0
                if total > 0:
                    pct = min(99.0, max(0.0, (downloaded / total) * 100.0))
                    progress_cb(pct, f"Downloading ({pct:.0f}%)")
                else:
                    progress_cb(50.0, "Downloading media stream...")
            elif status == "finished":
                progress_cb(100.0, "Download complete. Preparing output...")

        opts = self._base_ydl_opts(socket_timeout=min(timeout, 30))
        opts.update(
            {
                "skip_download": False,
                "format": format_selector,
                "outtmpl": str(target_dir / output_template),
                "progress_hooks": [hook],
                "overwrites": True,
                "nopart": False,
                "updatetime": False,
            }
        )
        if item_index is not None:
            opts["noplaylist"] = False
            opts["playlist_items"] = str(item_index + 1)
        # Keep video+audio merge inside our explicit FFmpeg wrapper when possible,
        # or let yt-dlp produce a single mkv/mp4 only if user requested combined format.
        if "+" in format_selector:
            opts["merge_output_format"] = "mp4"

        before = {p.resolve() for p in target_dir.iterdir() if p.is_file()}
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                if info and info.get("_type") == "playlist":
                    entries = [e for e in (info.get("entries") or []) if isinstance(e, dict)]
                    if item_index is not None and entries:
                        info = entries[0]
                    else:
                        info = entries[0] if entries else None
                if info:
                    expected = Path(ydl.prepare_filename(info))
                    if expected.is_file():
                        return expected
        except Exception as exc:  # noqa: BLE001
            raise self._translate_error(exc) from exc

        # Fallback: locate the newly created non-temp file inside target_dir
        candidates = [
            p
            for p in target_dir.iterdir()
            if p.is_file() and p.resolve() not in before and not p.name.endswith(".part")
        ]
        if not candidates:
            raise ExtractionError("Download completed without producing an output file.")
        candidates.sort(key=lambda p: p.stat().st_size, reverse=True)
        return candidates[0]

    async def download(
        self,
        url: str,
        format_selector: str,
        target_dir: Path,
        output_template: str,
        *,
        timeout: int,
        progress_cb: Optional[ProgressCallback] = None,
        item_index: Optional[int] = None,
    ) -> Path:
        normalized = self.normalize_url(url)
        try:
            path = await asyncio.wait_for(
                asyncio.to_thread(
                    self._download_sync,
                    normalized,
                    format_selector,
                    target_dir,
                    output_template,
                    timeout,
                    progress_cb,
                    item_index,
                ),
                timeout=timeout + 10,
            )
        except asyncio.TimeoutError as exc:
            raise ExtractionError(
                "Media download timed out.",
                status_code=504,
                code="download_timeout",
            ) from exc

        file_size = path.stat().st_size
        if file_size > self.max_file_size_bytes:
            actual_mb = file_size / (1024 * 1024)
            limit_mb = self.max_file_size_bytes / (1024 * 1024)
            path.unlink(missing_ok=True)
            raise FileTooLargeError(
                f"Downloaded file ({actual_mb:.1f} MB) exceeds the maximum permitted file size ({limit_mb:.0f} MB)."
            )
        return path
