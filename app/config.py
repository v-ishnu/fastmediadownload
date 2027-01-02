from __future__ import annotations

import shutil
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "fastmediadownload Downloader API"
    environment: str = "production"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"

    # Security / networking
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    trusted_proxies: str = "127.0.0.1,::1"

    # IP-based rate limits (requests per 60s window)
    rate_limit_inspect_per_minute: int = Field(default=30, ge=1, le=600)
    rate_limit_download_per_minute: int = Field(default=10, ge=1, le=120)
    rate_limit_poll_per_minute: int = Field(default=120, ge=10, le=1200)
    rate_limit_global_per_minute: int = Field(default=180, ge=10, le=2400)
    rate_limit_admin_per_minute: int = Field(default=30, ge=5, le=300)

    # Processing & resource limits
    max_concurrent_jobs: int = Field(default=3, ge=1, le=32)
    max_queue_size: int = Field(default=20, ge=1, le=200)
    max_file_size_mb: int = Field(default=2048, ge=1, le=10240)
    max_duration_seconds: int = Field(default=7200, ge=30, le=21600)
    max_thumbnail_size_mb: int = Field(default=10, ge=1, le=50)
    max_image_size_mb: int = Field(default=25, ge=1, le=100)
    max_image_count: int = Field(default=30, ge=1, le=100)
    max_zip_size_mb: int = Field(default=150, ge=10, le=1024)
    image_download_timeout_seconds: int = Field(default=20, ge=5, le=120)
    inspect_timeout_seconds: int = Field(default=35, ge=5, le=120)
    download_timeout_seconds: int = Field(default=300, ge=30, le=1800)
    ffmpeg_timeout_seconds: int = Field(default=180, ge=15, le=900)

    # Temporary storage & TTL cleanup (explicitly anchored to BACKEND_DIR to prevent CWD drift)
    temp_dir: Path = BACKEND_DIR / "temp"
    features_db_path: Path = BACKEND_DIR / "data" / "features.db"
    youtube_cookies_dir: Path = BACKEND_DIR / "data" / "secrets"
    youtube_cookies_max_bytes: int = Field(default=5242880, ge=1024, le=10485760)

    # Database backend selector ('sqlite' for rollback/unit tests, 'mariadb' for Stage 6 cutover)
    db_backend: str = Field(default="sqlite", pattern="^(sqlite|mariadb)$")

    # MariaDB 10.11.19 configuration (Stage 2 preparation; separate runtime vs migration credentials)
    db_host: str = "127.0.0.1"
    db_port: int = Field(default=3306, ge=1, le=65535)
    db_name: str = "fastmediadownload"
    db_user: str = "fmd_app"
    db_password: str = ""
    db_migration_user: str = ""
    db_migration_password: str = ""
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=5, ge=0, le=50)
    db_pool_timeout: int = Field(default=10, ge=1, le=60)
    db_pool_recycle: int = Field(default=1800, ge=60, le=7200)
    db_connect_timeout: int = Field(default=5, ge=1, le=60)
    db_read_timeout: int = Field(default=15, ge=1, le=120)
    db_write_timeout: int = Field(default=15, ge=1, le=120)
    admin_api_token: str = ""
    file_ttl_seconds: int = Field(default=600, ge=60, le=86400)
    thumbnail_ttl_seconds: int = Field(default=900, ge=60, le=86400)
    job_ttl_seconds: int = Field(default=900, ge=60, le=86400)
    cleanup_interval_seconds: int = Field(default=60, ge=10, le=3600)

    # Optional explicit binary paths (auto-detected from PATH if empty)
    ffmpeg_bin: str = ""
    ffprobe_bin: str = ""
    deno_bin: str = ""

    @field_validator("temp_dir", "features_db_path", "youtube_cookies_dir", mode="before")
    @classmethod
    def resolve_temp_dir(cls, value: str | Path) -> Path:
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = BACKEND_DIR / path
        return path.resolve()

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def max_thumbnail_size_bytes(self) -> int:
        return self.max_thumbnail_size_mb * 1024 * 1024

    @property
    def max_image_size_bytes(self) -> int:
        return self.max_image_size_mb * 1024 * 1024

    @property
    def max_zip_size_bytes(self) -> int:
        return self.max_zip_size_mb * 1024 * 1024

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def trusted_proxy_list(self) -> List[str]:
        return [p.strip() for p in self.trusted_proxies.split(",") if p.strip()]

    @property
    def resolved_ffmpeg(self) -> str | None:
        if self.ffmpeg_bin:
            return shutil.which(self.ffmpeg_bin) or (
                self.ffmpeg_bin if Path(self.ffmpeg_bin).is_file() else None
            )
        return shutil.which("ffmpeg")

    @property
    def resolved_ffprobe(self) -> str | None:
        if self.ffprobe_bin:
            return shutil.which(self.ffprobe_bin) or (
                self.ffprobe_bin if Path(self.ffprobe_bin).is_file() else None
            )
        return shutil.which("ffprobe")

    @property
    def resolved_deno(self) -> str | None:
        if self.deno_bin:
            return shutil.which(self.deno_bin) or (
                self.deno_bin if Path(self.deno_bin).is_file() else None
            )
        return shutil.which("deno")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.temp_dir.mkdir(parents=True, exist_ok=True)
    return settings
