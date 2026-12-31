from __future__ import annotations

from fastapi import APIRouter, Request

from app.core.errors import AppError
from app.core.url_detector import detect_url
from app.schemas.media import InspectRequest, InspectResponse
from app.services.feature_service import resolve_feature_key
from app.utils.validators import validate_url_syntax

router = APIRouter(prefix="/api/media", tags=["Media"])


@router.post("/inspect", response_model=InspectResponse)
async def inspect_media(payload: InspectRequest, request: Request) -> InspectResponse:
    """Validate URL, enforce feature flags, detect platform/content type, and return real formats."""
    try:
        normalized, _host = validate_url_syntax(payload.url)
        detected = detect_url(normalized)
        feature_key = resolve_feature_key(detected.platform, detected.content_type)
        request.app.state.feature_service.assert_feature_enabled(feature_key)
    except AppError as exc:
        if exc.code in {"FEATURE_UNDER_DEVELOPMENT", "FEATURE_MAINTENANCE"}:
            raise
    await request.app.state.rate_limiter.enforce(request, "inspect")
    return await request.app.state.extractor_engine.inspect(payload.url)
