from __future__ import annotations

from app.core.format_selector import parse_format_catalog
from app.schemas.media import ConversionType


def test_parse_format_catalog_returns_only_real_formats() -> None:
    sample_info = {
        "formats": [
            {
                "format_id": "sb0",
                "ext": "mhtml",
                "format_note": "storyboard",
                "vcodec": "none",
                "acodec": "none",
            },
            {
                "format_id": "137",
                "ext": "mp4",
                "height": 1080,
                "width": 1920,
                "fps": 30,
                "vcodec": "avc1.640028",
                "acodec": "none",
                "filesize": 10_000_000,
            },
            {
                "format_id": "22",
                "ext": "mp4",
                "height": 720,
                "width": 1280,
                "fps": 30,
                "vcodec": "avc1.64001F",
                "acodec": "mp4a.40.2",
                "filesize": 6_000_000,
            },
            {
                "format_id": "140",
                "ext": "m4a",
                "vcodec": "none",
                "acodec": "mp4a.40.2",
                "abr": 128.0,
                "filesize": 2_000_000,
            },
        ]
    }
    catalog = parse_format_catalog(sample_info)

    assert [r.resolution for r in catalog.resolutions] == ["1080p", "720p"]
    assert catalog.resolutions[0].requires_merge is True
    assert catalog.resolutions[0].filesize_bytes == 12_000_000
    assert catalog.resolutions[0].filesize_approx is True
    assert catalog.resolutions[1].requires_merge is False
    assert catalog.audio_options[0].conversion == ConversionType.MP3
    assert ConversionType.MP4 in catalog.available_conversions
    assert ConversionType.MP3 in catalog.available_conversions
    assert ConversionType.ORIGINAL in catalog.available_conversions
    assert not any(f.ext == "mhtml" for f in catalog.formats)


def test_parse_format_catalog_image_only() -> None:
    sample_info = {
        "url": "https://scontent.cdninstagram.com/photo.jpg",
        "ext": "jpg",
        "width": 1080,
        "height": 1350,
    }
    catalog = parse_format_catalog(sample_info)
    assert catalog.is_image_only is True
    assert catalog.resolutions == []
    assert catalog.audio_options == []
    assert catalog.available_conversions == [ConversionType.ORIGINAL]
