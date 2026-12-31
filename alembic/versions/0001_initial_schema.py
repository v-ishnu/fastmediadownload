"""Initial MariaDB schema: features, feature_audit_logs, cms_pages, cms_page_audit_logs.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-31
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "features",
        sa.Column("key", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("platform", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="enabled"),
        sa.Column("maintenance_message", sa.String(length=400), nullable=True),
        sa.Column("updated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_by", sa.String(length=100), nullable=False, server_default="system"),
        sa.PrimaryKeyConstraint("key"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index("ix_features_platform", "features", ["platform"], unique=False)

    op.create_table(
        "feature_audit_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("feature_key", sa.String(length=100), nullable=False),
        sa.Column("old_status", sa.String(length=32), nullable=False),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("old_message", sa.String(length=400), nullable=True),
        sa.Column("new_message", sa.String(length=400), nullable=True),
        sa.Column("actor", sa.String(length=100), nullable=False),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.ForeignKeyConstraint(
            ["feature_key"],
            ["features.key"],
            name="fk_feature_audit_feature_key",
            onupdate="CASCADE",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index("idx_feature_audit_key", "feature_audit_logs", ["feature_key", "id"], unique=False)

    op.create_table(
        "cms_pages",
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("content", mysql.MEDIUMTEXT(), nullable=False),
        sa.Column("draft_title", sa.String(length=200), nullable=True),
        sa.Column("draft_description", sa.String(length=500), nullable=True),
        sa.Column("draft_content", mysql.MEDIUMTEXT(), nullable=True),
        sa.Column("draft_seo_title", sa.String(length=200), nullable=True),
        sa.Column("draft_seo_description", sa.String(length=500), nullable=True),
        sa.Column("draft_canonical_url", sa.String(length=500), nullable=True),
        sa.Column("seo_title", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("seo_description", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("canonical_url", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="published"),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_by", sa.String(length=100), nullable=False, server_default="system"),
        sa.PrimaryKeyConstraint("slug"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index("ix_cms_pages_status", "cms_pages", ["status"], unique=False)

    op.create_table(
        "cms_page_audit_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("actor", sa.String(length=100), nullable=False),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.ForeignKeyConstraint(
            ["slug"],
            ["cms_pages.slug"],
            name="fk_cms_page_audit_slug",
            onupdate="CASCADE",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index("idx_cms_page_audit_slug", "cms_page_audit_logs", ["slug", "id"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_cms_page_audit_slug", table_name="cms_page_audit_logs")
    op.drop_table("cms_page_audit_logs")
    op.drop_index("ix_cms_pages_status", table_name="cms_pages")
    op.drop_table("cms_pages")
    op.drop_index("idx_feature_audit_key", table_name="feature_audit_logs")
    op.drop_table("feature_audit_logs")
    op.drop_index("ix_features_platform", table_name="features")
    op.drop_table("features")
