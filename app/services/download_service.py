from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Set

from app.config import Settings
from app.core.errors import AppError, FileTooLargeError, InvalidURLError, MediaNotFoundError, ServerBusyError
from app.core.extractor import IMAGE_DIRECT_CONTENT_TYPES, UnifiedExtractorEngine
from app.core.format_selector import parse_format_catalog
from app.core.image_processor import build_image_zip, download_single_image
from app.core.media_processor import MediaProcessor
from app.core.storage import TempStorage
from app.schemas.download import DownloadCreatedResponse, JobStatus, JobStatusResponse
from app.schemas.media import ConversionType, Platform
from app.utils.helpers import is_safe_format_id

logger = logging.getLogger(__name__)


@dataclass
class JobRecord:
    job_id: str
    url: str
    platform: Platform
    format_id: Optional[str]
    conversion: ConversionType
    item_index: Optional[int] = None
    image_role: Optional[str] = None
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    message: str = "Queued for processing"
    title: Optional[str] = None
    filename: Optional[str] = None
    mime_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    download_token: Optional[str] = None
    expires_at: Optional[datetime] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_response(self) -> JobStatusResponse:
        return JobStatusResponse(
            job_id=self.job_id,
            status=self.status,
            platform=self.platform,
            conversion=self.conversion,
            progress=round(self.progress, 1),
            message=self.message,
            title=self.title,
            filename=self.filename,
            mime_type=self.mime_type,
            file_size_bytes=self.file_size_bytes,
            download_token=self.download_token,
            download_url=f"/api/media/file/{self.download_token}" if self.download_token else None,
            expires_at=self.expires_at,
            error=self.error,
            error_code=self.error_code,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )


class DownloadService:
    """
    Coordinates background media extraction, FFmpeg conversion, concurrency caps,
    job status tracking, and automatic cleanup of failed/expired jobs.
    """

    def __init__(
        self,
        settings: Settings,
        storage: TempStorage,
        engine: UnifiedExtractorEngine,
        processor: MediaProcessor,
    ) -> None:
        self.settings = settings
        self.storage = storage
        self.engine = engine
        self.processor = processor
        self._semaphore = asyncio.Semaphore(settings.max_concurrent_jobs)
        self._jobs: Dict[str, JobRecord] = {}
        self._tasks: Set[asyncio.Task[None]] = set()
        self._lock = asyncio.Lock()

    def _active_and_queued_counts(self) -> tuple[int, int]:
        active = 0
        queued = 0
        for job in self._jobs.values():
            if job.status in {JobStatus.VALIDATING, JobStatus.DOWNLOADING, JobStatus.PROCESSING}:
                active += 1
            elif job.status == JobStatus.QUEUED:
                queued += 1
        return active, queued

    @property
    def active_jobs(self) -> int:
        return self._active_and_queued_counts()[0]

    @property
    def queued_jobs(self) -> int:
        return self._active_and_queued_counts()[1]

    async def enqueue(
        self,
        raw_url: str,
        *,
        format_id: Optional[str] = None,
        conversion: ConversionType = ConversionType.ORIGINAL,
        item_index: Optional[int] = None,
        image_role: Optional[str] = None,
    ) -> DownloadCreatedResponse:
        if not is_safe_format_id(format_id):
            raise InvalidURLError("Invalid format identifier.")
        if image_role is not None and image_role not in {"avatar", "cover"}:
            raise InvalidURLError("Invalid image role selector.")

        # Validate URL, SSRF, domain allowlist, and platform synchronously before accepting job
        normalized_url, platform, _adapter = await self.engine.validate_and_detect(raw_url)

        async with self._lock:
            active, queued = self._active_and_queued_counts()
            if active + queued >= self.settings.max_concurrent_jobs + self.settings.max_queue_size:
                raise ServerBusyError()

            job_id = uuid.uuid4().hex
            record = JobRecord(
                job_id=job_id,
                url=normalized_url,
                platform=platform,
                format_id=format_id,
                conversion=conversion,
                item_index=item_index,
                image_role=image_role,
            )
            self._jobs[job_id] = record

        task = asyncio.create_task(self._run_job(record))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

        return DownloadCreatedResponse(
            job_id=job_id,
            status=record.status,
            platform=platform,
            conversion=conversion,
            status_url=f"/api/media/status/{job_id}",
            message="Download job queued.",
        )

    async def get_status(self, job_id: str) -> JobStatusResponse:
        async with self._lock:
            record = self._jobs.get(job_id)
            if not record:
                raise MediaNotFoundError("Job not found or expired.")
            if (
                record.status == JobStatus.READY
                and record.expires_at
                and record.expires_at <= datetime.now(timezone.utc)
            ):
                record.status = JobStatus.EXPIRED
                record.download_token = None
                record.message = "Download link has expired."
                record.updated_at = datetime.now(timezone.utc)
            return record.to_response()

    async def _update(
        self,
        record: JobRecord,
        *,
        status: Optional[JobStatus] = None,
        progress: Optional[float] = None,
        message: Optional[str] = None,
        title: Optional[str] = None,
    ) -> None:
        async with self._lock:
            if status is not None:
                record.status = status
            if progress is not None:
                record.progress = max(0.0, min(100.0, progress))
            if message is not None:
                record.message = message
            if title is not None:
                record.title = title
            record.updated_at = datetime.now(timezone.utc)

    async def _run_job(self, record: JobRecord) -> None:
        job_dir = None
        loop = asyncio.get_running_loop()

        def on_progress(pct: float, msg: str) -> None:
            # Map raw download progress onto 15%..80% of total job progress
            mapped = 15.0 + (pct * 0.65)
            asyncio.run_coroutine_threadsafe(
                self._update(record, status=JobStatus.DOWNLOADING, progress=mapped, message=msg),
                loop,
            )

        try:
            async with self._semaphore:
                await self._update(
                    record,
                    status=JobStatus.VALIDATING,
                    progress=5.0,
                    message="Validating media metadata and selected format...",
                )
                adapter = self.engine.get_adapter(record.platform)
                resolved_url = await adapter.resolve_url(
                    record.url,
                    timeout=min(self.settings.inspect_timeout_seconds, 15),
                )
                resolved_type = adapter.detect_content_type(resolved_url)
                wants_image_pipeline = record.platform != Platform.YOUTUBE and (
                    resolved_type in IMAGE_DIRECT_CONTENT_TYPES
                    or record.conversion == ConversionType.ZIP
                    or record.image_role in {"avatar", "cover"}
                )

                if wants_image_pipeline:
                    collection = await adapter.extract_images(
                        resolved_url,
                        timeout=min(self.settings.inspect_timeout_seconds, 20),
                    )
                    if collection is None or not collection.images:
                        raise InvalidURLError("No publicly accessible images were found at this URL.")

                    await self._update(
                        record,
                        status=JobStatus.DOWNLOADING,
                        progress=25.0,
                        message=(
                            "Downloading images and creating ZIP archive..."
                            if record.conversion == ConversionType.ZIP
                            else "Streaming image from source..."
                        ),
                        title=collection.title,
                    )
                    job_dir = self.storage.create_job_dir(record.job_id)

                    if record.conversion == ConversionType.ZIP:
                        processed_img = await build_image_zip(
                            collection.images,
                            job_dir,
                            title=collection.title,
                            max_image_count=self.settings.max_image_count,
                            max_image_bytes=self.settings.max_image_size_bytes,
                            max_zip_bytes=self.settings.max_zip_size_bytes,
                            timeout=float(self.settings.image_download_timeout_seconds),
                        )
                    else:
                        target_asset = None
                        if record.image_role == "avatar" and collection.profile and collection.profile.avatar:
                            target_asset = collection.profile.avatar
                        elif record.image_role == "cover" and collection.profile and collection.profile.cover_photo:
                            target_asset = collection.profile.cover_photo
                        elif record.item_index is not None:
                            if record.item_index >= len(collection.images):
                                raise InvalidURLError("Selected image index is out of range.")
                            target_asset = collection.images[record.item_index]
                        else:
                            target_asset = collection.images[0]

                        processed_img = await download_single_image(
                            target_asset,
                            job_dir,
                            title=collection.title,
                            max_image_bytes=self.settings.max_image_size_bytes,
                            timeout=float(self.settings.image_download_timeout_seconds),
                        )

                    artifact = await self.storage.register_file(
                        processed_img.output_path,
                        processed_img.filename,
                        job_dir=job_dir,
                        mime_type=processed_img.mime_type,
                    )
                    async with self._lock:
                        record.status = JobStatus.READY
                        record.progress = 100.0
                        record.message = "Ready to download."
                        record.title = collection.title
                        record.filename = artifact.filename
                        record.mime_type = artifact.mime_type
                        record.file_size_bytes = artifact.size_bytes
                        record.download_token = artifact.token
                        record.expires_at = artifact.expires_at
                        record.updated_at = datetime.now(timezone.utc)
                    return

                extracted = await adapter.extract_info(
                    resolved_url,
                    timeout=self.settings.inspect_timeout_seconds,
                )

                # Handle Instagram image-only posts, photo carousels, and image slides
                # inside mixed-media carousels via HTTP streaming (no FFmpeg / video formats).
                if (
                    record.platform in {Platform.INSTAGRAM, Platform.PINTEREST}
                    and hasattr(adapter, "build_image_collection_from_info")
                ):
                    ig_collection = adapter.build_image_collection_from_info(
                        extracted.source_url,
                        extracted.raw_info,
                        extracted.entries,
                    )
                    if (
                        ig_collection is None
                        and record.item_index is not None
                        and extracted.entries
                        and hasattr(adapter, "extract_entry_image_asset")
                    ):
                        if record.item_index < len(extracted.entries):
                            slide = extracted.entries[record.item_index]
                            slide_asset = adapter.extract_entry_image_asset(
                                slide,
                                fallback_title=extracted.title,
                                index=record.item_index,
                            )
                            if slide_asset is not None:
                                job_dir = self.storage.create_job_dir(record.job_id)
                                processed_img = await download_single_image(
                                    slide_asset,
                                    job_dir,
                                    title=extracted.title,
                                    max_image_bytes=self.settings.max_image_size_bytes,
                                    timeout=float(self.settings.image_download_timeout_seconds),
                                )
                                artifact = await self.storage.register_file(
                                    processed_img.output_path,
                                    processed_img.filename,
                                    job_dir=job_dir,
                                    mime_type=processed_img.mime_type,
                                )
                                async with self._lock:
                                    record.status = JobStatus.READY
                                    record.progress = 100.0
                                    record.message = "Ready to download."
                                    record.title = extracted.title
                                    record.filename = artifact.filename
                                    record.mime_type = artifact.mime_type
                                    record.file_size_bytes = artifact.size_bytes
                                    record.download_token = artifact.token
                                    record.expires_at = artifact.expires_at
                                    record.updated_at = datetime.now(timezone.utc)
                                return
                    if ig_collection is not None and ig_collection.images:
                        job_dir = self.storage.create_job_dir(record.job_id)
                        if record.conversion == ConversionType.ZIP:
                            processed_img = await build_image_zip(
                                ig_collection.images,
                                job_dir,
                                title=ig_collection.title,
                                max_image_count=self.settings.max_image_count,
                                max_image_bytes=self.settings.max_image_size_bytes,
                                max_zip_bytes=self.settings.max_zip_size_bytes,
                                timeout=float(self.settings.image_download_timeout_seconds),
                            )
                        else:
                            idx = record.item_index if record.item_index is not None else 0
                            if idx >= len(ig_collection.images):
                                raise InvalidURLError("Selected image index is out of range.")
                            processed_img = await download_single_image(
                                ig_collection.images[idx],
                                job_dir,
                                title=ig_collection.title,
                                max_image_bytes=self.settings.max_image_size_bytes,
                                timeout=float(self.settings.image_download_timeout_seconds),
                            )
                        artifact = await self.storage.register_file(
                            processed_img.output_path,
                            processed_img.filename,
                            job_dir=job_dir,
                            mime_type=processed_img.mime_type,
                        )
                        async with self._lock:
                            record.status = JobStatus.READY
                            record.progress = 100.0
                            record.message = "Ready to download."
                            record.title = ig_collection.title
                            record.filename = artifact.filename
                            record.mime_type = artifact.mime_type
                            record.file_size_bytes = artifact.size_bytes
                            record.download_token = artifact.token
                            record.expires_at = artifact.expires_at
                            record.updated_at = datetime.now(timezone.utc)
                        return

                target_info = extracted.raw_info
                target_title = extracted.title
                if record.item_index is not None and extracted.entries:
                    if record.item_index >= len(extracted.entries):
                        raise InvalidURLError("Selected carousel item index is out of range.")
                    target_info = extracted.entries[record.item_index]
                    target_title = str(
                        target_info.get("title") or f"{extracted.title} (Item {record.item_index + 1})"
                    ).strip()[:200]
                catalog = parse_format_catalog(target_info)
                format_selector, selected = self.engine.resolve_format_selector(
                    catalog.formats,
                    record.format_id,
                    record.conversion,
                )

                if (
                    selected is not None
                    and selected.filesize_bytes is not None
                    and not selected.filesize_approx
                    and selected.filesize_bytes > self.settings.max_file_size_bytes
                ):
                    actual_mb = selected.filesize_bytes / (1024 * 1024)
                    limit_mb = self.settings.max_file_size_bytes / (1024 * 1024)
                    raise FileTooLargeError(
                        f"Selected format ({actual_mb:.1f} MB) exceeds the maximum permitted file size ({limit_mb:.0f} MB)."
                    )

                await self._update(
                    record,
                    status=JobStatus.DOWNLOADING,
                    progress=15.0,
                    message="Starting download from source...",
                    title=target_title,
                )

                job_dir = self.storage.create_job_dir(record.job_id)
                source_path = await self.engine.download_source(
                    adapter,
                    extracted.source_url,
                    format_selector,
                    job_dir,
                    progress_cb=on_progress,
                    item_index=record.item_index,
                )

                await self._update(
                    record,
                    status=JobStatus.PROCESSING,
                    progress=85.0,
                    message=(
                        "Converting audio to MP3..."
                        if record.conversion == ConversionType.MP3
                        else (
                            "Finalizing MP4 output..."
                            if record.conversion == ConversionType.MP4
                            else "Preparing original file..."
                        )
                    ),
                )

                processed = await self.processor.process(
                    source_path,
                    job_dir,
                    title=target_title,
                    conversion=record.conversion,
                    source_abr_kbps=selected.abr_kbps if selected else None,
                )

                artifact = await self.storage.register_file(
                    processed.output_path,
                    processed.filename,
                    job_dir=job_dir,
                    mime_type=processed.mime_type,
                )

                async with self._lock:
                    record.status = JobStatus.READY
                    record.progress = 100.0
                    record.message = "Ready to download."
                    record.title = target_title
                    record.filename = artifact.filename
                    record.mime_type = artifact.mime_type
                    record.file_size_bytes = artifact.size_bytes
                    record.download_token = artifact.token
                    record.expires_at = artifact.expires_at
                    record.updated_at = datetime.now(timezone.utc)
        except AppError as exc:
            logger.info("Job %s failed: [%s] %s", record.job_id, exc.code, exc.message)
            if job_dir:
                self.storage.remove_job_dir(job_dir)
            async with self._lock:
                record.status = JobStatus.FAILED
                record.error = exc.message
                record.error_code = exc.code
                record.message = exc.message
                record.updated_at = datetime.now(timezone.utc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected error processing job %s: %s", record.job_id, exc)
            if job_dir:
                self.storage.remove_job_dir(job_dir)
            async with self._lock:
                record.status = JobStatus.FAILED
                record.error = "An unexpected error occurred while processing the media."
                record.error_code = "internal_error"
                record.message = record.error
                record.updated_at = datetime.now(timezone.utc)

    async def prune_expired_jobs(self) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=self.settings.job_ttl_seconds)
        removed = 0
        async with self._lock:
            for job_id, record in list(self._jobs.items()):
                if (
                    record.status in {JobStatus.READY, JobStatus.FAILED, JobStatus.EXPIRED}
                    and record.updated_at <= cutoff
                ):
                    self._jobs.pop(job_id, None)
                    removed += 1
        return removed

    async def shutdown(self) -> None:
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
