from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.core.errors import AccessRestrictedError, ExtractionError, FileTooLargeError
from app.extractors.youtube import YouTubeExtractor
from app.schemas.media import ContentType, Platform


def _make_extractor(deno_bin: str | None = "/usr/local/bin/deno") -> YouTubeExtractor:
    return YouTubeExtractor(
        max_file_size_bytes=50 * 1024 * 1024,
        max_duration_seconds=3600,
        ffmpeg_bin=None,
        deno_bin=deno_bin,
    )


def test_youtube_opts_use_deno_and_no_hardcoded_player_client_or_cookies() -> None:
    extractor = _make_extractor(deno_bin="/opt/homebrew/bin/deno")
    opts = extractor._base_ydl_opts(socket_timeout=20)

    assert opts["js_runtimes"] == {"deno": {"path": "/opt/homebrew/bin/deno"}}
    assert "cookiefile" not in opts
    assert "cookiesfrombrowser" not in opts
    assert opts["nocheckcertificate"] is False
    assert opts["geo_bypass"] is False
    assert "player_client" not in opts.get("extractor_args", {}).get("youtube", {})


def test_youtube_opts_without_deno_omits_js_runtime() -> None:
    extractor = _make_extractor(deno_bin=None)
    opts = extractor._base_ydl_opts(socket_timeout=20)
    assert "js_runtimes" not in opts


def test_extraction_diagnostics_shape() -> None:
    extractor = _make_extractor(deno_bin="/opt/homebrew/bin/deno")
    diag = extractor.extraction_diagnostics()
    assert diag["platform"] == "youtube"
    assert "yt_dlp_version" in diag
    assert diag["deno_path"] == "/opt/homebrew/bin/deno"
    assert isinstance(diag["ejs_available"], bool)
    assert diag["ffmpeg_available"] is False


@pytest.mark.parametrize(
    ("raw_error", "expected_type", "expected_status", "expected_code"),
    [
        (
            "ERROR: [youtube] abc123: The page needs to be reloaded.",
            ExtractionError,
            502,
            "upstream_page_reload",
        ),
        (
            "ERROR: [youtube] xw4ko4WuI0Y: Sign in to confirm you're not a bot. This helps protect our community.",
            ExtractionError,
            502,
            "platform_bot_verification",
        ),
        (
            "ERROR: [youtube] xw4ko4WuI0Y: Sign in to confirm you\u2019re not a bot. This helps protect our community.",
            ExtractionError,
            502,
            "platform_bot_verification",
        ),
        (
            "ERROR: HTTP Error 429: Too Many Requests",
            ExtractionError,
            429,
            "platform_rate_limited",
        ),
        (
            "ERROR: Join this channel to get access to members-only content.",
            AccessRestrictedError,
            403,
            "access_restricted",
        ),
        (
            "ERROR: Private video. Sign in if you've been granted access.",
            AccessRestrictedError,
            403,
            "access_restricted",
        ),
        (
            "ERROR: This video is DRM protected.",
            AccessRestrictedError,
            403,
            "access_restricted",
        ),
        (
            "ERROR: Video unavailable",
            ExtractionError,
            404,
            "media_unavailable",
        ),
        (
            "ERROR: Unsupported URL: https://www.youtube.com/feed/subscriptions",
            ExtractionError,
            400,
            "unsupported_media_url",
        ),
        (
            "ERROR: Read timed out",
            ExtractionError,
            504,
            "extraction_timeout",
        ),
        (
            "ERROR: File is larger than max-filesize",
            FileTooLargeError,
            413,
            "file_too_large",
        ),
        (
            "ERROR: Unexpected upstream failure",
            ExtractionError,
            502,
            "extraction_failed",
        ),
    ],
)
def test_translate_error_status_codes(
    raw_error: str,
    expected_type: type[Exception],
    expected_status: int,
    expected_code: str,
) -> None:
    extractor = _make_extractor()
    translated = extractor._translate_error(RuntimeError(raw_error))
    assert isinstance(translated, expected_type)
    assert translated.status_code == expected_status
    assert translated.code == expected_code


@pytest.mark.asyncio
async def test_youtube_extract_info_returns_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    extractor = _make_extractor()
    fake_info = {
        "id": "dQw4w9WgXcQ",
        "title": "Sample YouTube Video",
        "uploader": "Sample Channel",
        "duration": 212,
        "webpage_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "formats": [
            {
                "format_id": "18",
                "ext": "mp4",
                "height": 360,
                "width": 640,
                "vcodec": "avc1.42001E",
                "acodec": "mp4a.40.2",
            }
        ],
    }

    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.return_value = fake_info
    fake_module = SimpleNamespace(YoutubeDL=lambda _opts: fake_ydl)

    monkeypatch.setattr(extractor, "_import_yt_dlp", lambda: fake_module)

    extracted = await extractor.extract_info("https://www.youtube.com/watch?v=dQw4w9WgXcQ", timeout=15)
    assert extracted.platform == Platform.YOUTUBE
    assert extracted.content_type == ContentType.VIDEO
    assert extracted.media_id == "dQw4w9WgXcQ"
    assert extracted.title == "Sample YouTube Video"
    assert extracted.duration_seconds == 212.0


@pytest.mark.asyncio
async def test_youtube_extract_info_page_reload_error(monkeypatch: pytest.MonkeyPatch) -> None:
    extractor = _make_extractor()

    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.side_effect = RuntimeError("[youtube] abc: The page needs to be reloaded.")
    fake_module = SimpleNamespace(YoutubeDL=lambda _opts: fake_ydl)

    monkeypatch.setattr(extractor, "_import_yt_dlp", lambda: fake_module)

    with pytest.raises(ExtractionError) as exc_info:
        await extractor.extract_info("https://www.youtube.com/watch?v=dQw4w9WgXcQ", timeout=15)
    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "upstream_page_reload"


@pytest.mark.asyncio
async def test_download_enforces_max_file_size_with_clear_message(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    extractor = YouTubeExtractor(
        max_file_size_bytes=5 * 1024 * 1024,
        max_duration_seconds=3600,
    )
    oversized = tmp_path / "source.mp4"
    oversized.write_bytes(b"0" * (6 * 1024 * 1024))

    monkeypatch.setattr(extractor, "_download_sync", lambda *args, **kwargs: oversized)

    with pytest.raises(FileTooLargeError) as exc_info:
        await extractor.download(
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "best",
            tmp_path,
            "source.%(ext)s",
            timeout=15,
        )
    assert "6.0 MB" in exc_info.value.message
    assert "5 MB" in exc_info.value.message
    assert not oversized.exists()


@pytest.mark.asyncio
async def test_download_allows_file_above_old_500mb_limit_when_configured(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    extractor = YouTubeExtractor(
        max_file_size_bytes=2048 * 1024 * 1024,
        max_duration_seconds=3600,
    )
    valid_file = tmp_path / "source.mp4"
    valid_file.write_bytes(b"ok")

    monkeypatch.setattr(extractor, "_download_sync", lambda *args, **kwargs: valid_file)

    result = await extractor.download(
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "best",
        tmp_path,
        "source.%(ext)s",
        timeout=15,
    )
    assert result == valid_file
    assert valid_file.exists()
