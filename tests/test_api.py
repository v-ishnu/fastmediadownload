from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.core.errors import ExtractionError
from app.main import create_app
from app.schemas.media import ContentType, ConversionType, InspectResponse, Platform, ResolutionOption


@pytest.fixture()
def test_app(tmp_path: Path):
    settings = Settings(
        environment="test",
        temp_dir=tmp_path / "temp",
        features_db_path=tmp_path / "data" / "features.db",
        rate_limit_inspect_per_minute=20,
        rate_limit_download_per_minute=10,
        rate_limit_poll_per_minute=120,
        rate_limit_global_per_minute=200,
    )
    return create_app(settings)


@pytest.mark.asyncio
async def test_health_endpoint_and_security_headers(test_app) -> None:
    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "ffmpeg_available" in data
    assert "deno_available" in data
    assert "ejs_available" in data
    assert "python_version" in data
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"


@pytest.mark.asyncio
async def test_inspect_rejects_disallowed_domain(test_app) -> None:
    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        resp = await client.post("/api/media/inspect", json={"url": "https://evil.example.com/v/1"})
    assert resp.status_code == 400
    assert resp.json()["code"] == "invalid_url"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad_body",
    [
        {},
        {"url": ""},
        {"url": "short"},
        {"url": 12345},
    ],
)
async def test_inspect_invalid_request_body_returns_422(test_app, bad_body: dict) -> None:
    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        resp = await client.post("/api/media/inspect", json=bad_body)
    assert resp.status_code == 422
    body = resp.json()
    assert body["code"] == "validation_error"
    assert isinstance(body.get("field_errors"), list)
    assert body["field_errors"]


@pytest.mark.asyncio
async def test_inspect_extraction_failure_returns_502_not_422_and_hides_details_in_prod(tmp_path: Path) -> None:
    prod_settings = Settings(
        environment="production",
        temp_dir=tmp_path / "prod_temp",
        features_db_path=tmp_path / "prod_data" / "features.db",
    )
    prod_app = create_app(prod_settings)
    prod_app.state.extractor_engine.inspect = AsyncMock(
        side_effect=ExtractionError(
            "YouTube temporarily rejected the extraction request and asked to reload the page.",
            status_code=502,
            code="upstream_page_reload",
            details="Traceback (most recent call last): internal yt-dlp details",
        )
    )

    async with AsyncClient(transport=ASGITransport(app=prod_app), base_url="http://test") as client:
        resp = await client.post(
            "/api/media/inspect",
            json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
        )
    assert resp.status_code == 502
    body = resp.json()
    assert body["code"] == "upstream_page_reload"
    assert "details" not in body
    assert "Traceback" not in resp.text


@pytest.mark.asyncio
async def test_inspect_unhandled_error_returns_500_without_stacktrace(test_app) -> None:
    test_app.state.extractor_engine.inspect = AsyncMock(side_effect=RuntimeError("secret internal failure"))

    async with AsyncClient(
        transport=ASGITransport(app=test_app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        resp = await client.post(
            "/api/media/inspect",
            json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
        )
    assert resp.status_code == 500
    body = resp.json()
    assert body["code"] == "internal_error"
    assert "secret internal failure" not in resp.text
    assert "Traceback" not in resp.text


@pytest.mark.asyncio
async def test_inspect_returns_mocked_metadata(test_app) -> None:
    mock_response = InspectResponse(
        platform=Platform.YOUTUBE,
        content_type=ContentType.VIDEO,
        source_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        media_id="dQw4w9WgXcQ",
        title="Sample Public Video",
        uploader="Sample Channel",
        duration_seconds=120,
        resolutions=[
            ResolutionOption(
                resolution="720p",
                height=720,
                best_format_id="22",
                filesize_bytes=5_000_000,
                ext="mp4",
            )
        ],
        available_conversions=[ConversionType.MP4, ConversionType.MP3, ConversionType.ORIGINAL],
    )
    test_app.state.extractor_engine.inspect = AsyncMock(return_value=mock_response)

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        resp = await client.post(
            "/api/media/inspect",
            json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["platform"] == "youtube"
    assert body["resolutions"][0]["resolution"] == "720p"


@pytest.mark.asyncio
async def test_file_and_thumbnail_streaming_by_token(test_app, tmp_path: Path) -> None:
    sample_file = test_app.state.storage.create_job_dir("job123") / "sample.mp4"
    sample_file.write_bytes(b"fake-mp4-bytes-123456")
    artifact = await test_app.state.storage.register_file(
        sample_file,
        "sample video.mp4",
        job_dir=sample_file.parent,
        mime_type="video/mp4",
    )

    thumb = await test_app.state.storage.register_thumbnail(
        b"\xff\xd8\xff\xe0fakejpeg",
        ext="jpg",
        mime_type="image/jpeg",
        filename="sample-thumb",
    )

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        file_resp = await client.get(f"/api/media/file/{artifact.token}")
        assert file_resp.status_code == 200
        assert file_resp.content == b"fake-mp4-bytes-123456"
        assert "attachment;" in file_resp.headers["content-disposition"]

        thumb_resp = await client.get(f"/api/media/thumbnail/{thumb.token}")
        assert thumb_resp.status_code == 200
        assert thumb_resp.headers["content-type"].startswith("image/jpeg")

        bad_resp = await client.get("/api/media/file/not-a-valid-token")
        assert bad_resp.status_code == 404
