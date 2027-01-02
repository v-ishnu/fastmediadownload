from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.routes import download, features, health, inspect, pages, thumbnail, youtube_cookies
from app.config import Settings, get_settings
from app.db import create_mariadb_engine, create_session_factory
from app.core.errors import AppError, RateLimitExceededError
from app.core.extractor import UnifiedExtractorEngine
from app.core.ffmpeg import FFmpegWrapper
from app.core.media_processor import MediaProcessor
from app.core.security import RateLimitService
from app.core.storage import TempStorage
from app.services.cleanup_service import CleanupService
from app.services.download_service import DownloadService
from app.services.feature_service import FeatureService, FeatureUnavailableError
from app.services.page_service import PageService
from app.services.youtube_cookies import YouTubeCookieManager


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        return response


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    _configure_logging(cfg.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await app.state.cleanup_service.start()
        try:
            yield
        finally:
            await app.state.cleanup_service.stop()
            await app.state.download_service.shutdown()
            await app.state.storage.cleanup_expired(orphan_max_age_seconds=0)
            if getattr(app.state, "db_engine", None) is not None:
                app.state.db_engine.dispose()

    app = FastAPI(
        title=cfg.app_name,
        version="1.0.0",
        description=(
            "Unified public multi-platform media extraction API supporting publicly accessible "
            "YouTube, Facebook, and Instagram content. No authentication required."
        ),
        lifespan=lifespan,
    )

    storage = TempStorage(
        cfg.temp_dir,
        file_ttl_seconds=cfg.file_ttl_seconds,
        thumbnail_ttl_seconds=cfg.thumbnail_ttl_seconds,
    )
    ffmpeg = FFmpegWrapper(
        cfg.resolved_ffmpeg,
        cfg.resolved_ffprobe,
        timeout_seconds=cfg.ffmpeg_timeout_seconds,
    )
    youtube_cookie_manager = YouTubeCookieManager(
        cfg.youtube_cookies_dir,
        max_bytes=cfg.youtube_cookies_max_bytes,
    )
    extractor_engine = UnifiedExtractorEngine(
        cfg,
        storage,
        youtube_cookie_manager=youtube_cookie_manager,
    )
    media_processor = MediaProcessor(ffmpeg)
    download_service = DownloadService(cfg, storage, extractor_engine, media_processor)
    db_engine = None
    if cfg.db_backend == "mariadb":
        db_engine = create_mariadb_engine(cfg)
        session_factory = create_session_factory(db_engine)
        feature_service = FeatureService(session_factory=session_factory)
        page_service = PageService(session_factory=session_factory)
    else:
        feature_service = FeatureService(cfg.features_db_path)
        page_service = PageService(cfg.features_db_path)
    rate_limiter = RateLimitService(cfg)
    cleanup_service = CleanupService(
        storage=storage,
        download_service=download_service,
        rate_limiter=rate_limiter,
        interval_seconds=cfg.cleanup_interval_seconds,
    )

    app.state.settings = cfg
    app.state.started_at = time.monotonic()
    app.state.storage = storage
    app.state.ffmpeg = ffmpeg
    app.state.youtube_cookie_manager = youtube_cookie_manager
    app.state.extractor_engine = extractor_engine
    app.state.media_processor = media_processor
    app.state.download_service = download_service
    app.state.db_engine = db_engine
    app.state.feature_service = feature_service
    app.state.page_service = page_service
    app.state.rate_limiter = rate_limiter
    app.state.cleanup_service = cleanup_service

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
        expose_headers=["Content-Disposition", "Content-Length", "Retry-After"],
    )

    @app.exception_handler(RateLimitExceededError)
    async def rate_limit_handler(_request: Request, exc: RateLimitExceededError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.message, "code": exc.code},
            headers={"Retry-After": str(exc.retry_after)},
        )

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        log = logging.getLogger("app.errors")
        if exc.status_code >= 500:
            log.warning(
                "Application error %s [%s] on %s %s: %s (details=%s)",
                exc.status_code,
                exc.code,
                request.method,
                request.url.path,
                exc.message,
                exc.details,
            )
        if isinstance(exc, FeatureUnavailableError):
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "success": False,
                    "error": exc.message,
                    "message": exc.message,
                    "code": exc.code,
                    "feature": exc.feature_key,
                },
            )
        payload = {"error": exc.message, "code": exc.code}
        if exc.details and cfg.environment not in {"production"}:
            payload["details"] = exc.details
        return JSONResponse(status_code=exc.status_code, content=payload)

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        field_errors = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", ()) if part != "body")
            field_errors.append(
                {
                    "field": loc or "body",
                    "message": str(err.get("msg", "Invalid value.")),
                }
            )
        first_msg = field_errors[0]["message"] if field_errors else "Invalid request payload."
        return JSONResponse(
            status_code=422,
            content={
                "error": first_msg,
                "code": "validation_error",
                "field_errors": field_errors,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger(__name__).exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"error": "An unexpected internal error occurred.", "code": "internal_error"},
        )

    app.include_router(health.router)
    app.include_router(features.router)
    app.include_router(youtube_cookies.router)
    app.include_router(pages.router)
    app.include_router(inspect.router)
    app.include_router(download.router)
    app.include_router(thumbnail.router)

    return app


app = create_app()
