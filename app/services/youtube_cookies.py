from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from app.core.errors import AppError

logger = logging.getLogger(__name__)

CookieFileStatus = Literal["uploaded", "missing", "invalid"]

COOKIE_FILENAME = "youtube_cookies.txt"
META_FILENAME = "youtube_cookies_meta.json"
MAX_AUDIT_LOGS = 50

ALLOWED_YOUTUBE_COOKIE_DOMAINS = (
    "youtube.com",
    "google.com",
    "youtu.be",
    "googlevideo.com",
    "ytimg.com",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_youtube_domain(domain: str) -> bool:
    cleaned = domain.strip().lower().lstrip(".")
    if cleaned.startswith("#httponly_"):
        cleaned = cleaned[len("#httponly_"):].lstrip(".")
    return any(cleaned == d or cleaned.endswith(f".{d}") for d in ALLOWED_YOUTUBE_COOKIE_DOMAINS)


def validate_netscape_cookies(raw_bytes: bytes, *, max_bytes: int) -> int:
    """
    Strictly validate a YouTube Netscape-format cookies.txt payload.

    Returns the count of valid YouTube/Google cookie rows found.
    NEVER includes raw cookie values, names, or file lines in raised error messages.
    """
    if not raw_bytes:
        raise AppError(
            "Cookie file is empty.",
            status_code=400,
            code="cookie_file_empty",
        )
    if len(raw_bytes) > max_bytes:
        raise AppError(
            f"Cookie file exceeds the maximum allowed size ({max_bytes} bytes).",
            status_code=413,
            code="cookie_file_too_large",
        )
    if b"\x00" in raw_bytes:
        raise AppError(
            "Cookie file appears to be binary or corrupted. Upload a UTF-8 Netscape cookies.txt file.",
            status_code=400,
            code="cookie_file_invalid_format",
        )

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise AppError(
            "Cookie file must be valid UTF-8 text in Netscape cookies.txt format.",
            status_code=400,
            code="cookie_file_invalid_encoding",
        ) from exc

    lines = text.splitlines()
    if not lines:
        raise AppError(
            "Cookie file is empty.",
            status_code=400,
            code="cookie_file_empty",
        )

    has_netscape_header = any(
        line.strip().lower().startswith(("# netscape http cookie file", "# http cookie file"))
        for line in lines[:5]
    )

    valid_rows = 0
    youtube_rows = 0
    malformed_rows = 0

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#") and not line.lower().startswith("#httponly_"):
            continue

        parts = raw_line.rstrip("\r\n").split("\t")
        if len(parts) != 7:
            malformed_rows += 1
            continue

        domain, include_subdomains, path, secure, expires, name, _value = parts
        if include_subdomains.upper() not in {"TRUE", "FALSE"}:
            malformed_rows += 1
            continue
        if secure.upper() not in {"TRUE", "FALSE"}:
            malformed_rows += 1
            continue
        if not path.startswith("/"):
            malformed_rows += 1
            continue
        try:
            int(expires)
        except ValueError:
            malformed_rows += 1
            continue
        if not domain.strip() or not name.strip():
            malformed_rows += 1
            continue

        valid_rows += 1
        if _is_youtube_domain(domain):
            youtube_rows += 1

    if valid_rows == 0:
        raise AppError(
            "Invalid cookie file format. Expected Netscape cookies.txt with 7 tab-separated columns.",
            status_code=400,
            code="cookie_file_invalid_format",
        )
    if not has_netscape_header and malformed_rows > 0:
        raise AppError(
            "Malformed cookie file. Missing Netscape header and contains invalid rows.",
            status_code=400,
            code="cookie_file_invalid_format",
        )
    if malformed_rows > valid_rows:
        raise AppError(
            "Cookie file contains too many malformed entries.",
            status_code=400,
            code="cookie_file_invalid_format",
        )
    if youtube_rows == 0:
        raise AppError(
            "No YouTube or Google domain cookies were found in the uploaded file.",
            status_code=400,
            code="cookie_file_no_youtube_cookies",
        )

    return youtube_rows


class YouTubeCookieManager:
    """
    Production-ready, YouTube-only runtime cookie manager.

    - Stores cookie file outside public directories with 0700 dir / 0600 file perms.
    - Never stores cookie contents in SQLite, MariaDB, API responses, or logs.
    - Uses POSIX atomic temp-file + fsync + os.replace() so active yt-dlp jobs
      reading the previous inode are never interrupted during replacement.
    - Stores only non-sensitive metadata & audit logs in META_FILENAME.
    """

    def __init__(self, secrets_dir: Path, *, max_bytes: int = 5_242_880) -> None:
        self.secrets_dir = secrets_dir.resolve()
        self.max_bytes = max_bytes
        self.cookie_path = (self.secrets_dir / COOKIE_FILENAME).resolve()
        self.meta_path = (self.secrets_dir / META_FILENAME).resolve()
        self._lock = threading.RLock()
        self._ensure_dir()

    def _ensure_dir(self) -> None:
        try:
            self.secrets_dir.mkdir(parents=True, exist_ok=True)
            os.chmod(self.secrets_dir, 0o700)
        except OSError as exc:
            logger.warning("Could not harden YouTube cookies directory permissions: %s", type(exc).__name__)

    def _assert_inside_secrets_dir(self, path: Path) -> Path:
        resolved = path.resolve()
        try:
            resolved.relative_to(self.secrets_dir)
        except ValueError as exc:
            raise AppError("Invalid cookie storage path.", status_code=500, code="cookie_storage_error") from exc
        return resolved

    def _default_meta(self) -> Dict[str, Any]:
        return {
            "enabled": False,
            "file_status": "missing",
            "file_size_bytes": None,
            "last_upload_at": None,
            "last_replaced_at": None,
            "last_validated_at": None,
            "last_error_category": None,
            "audit_logs": [],
        }

    def _read_meta(self) -> Dict[str, Any]:
        if not self.meta_path.is_file():
            return self._default_meta()
        try:
            raw = json.loads(self.meta_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return self._default_meta()
            meta = self._default_meta()
            meta.update(raw)
            if not isinstance(meta.get("audit_logs"), list):
                meta["audit_logs"] = []
            return meta
        except (OSError, json.JSONDecodeError):
            return self._default_meta()

    def _write_meta_atomic(self, meta: Dict[str, Any]) -> None:
        self._ensure_dir()
        target = self._assert_inside_secrets_dir(self.meta_path)
        payload = json.dumps(meta, indent=2, sort_keys=True).encode("utf-8")
        fd, tmp_name = tempfile.mkstemp(prefix=".yt_meta_", dir=str(self.secrets_dir))
        try:
            os.chmod(tmp_name, 0o600)
            with os.fdopen(fd, "wb") as fh:
                fh.write(payload)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_name, target)
            os.chmod(target, 0o600)
        except OSError as exc:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise AppError(
                "Failed to persist YouTube cookie configuration metadata.",
                status_code=500,
                code="cookie_storage_error",
            ) from exc

    def _append_audit(self, meta: Dict[str, Any], action: str, actor: str, detail: str) -> None:
        logs: List[Dict[str, str]] = list(meta.get("audit_logs") or [])
        logs.insert(
            0,
            {
                "action": action,
                "actor": actor,
                "timestamp": _now_iso(),
                "detail": detail,
            },
        )
        meta["audit_logs"] = logs[:MAX_AUDIT_LOGS]

    def _check_file_readable(self) -> tuple[bool, Optional[int], Optional[str]]:
        if not self.cookie_path.exists():
            return False, None, None
        try:
            size = self.cookie_path.stat().st_size
            with open(self.cookie_path, "rb") as fh:
                fh.read(1)
            if size <= 0:
                return False, 0, "invalid"
            return True, size, None
        except PermissionError:
            return False, None, "cookie_file_inaccessible"
        except OSError:
            return False, None, "cookie_file_inaccessible"

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            meta = self._read_meta()
            readable, actual_size, err = self._check_file_readable()
            file_status: CookieFileStatus
            if err == "invalid":
                file_status = "invalid"
            elif not self.cookie_path.exists():
                file_status = "missing"
            elif not readable:
                file_status = meta.get("file_status") or "uploaded"
            else:
                file_status = meta.get("file_status") if meta.get("file_status") == "invalid" else "uploaded"

            enabled = bool(meta.get("enabled"))
            configured_to_use = bool(enabled and file_status == "uploaded" and readable)
            last_error = meta.get("last_error_category")
            if err == "cookie_file_inaccessible":
                last_error = "cookie_file_inaccessible"

            return {
                "enabled": enabled,
                "file_status": file_status,
                "configured_to_use_cookies": configured_to_use,
                "file_size_bytes": actual_size if actual_size is not None else meta.get("file_size_bytes"),
                "max_upload_bytes": self.max_bytes,
                "last_upload_at": meta.get("last_upload_at"),
                "last_replaced_at": meta.get("last_replaced_at"),
                "last_validated_at": meta.get("last_validated_at"),
                "last_error_category": last_error,
                "audit_logs": list(meta.get("audit_logs") or []),
            }

    def upload_or_replace(self, raw_bytes: bytes, *, actor: str = "admin") -> Dict[str, Any]:
        validate_netscape_cookies(raw_bytes, max_bytes=self.max_bytes)

        with self._lock:
            self._ensure_dir()
            target = self._assert_inside_secrets_dir(self.cookie_path)
            is_replacement = target.exists()
            now = _now_iso()

            fd, tmp_name = tempfile.mkstemp(prefix=".yt_cookie_", dir=str(self.secrets_dir))
            try:
                os.chmod(tmp_name, 0o600)
                with os.fdopen(fd, "wb") as fh:
                    fh.write(raw_bytes)
                    fh.flush()
                    os.fsync(fh.fileno())
                os.replace(tmp_name, target)
                os.chmod(target, 0o600)
            except OSError as exc:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                logger.warning("Failed to write YouTube cookie file atomically: %s", type(exc).__name__)
                raise AppError(
                    "Failed to save YouTube cookie file due to a server filesystem error.",
                    status_code=500,
                    code="cookie_replacement_failed",
                ) from exc

            meta = self._read_meta()
            meta["enabled"] = True
            meta["file_status"] = "uploaded"
            meta["file_size_bytes"] = len(raw_bytes)
            meta["last_validated_at"] = now
            meta["last_error_category"] = None
            if is_replacement:
                meta["last_replaced_at"] = now
                if not meta.get("last_upload_at"):
                    meta["last_upload_at"] = now
                self._append_audit(meta, "replace", actor, f"Replaced active cookie file ({len(raw_bytes)} bytes).")
            else:
                meta["last_upload_at"] = now
                self._append_audit(meta, "upload", actor, f"Uploaded cookie file ({len(raw_bytes)} bytes).")

            self._write_meta_atomic(meta)
            logger.info("YouTube cookies %s by %s (%d bytes).", "replaced" if is_replacement else "uploaded", actor, len(raw_bytes))
            return self.get_status()

    def set_enabled(self, enabled: bool, *, actor: str = "admin") -> Dict[str, Any]:
        with self._lock:
            meta = self._read_meta()
            if enabled and not self.cookie_path.exists():
                raise AppError(
                    "Cannot enable YouTube cookies because no cookie file has been uploaded.",
                    status_code=400,
                    code="cookie_file_missing",
                )
            meta["enabled"] = bool(enabled)
            self._append_audit(
                meta,
                "enable" if enabled else "disable",
                actor,
                "Enabled YouTube cookie authentication." if enabled else "Disabled YouTube cookie authentication.",
            )
            self._write_meta_atomic(meta)
            logger.info("YouTube cookie authentication %s by %s.", "enabled" if enabled else "disabled", actor)
            return self.get_status()

    def remove(self, *, actor: str = "admin") -> Dict[str, Any]:
        with self._lock:
            target = self._assert_inside_secrets_dir(self.cookie_path)
            if target.exists():
                try:
                    size = target.stat().st_size
                    if size > 0:
                        with open(target, "r+b") as fh:
                            fh.write(b"\x00" * size)
                            fh.flush()
                            os.fsync(fh.fileno())
                except OSError:
                    pass
                try:
                    target.unlink(missing_ok=True)
                except OSError as exc:
                    raise AppError(
                        "Failed to remove YouTube cookie file.",
                        status_code=500,
                        code="cookie_delete_failed",
                    ) from exc

            meta = self._read_meta()
            meta["enabled"] = False
            meta["file_status"] = "missing"
            meta["file_size_bytes"] = None
            meta["last_error_category"] = None
            self._append_audit(meta, "remove", actor, "Removed YouTube cookie file and disabled cookie authentication.")
            self._write_meta_atomic(meta)
            logger.info("YouTube cookies removed by %s.", actor)
            return self.get_status()

    def resolve_active_cookiefile(self) -> Optional[str]:
        with self._lock:
            meta = self._read_meta()
            if not meta.get("enabled"):
                return None
            if not self.cookie_path.exists():
                return None
            readable, _size, err = self._check_file_readable()
            if not readable:
                self.record_error_category(err or "cookie_file_inaccessible")
                return None
            return str(self.cookie_path)

    def record_error_category(self, category: Optional[str]) -> None:
        with self._lock:
            meta = self._read_meta()
            if meta.get("last_error_category") == category:
                return
            meta["last_error_category"] = category
            try:
                self._write_meta_atomic(meta)
            except AppError:
                pass
