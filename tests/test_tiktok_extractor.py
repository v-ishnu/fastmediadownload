from __future__ import annotations

import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.errors import ExtractionError
from app.extractors.tiktok import TikTokExtractor
from app.schemas.media import ContentType, Platform


def _make_extractor() -> TikTokExtractor:
    return TikTokExtractor(
        max_file_size_bytes=50 * 1024 * 1024,
        max_duration_seconds=3600,
    )


def test_tiktok_allowed_extractors_and_bare_domain_normalization() -> None:
    ext = _make_extractor()
    opts = ext._base_ydl_opts()
    patterns = [re.compile(p) for p in opts["allowed_extractors"]]
    assert any(p.search("TikTok") for p in patterns)
    assert any(p.search("vm.tiktok") for p in patterns)
    assert any(p.search("tiktok:sound") for p in patterns)
    assert not any(p.search("tiktok:user") for p in patterns)

    # Bare tiktok.com must normalize to www.tiktok.com for yt-dlp's TikTokIE
    assert (
        ext.normalize_url("https://tiktok.com/@tiktok/video/7106594312292453675")
        == "https://www.tiktok.com/@tiktok/video/7106594312292453675"
    )
    assert (
        ext.normalize_url("https://vm.tiktok.com/ZM8abcdef/")
        == "https://vm.tiktok.com/ZM8abcdef/"
    )


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.tiktok.com/@tiktok/video/7106594312292453675", ContentType.VIDEO),
        ("https://tiktok.com/@tiktok/video/7106594312292453675", ContentType.VIDEO),
        ("https://vm.tiktok.com/ZM8abcdef/", ContentType.VIDEO),
        ("https://vt.tiktok.com/ZS8abcdef/", ContentType.VIDEO),
        ("https://www.tiktok.com/@tiktok/photo/7300000000000000000", ContentType.IMAGE),
        ("https://www.tiktok.com/music/original-sound-7106594312292453675", ContentType.AUDIO),
    ],
)
def test_tiktok_content_type_detection(url: str, expected: ContentType) -> None:
    assert _make_extractor().detect_content_type(url) == expected


@pytest.mark.asyncio
async def test_tiktok_short_url_resolves_safely(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_extractor()
    mock_resolve = AsyncMock(return_value="https://tiktok.com/@user/video/7106594312292453675")
    monkeypatch.setattr("app.extractors.tiktok.resolve_safe_share_redirect", mock_resolve)

    resolved = await ext.resolve_url("https://vm.tiktok.com/ZM8abcdef/")
    assert resolved == "https://www.tiktok.com/@user/video/7106594312292453675"
    mock_resolve.assert_awaited_once()


@pytest.mark.asyncio
async def test_tiktok_photo_post_allowed_for_image_pipeline() -> None:
    ext = _make_extractor()
    resolved = await ext.resolve_url("https://www.tiktok.com/@tiktok/photo/7300000000000000000")
    assert resolved == "https://www.tiktok.com/@tiktok/photo/7300000000000000000"
    assert ext.detect_content_type(resolved) == ContentType.IMAGE


@pytest.mark.asyncio
async def test_tiktok_extract_video_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_extractor()
    fake_info = {
        "id": "7106594312292453675",
        "title": "Sample TikTok Video",
        "uploader": "tiktok",
        "duration": 15.0,
        "formats": [
            {
                "format_id": "bytevc1_720p",
                "ext": "mp4",
                "height": 1280,
                "width": 720,
                "vcodec": "h265",
                "acodec": "aac",
            }
        ],
    }
    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.return_value = fake_info
    monkeypatch.setattr(ext, "_import_yt_dlp", lambda: SimpleNamespace(YoutubeDL=lambda _opts: fake_ydl))

    info = await ext.extract_info("https://tiktok.com/@tiktok/video/7106594312292453675", timeout=15)
    assert info.platform == Platform.TIKTOK
    assert info.content_type == ContentType.VIDEO
    assert info.media_id == "7106594312292453675"
    assert info.uploader == "tiktok"
    assert info.duration_seconds == 15.0


@pytest.mark.asyncio
async def test_tiktok_carousel_preserves_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_extractor()
    fake_playlist = {
        "_type": "playlist",
        "entries": [
            {"id": "p1", "title": "Slide 1", "ext": "webp", "url": "https://p16-sign.tiktokcdn.com/1.webp"},
            {"id": "p2", "title": "Slide 2", "ext": "webp", "url": "https://p16-sign.tiktokcdn.com/2.webp"},
        ],
    }
    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.return_value = fake_playlist
    monkeypatch.setattr(ext, "_import_yt_dlp", lambda: SimpleNamespace(YoutubeDL=lambda _opts: fake_ydl))

    info = await ext.extract_info("https://www.tiktok.com/@tiktok/video/7106594312292453675", timeout=15)
    assert info.content_type == ContentType.CAROUSEL
    assert len(info.entries) == 2
