from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Dict, Optional

if TYPE_CHECKING:
    from app.services.youtube_cookies import YouTubeCookieManager

from app.config import Settings
from app.core.errors import AppError, InvalidURLError, UnsupportedPlatformError
from app.core.format_selector import parse_format_catalog
from app.core.image_extractor import fetch_and_cache_image_preview
from app.core.metadata import fetch_and_store_thumbnail, pick_best_thumbnail
from app.core.security import validate_public_url
from app.core.storage import TempStorage
from app.core.url_detector import detect_url
from app.extractors.base import BasePlatformExtractor, ExtractedImageCollection, ExtractedInfo, ProgressCallback
from app.extractors.facebook import FacebookExtractor
from app.extractors.instagram import InstagramExtractor
from app.extractors.pinterest import PinterestExtractor
from app.extractors.reddit import RedditExtractor
from app.extractors.tiktok import TikTokExtractor
from app.extractors.twitter import TwitterExtractor
from app.extractors.youtube import YouTubeExtractor
from app.schemas.media import (
    CarouselItem,
    ContentType,
    ConversionType,
    ImageAsset,
    InspectResponse,
    MediaFormat,
    Platform,
    ThumbnailInfo,
)

IMAGE_DIRECT_CONTENT_TYPES = frozenset(
    {
        ContentType.IMAGE,
        ContentType.ALBUM,
        ContentType.PROFILE,
        ContentType.PROFILE_PICTURE,
        ContentType.COVER_PHOTO,
    }
)


class UnifiedExtractorEngine:
    """
    Single unified Python extraction engine managing all platform adapters.
    """

    def __init__(
        self,
        settings: Settings,
        storage: TempStorage,
        *,
        youtube_cookie_manager: Optional["YouTubeCookieManager"] = None,
    ) -> None:
        self.settings = settings
        self.storage = storage
        common_kwargs = {
            "max_file_size_bytes": settings.max_file_size_bytes,
            "max_duration_seconds": settings.max_duration_seconds,
            "ffmpeg_bin": settings.resolved_ffmpeg,
            "deno_bin": settings.resolved_deno,
        }
        self._adapters: Dict[Platform, BasePlatformExtractor] = {
            Platform.YOUTUBE: YouTubeExtractor(**common_kwargs, cookie_manager=youtube_cookie_manager),
            Platform.FACEBOOK: FacebookExtractor(**common_kwargs),
            Platform.INSTAGRAM: InstagramExtractor(**common_kwargs),
            Platform.TIKTOK: TikTokExtractor(**common_kwargs),
            Platform.TWITTER: TwitterExtractor(**common_kwargs),
            Platform.REDDIT: RedditExtractor(**common_kwargs),
            Platform.PINTEREST: PinterestExtractor(**common_kwargs),
        }

    def get_adapter(self, platform: Platform) -> BasePlatformExtractor:
        adapter = self._adapters.get(platform)
        if not adapter:
            raise UnsupportedPlatformError(f"Unsupported platform: {platform.value}")
        return adapter

    async def validate_and_detect(self, raw_url: str) -> tuple[str, Platform, BasePlatformExtractor]:
        normalized_url, _host, _ips = await validate_public_url(raw_url, allow_thumbnail_cdn=False)
        detected = detect_url(normalized_url)
        adapter = self.get_adapter(detected.platform)
        if not adapter.can_handle(normalized_url):
            raise UnsupportedPlatformError("No extractor available for this URL.")
        return normalized_url, detected.platform, adapter

    async def _build_image_inspect_response(self, collection: ExtractedImageCollection) -> InspectResponse:
        enriched_images: list[ImageAsset] = []
        max_preview_count = min(len(collection.images), self.settings.max_image_count)
        for asset in collection.images[:max_preview_count]:
            cached = await fetch_and_cache_image_preview(
                asset.url,
                self.storage,
                title=asset.filename or collection.title,
                max_bytes=self.settings.max_thumbnail_size_bytes,
                timeout=min(float(self.settings.image_download_timeout_seconds), 12.0),
            )
            if cached:
                token, preview_url, ext, mime_type, w, h, size_bytes = cached
                enriched = asset.model_copy(
                    update={
                        "preview_token": token,
                        "preview_url": preview_url,
                        "ext": ext,
                        "mime_type": mime_type,
                        "width": w or asset.width,
                        "height": h or asset.height,
                        "filesize_bytes": size_bytes or asset.filesize_bytes,
                    }
                )
            else:
                enriched = asset
            enriched_images.append(enriched)

        # Keep profile references synchronized with enriched preview metadata
        profile = collection.profile
        if profile:
            avatar_update = next((img for img in enriched_images if img.is_profile_picture), profile.avatar)
            cover_update = next((img for img in enriched_images if img.is_cover_photo), profile.cover_photo)
            profile = profile.model_copy(update={"avatar": avatar_update, "cover_photo": cover_update})

        primary = enriched_images[0] if enriched_images else None
        thumbnail_info = (
            ThumbnailInfo(
                url=primary.preview_url,
                token=primary.preview_token,
                width=primary.width,
                height=primary.height,
            )
            if primary and primary.preview_url
            else None
        )
        conversions = [ConversionType.ORIGINAL]
        if len(enriched_images) > 1:
            conversions.append(ConversionType.ZIP)

        formats = [
            MediaFormat(
                format_id=f"img_{img.index}",
                ext=img.ext,
                label=f"{img.ext.upper()} Image" + (f" ({img.width}x{img.height})" if img.width and img.height else ""),
                resolution=f"{img.width}x{img.height}" if img.width and img.height else None,
                width=img.width,
                height=img.height,
                filesize_bytes=img.filesize_bytes,
                has_video=False,
                has_audio=False,
                requires_merge=False,
                media_kind="image",
            )
            for img in enriched_images
        ]

        return InspectResponse(
            platform=collection.platform,
            content_type=collection.content_type,
            source_url=collection.source_url,
            media_id=collection.media_id,
            title=collection.title,
            uploader=collection.uploader,
            duration_seconds=None,
            thumbnail=thumbnail_info,
            resolutions=[],
            formats=formats,
            audio_options=[],
            available_conversions=conversions,
            is_image_only=True,
            is_carousel=len(enriched_images) > 1,
            media_items=[],
            image_count=len(enriched_images),
            images=enriched_images,
            profile=profile,
            caption=collection.caption,
            supports_zip=len(enriched_images) > 1,
            warnings=list(collection.warnings),
        )

    async def inspect(self, raw_url: str) -> InspectResponse:
        normalized_url, platform, adapter = await self.validate_and_detect(raw_url)
        resolved_url = await adapter.resolve_url(
            normalized_url,
            timeout=min(self.settings.inspect_timeout_seconds, 15),
        )
        resolved_type = adapter.detect_content_type(resolved_url)

        if platform != Platform.YOUTUBE and resolved_type in IMAGE_DIRECT_CONTENT_TYPES:
            collection = await adapter.extract_images(
                resolved_url,
                timeout=min(self.settings.inspect_timeout_seconds, 20),
            )
            if collection is not None:
                return await self._build_image_inspect_response(collection)

        try:
            extracted: ExtractedInfo = await adapter.extract_info(
                resolved_url,
                timeout=self.settings.inspect_timeout_seconds,
            )
        except AppError as exc:
            if (
                platform in {Platform.INSTAGRAM, Platform.FACEBOOK, Platform.TWITTER, Platform.REDDIT, Platform.PINTEREST}
                and resolved_type == ContentType.POST
                and exc.code not in {"access_restricted", "login_required", "rate_limited", "platform_rate_limited", "upstream_rate_limited"}
            ):
                collection = await adapter.extract_images(
                    resolved_url,
                    timeout=min(self.settings.inspect_timeout_seconds, 20),
                )
                if collection is not None:
                    return await self._build_image_inspect_response(collection)
            raise

        # Instagram image-only posts and photo carousels returned via ignore_no_formats_error
        if platform == Platform.INSTAGRAM and isinstance(adapter, InstagramExtractor):
            ig_collection = adapter.build_image_collection_from_info(
                extracted.source_url,
                extracted.raw_info,
                extracted.entries,
            )
            if ig_collection is not None:
                return await self._build_image_inspect_response(ig_collection)

        # Pinterest image-only pins returned via ignore_no_formats_error
        if platform == Platform.PINTEREST and isinstance(adapter, PinterestExtractor):
            pin_collection = adapter.build_image_collection_from_info(
                extracted.source_url,
                extracted.raw_info,
                extracted.entries,
            )
            if pin_collection is not None:
                return await self._build_image_inspect_response(pin_collection)

        catalog = parse_format_catalog(extracted.raw_info)
        thumb_url, thumb_w, thumb_h = pick_best_thumbnail(extracted.raw_info)
        thumbnail_info = await fetch_and_store_thumbnail(
            thumb_url,
            self.storage,
            title=extracted.title,
            max_bytes=self.settings.max_thumbnail_size_bytes,
            width=thumb_w,
            height=thumb_h,
        )

        # Build carousel items only when adapter returned multiple authorized entries
        media_items: list[CarouselItem] = []
        is_carousel = len(extracted.entries) > 1
        if is_carousel:
            for idx, entry in enumerate(extracted.entries[:20]):
                item_catalog = parse_format_catalog(entry)
                item_thumb_url, item_w, item_h = pick_best_thumbnail(entry)
                # For Instagram mixed-media carousels, synthesize a real image format
                # for image-only slides that have no video/audio streams.
                if (
                    platform == Platform.INSTAGRAM
                    and isinstance(adapter, InstagramExtractor)
                    and not item_catalog.formats
                ):
                    ig_asset = adapter.extract_entry_image_asset(
                        entry,
                        fallback_title=f"{extracted.title} {idx + 1}",
                        index=idx,
                    )
                    if ig_asset is not None:
                        item_thumb_url = item_thumb_url or ig_asset.url
                        item_w = item_w or ig_asset.width
                        item_h = item_h or ig_asset.height
                        item_catalog.formats = [
                            MediaFormat(
                                format_id=f"img_{idx}",
                                ext=ig_asset.ext,
                                label=f"{ig_asset.ext.upper()} Image"
                                + (f" ({item_w}x{item_h})" if item_w and item_h else ""),
                                resolution=f"{item_w}x{item_h}" if item_w and item_h else None,
                                width=item_w,
                                height=item_h,
                                has_video=False,
                                has_audio=False,
                                requires_merge=False,
                                media_kind="image",
                            )
                        ]
                        item_catalog.available_conversions = [ConversionType.ORIGINAL]
                        item_catalog.is_image_only = True
                item_thumb = await fetch_and_store_thumbnail(
                    item_thumb_url,
                    self.storage,
                    title=f"{extracted.title} {idx + 1}",
                    max_bytes=self.settings.max_thumbnail_size_bytes,
                    width=item_w,
                    height=item_h,
                )
                item_type = (
                    ContentType.IMAGE
                    if item_catalog.is_image_only
                    else (
                        ContentType.AUDIO
                        if not item_catalog.resolutions and item_catalog.audio_options
                        else ContentType.VIDEO
                    )
                )
                item_dur = entry.get("duration")
                try:
                    item_dur_val = float(item_dur) if item_dur is not None else None
                except (TypeError, ValueError):
                    item_dur_val = None
                media_items.append(
                    CarouselItem(
                        index=idx,
                        media_id=str(entry.get("id")) if entry.get("id") is not None else None,
                        title=str(entry.get("title") or f"{extracted.title} (Item {idx + 1})").strip()[:200],
                        content_type=item_type,
                        duration_seconds=item_dur_val,
                        thumbnail=item_thumb,
                        formats=item_catalog.formats,
                        resolutions=item_catalog.resolutions,
                        audio_options=item_catalog.audio_options,
                        available_conversions=item_catalog.available_conversions,
                        is_image_only=item_catalog.is_image_only,
                    )
                )

        # Only report watermark_free when a source format explicitly states no watermark
        watermark_free: Optional[bool] = None
        if extracted.platform == Platform.TIKTOK:
            raw_formats = extracted.raw_info.get("formats") or []
            if any(
                "no watermark" in str(f.get("format_note") or "").lower()
                or "nowatermark" in str(f.get("format_id") or "").lower()
                for f in raw_formats
                if isinstance(f, dict)
            ):
                watermark_free = True

        warnings: list[str] = []
        if not self.settings.resolved_ffmpeg:
            warnings.append("FFmpeg is not currently available; format conversion and adaptive stream merging may be unavailable.")
        if not catalog.formats and not media_items:
            warnings.append("No downloadable public formats were reported by the source.")

        return InspectResponse(
            platform=extracted.platform,
            content_type=extracted.content_type,
            source_url=extracted.source_url,
            media_id=extracted.media_id,
            title=extracted.title,
            uploader=extracted.uploader,
            duration_seconds=extracted.duration_seconds,
            thumbnail=thumbnail_info,
            resolutions=catalog.resolutions,
            formats=catalog.formats,
            audio_options=catalog.audio_options,
            available_conversions=catalog.available_conversions,
            is_image_only=catalog.is_image_only,
            is_carousel=is_carousel,
            media_items=media_items,
            watermark_free=watermark_free,
            warnings=warnings,
        )

    def resolve_format_selector(
        self,
        formats: list[MediaFormat],
        requested_format_id: Optional[str],
        conversion: ConversionType,
    ) -> tuple[str, Optional[MediaFormat]]:
        """
        Translate a user's selected format_id + conversion into a safe yt-dlp
        format selector using strictly inspected formats.
        """
        selected: Optional[MediaFormat] = None
        if requested_format_id:
            selected = next((f for f in formats if f.format_id == requested_format_id), None)
            if selected is None:
                raise InvalidURLError(
                    "The selected format is not available for this media. Please re-inspect the URL and choose a listed format."
                )

        if conversion == ConversionType.MP3:
            if selected and selected.has_audio:
                return selected.format_id, selected
            best_audio = next((f for f in formats if f.media_kind == "audio"), None)
            if best_audio:
                return best_audio.format_id, best_audio
            best_muxed = next((f for f in formats if f.has_audio), None)
            if best_muxed:
                return best_muxed.format_id, best_muxed
            raise InvalidURLError("No audio stream is available for MP3 conversion.")

        if selected:
            if selected.requires_merge:
                # Pair with best available audio track for valid MP4 output
                if self.settings.resolved_ffmpeg:
                    return f"{selected.format_id}+bestaudio/best", selected
                return selected.format_id, selected
            return selected.format_id, selected

        # Default fallback when no explicit format_id is provided
        if conversion == ConversionType.MP4:
            best_video = next((f for f in formats if f.media_kind == "video"), None)
            if best_video and best_video.requires_merge and self.settings.resolved_ffmpeg:
                return f"{best_video.format_id}+bestaudio/best", best_video
            if best_video:
                return best_video.format_id, best_video
            return "bestvideo+bestaudio/best", None

        return "best", None

    async def download_source(
        self,
        adapter: BasePlatformExtractor,
        normalized_url: str,
        format_selector: str,
        job_dir: Path,
        *,
        progress_cb: Optional[ProgressCallback] = None,
        item_index: Optional[int] = None,
    ) -> Path:
        return await adapter.download(
            normalized_url,
            format_selector,
            job_dir,
            "source.%(ext)s",
            timeout=self.settings.download_timeout_seconds,
            progress_cb=progress_cb,
            item_index=item_index,
        )
