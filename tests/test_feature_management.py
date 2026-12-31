from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def _make_client(tmp_path: Path, admin_token: str = "test-admin-secret-token") -> TestClient:
    cfg = Settings(
        temp_dir=tmp_path / "temp",
        features_db_path=tmp_path / "data" / "features.db",
        admin_api_token=admin_token,
    )
    app = create_app(cfg)
    return TestClient(app)


def test_public_features_seeded_enabled(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/api/features")
    assert resp.status_code == 200
    features = resp.json()["features"]
    assert len(features) >= 20
    by_key = {f["key"]: f for f in features}
    assert by_key["youtube_video"]["status"] == "enabled"
    assert by_key["youtube_audio"]["status"] == "enabled"
    assert by_key["instagram_profile_picture"]["status"] == "enabled"
    assert "updated_by" not in by_key["youtube_video"]


def test_admin_endpoints_fail_closed_when_token_unset(tmp_path: Path) -> None:
    client = _make_client(tmp_path, admin_token="")
    resp = client.get("/api/admin/features")
    assert resp.status_code == 503
    assert resp.json()["code"] == "admin_not_configured"


def test_admin_auth_rejects_missing_and_invalid_tokens(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    assert client.get("/api/admin/features").status_code == 401
    assert (
        client.get("/api/admin/features", headers={"Authorization": "Bearer wrong"}).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/admin/features/youtube_audio",
            json={"status": "disabled"},
            headers={"Authorization": "Bearer wrong"},
        ).status_code
        == 403
    )


def test_admin_disable_feature_blocks_inspect_and_download_immediately(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    headers = {"Authorization": "Bearer test-admin-secret-token"}

    # Disable youtube_audio via admin API
    upd = client.patch(
        "/api/admin/features/youtube_audio",
        json={"status": "disabled"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["feature"]["status"] == "disabled"

    # Direct API request to /api/media/download with conversion=mp3 MUST be rejected
    dl = client.post(
        "/api/media/download",
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "conversion": "mp3"},
    )
    assert dl.status_code == 503
    body = dl.json()
    assert body["success"] is False
    assert body["code"] == "FEATURE_UNDER_DEVELOPMENT"
    assert body["feature"] == "youtube_audio"

    # Maintenance mode on youtube_video with custom message
    maint = client.patch(
        "/api/admin/features/youtube_video",
        json={"status": "maintenance", "maintenance_message": "Upgrading YouTube extractor."},
        headers=headers,
    )
    assert maint.status_code == 200

    insp = client.post(
        "/api/media/inspect",
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
    )
    assert insp.status_code == 503
    insp_body = insp.json()
    assert insp_body["success"] is False
    assert insp_body["code"] == "FEATURE_MAINTENANCE"
    assert insp_body["message"] == "Upgrading YouTube extractor."
    assert insp_body["feature"] == "youtube_video"

    # Audit log recorded both changes
    admin_list = client.get("/api/admin/features", headers=headers)
    assert admin_list.status_code == 200
    logs = admin_list.json()["audit_logs"]
    assert len(logs) == 2
    assert {l["feature_key"] for l in logs} == {"youtube_audio", "youtube_video"}


def test_unknown_feature_key_and_invalid_status_rejected(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    headers = {"Authorization": "Bearer test-admin-secret-token"}

    unknown = client.patch(
        "/api/admin/features/does_not_exist",
        json={"status": "disabled"},
        headers=headers,
    )
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "feature_not_found"

    invalid = client.patch(
        "/api/admin/features/youtube_video",
        json={"status": "broken_status"},
        headers=headers,
    )
    assert invalid.status_code == 422


def test_database_unavailable_returns_safe_503_without_leaking_internals(
    tmp_path: Path,
    monkeypatch,
) -> None:
    import sqlite3

    client = _make_client(tmp_path)
    headers = {"Authorization": "Bearer test-admin-secret-token"}

    def boom():
        raise sqlite3.OperationalError("database is locked at /secret/path/features.db")

    monkeypatch.setattr(client.app.state.feature_service, "_connect", boom)
    resp = client.get("/api/admin/features", headers=headers)
    assert resp.status_code == 503
    body = resp.json()
    assert body["code"] == "feature_db_unavailable"
    assert "/secret/path" not in str(body)
