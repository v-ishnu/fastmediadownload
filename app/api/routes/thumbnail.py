from __future__ import annotations

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse

from app.utils.helpers import build_content_disposition

router = APIRouter(prefix="/api/media", tags=["Thumbnail"])


@router.get("/thumbnail/{token}")
async def get_thumbnail(
    token: str,
    request: Request,
    download: bool = Query(default=False, description="Set true to force attachment download."),
) -> StreamingResponse:
    """Stream a safely cached thumbnail image by opaque token."""
    await request.app.state.rate_limiter.enforce(request, "poll")
    storage = request.app.state.storage
    artifact = await storage.get_thumbnail(token)

    disposition = (
        build_content_disposition(artifact.filename)
        if download
        else build_content_disposition(artifact.filename).replace("attachment;", "inline;", 1)
    )
    headers = {
        "Content-Disposition": disposition,
        "Content-Length": str(artifact.size_bytes),
        "Cache-Control": "private, max-age=600",
        "X-Content-Type-Options": "nosniff",
    }
    return StreamingResponse(
        storage.stream_file(artifact.file_path, artifact=artifact),
        media_type=artifact.mime_type,
        headers=headers,
    )
