#!/usr/bin/env python3
"""
Idempotent SQLite -> MariaDB 10.11.19 data migration & reconciliation utility.
Reads ONLY the authoritative SQLite DB (read-only URI mode) and writes to MariaDB
using SQLAlchemy 2.x with dedicated migration credentials.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.engine import create_mariadb_engine
from app.db.models import (
    CmsPageAuditLogModel,
    CmsPageModel,
    FeatureAuditLogModel,
    FeatureModel,
)


def _parse_utc_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    s = str(value).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _read_sqlite_readonly(sqlite_path: Path) -> Dict[str, List[Dict[str, Any]]]:
    uri = f"file:{sqlite_path.resolve()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        data: Dict[str, List[Dict[str, Any]]] = {}
        for table, order_by in [
            ("features", "`key` ASC"),
            ("feature_audit_logs", "id ASC"),
            ("cms_pages", "slug ASC"),
            ("cms_page_audit_logs", "id ASC"),
        ]:
            rows = conn.execute(f"SELECT * FROM {table} ORDER BY {order_by}").fetchall()
            data[table] = [dict(r) for r in rows]
        return data
    finally:
        conn.close()


def _compare_val(src: Any, dst: Any, is_dt: bool = False) -> bool:
    if src is None and dst is None:
        return True
    if is_dt:
        if src is None or dst is None:
            return False
        return _parse_utc_dt(src) == _parse_utc_dt(dst)
    return src == dst


def migrate(sqlite_path: Path, *, dry_run: bool = True) -> int:
    src = _read_sqlite_readonly(sqlite_path)
    settings = get_settings()
    engine = create_mariadb_engine(settings, use_migration_credentials=True)

    conflicts = 0
    mode_label = "DRY_RUN" if dry_run else "LIVE_IMPORT"
    print(f"=== MIGRATION MODE: {mode_label} | SOURCE: {sqlite_path.resolve()} ===")

    try:
        with Session(engine) as session:
            # Dependency order: parents first, audit logs second.
            plan = [
                ("features", FeatureModel, "key", ["name", "description", "platform", "status", "maintenance_message", "updated_at", "updated_by"], {"updated_at"}),
                ("feature_audit_logs", FeatureAuditLogModel, "id", ["feature_key", "old_status", "new_status", "old_message", "new_message", "actor", "created_at"], {"created_at"}),
                ("cms_pages", CmsPageModel, "slug", ["title", "description", "content", "draft_title", "draft_description", "draft_content", "draft_seo_title", "draft_seo_description", "draft_canonical_url", "seo_title", "seo_description", "canonical_url", "status", "created_at", "updated_at", "updated_by"], {"created_at", "updated_at"}),
                ("cms_page_audit_logs", CmsPageAuditLogModel, "id", ["slug", "action", "actor", "created_at"], {"created_at"}),
            ]

            for table, model, pk_col, compare_cols, dt_cols in plan:
                src_rows = src[table]
                existing_objs = {getattr(o, pk_col): o for o in session.execute(select(model)).scalars().all()}
                to_insert = 0
                identical = 0
                table_conflicts = 0

                for row in src_rows:
                    pk = row[pk_col]
                    if pk in existing_objs:
                        dst_obj = existing_objs[pk]
                        mismatches = [
                            c for c in compare_cols
                            if not _compare_val(row.get(c), getattr(dst_obj, c), is_dt=(c in dt_cols))
                        ]
                        if mismatches:
                            table_conflicts += 1
                            conflicts += 1
                            print(f"  CONFLICT {table}[{pk_col}={pk!r}]: differing columns={mismatches}")
                        else:
                            identical += 1
                        continue

                    to_insert += 1
                    if not dry_run:
                        kwargs: Dict[str, Any] = {pk_col: pk}
                        for c in compare_cols:
                            val = row.get(c)
                            if c in dt_cols and val is not None:
                                val = _parse_utc_dt(val)
                            kwargs[c] = val
                        session.add(model(**kwargs))

                print(
                    f"TABLE {table}: src={len(src_rows)} dst_existing={len(existing_objs)} "
                    f"to_insert={to_insert} identical={identical} conflicts={table_conflicts}"
                )

            if conflicts > 0:
                print(f"ABORTING: {conflicts} conflict(s) detected. Existing MariaDB rows were NOT overwritten.")
                session.rollback()
                return 2

            if dry_run:
                session.rollback()
                print("DRY_RUN_OK: Zero conflicts. No writes committed.")
            else:
                session.commit()
                print("IMPORT_OK: Transaction committed cleanly.")

            # Post-check destination counts
            for table, model, *_ in plan:
                dst_count = len(session.execute(select(model)).scalars().all())
                print(f"  VERIFY_COUNT {table}: dst={dst_count}")

        return 0
    finally:
        engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate authoritative SQLite DB to MariaDB 10.11.19.")
    parser.add_argument(
        "--sqlite",
        type=Path,
        default=BACKEND_DIR / "data" / "features.db",
        help="Path to authoritative source SQLite database.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and report planned inserts/conflicts without writing to MariaDB.",
    )
    args = parser.parse_args()
    return migrate(args.sqlite, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
