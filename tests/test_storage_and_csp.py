from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.storage import TempStorage
from app.main import create_app


@pytest.mark.asyncio
async def test_cleanup_does_not_delete_file_during_active_stream(tmp_path: Path) -> None:
    storage = TempStorage(tmp_path, file_ttl_seconds=1, thumbnail_ttl_seconds=1)
    job_dir = storage.create_job_dir("job123")
    sample = job_dir / "video.mp4"
    sample.write_bytes(b"0123456789" * 100)

    artifact = await storage.register_file(sample, "video.mp4", job_dir=job_dir, ttl_seconds=1)
    artifact.expires_at = datetime.now(timezone.utc) - timedelta(seconds=10)

    gen = storage.stream_file(artifact.file_path, chunk_size=50, artifact=artifact)
    first_chunk = await gen.__anext__()
    assert first_chunk
    assert artifact.active_streams == 1

    # Cleanup must skip the actively streaming file
    removed_during = await storage.cleanup_expired(orphan_max_age_seconds=0)
    assert removed_during == 0
    assert sample.is_file()

    # Finish draining the stream
    async for _chunk in gen:
        pass
    assert artifact.active_streams == 0

    # Now cleanup removes the expired file cleanly
    removed_after = await storage.cleanup_expired(orphan_max_age_seconds=0)
    assert removed_after >= 1
    assert not sample.exists()


def test_api_includes_content_security_policy_header(tmp_path: Path) -> None:
    cfg = Settings(temp_dir=tmp_path)
    app = create_app(cfg)
    client = TestClient(app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.headers.get("Content-Security-Policy") == "default-src 'none'; frame-ancestors 'none'"
