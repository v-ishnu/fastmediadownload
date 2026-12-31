from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import quote_plus

if TYPE_CHECKING:
    from app.config import Settings


class DatabaseConfigurationError(RuntimeError):
    """Raised when MariaDB configuration is missing or invalid."""


class DatabaseConnectivityError(RuntimeError):
    """Raised when MariaDB cannot be reached. Never embeds credentials."""


def build_mariadb_url(
    settings: "Settings",
    *,
    use_migration_credentials: bool = False,
) -> str:
    """
    Build a properly URL-encoded SQLAlchemy PyMySQL URL for MariaDB 10.11.19.
    Uses quote_plus so special characters (@, :, /, #, %) in passwords never break parsing.
    """
    host = (settings.db_host or "").strip()
    db_name = (settings.db_name or "").strip()
    user = (
        settings.db_migration_user.strip()
        if use_migration_credentials and settings.db_migration_user.strip()
        else (settings.db_user or "").strip()
    )
    password = (
        settings.db_migration_password
        if use_migration_credentials and settings.db_migration_user.strip()
        else settings.db_password
    )

    if not host:
        raise DatabaseConfigurationError("DB_HOST is required for MariaDB connections.")
    if not db_name:
        raise DatabaseConfigurationError("DB_NAME is required for MariaDB connections.")
    if not user:
        raise DatabaseConfigurationError("DB_USER is required for MariaDB connections.")
    if not password:
        raise DatabaseConfigurationError(
            "DB_PASSWORD (or DB_MIGRATION_PASSWORD) is required for MariaDB connections."
        )

    encoded_user = quote_plus(user)
    encoded_pass = quote_plus(password)
    encoded_db = quote_plus(db_name)
    return (
        f"mysql+pymysql://{encoded_user}:{encoded_pass}"
        f"@{host}:{int(settings.db_port)}/{encoded_db}?charset=utf8mb4"
    )


def create_mariadb_engine(
    settings: "Settings",
    *,
    use_migration_credentials: bool = False,
) -> Any:
    """
    Create a bounded SQLAlchemy 2.x Engine configured for MariaDB 10.11.19 (InnoDB, utf8mb4).
    Lazy import keeps Stage 2 compatible even before MariaDB drivers are installed in test envs.
    """
    try:
        from sqlalchemy import create_engine
    except ImportError as exc:
        raise DatabaseConfigurationError(
            "SQLAlchemy 2.x is not installed. Run: pip install -r requirements.txt"
        ) from exc

    url = build_mariadb_url(settings, use_migration_credentials=use_migration_credentials)
    connect_args = {
        "connect_timeout": int(settings.db_connect_timeout),
        "read_timeout": int(settings.db_read_timeout),
        "write_timeout": int(settings.db_write_timeout),
        "charset": "utf8mb4",
    }
    return create_engine(
        url,
        pool_size=int(settings.db_pool_size),
        max_overflow=int(settings.db_max_overflow),
        pool_timeout=int(settings.db_pool_timeout),
        pool_recycle=int(settings.db_pool_recycle),
        pool_pre_ping=True,
        future=True,
        connect_args=connect_args,
    )


def create_session_factory(engine: Any) -> Any:
    """Create a SQLAlchemy 2.x sessionmaker bound to the provided Engine."""
    try:
        from sqlalchemy.orm import sessionmaker
    except ImportError as exc:
        raise DatabaseConfigurationError(
            "SQLAlchemy 2.x is not installed. Run: pip install -r requirements.txt"
        ) from exc
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def verify_connection(engine: Any) -> Optional[str]:
    """
    Execute a non-destructive `SELECT VERSION()` ping against MariaDB.
    Raises DatabaseConnectivityError without exposing passwords or DSNs.
    """
    try:
        from sqlalchemy import text
        from sqlalchemy.exc import SQLAlchemyError
    except ImportError as exc:
        raise DatabaseConfigurationError(
            "SQLAlchemy 2.x is not installed. Run: pip install -r requirements.txt"
        ) from exc

    try:
        with engine.connect() as conn:
            row = conn.execute(text("SELECT VERSION()")).fetchone()
            return str(row[0]) if row else None
    except SQLAlchemyError as exc:
        raise DatabaseConnectivityError(
            f"Unable to connect to MariaDB ({type(exc).__name__})."
        ) from None
