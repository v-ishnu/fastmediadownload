from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel

from app.api.routes.features import require_admin
from app.core.errors import AppError

router = APIRouter(prefix="/api/admin/youtube/cookies", tags=["YouTube Cookies"])


class CookieToggleRequest(BaseModel):
    enabled: bool


@router.get("/status")
async def get_youtube_cookie_status(
    request: Request,
    _actor: str = Depends(require_admin),
) -> dict:
    """Return non-sensitive YouTube cookie configuration status (never returns cookie contents)."""
    return request.app.state.youtube_cookie_manager.get_status()


@router.post("/upload")
async def upload_youtube_cookies(
    request: Request,
    actor: str = Depends(require_admin),
    x_cookie_filename: str | None = Header(default=None),
) -> dict:
    """
    Upload or atomically replace the active YouTube Netscape cookies.txt file.
    Accepts raw text/plain bytes with strict server-side size and format validation.
    """
    if x_cookie_filename:
        fname = x_cookie_filename.strip().lower()
        if fname and not fname.endswith(".txt"):
            raise AppError(
                "Only .txt Netscape cookie files are accepted.",
                status_code=400,
                code="cookie_file_unsupported_extension",
            )

    manager = request.app.state.youtube_cookie_manager
    max_bytes = manager.max_bytes

    buf = bytearray()
    async for chunk in request.stream():
        if not chunk:
            continue
        buf.extend(chunk)
        if len(buf) > max_bytes:
            raise AppError(
                f"Cookie file exceeds the maximum allowed size ({max_bytes} bytes).",
                status_code=413,
                code="cookie_file_too_large",
            )

    status = manager.upload_or_replace(bytes(buf), actor=actor)
    return {"success": True, **status}


@router.patch("")
async def toggle_youtube_cookies(
    payload: CookieToggleRequest,
    request: Request,
    actor: str = Depends(require_admin),
) -> dict:
    """Enable or disable YouTube cookie authentication at runtime without restart."""
    status = request.app.state.youtube_cookie_manager.set_enabled(payload.enabled, actor=actor)
    return {"success": True, **status}


@router.delete("")
async def delete_youtube_cookies(
    request: Request,
    actor: str = Depends(require_admin),
) -> dict:
    """Securely remove the active YouTube cookie file and disable cookie authentication."""
    status = request.app.state.youtube_cookie_manager.remove(actor=actor)
    return {"success": True, **status}
