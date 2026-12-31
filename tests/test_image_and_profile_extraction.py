from __future__ import annotations

import json
import struct
import zipfile
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.core.errors import AccessRestrictedError, ExtractionError
from app.core.image_extractor import (
    dedupe_image_urls,
    extract_meta_tags,
    parse_image_dimensions,
    sniff_image_type,
)
from app.core.image_processor import build_image_zip, download_single_image
from app.core.url_detector import detect_url
from app.extractors.facebook import FacebookExtractor
from app.extractors.instagram import InstagramExtractor
from app.extractors.tiktok import TikTokExtractor
from app.schemas.media import ContentType, ImageAsset, Platform
from app.utils.validators import validate_url_syntax


def _make_png_bytes(width: int = 12, height: int = 8) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr + b"\x00\x00\x00\x00"


def _make_gif_bytes(width: int = 16, height: int = 10) -> bytes:
    return b"GIF89a" + struct.pack("<HH", width, height) + b"\x00\x00\x00"


@pytest.mark.parametrize(
    ("url", "expected_platform", "expected_type"),
    [
        ("https://www.instagram.com/natgeo/", Platform.INSTAGRAM, ContentType.PROFILE),
        ("https://www.instagram.com/natgeo", Platform.INSTAGRAM, ContentType.PROFILE),
        ("https://www.instagram.com/explore/", Platform.INSTAGRAM, ContentType.POST),
        ("https://www.facebook.com/natgeo/", Platform.FACEBOOK, ContentType.PROFILE),
        ("https://www.facebook.com/profile.php?id=100001234567890", Platform.FACEBOOK, ContentType.PROFILE),
        ("https://www.facebook.com/natgeo/picture", Platform.FACEBOOK, ContentType.PROFILE_PICTURE),
        ("https://www.facebook.com/natgeo/cover", Platform.FACEBOOK, ContentType.COVER_PHOTO),
        ("https://www.facebook.com/natgeo/photos/", Platform.FACEBOOK, ContentType.ALBUM),
        ("https://www.facebook.com/media/set/?set=a.12345", Platform.FACEBOOK, ContentType.ALBUM),
        ("https://www.tiktok.com/@tiktok", Platform.TIKTOK, ContentType.PROFILE),
        ("https://www.tiktok.com/@tiktok/", Platform.TIKTOK, ContentType.PROFILE),
    ],
)
def test_extended_url_detection_profiles_albums_and_covers(
    url: str,
    expected_platform: Platform,
    expected_type: ContentType,
) -> None:
    normalized, _host = validate_url_syntax(url)
    detected = detect_url(normalized)
    assert detected.platform == expected_platform
    assert detected.content_type == expected_type


def test_sniff_image_type_and_dimensions() -> None:
    png = _make_png_bytes(640, 480)
    assert sniff_image_type(png) == "png"
    assert parse_image_dimensions(png) == (640, 480)

    gif = _make_gif_bytes(320, 240)
    assert sniff_image_type(gif) == "gif"
    assert parse_image_dimensions(gif) == (320, 240)

    assert sniff_image_type(b"\xff\xd8\xff\xe0\x00\x10JFIF") == "jpg"
    assert sniff_image_type(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "webp"
    assert sniff_image_type(b"<html>not an image</html>") is None


def test_dedupe_image_urls_and_meta_tags() -> None:
    urls = [
        "https://scontent.cdninstagram.com/a.jpg?x=1&amp;y=2",
        "https://scontent.cdninstagram.com/a.jpg?x=1&y=2",
        "ftp://invalid.example.com/a.jpg",
        "https://scontent.cdninstagram.com/b.jpg",
    ]
    assert dedupe_image_urls(urls) == [
        "https://scontent.cdninstagram.com/a.jpg?x=1&y=2",
        "https://scontent.cdninstagram.com/b.jpg",
    ]
    html_doc = """
    <html><head>
      <title>Sample Page</title>
      <meta property="og:title" content="Test Title" />
      <meta content="https://scontent.xx.fbcdn.net/pic.jpg" property="og:image" />
    </head></html>
    """
    meta, title = extract_meta_tags(html_doc)
    assert title == "Sample Page"
    assert meta["og:title"] == ["Test Title"]
    assert meta["og:image"] == ["https://scontent.xx.fbcdn.net/pic.jpg"]


@pytest.mark.asyncio
async def test_instagram_profile_picture_extraction_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = InstagramExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    html_doc = """
    <html><head>
      <meta property="og:title" content="Nat Geo • Instagram photos and videos" />
      <script>{"profile_pic_url_hd":"https:\\/\\/scontent.cdninstagram.com\\/hd_avatar.jpg?a=1\\u0026b=2"}</script>
    </head></html>
    """
    monkeypatch.setattr(
        "app.extractors.instagram.InstagramExtractor._fetch_web_profile_info",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/natgeo/", html_doc)),
    )
    col = await ext.extract_images("https://www.instagram.com/natgeo/")
    assert col is not None
    assert col.content_type == ContentType.PROFILE_PICTURE
    assert col.profile is not None
    assert col.profile.username == "natgeo"
    assert len(col.images) == 1
    assert col.images[0].is_profile_picture is True
    assert "hd_avatar.jpg?a=1&b=2" in col.images[0].url


@pytest.mark.asyncio
async def test_instagram_profile_without_public_image_raises_honestly(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = InstagramExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    monkeypatch.setattr(
        "app.extractors.instagram.InstagramExtractor._fetch_web_profile_info",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/privateuser/", "<html></html>")),
    )
    with pytest.raises(ExtractionError) as exc_info:
        await ext.extract_images("https://www.instagram.com/privateuser/")
    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "profile_picture_unavailable"


@pytest.mark.asyncio
async def test_instagram_post_og_carousel_extraction_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = InstagramExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    ld_json = json.dumps(
        {
            "image": [
                "https://scontent.cdninstagram.com/slide1.jpg",
                {"url": "https://scontent.cdninstagram.com/slide2.png"},
            ]
        }
    )
    html_doc = f"""
    <html><head>
      <meta property="og:title" content="Carousel Post" />
      <meta property="og:description" content="Sample caption" />
      <script type="application/ld+json">{ld_json}</script>
    </head></html>
    """
    monkeypatch.setattr(
        "app.extractors.instagram.fetch_public_html",
        AsyncMock(return_value=("https://www.instagram.com/p/C98765xyz/", html_doc)),
    )
    col = await ext.extract_images("https://www.instagram.com/p/C98765xyz/")
    assert col is not None
    assert col.content_type == ContentType.CAROUSEL
    assert col.caption == "Sample caption"
    assert len(col.images) == 2


@pytest.mark.asyncio
async def test_facebook_profile_cover_and_album_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = FacebookExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    profile_html = """
    <html><head><meta property="og:title" content="Public Page" /></head>
    <body>
      {"profilePicLarge":{"uri":"https:\\/\\/scontent.xx.fbcdn.net\\/avatar.jpg"}}
      {"coverPhoto":{"uri":"https:\\/\\/scontent.xx.fbcdn.net\\/cover.jpg"}}
    </body></html>
    """
    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(return_value=("https://www.facebook.com/publicpage/", profile_html)),
    )
    col = await ext.extract_images("https://www.facebook.com/publicpage/")
    assert col is not None
    assert col.profile is not None
    assert col.profile.avatar is not None
    assert col.profile.cover_photo is not None
    assert len(col.images) == 2

    album_html = """
    <html><head><meta property="og:title" content="My Album" /></head>
    <body>
      <img src="https://scontent.xx.fbcdn.net/photo1.jpg" />
      <img src="https://scontent.xx.fbcdn.net/photo2.jpg" />
    </body></html>
    """
    monkeypatch.setattr(
        "app.extractors.facebook.fetch_public_html",
        AsyncMock(return_value=("https://www.facebook.com/publicpage/photos/", album_html)),
    )
    album = await ext.extract_images("https://www.facebook.com/publicpage/photos/")
    assert album is not None
    assert album.content_type == ContentType.ALBUM
    assert len(album.images) == 2


@pytest.mark.asyncio
async def test_tiktok_photo_carousel_and_profile_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    ext = TikTokExtractor(max_file_size_bytes=50 * 1024 * 1024, max_duration_seconds=3600)
    photo_payload = {
        "__DEFAULT_SCOPE__": {
            "webapp.video-detail": {
                "itemInfo": {
                    "itemStruct": {
                        "desc": "Sunset slides",
                        "author": {"uniqueId": "creator1"},
                        "imagePost": {
                            "images": [
                                {"imageURL": {"urlList": ["https://p16-sign.tiktokcdn.com/s1.webp"]}, "imageWidth": 1080, "imageHeight": 1920},
                                {"imageURL": {"urlList": ["https://p16-sign.tiktokcdn.com/s2.webp"]}, "imageWidth": 1080, "imageHeight": 1920},
                            ]
                        },
                    }
                }
            }
        }
    }
    photo_html = f'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__">{json.dumps(photo_payload)}</script>'
    monkeypatch.setattr(
        "app.extractors.tiktok.fetch_public_html",
        AsyncMock(return_value=("https://www.tiktok.com/@creator1/photo/7300000000000000000", photo_html)),
    )
    col = await ext.extract_images("https://www.tiktok.com/@creator1/photo/7300000000000000000")
    assert col is not None
    assert col.content_type == ContentType.CAROUSEL
    assert col.caption == "Sunset slides"
    assert len(col.images) == 2
    assert col.images[0].width == 1080
    assert col.images[0].height == 1920

    # Video thumbnail must never be returned as photo-mode slides
    no_slides_html = '<html><head><meta property="og:image" content="https://p16-sign.tiktokcdn.com/thumb.jpg" /></head></html>'
    monkeypatch.setattr(
        "app.extractors.tiktok.fetch_public_html",
        AsyncMock(return_value=("https://www.tiktok.com/@creator1/photo/7300000000000000001", no_slides_html)),
    )
    with pytest.raises(ExtractionError) as exc_info:
        await ext.extract_images("https://www.tiktok.com/@creator1/photo/7300000000000000001")
    assert exc_info.value.code == "tiktok_photo_unavailable"

    profile_payload = {
        "__DEFAULT_SCOPE__": {
            "webapp.user-detail": {
                "userInfo": {
                    "user": {
                        "uniqueId": "creator1",
                        "nickname": "Creator One",
                        "avatarLarger": "https://p16-sign.tiktokcdn.com/avatar_lg.jpg",
                    }
                }
            }
        }
    }
    profile_html = f'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__">{json.dumps(profile_payload)}</script>'
    monkeypatch.setattr(
        "app.extractors.tiktok.fetch_public_html",
        AsyncMock(return_value=("https://www.tiktok.com/@creator1", profile_html)),
    )
    prof = await ext.extract_images("https://www.tiktok.com/@creator1")
    assert prof is not None
    assert prof.content_type == ContentType.PROFILE_PICTURE
    assert prof.profile is not None
    assert prof.profile.avatar is not None
    assert "avatar_lg.jpg" in prof.profile.avatar.url


@pytest.mark.asyncio
async def test_download_single_image_and_build_zip_mocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    png_bytes = _make_png_bytes(10, 10)

    async def fake_stream(url: str, dest_path: Path, **_kwargs):
        if "missing" in url:
            raise ExtractionError("missing", status_code=404)
        final = dest_path.with_suffix(".png")
        final.write_bytes(png_bytes)
        return final, "png", "image/png", 10, 10, len(png_bytes)

    monkeypatch.setattr("app.core.image_processor.stream_image_to_file", fake_stream)

    assets = [
        ImageAsset(index=0, url="https://scontent.cdninstagram.com/1.png", filename="slide_1.png", ext="png"),
        ImageAsset(index=1, url="https://scontent.cdninstagram.com/missing.png", filename="slide_2.png", ext="png"),
        ImageAsset(index=2, url="https://scontent.cdninstagram.com/3.png", filename="slide_3.png", ext="png"),
        ImageAsset(index=3, url="https://scontent.cdninstagram.com/1.png", filename="slide_1_dup.png", ext="png"),
    ]

    single = await download_single_image(assets[0], tmp_path, title="Single", max_image_bytes=1024 * 1024, timeout=10.0)
    assert single.output_path.is_file()
    assert single.mime_type == "image/png"
    assert single.image_count == 1

    zip_res = await build_image_zip(assets, tmp_path, title="Album")
    assert zip_res.output_path.is_file()
    assert zip_res.mime_type == "application/zip"
    assert zip_res.image_count == 2  # deduplicated + gracefully skipped missing
    assert zip_res.skipped_count == 1
    with zipfile.ZipFile(zip_res.output_path, "r") as zf:
        assert len(zf.namelist()) == 2
