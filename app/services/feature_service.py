from __future__ import annotations

import logging
import sqlite3
import threading
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.errors import AppError
from app.schemas.media import ContentType, ConversionType, Platform


logger = logging.getLogger(__name__)


class FeatureStatus(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    MAINTENANCE = "maintenance"


class FeatureUnavailableError(AppError):
    def __init__(
        self,
        *,
        feature_key: str,
        status: FeatureStatus,
        message: str,
    ) -> None:
        code = (
            "FEATURE_UNDER_DEVELOPMENT"
            if status == FeatureStatus.DISABLED
            else "FEATURE_MAINTENANCE"
        )
        super().__init__(
            message,
            status_code=503,
            code=code,
            details=None,
        )
        self.feature_key = feature_key
        self.feature_status = status


# Registry of REAL implemented features in FastMediaDownload
DEFAULT_FEATURES: List[Dict[str, str]] = [
    # YouTube
    {"key": "youtube_video", "name": "YouTube Video Download", "description": "Inspect and download public YouTube videos.", "platform": "youtube"},
    {"key": "youtube_shorts", "name": "YouTube Shorts Download", "description": "Download public vertical YouTube Shorts.", "platform": "youtube"},
    {"key": "youtube_thumbnail", "name": "YouTube Thumbnail Download", "description": "Preview and download YouTube video thumbnails.", "platform": "youtube"},
    {"key": "youtube_audio", "name": "YouTube Audio Download", "description": "Extract MP3 audio from public YouTube videos.", "platform": "youtube"},
    {"key": "youtube_mp4", "name": "YouTube to MP4", "description": "Convert and download YouTube videos as MP4.", "platform": "youtube"},
    # Facebook
    {"key": "facebook_video", "name": "Facebook Video Download", "description": "Download public Facebook videos and fb.watch links.", "platform": "facebook"},
    {"key": "facebook_reels", "name": "Facebook Reels Download", "description": "Download public Facebook Reels.", "platform": "facebook"},
    {"key": "facebook_post", "name": "Facebook Post Download", "description": "Inspect public Facebook posts and /share/p/ links.", "platform": "facebook"},
    {"key": "facebook_photo", "name": "Facebook Photo Download", "description": "Download public Facebook photos and albums.", "platform": "facebook"},
    {"key": "facebook_profile_picture", "name": "Facebook Profile Picture", "description": "Extract publicly exposed Facebook profile/page pictures.", "platform": "facebook"},
    {"key": "facebook_audio", "name": "Facebook Audio Download", "description": "Extract MP3 audio from public Facebook videos/Reels.", "platform": "facebook"},
    # Instagram
    {"key": "instagram_reels", "name": "Instagram Reels Download", "description": "Download public Instagram Reels.", "platform": "instagram"},
    {"key": "instagram_video", "name": "Instagram Video Download", "description": "Download public Instagram video and /tv/ posts.", "platform": "instagram"},
    {"key": "instagram_post", "name": "Instagram Post Download", "description": "Inspect public Instagram /p/ posts.", "platform": "instagram"},
    {"key": "instagram_photo", "name": "Instagram Photo Download", "description": "Download public Instagram single-photo posts.", "platform": "instagram"},
    {"key": "instagram_carousel", "name": "Instagram Carousel Download", "description": "Download Instagram carousels individually or as ZIP.", "platform": "instagram"},
    {"key": "instagram_profile_picture", "name": "Instagram Profile Picture", "description": "Download publicly exposed Instagram profile pictures.", "platform": "instagram"},
    {"key": "instagram_audio", "name": "Instagram Audio Download", "description": "Extract MP3 audio from public Instagram Reels/videos.", "platform": "instagram"},
    # TikTok
    {"key": "tiktok_video", "name": "TikTok Video Download", "description": "Download public TikTok videos and short links.", "platform": "tiktok"},
    {"key": "tiktok_photo", "name": "TikTok Photo Download", "description": "Download public TikTok photo-mode posts.", "platform": "tiktok"},
    {"key": "tiktok_slideshow", "name": "TikTok Slideshow Download", "description": "Download TikTok slideshows individually or as ZIP.", "platform": "tiktok"},
    {"key": "tiktok_profile_picture", "name": "TikTok Profile Picture", "description": "Download publicly accessible TikTok creator avatars.", "platform": "tiktok"},
    {"key": "tiktok_audio", "name": "TikTok Audio Download", "description": "Extract MP3 audio from public TikTok videos.", "platform": "tiktok"},
    # Twitter / X
    {"key": "twitter_video", "name": "Twitter/X Video Download", "description": "Download public Twitter/X video posts.", "platform": "twitter"},
    {"key": "twitter_image", "name": "Twitter/X Image Download", "description": "Download public Twitter/X image posts.", "platform": "twitter"},
    {"key": "twitter_gif", "name": "Twitter/X GIF Download", "description": "Download public Twitter/X GIF posts.", "platform": "twitter"},
    # Reddit
    {"key": "reddit_video", "name": "Reddit Video Download", "description": "Download public Reddit videos with merged FFmpeg audio.", "platform": "reddit"},
    {"key": "reddit_image", "name": "Reddit Image Download", "description": "Download public Reddit image posts.", "platform": "reddit"},
    {"key": "reddit_gallery", "name": "Reddit Gallery Download", "description": "Download public Reddit multi-image galleries.", "platform": "reddit"},
    {"key": "reddit_gif", "name": "Reddit GIF Download", "description": "Download public Reddit GIF posts.", "platform": "reddit"},
    # Pinterest
    {"key": "pinterest_video", "name": "Pinterest Video Download", "description": "Download public Pinterest video pins.", "platform": "pinterest"},
    {"key": "pinterest_image", "name": "Pinterest Image Download", "description": "Download public Pinterest image pins.", "platform": "pinterest"},
]


def resolve_feature_key(
    platform: Platform,
    content_type: ContentType,
    conversion: Optional[ConversionType] = None,
) -> Optional[str]:
    """Map an inspect/download request to its canonical feature registry key."""
    if conversion == ConversionType.MP3:
        return f"{platform.value}_audio"

    if platform == Platform.YOUTUBE:
        if content_type == ContentType.SHORTS:
            return "youtube_shorts"
        if content_type == ContentType.AUDIO:
            return "youtube_audio"
        if conversion == ConversionType.MP4:
            return "youtube_mp4"
        return "youtube_video"

    if platform == Platform.FACEBOOK:
        if content_type == ContentType.REEL:
            return "facebook_reels"
        if content_type in {ContentType.IMAGE, ContentType.ALBUM, ContentType.CAROUSEL}:
            return "facebook_photo"
        if content_type in {ContentType.PROFILE, ContentType.PROFILE_PICTURE, ContentType.COVER_PHOTO}:
            return "facebook_profile_picture"
        if content_type == ContentType.POST:
            return "facebook_post"
        return "facebook_video"

    if platform == Platform.INSTAGRAM:
        if content_type == ContentType.REEL:
            return "instagram_reels"
        if content_type == ContentType.AUDIO:
            return "instagram_audio"
        if content_type in {ContentType.PROFILE, ContentType.PROFILE_PICTURE}:
            return "instagram_profile_picture"
        if content_type == ContentType.CAROUSEL:
            return "instagram_carousel"
        if content_type == ContentType.IMAGE:
            return "instagram_photo"
        if content_type == ContentType.POST:
            return "instagram_post"
        return "instagram_video"

    if platform == Platform.TIKTOK:
        if content_type == ContentType.AUDIO:
            return "tiktok_audio"
        if content_type in {ContentType.PROFILE, ContentType.PROFILE_PICTURE}:
            return "tiktok_profile_picture"
        if content_type == ContentType.CAROUSEL:
            return "tiktok_slideshow"
        if content_type == ContentType.IMAGE:
            return "tiktok_photo"
        return "tiktok_video"

    if platform == Platform.TWITTER:
        if content_type == ContentType.IMAGE:
            return "twitter_image"
        return "twitter_video"

    if platform == Platform.REDDIT:
        if content_type == ContentType.ALBUM:
            return "reddit_gallery"
        if content_type == ContentType.IMAGE:
            return "reddit_image"
        return "reddit_video"

    if platform == Platform.PINTEREST:
        if content_type == ContentType.IMAGE:
            return "pinterest_image"
        return "pinterest_video"

    return None


def _dt_to_iso(value: Any) -> str:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc).isoformat()
        return value.astimezone(timezone.utc).isoformat()
    return str(value)


class FeatureService:
    """
    Feature availability registry with audit logging.
    Supports MariaDB via SQLAlchemy 2.x (session_factory) or SQLite fallback (db_path).
    Never dual-writes.
    """

    def __init__(self, db_path: Optional[Path] = None, *, session_factory: Any = None) -> None:
        self._session_factory = session_factory
        self._lock = threading.RLock()
        if session_factory is not None:
            self.db_path: Optional[Path] = None
            return
        if db_path is None:
            raise ValueError("FeatureService requires either db_path or session_factory.")
        self.db_path = db_path.resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            with self._connect() as conn:
                conn.execute("PRAGMA journal_mode=WAL;")
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS features (
                        key TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        description TEXT NOT NULL,
                        platform TEXT NOT NULL,
                        status TEXT NOT NULL CHECK (status IN ('enabled', 'disabled', 'maintenance')),
                        maintenance_message TEXT,
                        updated_at TEXT NOT NULL,
                        updated_by TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS feature_audit_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        feature_key TEXT NOT NULL,
                        old_status TEXT NOT NULL,
                        new_status TEXT NOT NULL,
                        old_message TEXT,
                        new_message TEXT,
                        actor TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_feature_audit_key ON feature_audit_logs(feature_key, id DESC)"
                )
                for feat in DEFAULT_FEATURES:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO features
                            (key, name, description, platform, status, maintenance_message, updated_at, updated_by)
                        VALUES (?, ?, ?, ?, 'enabled', NULL, ?, 'system_seed')
                        """,
                        (feat["key"], feat["name"], feat["description"], feat["platform"], now),
                    )
                conn.commit()

    def list_features(self, *, include_audit: bool = False) -> List[Dict[str, Any]]:
        if self._session_factory is not None:
            from sqlalchemy import select
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import FeatureModel

            try:
                with self._session_factory() as session:
                    rows = session.execute(
                        select(FeatureModel).order_by(FeatureModel.platform, FeatureModel.name)
                    ).scalars().all()
            except SQLAlchemyError as exc:
                logger.warning("MariaDB error reading features: %s", type(exc).__name__)
                raise AppError(
                    "Feature configuration database is temporarily unavailable.",
                    status_code=503,
                    code="feature_db_unavailable",
                ) from None
            items: List[Dict[str, Any]] = []
            for row in rows:
                item: Dict[str, Any] = {
                    "key": row.key,
                    "name": row.name,
                    "description": row.description,
                    "platform": row.platform,
                    "status": row.status,
                    "maintenance_message": row.maintenance_message,
                    "updated_at": _dt_to_iso(row.updated_at),
                }
                if include_audit:
                    item["updated_by"] = row.updated_by
                items.append(item)
            return items

        try:
            with self._lock:
                with self._connect() as conn:
                    rows = conn.execute(
                        "SELECT key, name, description, platform, status, maintenance_message, updated_at, updated_by "
                        "FROM features ORDER BY platform, name"
                    ).fetchall()
        except sqlite3.Error as exc:
            logger.exception("Failed to read features table: %s", exc)
            raise AppError(
                "Feature configuration database is temporarily unavailable.",
                status_code=503,
                code="feature_db_unavailable",
            ) from exc
        items = []
        for row in rows:
            item = {
                "key": row["key"],
                "name": row["name"],
                "description": row["description"],
                "platform": row["platform"],
                "status": row["status"],
                "maintenance_message": row["maintenance_message"],
                "updated_at": row["updated_at"],
            }
            if include_audit:
                item["updated_by"] = row["updated_by"]
            items.append(item)
        return items

    def list_audit_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(limit, 200))
        if self._session_factory is not None:
            from sqlalchemy import select
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import FeatureAuditLogModel

            try:
                with self._session_factory() as session:
                    rows = session.execute(
                        select(FeatureAuditLogModel)
                        .order_by(FeatureAuditLogModel.id.desc())
                        .limit(safe_limit)
                    ).scalars().all()
            except SQLAlchemyError as exc:
                logger.warning("MariaDB error reading feature_audit_logs: %s", type(exc).__name__)
                raise AppError(
                    "Feature configuration database is temporarily unavailable.",
                    status_code=503,
                    code="feature_db_unavailable",
                ) from None
            return [
                {
                    "id": r.id,
                    "feature_key": r.feature_key,
                    "old_status": r.old_status,
                    "new_status": r.new_status,
                    "old_message": r.old_message,
                    "new_message": r.new_message,
                    "actor": r.actor,
                    "created_at": _dt_to_iso(r.created_at),
                }
                for r in rows
            ]

        try:
            with self._lock:
                with self._connect() as conn:
                    rows = conn.execute(
                        "SELECT id, feature_key, old_status, new_status, old_message, new_message, actor, created_at "
                        "FROM feature_audit_logs ORDER BY id DESC LIMIT ?",
                        (safe_limit,),
                    ).fetchall()
        except sqlite3.Error as exc:
            logger.exception("Failed to read feature_audit_logs table: %s", exc)
            raise AppError(
                "Feature configuration database is temporarily unavailable.",
                status_code=503,
                code="feature_db_unavailable",
            ) from exc
        return [dict(r) for r in rows]

    def get_feature(self, key: str) -> Optional[Dict[str, Any]]:
        if self._session_factory is not None:
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import FeatureModel

            try:
                with self._session_factory() as session:
                    row = session.get(FeatureModel, key)
            except SQLAlchemyError as exc:
                logger.warning("MariaDB error querying feature key=%s: %s", key, type(exc).__name__)
                raise AppError(
                    "Feature configuration database is temporarily unavailable.",
                    status_code=503,
                    code="feature_db_unavailable",
                ) from None
            if not row:
                return None
            return {
                "key": row.key,
                "name": row.name,
                "description": row.description,
                "platform": row.platform,
                "status": row.status,
                "maintenance_message": row.maintenance_message,
                "updated_at": _dt_to_iso(row.updated_at),
                "updated_by": row.updated_by,
            }

        try:
            with self._lock:
                with self._connect() as conn:
                    row = conn.execute(
                        "SELECT key, name, description, platform, status, maintenance_message, updated_at, updated_by "
                        "FROM features WHERE key = ?",
                        (key,),
                    ).fetchone()
        except sqlite3.Error as exc:
            logger.exception("Failed to query feature key=%s: %s", key, exc)
            raise AppError(
                "Feature configuration database is temporarily unavailable.",
                status_code=503,
                code="feature_db_unavailable",
            ) from exc
        return dict(row) if row else None

    def update_feature(
        self,
        key: str,
        *,
        status: FeatureStatus,
        maintenance_message: Optional[str] = None,
        actor: str = "admin",
    ) -> Dict[str, Any]:
        cleaned_msg = maintenance_message.strip()[:400] if isinstance(maintenance_message, str) and maintenance_message.strip() else None
        if self._session_factory is not None:
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import FeatureAuditLogModel, FeatureModel

            now_dt = datetime.now(timezone.utc).replace(tzinfo=None)
            try:
                with self._session_factory() as session:
                    existing = session.get(FeatureModel, key)
                    if not existing:
                        raise AppError(f"Unknown feature key: {key}", status_code=404, code="feature_not_found")
                    old_status = existing.status
                    old_msg = existing.maintenance_message
                    existing.status = status.value
                    existing.maintenance_message = cleaned_msg
                    existing.updated_at = now_dt
                    existing.updated_by = actor
                    session.add(
                        FeatureAuditLogModel(
                            feature_key=key,
                            old_status=old_status,
                            new_status=status.value,
                            old_message=old_msg,
                            new_message=cleaned_msg,
                            actor=actor,
                            created_at=now_dt,
                        )
                    )
                    session.commit()
                    session.refresh(existing)
                    return {
                        "key": existing.key,
                        "name": existing.name,
                        "description": existing.description,
                        "platform": existing.platform,
                        "status": existing.status,
                        "maintenance_message": existing.maintenance_message,
                        "updated_at": _dt_to_iso(existing.updated_at),
                        "updated_by": existing.updated_by,
                    }
            except AppError:
                raise
            except SQLAlchemyError as exc:
                logger.warning("MariaDB error updating feature key=%s: %s", key, type(exc).__name__)
                raise AppError(
                    "Feature configuration database is temporarily unavailable.",
                    status_code=503,
                    code="feature_db_unavailable",
                ) from None

        now = datetime.now(timezone.utc).isoformat()
        try:
            with self._lock:
                with self._connect() as conn:
                    existing = conn.execute(
                        "SELECT key, status, maintenance_message FROM features WHERE key = ?",
                        (key,),
                    ).fetchone()
                    if not existing:
                        raise AppError(f"Unknown feature key: {key}", status_code=404, code="feature_not_found")
                    conn.execute(
                        """
                        UPDATE features
                        SET status = ?, maintenance_message = ?, updated_at = ?, updated_by = ?
                        WHERE key = ?
                        """,
                        (status.value, cleaned_msg, now, actor, key),
                    )
                    conn.execute(
                        """
                        INSERT INTO feature_audit_logs
                            (feature_key, old_status, new_status, old_message, new_message, actor, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            key,
                            existing["status"],
                            status.value,
                            existing["maintenance_message"],
                            cleaned_msg,
                            actor,
                            now,
                        ),
                    )
                    conn.commit()
                    updated = conn.execute(
                        "SELECT key, name, description, platform, status, maintenance_message, updated_at, updated_by "
                        "FROM features WHERE key = ?",
                        (key,),
                    ).fetchone()
        except sqlite3.Error as exc:
            logger.exception("Failed to update feature key=%s: %s", key, exc)
            raise AppError(
                "Feature configuration database is temporarily unavailable.",
                status_code=503,
                code="feature_db_unavailable",
            ) from exc
        return dict(updated)

    def assert_feature_enabled(self, key: Optional[str]) -> None:
        if not key:
            return
        feature = self.get_feature(key)
        if not feature:
            return
        status_val = feature["status"]
        if status_val == FeatureStatus.DISABLED.value:
            raise FeatureUnavailableError(
                feature_key=key,
                status=FeatureStatus.DISABLED,
                message="This feature is currently under development.",
            )
        if status_val == FeatureStatus.MAINTENANCE.value:
            msg = feature.get("maintenance_message") or "This feature is temporarily unavailable."
            raise FeatureUnavailableError(
                feature_key=key,
                status=FeatureStatus.MAINTENANCE,
                message=msg,
            )
