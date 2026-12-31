from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest

from app.core.errors import ExtractionError, SecurityBlockError
from app.core.security import resolve_safe_share_redirect
from app.core.url_detector import detect_url
from app.extractors.pinterest import PinterestExtractor
from app.extractors.reddit import RedditExtractor
from app.extractors.twitter import TwitterExtractor
from app.schemas.media import ContentType, Platform
from app.services.feature_service import FeatureService, FeatureStatus, resolve_feature_key
from app.utils.validators import PLATFORM_ALLOWED_HOSTS, validate_url_syntax


@pytest.mark.parametrize(
    ("url", "expected_platform", "expected_type"),
    [
        ("https://x.com/user/status/1234567890123456789", Platform.TWITTER, ContentType.POST),
        ("https://twitter.com/user/status/1234567890123456789", Platform.TWITTER, ContentType.POST),
        ("https://mobile.twitter.com/user/status/1234567890123456789", Platform.TWITTER, ContentType.POST),
        ("https://www.reddit.com/r/pics/comments/abc123/sample_post/", Platform.REDDIT, ContentType.POST),
        ("https://old.reddit.com/r/videos/comments/xyz789/sample_video/", Platform.REDDIT, ContentType.POST),
        ("https://redd.it/abc123", Platform.REDDIT, ContentType.POST),
        ("https://www.reddit.com/gallery/gal123", Platform.REDDIT, ContentType.ALBUM),
        ("https://i.redd.it/sampleimage.jpg", Platform.REDDIT, ContentType.IMAGE),
        ("https://v.redd.it/samplevideo", Platform.REDDIT, ContentType.VIDEO),
        ("https://www.pinterest.com/pin/123456789012345/", Platform.PINTEREST, ContentType.POST),
        ("https://in.pinterest.com/pin/123456789012345/", Platform.PINTEREST, ContentType.POST),
        ("https://pin.it/AbCdEf123", Platform.PINTEREST, ContentType.POST),
    ],
)
def test_new_platform_url_detection(url: str, expected_platform: Platform, expected_type: ContentType) -> None:
    normalized, _host = validate_url_syntax(url)
    detected = detect_url(normalized)
    assert detected.platform == expected_platform
    assert detected.content_type == expected_type


def test_new_platform_allowed_extractors_match_ytdlp() -> None:
    tw = TwitterExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    rd = RedditExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    pn = PinterestExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)

    assert any(re.search(p, "twitter") for p in tw._allowed_extractors())
    assert any(re.search(p, "Reddit") for p in rd._allowed_extractors())
    assert any(re.search(p, "Pinterest") for p in pn._allowed_extractors())
    assert tw.normalize_url("https://x.com/u/status/1") == "https://x.com/u/status/1"
    assert tw.normalize_url("https://mobile.x.com/u/status/1") == "https://x.com/u/status/1"
    assert tw.normalize_url("https://mobile.twitter.com/u/status/1") == "https://twitter.com/u/status/1"
    assert tw._base_ydl_opts()["ignore_no_formats_error"] is True
    assert pn._base_ydl_opts()["ignore_no_formats_error"] is True


@pytest.mark.asyncio
async def test_twitter_image_extraction_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = TwitterExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    html_doc = """
    <html><head>
      <meta property="og:title" content="Sample X Post" />
      <meta property="og:image" content="https://pbs.twimg.com/media/ABC123.jpg?name=large" />
    </head>
    <body><img src="https://pbs.twimg.com/media/DEF456.png" /></body></html>
    """
    monkeypatch.setattr(
        "app.extractors.twitter.fetch_public_html",
        AsyncMock(return_value=("https://twitter.com/user/status/999888777", html_doc)),
    )
    col = await ext.extract_images("https://x.com/user/status/999888777")
    assert col is not None
    assert col.content_type == ContentType.CAROUSEL
    assert len(col.images) == 2


def test_reddit_gallery_and_single_image_json_parsing() -> None:
    ext = RedditExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    gallery_payload = [
        {
            "data": {
                "children": [
                    {
                        "data": {
                            "id": "gal1",
                            "title": "Sample Gallery",
                            "author": "alice",
                            "gallery_data": {"items": [{"media_id": "m1"}, {"media_id": "m2"}]},
                            "media_metadata": {
                                "m1": {"status": "valid", "s": {"u": "https://preview.redd.it/m1.jpg?a=1&amp;b=2"}},
                                "m2": {"status": "valid", "s": {"u": "https://preview.redd.it/m2.png"}},
                            },
                        }
                    }
                ]
            }
        }
    ]
    col = ext._parse_reddit_post_json("https://www.reddit.com/gallery/gal1", gallery_payload)
    assert col is not None
    assert col.content_type == ContentType.ALBUM
    assert len(col.images) == 2
    assert "&amp;" not in col.images[0].url

    single_payload = [
        {
            "data": {
                "children": [
                    {
                        "data": {
                            "id": "img1",
                            "title": "Single Image",
                            "author": "bob",
                            "url_overridden_by_dest": "https://i.redd.it/single.jpg",
                        }
                    }
                ]
            }
        }
    ]
    col_single = ext._parse_reddit_post_json("https://www.reddit.com/r/pics/comments/img1/", single_payload)
    assert col_single is not None
    assert col_single.content_type == ContentType.IMAGE
    assert len(col_single.images) == 1


@pytest.mark.asyncio
async def test_pinterest_prefers_original_image_and_resolves_short_url(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = PinterestExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    monkeypatch.setattr(
        "app.extractors.pinterest.resolve_safe_share_redirect",
        AsyncMock(return_value="https://www.pinterest.com/pin/123456789012345/"),
    )
    resolved = await ext.resolve_url("https://pin.it/AbCdEf123")
    assert resolved == "https://www.pinterest.com/pin/123456789012345/"

    html_doc = """
    <html><head>
      <meta property="og:title" content="Nice Pin" />
      <meta property="og:image" content="https://i.pinimg.com/736x/aa/bb/cc.jpg" />
    </head>
    <body>
      <img src="https://i.pinimg.com/originals/aa/bb/cc.jpg" />
    </body></html>
    """
    monkeypatch.setattr(
        "app.extractors.pinterest.fetch_public_html",
        AsyncMock(return_value=("https://www.pinterest.com/pin/123456789012345/", html_doc)),
    )
    col = await ext.extract_images("https://www.pinterest.com/pin/123456789012345/")
    assert col is not None
    assert col.images[0].url == "https://i.pinimg.com/originals/aa/bb/cc.jpg"


def test_new_platform_feature_keys_registered(tmp_path: Path) -> None:
    svc = FeatureService(tmp_path / "features.db")
    keys = {f["key"] for f in svc.list_features()}
    for expected in (
        "twitter_video",
        "twitter_image",
        "twitter_gif",
        "reddit_video",
        "reddit_image",
        "reddit_gallery",
        "reddit_gif",
        "pinterest_video",
        "pinterest_image",
    ):
        assert expected in keys

    assert resolve_feature_key(Platform.TWITTER, ContentType.IMAGE) == "twitter_image"
    assert resolve_feature_key(Platform.REDDIT, ContentType.ALBUM) == "reddit_gallery"
    assert resolve_feature_key(Platform.PINTEREST, ContentType.VIDEO) == "pinterest_video"
    svc.update_feature("pinterest_image", status=FeatureStatus.DISABLED)
    with pytest.raises(ExtractionError if False else Exception):
        svc.assert_feature_enabled("pinterest_image")


@pytest.mark.asyncio
async def test_reddit_share_s_url_resolves_safely(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = RedditExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    canonical = "https://www.reddit.com/r/20sIndiaReal/comments/1yvft2l/dark_secrets_confession/"
    mock_resolve = AsyncMock(return_value=f"{canonical}?share_id=abc123&utm_source=share")
    monkeypatch.setattr("app.extractors.reddit.resolve_safe_share_redirect", mock_resolve)

    resolved = await ext.resolve_url("https://www.reddit.com/r/20sIndiaReal/s/x3gejo59ri")
    assert resolved == canonical
    mock_resolve.assert_awaited_once()


class _FakeAsyncClient:
    """Minimal httpx.AsyncClient substitute for deterministic redirect chain tests."""

    def __init__(self, responses: dict[str, tuple[int, str | None]], *args, **kwargs) -> None:
        self._responses = responses

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, *exc) -> None:
        return None

    async def head(self, url: str) -> httpx.Response:
        status, location = self._responses[url]
        headers = {"location": location} if location is not None else {}
        return httpx.Response(status_code=status, headers=headers, request=httpx.Request("HEAD", url))

    async def get(self, url: str) -> httpx.Response:
        return await self.head(url)


@pytest.mark.asyncio
async def test_pinterest_pin_it_redirect_via_api_pinterest(monkeypatch: pytest.MonkeyPatch) -> None:
    chain = {
        "https://pin.it/AbCdEf123": (308, "https://api.pinterest.com/url_shortener/AbCdEf123/redirect/"),
        "https://api.pinterest.com/url_shortener/AbCdEf123/redirect/": (
            302,
            "https://www.pinterest.com/pin/123456789012345/?invite_code=xyz",
        ),
        "https://www.pinterest.com/pin/123456789012345/?invite_code=xyz": (200, None),
    }
    monkeypatch.setattr(
        "app.core.security.httpx.AsyncClient",
        lambda *a, **kw: _FakeAsyncClient(chain, *a, **kw),
    )
    monkeypatch.setattr(
        "app.core.security.resolve_and_validate_host",
        lambda _host, _port=443: ["199.232.100.84"],
    )

    ext = PinterestExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    resolved = await ext.resolve_url("https://pin.it/AbCdEf123")
    assert resolved == "https://www.pinterest.com/pin/123456789012345/"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "regional_url",
    [
        "https://www.pinterest.com/pin/123456789012345/",
        "https://in.pinterest.com/pin/123456789012345/",
        "https://uk.pinterest.com/pin/123456789012345/",
        "https://de.pinterest.com/pin/123456789012345/",
    ],
)
async def test_pinterest_pin_it_regional_redirects_allowed(
    monkeypatch: pytest.MonkeyPatch, regional_url: str
) -> None:
    chain = {
        "https://pin.it/RegTest1": (308, "https://api.pinterest.com/url_shortener/RegTest1/redirect/"),
        "https://api.pinterest.com/url_shortener/RegTest1/redirect/": (302, regional_url),
        regional_url: (200, None),
    }
    monkeypatch.setattr(
        "app.core.security.httpx.AsyncClient",
        lambda *a, **kw: _FakeAsyncClient(chain, *a, **kw),
    )
    monkeypatch.setattr(
        "app.core.security.resolve_and_validate_host",
        lambda _host, _port=443: ["199.232.100.84"],
    )

    ext = PinterestExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    assert await ext.resolve_url("https://pin.it/RegTest1") == regional_url


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "malicious_target",
    [
        "https://evil.example.com/phish",
        "http://localhost/admin",
        "http://10.0.0.1/internal",
        "http://192.168.1.1/router",
        "http://[fc00::1]/secret",
        "http://[::1]/loopback",
    ],
)
async def test_pinterest_redirect_blocks_external_and_private_targets(
    monkeypatch: pytest.MonkeyPatch, malicious_target: str
) -> None:
    chain = {
        "https://pin.it/BadLink": (302, malicious_target),
    }
    monkeypatch.setattr(
        "app.core.security.httpx.AsyncClient",
        lambda *a, **kw: _FakeAsyncClient(chain, *a, **kw),
    )
    monkeypatch.setattr(
        "app.core.security.resolve_and_validate_host",
        lambda _host, _port=443: ["199.232.100.84"],
    )

    with pytest.raises(SecurityBlockError):
        await resolve_safe_share_redirect(
            "https://pin.it/BadLink",
            allowed_hosts=PLATFORM_ALLOWED_HOSTS["pinterest"],
        )


def test_pinterest_standard_and_india_urls_pass_syntax_validation() -> None:
    for u in (
        "https://www.pinterest.com/pin/123456789012345/",
        "https://in.pinterest.com/pin/123456789012345/",
    ):
        norm, host = validate_url_syntax(u)
        assert norm == u
        assert host in PLATFORM_ALLOWED_HOSTS["pinterest"]


def test_pinterest_build_image_collection_prefers_verified_original() -> None:
    ext = PinterestExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    raw = {
        "id": "1101482021406974721",
        "title": "Cozy Home Hack",
        "uploader": "lilystore",
        "description": "Sample caption",
        "formats": [],
        "thumbnails": [
            {"url": "https://i.pinimg.com/236x/2e/9a/b0/abc.jpg", "width": 236, "height": 419},
            {"url": "https://i.pinimg.com/736x/2e/9a/b0/abc.jpg", "width": 688, "height": 1223},
            {"url": "https://i.pinimg.com/originals/2e/9a/b0/abc.jpg", "width": 688, "height": 1223},
        ],
    }
    col = ext.build_image_collection_from_info("https://www.pinterest.com/pin/1101482021406974721/", raw)
    assert col is not None
    assert col.content_type == ContentType.IMAGE
    assert col.uploader == "lilystore"
    assert len(col.images) == 1
    assert col.images[0].url == "https://i.pinimg.com/originals/2e/9a/b0/abc.jpg"
    assert col.images[0].width == 688
    assert col.images[0].height == 1223
    assert col.images[0].resolution_tier == "high"
    assert col.images[0].extraction_method == "yt_dlp_thumbnails"


def test_pinterest_build_image_collection_does_not_fabricate_original() -> None:
    ext = PinterestExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    raw = {
        "id": "999",
        "title": "Resized Only Pin",
        "formats": [],
        "thumbnails": [
            {"url": "https://i.pinimg.com/236x/aa/bb/cc.jpg", "width": 236, "height": 419},
            {"url": "https://i.pinimg.com/736x/aa/bb/cc.jpg", "width": 736, "height": 1308},
            {"url": "https://evil.example.com/originals/aa/bb/cc.jpg", "width": 2000, "height": 2000},
        ],
    }
    col = ext.build_image_collection_from_info("https://www.pinterest.com/pin/999/", raw)
    assert col is not None
    assert col.images[0].url == "https://i.pinimg.com/736x/aa/bb/cc.jpg"
    assert "/originals/" not in col.images[0].url
    assert col.images[0].resolution_tier == "standard"


def test_pinterest_build_image_collection_returns_none_for_video_pin() -> None:
    ext = PinterestExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    raw = {
        "id": "777",
        "title": "Video Pin",
        "formats": [{"format_id": "v1", "ext": "mp4", "vcodec": "avc1"}],
        "thumbnails": [
            {"url": "https://i.pinimg.com/originals/aa/bb/cc.jpg", "width": 688, "height": 1223},
        ],
    }
    assert ext.build_image_collection_from_info("https://www.pinterest.com/pin/777/", raw) is None


@pytest.mark.asyncio
async def test_pinterest_html_fallback_ignores_unrelated_ui_original(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = PinterestExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    html_doc = """
    <html><head>
      <meta property="og:title" content="Actual Pin" />
      <meta property="og:image" content="https://i.pinimg.com/736x/2e/9a/b0/pinhash.jpg" />
    </head>
    <body>
      <img src="https://i.pinimg.com/originals/d5/3b/01/unrelated_ui_asset.png" />
      <img src="https://i.pinimg.com/originals/2e/9a/b0/pinhash.jpg" />
    </body></html>
    """
    monkeypatch.setattr(
        "app.extractors.pinterest.fetch_public_html",
        AsyncMock(return_value=("https://www.pinterest.com/pin/1101482021406974721/", html_doc)),
    )
    col = await ext.extract_images("https://www.pinterest.com/pin/1101482021406974721/")
    assert col is not None
    assert col.images[0].url == "https://i.pinimg.com/originals/2e/9a/b0/pinhash.jpg"
