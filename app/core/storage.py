from __future__ import annotations

import asyncio
import logging
import secrets
import shutil
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import AsyncIterator, Dict, Optional

from app.core.errors import MediaNotFoundError, SecurityBlockError
from app.utils.helpers import guess_mime_type, is_safe_token

logger = logging.getLogger(__name__)

STREAM_CHUNK_SIZE = 128 * 1024  # 128 KiB chunks


@dataclass
class StoredArtifact:
    token: str
    file_path: Path
    filename: str
    mime_type: str
    size_bytes: int
    expires_at: datetime
    job_dir: Optional[Path] = None
    downloads: int = 0
    active_streams: int = 0


class TempStorage:
    """
    Manages secure temporary files, cryptographically random download/thumbnail
    tokens, path-traversal guarantees, and TTL-based automatic deletion.
    """

    def __init__(self, base_dir: Path, file_ttl_seconds: int, thumbnail_ttl_seconds: int) -> None:
        self.base_dir = base_dir.resolve()
        self.jobs_dir = (self.base_dir / "jobs").resolve()
        self.thumbnails_dir = (self.base_dir / "thumbnails").resolve()
        self.file_ttl_seconds = file_ttl_seconds
        self.thumbnail_ttl_seconds = thumbnail_ttl_seconds

        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self.thumbnails_dir.mkdir(parents=True, exist_ok=True)

        self._files: Dict[str, StoredArtifact] = {}
        self._thumbnails: Dict[str, StoredArtifact] = {}
        self._lock = asyncio.Lock()

    def _assert_inside(self, candidate: Path, root: Path) -> Path:
        resolved = candidate.resolve()
        try:
            resolved.relative_to(root.resolve())
        except ValueError as exc:
            raise SecurityBlockError("Path traversal attempt blocked.") from exc
        return resolved

    def create_job_dir(self, job_id: str) -> Path:
        safe_id = "".join(ch for ch in job_id if ch.isalnum() or ch in "-_")
        if not safe_id:
            raise ValueError("Invalid job identifier.")
        job_dir = self._assert_inside(self.jobs_dir / safe_id, self.jobs_dir)
        job_dir.mkdir(parents=True, exist_ok=True)
        return job_dir

    def safe_job_path(self, job_dir: Path, filename: str) -> Path:
        safe_root = self._assert_inside(job_dir, self.jobs_dir)
        return self._assert_inside(safe_root / filename, safe_root)

    async def register_file(
        self,
        file_path: Path,
        filename: str,
        *,
        job_dir: Optional[Path] = None,
        mime_type: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> StoredArtifact:
        resolved = self._assert_inside(file_path, self.base_dir)
        if not resolved.is_file():
            raise MediaNotFoundError("Processed file is missing on storage.")

        token = secrets.token_urlsafe(32)
        size_bytes = resolved.stat().st_size
        resolved_mime = mime_type or guess_mime_type(resolved)
        expires_at = datetime.now(timezone.utc) + timedelta(
            seconds=ttl_seconds if ttl_seconds is not None else self.file_ttl_seconds
        )
        artifact = StoredArtifact(
            token=token,
            file_path=resolved,
            filename=filename,
            mime_type=resolved_mime,
            size_bytes=size_bytes,
            expires_at=expires_at,
            job_dir=self._assert_inside(job_dir, self.jobs_dir) if job_dir else None,
        )
        async with self._lock:
            self._files[token] = artifact
        return artifact

    async def register_thumbnail(
        self,
        data: bytes,
        ext: str,
        mime_type: str,
        filename: str = "thumbnail",
    ) -> StoredArtifact:
        clean_ext = ext.lstrip(".").lower() or "jpg"
        token = secrets.token_urlsafe(32)
        path = self._assert_inside(self.thumbnails_dir / f"{token}.{clean_ext}", self.thumbnails_dir)
        await asyncio.to_thread(path.write_bytes, data)

        expires_at = datetime.now(timezone.utc) + timedelta(seconds=self.thumbnail_ttl_seconds)
        artifact = StoredArtifact(
            token=token,
            file_path=path,
            filename=f"{filename}.{clean_ext}",
            mime_type=mime_type,
            size_bytes=len(data),
            expires_at=expires_at,
        )
        async with self._lock:
            self._thumbnails[token] = artifact
        return artifact

    async def get_file(self, token: str) -> StoredArtifact:
        if not is_safe_token(token):
            raise MediaNotFoundError("Invalid download token.")
        async with self._lock:
            artifact = self._files.get(token)
            if not artifact:
                raise MediaNotFoundError("Download link not found or expired.")
            if artifact.expires_at <= datetime.now(timezone.utc):
                self._files.pop(token, None)
                self._delete_artifact_sync(artifact)
                raise MediaNotFoundError("Download link has expired.")
            if not artifact.file_path.is_file():
                self._files.pop(token, None)
                raise MediaNotFoundError("Download file is no longer available.")
            artifact.downloads += 1
            return artifact

    async def get_thumbnail(self, token: str) -> StoredArtifact:
        if not is_safe_token(token):
            raise MediaNotFoundError("Invalid thumbnail token.")
        async with self._lock:
            artifact = self._thumbnails.get(token)
            if not artifact:
                raise MediaNotFoundError("Thumbnail not found or expired.")
            if artifact.expires_at <= datetime.now(timezone.utc):
                self._thumbnails.pop(token, None)
                self._delete_artifact_sync(artifact)
                raise MediaNotFoundError("Thumbnail has expired.")
            if not artifact.file_path.is_file():
                self._thumbnails.pop(token, None)
                raise MediaNotFoundError("Thumbnail file is no longer available.")
            return artifact

    async def stream_file(
        self,
        path: Path,
        chunk_size: int = STREAM_CHUNK_SIZE,
        *,
        artifact: Optional[StoredArtifact] = None,
    ) -> AsyncIterator[bytes]:
        resolved = self._assert_inside(path, self.base_dir)
        loop = asyncio.get_running_loop()
        if artifact is not None:
            async with self._lock:
                artifact.active_streams += 1
        try:
            with open(resolved, "rb") as fh:
                while True:
                    chunk = await loop.run_in_executor(None, fh.read, chunk_size)
                    if not chunk:
                        break
                    yield chunk
        finally:
            if artifact is not None:
                async with self._lock:
                    artifact.active_streams = max(0, artifact.active_streams - 1)

    def remove_job_dir(self, job_dir: Path) -> None:
        try:
            safe = self._assert_inside(job_dir, self.jobs_dir)
            if safe.exists():
                shutil.rmtree(safe, ignore_errors=True)
        except SecurityBlockError:
            logger.warning("Refused to remove directory outside jobs_dir: %s", job_dir)

    def _delete_artifact_sync(self, artifact: StoredArtifact) -> None:
        try:
            if artifact.job_dir and artifact.job_dir.exists():
                shutil.rmtree(artifact.job_dir, ignore_errors=True)
            elif artifact.file_path.exists():
                artifact.file_path.unlink(missing_ok=True)
        except OSError as exc:
            logger.warning("Failed to remove temp artifact %s: %s", artifact.file_path, exc)

    async def cleanup_expired(self, orphan_max_age_seconds: int = 1800) -> int:
        now = datetime.now(timezone.utc)
        removed = 0
        to_delete: list[StoredArtifact] = []
        active_job_dirs = set()
        active_thumbs = set()

        async with self._lock:
            for token, art in list(self._files.items()):
                if art.active_streams > 0:
                    if art.job_dir:
                        active_job_dirs.add(art.job_dir.resolve())
                    continue
                if art.expires_at <= now or not art.file_path.exists():
                    to_delete.append(art)
                    self._files.pop(token, None)
                elif art.job_dir:
                    active_job_dirs.add(art.job_dir.resolve())

            for token, art in list(self._thumbnails.items()):
                if art.active_streams > 0:
                    active_thumbs.add(art.file_path.resolve())
                    continue
                if art.expires_at <= now or not art.file_path.exists():
                    to_delete.append(art)
                    self._thumbnails.pop(token, None)
                else:
                    active_thumbs.add(art.file_path.resolve())

        for art in to_delete:
            await asyncio.to_thread(self._delete_artifact_sync, art)
            removed += 1

        # Remove stale orphaned files/directories not tracked in memory
        cutoff = time.time() - orphan_max_age_seconds
        if self.jobs_dir.exists():
            for entry in list(self.jobs_dir.iterdir()):
                if entry.resolve() in active_job_dirs:
                    continue
                try:
                    if entry.stat().st_mtime < cutoff:
                        if entry.is_dir():
                            await asyncio.to_thread(shutil.rmtree, entry, True)
                        else:
                            entry.unlink(missing_ok=True)
                        removed += 1
                except OSError:
                    continue

        if self.thumbnails_dir.exists():
            for entry in list(self.thumbnails_dir.iterdir()):
                if entry.resolve() in active_thumbs:
                    continue
                try:
                    if entry.stat().st_mtime < cutoff:
                        entry.unlink(missing_ok=True)
                        removed += 1
                except OSError:
                    continue

        return removed

    def disk_free_mb(self) -> float:
        usage = shutil.disk_usage(self.base_dir)
        return round(usage.free / (1024 * 1024), 1)
