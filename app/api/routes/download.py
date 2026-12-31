from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.core.errors import AppError
from app.core.url_detector import detect_url
from app.schemas.download import DownloadCreatedResponse, DownloadRequest, JobStatusResponse
from app.services.feature_service import resolve_feature_key
from app.utils.helpers import build_content_disposition
from app.utils.validators import validate_url_syntax

router = APIRouter(prefix="/api/media", tags=["Download"])


@router.post("/download", response_model=DownloadCreatedResponse, status_code=202)
async def start_download(payload: DownloadRequest, request: Request) -> DownloadCreatedResponse:
    """Enqueue a background download/conversion job for a validated public media URL."""
    try:
        normalized, _host = validate_url_syntax(payload.url)
        detected = detect_url(normalized)
        feature_key = resolve_feature_key(detected.platform, detected.content_type, payload.conversion)
        request.app.state.feature_service.assert_feature_enabled(feature_key)
    except AppError as exc:
        if exc.code in {"FEATURE_UNDER_DEVELOPMENT", "FEATURE_MAINTENANCE"}:
            raise
    await request.app.state.rate_limiter.enforce(request, "download")
    return await request.app.state.download_service.enqueue(
        payload.url,
        format_id=payload.format_id,
        conversion=payload.conversion,
        item_index=payload.item_index,
        image_role=payload.image_role,
    )


@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str, request: Request) -> JobStatusResponse:
    """Return current processing status and download token once ready."""
    await request.app.state.rate_limiter.enforce(request, "poll")
    return await request.app.state.download_service.get_status(job_id)


@router.get("/file/{token}")
async def download_file(token: str, request: Request) -> StreamingResponse:
    """Stream the processed media file using an opaque temporary download token."""
    await request.app.state.rate_limiter.enforce(request, "poll")
    storage = request.app.state.storage
    artifact = await storage.get_file(token)

    headers = {
        "Content-Disposition": build_content_disposition(artifact.filename),
        "Content-Length": str(artifact.size_bytes),
        "Cache-Control": "no-store, private",
        "X-Content-Type-Options": "nosniff",
    }
    return StreamingResponse(
        storage.stream_file(artifact.file_path, artifact=artifact),
        media_type=artifact.mime_type,
        headers=headers,
    )
