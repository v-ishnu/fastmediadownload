from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.config import Settings
from app.core.errors import ExtractionError
from app.core.extractor import UnifiedExtractorEngine
from app.core.storage import TempStorage
from app.extractors.facebook import FacebookExtractor, get_curl_cffi_diagnostics
from app.schemas.media import ContentType, Platform


def _make_fb() -> FacebookExtractor:
    return FacebookExtractor(
        max_file_size_bytes=50 * 1024 * 1024,
        max_duration_seconds=3600,
    )


def test_curl_cffi_diagnostics_reports_boolean() -> None:
    diag = get_curl_cffi_diagnostics()
    assert isinstance(diag["curl_cffi_installed"], bool)
    assert "curl_cffi_version" in diag


def test_facebook_rate_limit_error_code() -> None:
    ext = _make_fb()
    err = ext._translate_error(RuntimeError("ERROR: HTTP Error 429: Too Many Requests"))
    assert err.status_code == 429
    assert err.code == "rate_limited"


@pytest.mark.asyncio
async def test_facebook_post_fallback_extracts_og_image_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_fb()
    html_doc = """
    <html><head>
      <meta property="og:title" content="Vishnu Prakash" />
      <meta property="og:description" content="Public post caption" />
      <meta property="og:image" content="https://scontent.xx.fbcdn.net/v/t39/real_post_image.jpg" />
    </head></html>
    """
    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(
            return_value=(
                "https://www.facebook.com/vshnuprkash/posts/pfbid02VBgGGdCEAqGu64CxqVj17LNjMCQGbx6mei2Nw3yhoaGnSXMRzVHtp3Y1mYBaakm6l/",
                html_doc,
            )
        ),
    )
    col = await ext.extract_images(
        "https://www.facebook.com/vshnuprkash/posts/pfbid02VBgGGdCEAqGu64CxqVj17LNjMCQGbx6mei2Nw3yhoaGnSXMRzVHtp3Y1mYBaakm6l/"
    )
    assert col is not None
    assert col.content_type == ContentType.IMAGE
    assert col.title == "Vishnu Prakash"
    assert len(col.images) == 1
    assert "fbcdn.net" in col.images[0].url
    assert col.warnings


@pytest.mark.asyncio
async def test_facebook_lookaside_crawler_interstitial_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_fb()
    html_doc = """
    <html><head>
      <meta property="og:title" content="Vishnu Prakash" />
      <meta property="og:image" content="https://lookaside.fbsbx.com/lookaside/crawler/media/?media_id=12345" />
    </head></html>
    """
    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(return_value=("https://www.facebook.com/user/posts/123/", html_doc)),
    )
    with pytest.raises(ExtractionError) as exc_info:
        await ext.extract_images("https://www.facebook.com/user/posts/123/")
    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "extraction_failed"


@pytest.mark.asyncio
async def test_facebook_profile_without_image_returns_502_not_403(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_fb()
    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(return_value=("https://www.facebook.com/vshnuprkash/", "<html><body>Profile</body></html>")),
    )
    with pytest.raises(ExtractionError) as exc_info:
        await ext.extract_images("https://www.facebook.com/vshnuprkash/")
    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "profile_picture_unavailable"


@pytest.mark.asyncio
async def test_facebook_post_login_and_restricted_classification(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_fb()
    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(return_value=("https://www.facebook.com/vikrampop.x/posts/1/", '<html><form id="login_form"></form></html>')),
    )
    with pytest.raises(ExtractionError) as exc_login:
        await ext.extract_images("https://www.facebook.com/vikrampop.x/posts/1/")
    assert exc_login.value.status_code == 403
    assert exc_login.value.code == "login_required"

    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(return_value=("https://www.facebook.com/vikrampop.x/posts/2/", "<html>This content isn't available right now</html>")),
    )
    with pytest.raises(ExtractionError) as exc_rest:
        await ext.extract_images("https://www.facebook.com/vikrampop.x/posts/2/")
    assert exc_rest.value.status_code == 403
    assert exc_rest.value.code == "restricted_content"


@pytest.mark.asyncio
async def test_facebook_post_empty_html_returns_502_not_404(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_fb()
    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(return_value=("https://www.facebook.com/user/posts/123/", "<html><body></body></html>")),
    )
    with pytest.raises(ExtractionError) as exc_info:
        await ext.extract_images("https://www.facebook.com/user/posts/123/")
    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "extraction_failed"


@pytest.mark.asyncio
async def test_engine_facebook_share_p_falls_back_after_tahoe_404(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = Settings(temp_dir=tmp_path)
    storage = TempStorage(tmp_path, file_ttl_seconds=60, thumbnail_ttl_seconds=60)
    engine = UnifiedExtractorEngine(cfg, storage)
    fb = engine.get_adapter(Platform.FACEBOOK)

    monkeypatch.setattr(
        "app.core.extractor.validate_public_url",
        AsyncMock(return_value=("https://www.facebook.com/share/p/1DBcZYkb6h/", "www.facebook.com", ["157.240.1.1"])),
    )
    monkeypatch.setattr(
        fb,
        "resolve_url",
        AsyncMock(return_value="https://www.facebook.com/vshnuprkash/posts/pfbid02VBgGGdCEAqGu64CxqVj17LNjMCQGbx6mei2Nw3yhoaGnSXMRzVHtp3Y1mYBaakm6l/"),
    )
    monkeypatch.setattr(
        fb,
        "extract_info",
        AsyncMock(side_effect=ExtractionError("HTTP Error 404: Not Found", status_code=404, code="media_unavailable")),
    )
    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(
            return_value=(
                "https://www.facebook.com/vshnuprkash/posts/pfbid02VBgGGdCEAqGu64CxqVj17LNjMCQGbx6mei2Nw3yhoaGnSXMRzVHtp3Y1mYBaakm6l/",
                '<html><head><meta property="og:title" content="Vishnu Prakash" /><meta property="og:image" content="https://scontent.xx.fbcdn.net/post.jpg" /></head></html>',
            )
        ),
    )
    monkeypatch.setattr(
        "app.core.extractor.fetch_and_cache_image_preview",
        AsyncMock(return_value=("tok1234567890123456", "/api/media/thumbnail/tok1234567890123456", "jpg", "image/jpeg", 800, 600, 40960)),
    )

    res = await engine.inspect("https://www.facebook.com/share/p/1DBcZYkb6h/")
    assert res.platform == Platform.FACEBOOK
    assert res.is_image_only is True
    assert res.image_count == 1
    assert res.title == "Vishnu Prakash"
