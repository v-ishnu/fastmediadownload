from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.media import ConversionType, Platform


class JobStatus(str, Enum):
    QUEUED = "queued"
    VALIDATING = "validating"
    DOWNLOADING = "downloading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    EXPIRED = "expired"


class DownloadRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2048, description="Public source media URL.")
    format_id: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Format identifier returned by /api/media/inspect.",
    )
    conversion: ConversionType = Field(
        default=ConversionType.ORIGINAL,
        description="Desired output conversion: original, mp4, mp3, or zip.",
    )
    item_index: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
        description="Optional 0-based entry index for carousel/album/multi-image posts.",
    )
    image_role: Optional[str] = Field(
        default=None,
        max_length=32,
        description="Optional profile media selector: 'avatar' or 'cover'.",
    )


class DownloadCreatedResponse(BaseModel):
    job_id: str
    status: JobStatus
    platform: Platform
    conversion: ConversionType
    status_url: str
    message: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: JobStatus
    platform: Optional[Platform] = None
    conversion: ConversionType = ConversionType.ORIGINAL
    progress: float = Field(default=0.0, ge=0.0, le=100.0)
    message: str = ""
    title: Optional[str] = None
    filename: Optional[str] = None
    mime_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    download_token: Optional[str] = None
    download_url: Optional[str] = None
    expires_at: Optional[datetime] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    uptime_seconds: float
    ffmpeg_available: bool
    ffprobe_available: bool
    deno_available: bool = False
    ejs_available: bool = False
    python_version: Optional[str] = None
    yt_dlp_version: Optional[str] = None
    active_jobs: int
    queued_jobs: int
    max_concurrent_jobs: int
    disk_free_mb: float
