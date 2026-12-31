from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import BACKEND_DIR, Settings
from app.main import create_app

sys.path.insert(0, str(BACKEND_DIR))
from scripts.backup_sqlite import backup_sqlite


def test_default_paths_anchored_to_backend_dir_regardless_of_cwd(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    cfg = Settings(_env_file=None)
    assert cfg.features_db_path == (BACKEND_DIR / "data" / "features.db").resolve()
    assert cfg.temp_dir == (BACKEND_DIR / "temp").resolve()
    assert cfg.features_db_path.is_absolute()
    assert cfg.temp_dir.is_absolute()


def test_admin_endpoints_enforce_rate_limiting_before_auth(tmp_path: Path) -> None:
    settings = Settings(
        _env_file=None,
        features_db_path=tmp_path / "data" / "features.db",
        temp_dir=tmp_path / "temp",
        admin_api_token="real-secret",
        rate_limit_admin_per_minute=5,
        rate_limit_global_per_minute=100,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        for _ in range(5):
            r = client.get("/api/admin/features", headers={"Authorization": "Bearer wrong"})
            assert r.status_code == 403
        # 6th attempt from same IP must hit 429 brute-force throttle
        r_throttled = client.get("/api/admin/features", headers={"Authorization": "Bearer wrong"})
        assert r_throttled.status_code == 429
        assert r_throttled.headers.get("retry-after") is not None


def test_sqlite_backup_permissions_integrity_and_isolated_restore(tmp_path: Path) -> None:
    src_db = tmp_path / "features.db"
    conn = sqlite3.connect(str(src_db))
    conn.execute("CREATE TABLE features (key TEXT PRIMARY KEY, status TEXT)")
    conn.execute("INSERT INTO features VALUES ('youtube_video', 'enabled')")
    conn.commit()
    conn.close()

    backup_dir = tmp_path / "backups"
    out = backup_sqlite(src_db, backup_dir, retention_days=30, verify_restore=True)
    assert out.is_file()
    assert out.stat().st_size > 0
    mode = os.stat(out).st_mode & 0o777
    assert mode == 0o600
    assert (os.stat(backup_dir).st_mode & 0o777) == 0o700
