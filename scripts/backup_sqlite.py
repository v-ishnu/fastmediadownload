#!/usr/bin/env python3
"""Consistent SQLite backup, integrity check, retention pruning, and isolated restore test."""
from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path


def backup_sqlite(
    db_path: Path,
    backup_dir: Path,
    *,
    retention_days: int = 30,
    verify_restore: bool = True,
) -> Path:
    src_path = db_path.expanduser().resolve()
    if not src_path.is_file():
        raise FileNotFoundError(f"Source SQLite database not found: {src_path}")

    dst_dir = backup_dir.expanduser().resolve()
    dst_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(dst_dir, 0o700)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_file = dst_dir / f"{src_path.stem}_{timestamp}.db"

    src_conn = sqlite3.connect(str(src_path), timeout=30.0)
    dst_conn = sqlite3.connect(str(backup_file), timeout=30.0)
    try:
        src_conn.backup(dst_conn)
        integrity = dst_conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"SQLite backup integrity check failed: {integrity}")
    finally:
        dst_conn.close()
        src_conn.close()

    os.chmod(backup_file, 0o600)

    if verify_restore:
        tmp_dir = Path(tempfile.mkdtemp(prefix="fmd_restore_test_"))
        try:
            restored = tmp_dir / backup_file.name
            shutil.copy2(backup_file, restored)
            r_conn = sqlite3.connect(str(restored))
            try:
                r_check = r_conn.execute("PRAGMA integrity_check").fetchone()[0]
                if r_check != "ok":
                    raise RuntimeError(f"Isolated restore integrity check failed: {r_check}")
                tables = [
                    r[0]
                    for r in r_conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                ]
                if "features" not in tables:
                    raise RuntimeError(f"Restored DB missing expected 'features' table: {tables}")
            finally:
                r_conn.close()
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    # Prune backups older than retention_days
    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, retention_days))
    for old_file in dst_dir.glob(f"{src_path.stem}_*.db"):
        mtime = datetime.fromtimestamp(old_file.stat().st_mtime, tz=timezone.utc)
        if mtime < cutoff and old_file != backup_file:
            old_file.unlink(missing_ok=True)

    return backup_file


def main() -> int:
    backend_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Create a verified SQLite backup.")
    parser.add_argument(
        "--db",
        type=Path,
        default=backend_dir / "data" / "features.db",
        help="Path to source SQLite database.",
    )
    parser.add_argument(
        "--backup-dir",
        type=Path,
        default=backend_dir / "backups",
        help="Directory to store timestamped backups.",
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=30,
        help="Days to retain old backups (default: 30).",
    )
    parser.add_argument(
        "--no-restore-test",
        action="store_true",
        help="Skip isolated temp-directory restore test.",
    )
    args = parser.parse_args()
    out = backup_sqlite(
        args.db,
        args.backup_dir,
        retention_days=args.retention_days,
        verify_restore=not args.no_restore_test,
    )
    print(f"BACKUP_OK path={out} size_bytes={out.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
