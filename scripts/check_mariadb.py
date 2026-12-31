#!/usr/bin/env python3
"""Non-destructive MariaDB connectivity check (SELECT VERSION() only)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.db import (
    DatabaseConfigurationError,
    DatabaseConnectivityError,
    create_mariadb_engine,
    verify_connection,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify MariaDB connectivity without modifying data.")
    parser.add_argument(
        "--migration",
        action="store_true",
        help="Use DB_MIGRATION_USER / DB_MIGRATION_PASSWORD instead of runtime credentials.",
    )
    args = parser.parse_args()

    settings = get_settings()
    engine = None
    try:
        engine = create_mariadb_engine(settings, use_migration_credentials=args.migration)
        version = verify_connection(engine)
        print(f"MARIADB_OK version={version or 'unknown'} host={settings.db_host} port={settings.db_port} db={settings.db_name}")
        return 0
    except (DatabaseConfigurationError, DatabaseConnectivityError) as exc:
        print(f"MARIADB_ERROR {exc}", file=sys.stderr)
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
