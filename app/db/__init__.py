"""MariaDB / SQLAlchemy 2.x database layer (Stage 2 preparation)."""
from app.db.engine import (
    DatabaseConfigurationError,
    DatabaseConnectivityError,
    build_mariadb_url,
    create_mariadb_engine,
    create_session_factory,
    verify_connection,
)

__all__ = [
    "DatabaseConfigurationError",
    "DatabaseConnectivityError",
    "build_mariadb_url",
    "create_mariadb_engine",
    "create_session_factory",
    "verify_connection",
]
