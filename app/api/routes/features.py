from __future__ import annotations

import secrets
from typing import Optional

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.services.feature_service import FeatureStatus

router = APIRouter(tags=["Features"])


class FeatureUpdateRequest(BaseModel):
    status: FeatureStatus
    maintenance_message: Optional[str] = Field(default=None, max_length=400)


async def rate_limit_admin(request: Request) -> None:
    """Enforce brute-force rate limiting on all /api/admin/* endpoints before auth checks."""
    await request.app.state.rate_limiter.enforce(request, "admin")


def require_admin(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    _rl: None = Depends(rate_limit_admin),
) -> str:
    configured = (request.app.state.settings.admin_api_token or "").strip()
    if not configured:
        raise AppError(
            "Admin feature management is not configured on this server.",
            status_code=503,
            code="admin_not_configured",
        )
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError(
            "Administrator authentication required.",
            status_code=401,
            code="admin_unauthorized",
        )
    provided = authorization[7:].strip()
    if not secrets.compare_digest(provided, configured):
        raise AppError(
            "Invalid administrator credentials.",
            status_code=403,
            code="admin_forbidden",
        )
    return "admin"


@router.get("/api/features")
async def get_public_features(request: Request) -> dict:
    """Return public feature availability statuses without exposing admin metadata."""
    return {
        "features": request.app.state.feature_service.list_features(include_audit=False),
    }


@router.get("/api/admin/features")
async def get_admin_features(
    request: Request,
    _actor: str = Depends(require_admin),
) -> dict:
    """Return all registered features and recent audit log entries (admin only)."""
    svc = request.app.state.feature_service
    return {
        "features": svc.list_features(include_audit=True),
        "audit_logs": svc.list_audit_logs(limit=50),
    }


@router.patch("/api/admin/features/{feature_key}")
async def update_admin_feature(
    feature_key: str,
    payload: FeatureUpdateRequest,
    request: Request,
    actor: str = Depends(require_admin),
) -> dict:
    """Update a feature status (enabled/disabled/maintenance) with audit logging."""
    updated = request.app.state.feature_service.update_feature(
        feature_key,
        status=payload.status,
        maintenance_message=payload.maintenance_message,
        actor=actor,
    )
    return {"success": True, "feature": updated}
