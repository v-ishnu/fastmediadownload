from __future__ import annotations

import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.errors import AccessRestrictedError, ExtractionError, SecurityBlockError
from app.extractors.facebook import FacebookExtractor
from app.schemas.media import ContentType, Platform


def _make_extractor() -> FacebookExtractor:
    return FacebookExtractor(
        max_file_size_bytes=50 * 1024 * 1024,
        max_duration_seconds=3600,
    )


def test_facebook_allowed_extractors_and_no_stale_ua() -> None:
    ext = _make_extractor()
    opts = ext._base_ydl_opts()
    assert "http_headers" not in opts  # rely on yt-dlp defaults
    assert ext.allow_multiple_entries is True
    patterns = [re.compile(p) for p in opts["allowed_extractors"]]
    assert any(p.search("facebook") for p in patterns)
    assert any(p.search("facebook:reel") for p in patterns)
    assert any(p.search("FacebookRedirectURL") for p in patterns)
    assert any(p.search("FacebookPluginsVideo") for p in patterns)
    assert not any(p.search("facebook:ads") for p in patterns)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.facebook.com/watch/?v=1234567890", ContentType.VIDEO),
        ("https://www.facebook.com/video.php?v=1234567890", ContentType.VIDEO),
        ("https://www.facebook.com/somepage/videos/1234567890/", ContentType.VIDEO),
        ("https://www.facebook.com/reel/9876543210", ContentType.REEL),
        ("https://www.facebook.com/share/r/abc123/", ContentType.REEL),
        ("https://www.facebook.com/share/v/abc123/", ContentType.VIDEO),
        ("https://www.facebook.com/share/p/abc123/", ContentType.POST),
        ("https://fb.watch/abc123XYZ/", ContentType.VIDEO),
        ("https://www.facebook.com/photo/?fbid=1234567890", ContentType.IMAGE),
    ],
)
def test_facebook_content_type_detection(url: str, expected: ContentType) -> None:
    assert _make_extractor().detect_content_type(url) == expected


@pytest.mark.asyncio
async def test_facebook_share_url_resolves_safely(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_extractor()
    mock_resolve = AsyncMock(return_value="https://www.facebook.com/reel/9876543210/")
    monkeypatch.setattr("app.extractors.facebook.resolve_safe_share_redirect", mock_resolve)

    resolved = await ext.resolve_url("https://fb.watch/abc123XYZ/")
    assert resolved == "https://www.facebook.com/reel/9876543210/"
    mock_resolve.assert_awaited_once()


@pytest.mark.asyncio
async def test_facebook_share_redirect_blocks_external_domain(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_extractor()
    monkeypatch.setattr(
        "app.extractors.facebook.resolve_safe_share_redirect",
        AsyncMock(side_effect=SecurityBlockError("Share URL redirected to a domain outside the permitted platform allowlist.")),
    )
    with pytest.raises(SecurityBlockError):
        await ext.resolve_url("https://fb.watch/evil/")


@pytest.mark.asyncio
async def test_facebook_extract_video_and_multi_entry_image_post(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_extractor()
    fake_playlist = {
        "_type": "playlist",
        "entries": [
            {
                "id": "img1",
                "title": "Public Photo 1",
                "ext": "jpg",
                "url": "https://scontent.xx.fbcdn.net/img1.jpg",
            },
            {
                "id": "img2",
                "title": "Public Photo 2",
                "ext": "png",
                "url": "https://scontent.xx.fbcdn.net/img2.png",
            },
        ],
    }
    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.return_value = fake_playlist
    monkeypatch.setattr(ext, "_import_yt_dlp", lambda: SimpleNamespace(YoutubeDL=lambda _opts: fake_ydl))

    info = await ext.extract_info("https://www.facebook.com/somepage/posts/123456/", timeout=15)
    assert info.platform == Platform.FACEBOOK
    assert info.content_type == ContentType.CAROUSEL
    assert len(info.entries) == 2


def test_facebook_unsupported_url_and_login_errors() -> None:
    ext = _make_extractor()
    unsupported = ext._translate_error(RuntimeError("ERROR: Unsupported URL: https://www.facebook.com/photo/?fbid=1"))
    assert isinstance(unsupported, ExtractionError)
    assert unsupported.status_code == 400
    assert unsupported.code == "facebook_unsupported_url"

    restricted = ext._translate_error(RuntimeError("ERROR: Login required to view this Facebook video"))
    assert isinstance(restricted, AccessRestrictedError)
    assert restricted.status_code == 403
