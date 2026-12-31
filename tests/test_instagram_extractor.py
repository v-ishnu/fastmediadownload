from __future__ import annotations

import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.errors import AccessRestrictedError, ExtractionError
from app.extractors.instagram import InstagramExtractor
from app.schemas.media import ContentType, Platform


def _make_extractor() -> InstagramExtractor:
    return InstagramExtractor(
        max_file_size_bytes=50 * 1024 * 1024,
        max_duration_seconds=3600,
    )


def test_instagram_allowed_extractors_and_no_stale_ua() -> None:
    ext = _make_extractor()
    opts = ext._base_ydl_opts()
    assert "http_headers" not in opts
    assert ext.allow_multiple_entries is True
    patterns = [re.compile(p) for p in opts["allowed_extractors"]]
    assert any(p.search("Instagram") for p in patterns)
    assert any(p.search("InstagramIOS") for p in patterns)
    assert not any(p.search("instagram:user") for p in patterns)
    assert not any(p.search("instagram:story") for p in patterns)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.instagram.com/reel/C12345abcde/", ContentType.REEL),
        ("https://www.instagram.com/reels/C12345abcde/", ContentType.REEL),
        ("https://www.instagram.com/share/reel/C12345abcde/", ContentType.REEL),
        ("https://www.instagram.com/p/C98765xyzab/", ContentType.POST),
        ("https://www.instagram.com/share/p/C98765xyzab/", ContentType.POST),
        ("https://www.instagram.com/tv/C55555aaaab/", ContentType.VIDEO),
        ("https://www.instagram.com/reels/audio/123456789012345/", ContentType.AUDIO),
    ],
)
def test_instagram_content_type_detection(url: str, expected: ContentType) -> None:
    assert _make_extractor().detect_content_type(url) == expected


@pytest.mark.asyncio
async def test_instagram_audio_page_rejected_honestly() -> None:
    ext = _make_extractor()
    with pytest.raises(ExtractionError) as exc_info:
        await ext.resolve_url("https://www.instagram.com/reels/audio/123456789012345/")
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "instagram_audio_page_unsupported"


@pytest.mark.asyncio
async def test_instagram_share_url_resolves_safely(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_extractor()
    mock_resolve = AsyncMock(return_value="https://www.instagram.com/reel/C12345abcde/")
    monkeypatch.setattr("app.extractors.instagram.resolve_safe_share_redirect", mock_resolve)

    resolved = await ext.resolve_url("https://www.instagram.com/share/reel/C12345abcde/")
    assert resolved == "https://www.instagram.com/reel/C12345abcde/"
    mock_resolve.assert_awaited_once()


@pytest.mark.asyncio
async def test_instagram_extract_carousel_preserves_all_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_extractor()
    fake_carousel = {
        "_type": "playlist",
        "entries": [
            {"id": "c1", "title": "Slide 1", "ext": "jpg", "url": "https://scontent.cdninstagram.com/1.jpg"},
            {"id": "c2", "title": "Slide 2", "ext": "mp4", "duration": 12.0, "formats": [{"format_id": "1", "ext": "mp4", "vcodec": "h264", "acodec": "aac"}]},
        ],
    }
    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.return_value = fake_carousel
    monkeypatch.setattr(ext, "_import_yt_dlp", lambda: SimpleNamespace(YoutubeDL=lambda _opts: fake_ydl))

    info = await ext.extract_info("https://www.instagram.com/p/C98765xyzab/", timeout=15)
    assert info.platform == Platform.INSTAGRAM
    assert info.content_type == ContentType.CAROUSEL
    assert len(info.entries) == 2


def test_instagram_login_required_and_unsupported_errors() -> None:
    ext = _make_extractor()
    login_err = ext._translate_error(RuntimeError("ERROR: [Instagram] login required"))
    assert isinstance(login_err, AccessRestrictedError)
    assert login_err.status_code == 403

    unsupported = ext._translate_error(RuntimeError("ERROR: Unsupported URL"))
    assert isinstance(unsupported, ExtractionError)
    assert unsupported.status_code == 400
    assert unsupported.code == "instagram_unsupported_url"
