from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.db.engine import (
    DatabaseConfigurationError,
    DatabaseConnectivityError,
    build_mariadb_url,
    verify_connection,
)


def test_mariadb_config_defaults_and_bounds() -> None:
    cfg = Settings(_env_file=None)
    assert cfg.db_host == "127.0.0.1"
    assert cfg.db_port == 3306
    assert cfg.db_name == "fastmediadownload"
    assert cfg.db_user == "fmd_app"
    assert cfg.db_pool_size == 5
    assert cfg.db_max_overflow == 5

    with pytest.raises(ValidationError):
        Settings(_env_file=None, db_port=99999)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, db_pool_size=0)


def test_build_mariadb_url_encodes_special_characters() -> None:
    cfg = Settings(
        _env_file=None,
        db_user="fmd@app",
        db_password="p@ss:word/1#2%3 space",
        db_name="fastmediadownload",
    )
    url = build_mariadb_url(cfg)
    assert url.startswith("mysql+pymysql://fmd%40app:p%40ss%3Aword%2F1%232%253+space@127.0.0.1:3306/")
    assert "charset=utf8mb4" in url


def test_build_mariadb_url_respects_docker_port_3307() -> None:
    cfg = Settings(
        _env_file=None,
        db_host="127.0.0.1",
        db_port=3307,
        db_user="fmd_app",
        db_password="dev_password",
    )
    url = build_mariadb_url(cfg)
    assert "@127.0.0.1:3307/fastmediadownload?charset=utf8mb4" in url


def test_build_mariadb_url_separates_migration_credentials() -> None:
    cfg = Settings(
        _env_file=None,
        db_user="fmd_app",
        db_password="runtime_secret",
        db_migration_user="fmd_migrator",
        db_migration_password="migration_secret",
    )
    assert "fmd_app:runtime_secret@" in build_mariadb_url(cfg, use_migration_credentials=False)
    assert "fmd_migrator:migration_secret@" in build_mariadb_url(cfg, use_migration_credentials=True)


def test_build_mariadb_url_rejects_missing_password() -> None:
    cfg = Settings(_env_file=None, db_password="")
    with pytest.raises(DatabaseConfigurationError, match="DB_PASSWORD"):
        build_mariadb_url(cfg)


def test_verify_connection_failure_hides_credentials() -> None:
    sqlalchemy = pytest.importorskip("sqlalchemy")

    class _BoomEngine:
        def connect(self):
            raise sqlalchemy.exc.OperationalError(
                "SELECT VERSION()",
                {},
                Exception("Access denied for 'fmd_app'@'127.0.0.1' using secret_pw_123"),
            )

    with pytest.raises(DatabaseConnectivityError) as exc_info:
        verify_connection(_BoomEngine())
    assert "secret_pw_123" not in str(exc_info.value)
