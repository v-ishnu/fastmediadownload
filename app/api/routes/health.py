from __future__ import annotations

import importlib.util
import sys
import time

from fastapi import APIRouter, Request

from app.schemas.download import HealthResponse

router = APIRouter(prefix="/api", tags=["Health"])


def _get_yt_dlp_version() -> str | None:
    try:
        import yt_dlp

        return getattr(yt_dlp.version, "__version__", None)
    except Exception:  # noqa: BLE001
        return None


def _is_ejs_available() -> bool:
    return importlib.util.find_spec("yt_dlp_ejs") is not None


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request) -> HealthResponse:
    settings = request.app.state.settings
    ffmpeg = request.app.state.ffmpeg
    download_service = request.app.state.download_service
    storage = request.app.state.storage
    uptime = max(0.0, time.monotonic() - request.app.state.started_at)

    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.environment,
        uptime_seconds=round(uptime, 2),
        ffmpeg_available=ffmpeg.has_ffmpeg,
        ffprobe_available=ffmpeg.has_ffprobe,
        deno_available=bool(settings.resolved_deno),
        ejs_available=_is_ejs_available(),
        python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        yt_dlp_version=_get_yt_dlp_version(),
        active_jobs=download_service.active_jobs,
        queued_jobs=download_service.queued_jobs,
        max_concurrent_jobs=settings.max_concurrent_jobs,
        disk_free_mb=storage.disk_free_mb(),
    )
