from __future__ import annotations

import importlib


def test_app_package_imports_cleanly() -> None:
    modules = [
        "app",
        "app.main",
        "app.config",
        "app.core.errors",
        "app.core.extractor",
        "app.core.format_selector",
        "app.core.security",
        "app.extractors.base",
        "app.extractors.youtube",
        "app.extractors.facebook",
        "app.extractors.instagram",
        "app.extractors.tiktok",
        "app.api.routes.inspect",
        "app.api.routes.download",
        "app.api.routes.thumbnail",
        "app.api.routes.health",
    ]
    for module_name in modules:
        mod = importlib.import_module(module_name)
        assert mod is not None


def test_fastapi_app_registers_expected_routes() -> None:
    from app.main import app

    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/health",
        "/api/media/inspect",
        "/api/media/download",
        "/api/media/status/{job_id}",
        "/api/media/file/{token}",
        "/api/media/thumbnail/{token}",
    }
    assert expected.issubset(paths)
