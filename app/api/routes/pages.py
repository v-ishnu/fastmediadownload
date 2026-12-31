from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.api.routes.features import require_admin

router = APIRouter(tags=["Pages"])


class PageUpdateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=500)
    content: str = Field(default="", max_length=200_000)
    seo_title: str = Field(default="", max_length=200)
    seo_description: str = Field(default="", max_length=500)
    canonical_url: Optional[str] = Field(default=None, max_length=500)
    mode: Literal["draft", "publish"] = "draft"


@router.get("/api/pages")
async def list_public_pages(request: Request) -> dict:
    """Return all published informational pages (drafts never exposed)."""
    return {"pages": request.app.state.page_service.list_public_pages()}


@router.get("/api/pages/{slug}")
async def get_public_page(slug: str, request: Request) -> dict:
    """Return published content for a single informational page."""
    return {"page": request.app.state.page_service.get_public_page(slug)}


@router.get("/api/admin/pages")
async def list_admin_pages(
    request: Request,
    _actor: str = Depends(require_admin),
) -> dict:
    """Return all CMS pages including draft fields and recent audit logs (admin only)."""
    svc = request.app.state.page_service
    return {
        "pages": svc.list_admin_pages(),
        "audit_logs": svc.list_audit_logs(limit=50),
    }


@router.get("/api/admin/pages/{slug}")
async def get_admin_page(
    slug: str,
    request: Request,
    _actor: str = Depends(require_admin),
) -> dict:
    """Return a single CMS page with draft content for admin editing/preview."""
    return {"page": request.app.state.page_service.get_admin_page(slug)}


@router.put("/api/admin/pages/{slug}")
async def update_admin_page(
    slug: str,
    payload: PageUpdateRequest,
    request: Request,
    actor: str = Depends(require_admin),
) -> dict:
    """Save a draft or publish sanitized rich-text updates for a page (admin only)."""
    updated = request.app.state.page_service.update_page(
        slug,
        title=payload.title,
        description=payload.description,
        content=payload.content,
        seo_title=payload.seo_title,
        seo_description=payload.seo_description,
        canonical_url=payload.canonical_url,
        mode=payload.mode,
        actor=actor,
    )
    return {"success": True, "page": updated}
