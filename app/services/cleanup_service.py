from __future__ import annotations

import asyncio
import logging
from typing import Optional

from app.core.security import RateLimitService
from app.core.storage import TempStorage
from app.services.download_service import DownloadService

logger = logging.getLogger(__name__)


class CleanupService:
    """Periodic background maintenance deleting expired temp files, jobs, and rate-limit buckets."""

    def __init__(
        self,
        storage: TempStorage,
        download_service: DownloadService,
        rate_limiter: RateLimitService,
        interval_seconds: int = 60,
    ) -> None:
        self.storage = storage
        self.download_service = download_service
        self.rate_limiter = rate_limiter
        self.interval_seconds = interval_seconds
        self._task: Optional[asyncio.Task[None]] = None
        self._stop_event = asyncio.Event()

    async def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._stop_event.clear()
        self._task = asyncio.create_task(self._loop(), name="cleanup_service")
        logger.info("Cleanup service started (interval=%ss).", self.interval_seconds)

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("Cleanup service stopped.")

    async def run_once(self) -> None:
        files_removed = await self.storage.cleanup_expired()
        jobs_removed = await self.download_service.prune_expired_jobs()
        buckets_removed = await self.rate_limiter.limiter.prune()
        if files_removed or jobs_removed:
            logger.info(
                "Cleanup pass removed %d temp artifacts, %d expired jobs, %d rate-limit entries.",
                files_removed,
                jobs_removed,
                buckets_removed,
            )

    async def _loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                await self.run_once()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Cleanup pass encountered an error: %s", exc)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=self.interval_seconds)
            except asyncio.TimeoutError:
                continue
