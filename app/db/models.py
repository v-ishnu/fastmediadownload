from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.dialects.mysql import DATETIME, MEDIUMTEXT
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


_UTC_DATETIME = DateTime().with_variant(DATETIME(fsp=6), "mysql")


class Base(DeclarativeBase):
    """Base declarative class for all FastMediaDownload MariaDB models."""


_MARIADB_TABLE_ARGS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


class FeatureModel(Base):
    __tablename__ = "features"
    __table_args__ = (_MARIADB_TABLE_ARGS,)

    # `key` is a reserved keyword in MariaDB/MySQL; SQLAlchemy quotes it automatically.
    key: Mapped[str] = mapped_column("key", String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    platform: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # Application-side status validation (avoid brittle DB ENUM migrations).
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="enabled")
    maintenance_message: Mapped[Optional[str]] = mapped_column(String(400), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(_UTC_DATETIME, nullable=False)
    updated_by: Mapped[str] = mapped_column(String(100), nullable=False, default="system")


class FeatureAuditLogModel(Base):
    __tablename__ = "feature_audit_logs"
    __table_args__ = (
        Index("idx_feature_audit_key", "feature_key", "id"),
        _MARIADB_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        primary_key=True,
        autoincrement=True,
    )
    feature_key: Mapped[str] = mapped_column(
        String(100),
        ForeignKey("features.key", name="fk_feature_audit_feature_key", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    old_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    old_message: Mapped[Optional[str]] = mapped_column(String(400), nullable=True)
    new_message: Mapped[Optional[str]] = mapped_column(String(400), nullable=True)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(_UTC_DATETIME, nullable=False)


class CmsPageModel(Base):
    __tablename__ = "cms_pages"
    __table_args__ = (_MARIADB_TABLE_ARGS,)

    slug: Mapped[str] = mapped_column(String(120), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text().with_variant(MEDIUMTEXT(), "mysql"), nullable=False)
    draft_title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    draft_description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    draft_content: Mapped[Optional[str]] = mapped_column(
        Text().with_variant(MEDIUMTEXT(), "mysql"), nullable=True
    )
    draft_seo_title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    draft_seo_description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    draft_canonical_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    seo_title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    seo_description: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    canonical_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    # Application-side status validation ('draft' / 'published').
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="published", index=True)
    created_at: Mapped[datetime] = mapped_column(_UTC_DATETIME, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(_UTC_DATETIME, nullable=False)
    updated_by: Mapped[str] = mapped_column(String(100), nullable=False, default="system")


class CmsPageAuditLogModel(Base):
    __tablename__ = "cms_page_audit_logs"
    __table_args__ = (
        Index("idx_cms_page_audit_slug", "slug", "id"),
        _MARIADB_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        primary_key=True,
        autoincrement=True,
    )
    slug: Mapped[str] = mapped_column(
        String(120),
        ForeignKey("cms_pages.slug", name="fk_cms_page_audit_slug", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(_UTC_DATETIME, nullable=False)
