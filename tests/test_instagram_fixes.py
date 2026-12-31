from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.config import Settings
from app.core.errors import AccessRestrictedError, ExtractionError
from app.core.extractor import UnifiedExtractorEngine
from app.core.storage import TempStorage
from app.core.url_detector import detect_url
from app.extractors.instagram import InstagramExtractor
from app.schemas.media import ContentType, ConversionType, Platform
from app.utils.validators import validate_url_syntax


def _make_ig() -> InstagramExtractor:
    return InstagramExtractor(
        max_file_size_bytes=50 * 1024 * 1024,
        max_duration_seconds=3600,
    )


def test_instagram_base_ydl_opts_enables_ignore_no_formats_error() -> None:
    ext = _make_ig()
    opts = ext._base_ydl_opts()
    assert opts.get("ignore_no_formats_error") is True


def test_instagram_error_classification_distinct_status_codes() -> None:
    ext = _make_ig()

    no_fmt = ext._translate_error(RuntimeError("ERROR: [Instagram] DhA1F0VtTp_: No video formats found!"))
    assert no_fmt.status_code == 400
    assert no_fmt.code == "instagram_no_video_formats"

    rate_lim = ext._translate_error(RuntimeError("ERROR: HTTP Error 429: Too Many Requests"))
    assert rate_lim.status_code == 429
    assert rate_lim.code == "rate_limited"

    login_err = ext._translate_error(RuntimeError("ERROR: [Instagram] login required"))
    assert isinstance(login_err, AccessRestrictedError)
    assert login_err.status_code == 403

    unsupported = ext._translate_error(RuntimeError("ERROR: Unsupported URL"))
    assert unsupported.status_code == 400
    assert unsupported.code == "instagram_unsupported_url"


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.instagram.com/p/DhA1GnZIwTe/", ContentType.POST),
        ("https://www.instagram.com/p/DhA1GnZIwTe/?igsh=abc123", ContentType.POST),
        ("https://www.instagram.com/reel/DhA1GnZIwTe/?utm_source=ig_web", ContentType.REEL),
        ("https://www.instagram.com/reels/DhA1GnZIwTe/", ContentType.REEL),
        ("https://www.instagram.com/vaishnavi_vashistha06/", ContentType.PROFILE),
        ("https://www.instagram.com/vaishnavi_vashistha06/?hl=en", ContentType.PROFILE),
        ("https://www.instagram.com/reels/audio/1234567890/", ContentType.AUDIO),
    ],
)
def test_instagram_url_detection_with_query_params(url: str, expected: ContentType) -> None:
    normalized, _host = validate_url_syntax(url)
    detected = detect_url(normalized)
    assert detected.platform == Platform.INSTAGRAM
    assert detected.content_type == expected


def test_instagram_single_image_post_without_video_formats_mocked() -> None:
    ext = _make_ig()
    raw_info = {
        "id": "DhA1F0VtTp_",
        "title": "Photo Post",
        "description": "Sunny day",
        "uploader": "creator",
        "formats": [],
        "thumbnails": [
            {"url": "https://scontent.cdninstagram.com/low.jpg", "width": 320, "height": 320},
            {"url": "https://scontent.cdninstagram.com/high.jpg", "width": 1080, "height": 1350},
        ],
    }
    col = ext.build_image_collection_from_info("https://www.instagram.com/p/DhA1GnZIwTe/", raw_info)
    assert col is not None
    assert col.content_type == ContentType.IMAGE
    assert col.media_id == "DhA1F0VtTp_"
    assert len(col.images) == 1
    assert col.images[0].url == "https://scontent.cdninstagram.com/high.jpg"
    assert col.images[0].width == 1080
    assert col.images[0].height == 1350


def test_instagram_image_carousel_extracts_all_slides_mocked() -> None:
    ext = _make_ig()
    entries = [
        {
            "id": "slide_a",
            "formats": [],
            "thumbnails": [{"url": "https://scontent.cdninstagram.com/s1.jpg", "width": 1080, "height": 1080}],
        },
        {
            "id": "slide_b",
            "formats": [],
            "thumbnails": [{"url": "https://scontent.cdninstagram.com/s2.jpg", "width": 1080, "height": 1080}],
        },
    ]
    col = ext.build_image_collection_from_info(
        "https://www.instagram.com/p/DhA1GnZIwTe/",
        {"id": "DhA1GnZIwTe", "title": "Carousel", "uploader": "creator"},
        entries=entries,
    )
    assert col is not None
    assert col.content_type == ContentType.CAROUSEL
    assert len(col.images) == 2


def test_instagram_mixed_media_carousel_returns_none_for_image_only_collection() -> None:
    ext = _make_ig()
    entries = [
        {
            "id": "slide_img",
            "formats": [],
            "thumbnails": [{"url": "https://scontent.cdninstagram.com/s1.jpg", "width": 1080, "height": 1080}],
        },
        {
            "id": "slide_vid",
            "duration": 10.0,
            "formats": [{"format_id": "v1", "ext": "mp4", "vcodec": "h264", "acodec": "aac", "url": "https://scontent.cdninstagram.com/v.mp4"}],
            "thumbnails": [{"url": "https://scontent.cdninstagram.com/vthumb.jpg", "width": 1080, "height": 1080}],
        },
    ]
    assert ext.build_image_collection_from_info("https://www.instagram.com/p/DhA1GnZIwTe/", entries[0], entries=entries) is None
    assert ext.extract_entry_image_asset(entries[0], fallback_title="Mixed", index=0) is not None
    # Must never treat video slide thumbnail as an image post slide
    assert ext.extract_entry_image_asset(entries[1], fallback_title="Mixed", index=1) is None


@pytest.mark.asyncio
async def test_instagram_profile_error_states_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = _make_ig()
    monkeypatch.setattr(ext, "_fetch_web_profile_info", AsyncMock(return_value=None))

    # Private profile -> 403 private_profile
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/priv/", '<html>{"is_private":true}</html>')),
    )
    with pytest.raises(ExtractionError) as exc_priv:
        await ext.extract_images("https://www.instagram.com/priv/")
    assert exc_priv.value.status_code == 403
    assert exc_priv.value.code == "private_profile"

    # Login required -> 403 login_required
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/gate/", '<html><a href="/accounts/login/">Log in</a></html>')),
    )
    with pytest.raises(ExtractionError) as exc_login:
        await ext.extract_images("https://www.instagram.com/gate/")
    assert exc_login.value.status_code == 403
    assert exc_login.value.code == "login_required"

    # Profile not found -> 404 profile_not_found
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/missing/", "<html>Sorry, this page isn't available.</html>")),
    )
    with pytest.raises(ExtractionError) as exc_404:
        await ext.extract_images("https://www.instagram.com/missing/")
    assert exc_404.value.status_code == 404
    assert exc_404.value.code == "profile_not_found"

    # Empty unauthenticated shell with no evidence -> 502 extraction_failed (NOT 404 or 403)
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/noavatar/", "<html><head><title>User</title></head></html>")),
    )
    with pytest.raises(ExtractionError) as exc_no_pic:
        await ext.extract_images("https://www.instagram.com/noavatar/")
    assert exc_no_pic.value.status_code == 502
    assert exc_no_pic.value.code == "profile_picture_unavailable"


@pytest.mark.asyncio
async def test_engine_inspect_routes_instagram_image_post_without_502(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = Settings(temp_dir=tmp_path)
    storage = TempStorage(tmp_path, file_ttl_seconds=60, thumbnail_ttl_seconds=60)
    engine = UnifiedExtractorEngine(cfg, storage)

    monkeypatch.setattr(
        "app.core.extractor.validate_public_url",
        AsyncMock(return_value=("https://www.instagram.com/p/DhA1GnZIwTe/", "www.instagram.com", ["157.240.1.1"])),
    )
    monkeypatch.setattr(
        "app.core.extractor.fetch_and_cache_image_preview",
        AsyncMock(return_value=("tok1234567890123456", "/api/media/thumbnail/tok1234567890123456", "jpg", "image/jpeg", 1080, 1350, 20480)),
    )
    ig_adapter = engine.get_adapter(Platform.INSTAGRAM)
    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.return_value = {
        "id": "DhA1F0VtTp_",
        "title": "Image Post",
        "formats": [],
        "thumbnails": [{"url": "https://scontent.cdninstagram.com/high.jpg", "width": 1080, "height": 1350}],
    }
    monkeypatch.setattr(ig_adapter, "_import_yt_dlp", lambda: SimpleNamespace(YoutubeDL=lambda _opts: fake_ydl))

    res = await engine.inspect("https://www.instagram.com/p/DhA1GnZIwTe/")
    assert res.platform == Platform.INSTAGRAM
    assert res.content_type == ContentType.IMAGE
    assert res.is_image_only is True
    assert res.image_count == 1
    assert res.images[0].width == 1080
    assert res.images[0].height == 1350
    assert res.available_conversions == [ConversionType.ORIGINAL]
