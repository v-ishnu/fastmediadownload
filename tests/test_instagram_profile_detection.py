from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.core.errors import ExtractionError
from app.extractors.instagram import InstagramExtractor
from app.schemas.media import ContentType


def _make_ig() -> InstagramExtractor:
    return InstagramExtractor(
        max_file_size_bytes=50 * 1024 * 1024,
        max_duration_seconds=3600,
    )


@pytest.mark.asyncio
async def test_public_profile_via_web_profile_info_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_ig()
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", "<html><body></body></html>")),
    )
    monkeypatch.setattr(
        ext,
        "_fetch_web_profile_info",
        AsyncMock(
            return_value={
                "username": "northlane.one",
                "full_name": "Northlane One",
                "is_private": False,
                "profile_pic_url_hd": "https://scontent.cdninstagram.com/northlane_hd.jpg",
            }
        ),
    )
    col = await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert col is not None
    assert col.content_type == ContentType.PROFILE_PICTURE
    assert col.profile is not None
    assert col.profile.username == "northlane.one"
    assert col.profile.display_name == "Northlane One"
    assert col.images[0].url == "https://scontent.cdninstagram.com/northlane_hd.jpg"


@pytest.mark.asyncio
async def test_private_profile_via_web_profile_info_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_ig()
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/_nav.nidhi_/", "<html><body></body></html>")),
    )
    monkeypatch.setattr(
        ext,
        "_fetch_web_profile_info",
        AsyncMock(
            return_value={
                "username": "_nav.nidhi_",
                "full_name": "Nidhi",
                "is_private": True,
                "profile_pic_url_hd": "https://scontent.cdninstagram.com/private_pic.jpg",
            }
        ),
    )
    with pytest.raises(ExtractionError) as exc_info:
        await ext.extract_images("https://www.instagram.com/_nav.nidhi_/")
    assert exc_info.value.status_code == 403
    assert exc_info.value.code == "private_profile"


@pytest.mark.asyncio
async def test_public_profile_missing_avatar_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_ig()
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", "<html><body></body></html>")),
    )
    monkeypatch.setattr(
        ext,
        "_fetch_web_profile_info",
        AsyncMock(
            return_value={
                "username": "northlane.one",
                "full_name": "Northlane One",
                "is_private": False,
                "profile_pic_url_hd": None,
                "profile_pic_url": None,
            }
        ),
    )
    with pytest.raises(ExtractionError) as exc_info:
        await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "profile_picture_unavailable"


@pytest.mark.asyncio
async def test_nonexistent_rate_limited_and_timeout_profiles_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_ig()
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", "<html><body></body></html>")),
    )

    monkeypatch.setattr(
        ext,
        "_fetch_web_profile_info",
        AsyncMock(return_value=None),
    )
    with pytest.raises(ExtractionError) as exc_unavail:
        await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert exc_unavail.value.status_code == 502
    assert exc_unavail.value.code == "profile_picture_unavailable"

    monkeypatch.setattr(
        ext,
        "_fetch_web_profile_info",
        AsyncMock(side_effect=ExtractionError("Rate limited", status_code=429, code="rate_limited")),
    )
    with pytest.raises(ExtractionError) as exc_429:
        await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert exc_429.value.status_code == 429
    assert exc_429.value.code == "rate_limited"

    monkeypatch.setattr(
        ext,
        "_fetch_web_profile_info",
        AsyncMock(side_effect=ExtractionError("Timeout", status_code=504, code="extraction_timeout")),
    )
    with pytest.raises(ExtractionError) as exc_504:
        await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert exc_504.value.status_code == 504
    assert exc_504.value.code == "extraction_timeout"


@pytest.mark.asyncio
async def test_profile_redirect_uses_canonical_url_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_ig()
    monkeypatch.setattr(ext, "_fetch_web_profile_info", AsyncMock(return_value=None))
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(
            return_value=(
                "https://www.instagram.com/northlane.official/",
                '<html><head><meta property="og:title" content="Northlane • Instagram" /><meta property="og:image" content="https://scontent.cdninstagram.com/nl.jpg" /></head></html>',
            )
        ),
    )
    col = await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert col is not None
    assert col.source_url == "https://www.instagram.com/northlane.official/"
    assert col.profile is not None
    assert col.profile.profile_url == "https://www.instagram.com/northlane.official/"
    assert col.profile.profile_status == "public"
    assert col.profile.extraction_available is True


@pytest.mark.asyncio
async def test_web_profile_info_404_is_inconclusive_not_profile_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_ig()
    fake_resp = type("Resp", (), {"status_code": 404, "json": lambda self: {}})()

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, _url):
            return fake_resp

    monkeypatch.setattr(
        "app.extractors.instagram.validate_public_url",
        AsyncMock(return_value=("https://www.instagram.com/api/v1/users/web_profile_info/?username=northlane.one", "www.instagram.com", ["157.240.1.1"])),
    )
    monkeypatch.setattr("app.extractors.instagram.httpx.AsyncClient", FakeClient)

    # _fetch_web_profile_info MUST return None on HTTP 404 (not raise profile_not_found)
    result = await ext._fetch_web_profile_info("northlane.one", 10.0)
    assert result is None

    # With public HTML fallback exposing og:image -> succeeds as public profile
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(
            return_value=(
                "https://www.instagram.com/northlane.one/",
                '<html><head><meta property="og:title" content="Northlane One • Instagram" /><meta property="og:image" content="https://scontent.cdninstagram.com/nl.jpg" /></head></html>',
            )
        ),
    )
    col = await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert col is not None
    assert col.profile is not None
    assert col.profile.profile_status == "public"
    assert col.profile.extraction_available is True

    # With inconclusive SPA shell fallback -> returns 502 extraction_failed (NOT 404)
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", "<html><body></body></html>")),
    )
    with pytest.raises(ExtractionError) as exc_502:
        await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert exc_502.value.status_code == 502
    assert exc_502.value.code == "profile_picture_unavailable"

    # With independent public HTML confirming missing page -> returns 404 profile_not_found
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", "<html>Sorry, this page isn't available.</html>")),
    )
    with pytest.raises(ExtractionError) as exc_404:
        await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert exc_404.value.status_code == 404
    assert exc_404.value.code == "profile_not_found"


@pytest.mark.asyncio
async def test_profile_pic_html_parser_variants_and_logo_filtering(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_ig()
    monkeypatch.setattr(ext, "_fetch_web_profile_info", AsyncMock(return_value=None))

    # 1. hd_profile_pic_versions picks largest dimensions
    versions_html = (
        '<script>{"hd_profile_pic_versions":['
        '{"width":150,"height":150,"url":"https:\\/\\/scontent.cdninstagram.com\\/small.jpg"},'
        '{"width":640,"height":640,"url":"https:\\/\\/scontent.cdninstagram.com\\/large.jpg?a=1\\u0026b=2"}'
        ']}</script>'
    )
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", versions_html)),
    )
    col = await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert col is not None
    assert col.images[0].url == "https://scontent.cdninstagram.com/large.jpg?a=1&b=2"
    assert col.images[0].resolution_tier == "high"
    assert col.images[0].width == 640
    assert col.images[0].height == 640
    assert col.images[0].filename == "northlane.one_profile.jpg"

    # 2. HTML-escaped &quot;profile_pic_url_hd&quot; preferred over standard profile_pic_url
    escaped_html = (
        '&quot;profile_pic_url&quot;:&quot;https://scontent.cdninstagram.com/std.jpg&quot;,'
        '&quot;profile_pic_url_hd&quot;:&quot;https:\\/\\/scontent.cdninstagram.com\\/hd.jpg?x=1\\u0026y\\u003d2&quot;'
    )
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", escaped_html)),
    )
    col_hd = await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert col_hd is not None
    assert col_hd.images[0].url == "https://scontent.cdninstagram.com/hd.jpg?x=1&y=2"
    assert col_hd.images[0].resolution_tier == "high"

    # 3. Generic static/logo asset in og:image MUST be rejected (not mistaken for profile pic)
    logo_html = '<html><head><meta property="og:image" content="https://static.cdninstagram.com/rsrc.php/v3/ig_logo.png" /></head></html>'
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", logo_html)),
    )
    with pytest.raises(ExtractionError) as exc_logo:
        await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert exc_logo.value.status_code == 502
    assert exc_logo.value.code == "profile_picture_unavailable"

    # 4. JSON-LD Person image
    jsonld_html = '<script type="application/ld+json">{"@type":"Person","image":"https://scontent.cdninstagram.com/person.jpg"}</script>'
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/northlane.one/", jsonld_html)),
    )
    col_ld = await ext.extract_images("https://www.instagram.com/northlane.one/")
    assert col_ld is not None
    assert col_ld.images[0].url == "https://scontent.cdninstagram.com/person.jpg"
    assert col_ld.images[0].extraction_method == "public_html_jsonld"

