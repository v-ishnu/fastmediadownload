from __future__ import annotations

import html
import re
import sqlite3
import threading
from datetime import datetime, timezone
from enum import Enum
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

from app.core.errors import AppError

ALLOWED_TAGS: Set[str] = {
    "h1", "h2", "h3", "h4", "h5", "h6",
    "p", "br", "hr",
    "strong", "b", "em", "i", "u", "s",
    "blockquote", "code", "pre",
    "ul", "ol", "li",
    "a",
    "table", "thead", "tbody", "tr", "th", "td",
    "div", "span",
}
VOID_TAGS: Set[str] = {"br", "hr"}
DROP_CONTENT_TAGS: Set[str] = {"script", "style", "iframe", "object", "embed", "svg", "math", "noscript"}
ALLOWED_ALIGN_VALUES: Set[str] = {"left", "center", "right", "justify"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class PageStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sanitize_url(raw: str) -> Optional[str]:
    val = (raw or "").strip()
    if not val:
        return None
    # Reject control characters or whitespace tricks used in javascript: bypasses
    cleaned = re.sub(r"[\x00-\x20\x7f]+", "", val)
    lower = cleaned.lower()
    if lower.startswith(("/", "#", "mailto:")):
        return html.escape(val, quote=True)
    parsed = urlparse(cleaned)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return html.escape(val, quote=True)
    return None


def _sanitize_style(raw: str) -> Optional[str]:
    if not raw:
        return None
    for part in raw.split(";"):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        if k.strip().lower() == "text-align":
            align = v.strip().lower()
            if align in ALLOWED_ALIGN_VALUES:
                return f"text-align: {align}"
    return None


class _AllowlistHTMLSanitizer(HTMLParser):
    """Strict zero-dependency allowlist HTML sanitizer to prevent stored/reflected XSS."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._out: List[str] = []
        self._open_tags: List[str] = []
        self._drop_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in DROP_CONTENT_TAGS:
            self._drop_depth += 1
            return
        if self._drop_depth > 0 or t not in ALLOWED_TAGS:
            return

        safe_attrs: List[str] = []
        has_blank_target = False
        for attr_name, attr_val in attrs:
            name = (attr_name or "").lower().strip()
            val = attr_val or ""
            if name.startswith("on"):
                continue
            if t == "a" and name == "href":
                safe_href = _sanitize_url(val)
                if safe_href:
                    safe_attrs.append(f'href="{safe_href}"')
            elif t == "a" and name == "target" and val.strip().lower() == "_blank":
                safe_attrs.append('target="_blank"')
                has_blank_target = True
            elif name == "title":
                safe_attrs.append(f'title="{html.escape(val, quote=True)}"')
            elif t in {"td", "th"} and name in {"colspan", "rowspan"} and val.strip().isdigit():
                num = max(1, min(int(val.strip()), 20))
                safe_attrs.append(f'{name}="{num}"')
            elif name == "style":
                safe_style = _sanitize_style(val)
                if safe_style:
                    safe_attrs.append(f'style="{safe_style}"')

        if has_blank_target:
            safe_attrs.append('rel="noopener noreferrer"')

        attr_str = f" {' '.join(safe_attrs)}" if safe_attrs else ""
        if t in VOID_TAGS:
            self._out.append(f"<{t}{attr_str} />")
        else:
            self._out.append(f"<{t}{attr_str}>")
            self._open_tags.append(t)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in DROP_CONTENT_TAGS or self._drop_depth > 0:
            return
        if t in VOID_TAGS:
            self._out.append(f"<{t} />")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in DROP_CONTENT_TAGS:
            if self._drop_depth > 0:
                self._drop_depth -= 1
            return
        if self._drop_depth > 0 or t not in ALLOWED_TAGS or t in VOID_TAGS:
            return
        if t in self._open_tags:
            while self._open_tags:
                popped = self._open_tags.pop()
                self._out.append(f"</{popped}>")
                if popped == t:
                    break

    def handle_data(self, data: str) -> None:
        if self._drop_depth > 0:
            return
        self._out.append(html.escape(data, quote=False))

    def get_html(self) -> str:
        while self._open_tags:
            self._out.append(f"</{self._open_tags.pop()}>")
        return "".join(self._out).strip()


def sanitize_rich_html(raw_html: str) -> str:
    """Sanitize rich-text HTML strictly against ALLOWED_TAGS and safe attributes."""
    if not raw_html or not isinstance(raw_html, str):
        return ""
    parser = _AllowlistHTMLSanitizer()
    parser.feed(raw_html)
    parser.close()
    return parser.get_html()


# Exact verbatim migration of the 6 existing public pages — no fabricated legal text.
DEFAULT_PAGES: List[Dict[str, str]] = [
    {
        "slug": "about",
        "title": "About fastmediadownload",
        "description": "An independent, privacy-focused web utility for inspecting and saving publicly accessible media.",
        "seo_title": "About Us — fastmediadownload",
        "seo_description": "Learn about fastmediadownload, an independent utility for inspecting and saving publicly accessible media from YouTube, Facebook, Instagram, and TikTok.",
        "canonical_url": "/about",
        "content": (
            "<h2>What fastmediadownload Does</h2>"
            "<p>fastmediadownload helps users inspect real, publicly exposed video, audio, thumbnail, and image "
            "metadata from YouTube, Facebook, Instagram, and TikTok links without requiring an account or browser extension.</p>"
            "<h2>Independent Service</h2>"
            "<p>fastmediadownload is an independent tool and is not affiliated with, endorsed by, or sponsored by "
            "YouTube, Google, Facebook, Instagram, Meta, or TikTok. All platform names and trademarks belong to their respective owners.</p>"
            "<h2>Compliance &amp; Privacy</h2>"
            "<p>fastmediadownload does not bypass login walls, private account restrictions, DRM, or CAPTCHA gates. "
            "Temporary downloaded files are served using short-lived tokens and deleted automatically after expiration.</p>"
        ),
    },
    {
        "slug": "contact",
        "title": "Contact Us",
        "description": "Questions, bug reports, or copyright inquiries regarding fastmediadownload.",
        "seo_title": "Contact Us — fastmediadownload",
        "seo_description": "How to reach the site operator for support, feedback, or copyright inquiries.",
        "canonical_url": "/contact",
        "content": (
            "<h2>General &amp; Copyright Inquiries</h2>"
            "<p>fastmediadownload does not host user-uploaded media libraries or store permanent copies of third-party content. "
            "All downloads are generated transiently on request and deleted automatically.</p>"
            "<p>To configure a public contact email for your deployment, update this page with your verified operator email "
            "address before submitting the site for Google AdSense review.</p>"
            "<h2>Related Policies</h2>"
            "<p>Please review our <a href=\"/copyright\">Copyright &amp; DMCA Policy</a> and "
            "<a href=\"/privacy-policy\">Privacy Policy</a> for more details.</p>"
        ),
    },
    {
        "slug": "privacy-policy",
        "title": "Privacy Policy",
        "description": "How fastmediadownload processes requests, temporary files, and optional third-party services.",
        "seo_title": "Privacy Policy — fastmediadownload",
        "seo_description": "How fastmediadownload handles submitted URLs, temporary files, rate limiting, and optional advertising cookies.",
        "canonical_url": "/privacy-policy",
        "content": (
            "<h2>1. No Accounts Required</h2>"
            "<p>fastmediadownload does not require account creation, login credentials, or personal profiles to use the service. "
            "We do not request or collect social media passwords or cookies.</p>"
            "<h2>2. Temporary Processing &amp; Deletion</h2>"
            "<p>Submitted URLs are processed solely to inspect public metadata and prepare the requested download. "
            "Temporary media files and thumbnails are stored with random tokens and automatically deleted after a short expiration period.</p>"
            "<h2>3. Rate Limiting &amp; Operational Logs</h2>"
            "<p>Client IP addresses may be temporarily processed in memory for abuse prevention and rate limiting. "
            "Standard server logs exclude cookies, credentials, and private session data.</p>"
            "<h2>4. Advertising &amp; Cookies</h2>"
            "<p>If Google AdSense is enabled on this deployment, Google and its partners may use cookies to serve ads based on "
            "prior visits to this or other websites. Users can manage ad personalization settings in their Google Account or browser preferences.</p>"
        ),
    },
    {
        "slug": "terms-of-service",
        "title": "Terms of Service",
        "description": "By using fastmediadownload, you agree to the following terms and acceptable-use requirements.",
        "seo_title": "Terms of Service — fastmediadownload",
        "seo_description": "Terms governing acceptable use of fastmediadownload for inspecting and saving publicly accessible media.",
        "canonical_url": "/terms-of-service",
        "content": (
            "<h2>1. Permission &amp; Lawful Use</h2>"
            "<p>You may only use fastmediadownload to download content that you own, have created, or have explicit permission "
            "from the rights holder to save. Publicly accessible media may still be protected by copyright.</p>"
            "<h2>2. Prohibited Activities</h2>"
            "<p>You agree not to attempt to bypass platform authentication, DRM, or privacy controls, abuse server resources, "
            "submit malicious URLs, or use automated scraping against this service.</p>"
            "<h2>3. Service Availability</h2>"
            "<p>fastmediadownload is provided &ldquo;as is&rdquo; without warranties of uninterrupted availability. "
            "External platforms may restrict or change public metadata access at any time.</p>"
        ),
    },
    {
        "slug": "copyright",
        "title": "Copyright & DMCA Policy",
        "description": "Intellectual property notice and user responsibility statement.",
        "seo_title": "Copyright & DMCA Policy — fastmediadownload",
        "seo_description": "fastmediadownload respects intellectual property rights and does not host permanent copies of third-party media.",
        "canonical_url": "/copyright",
        "content": (
            "<h2>No Permanent Media Hosting</h2>"
            "<p>fastmediadownload does not host, archive, index, or redistribute copyrighted media libraries. "
            "Files requested by users are transiently processed from publicly accessible third-party URLs and automatically removed after expiry.</p>"
            "<h2>User Responsibility</h2>"
            "<p>Users are solely responsible for ensuring they hold the necessary rights or permission before downloading or reusing "
            "any media retrieved through this utility.</p>"
            "<h2>Rights-Holder Requests</h2>"
            "<p>If you believe this service is being misused to infringe your rights, please contact the site operator with the "
            "relevant URLs and proof of ownership so appropriate action can be taken.</p>"
        ),
    },
    {
        "slug": "disclaimer",
        "title": "Disclaimer",
        "description": "Important notices regarding platform independence and technical limitations.",
        "seo_title": "Disclaimer — fastmediadownload",
        "seo_description": "Independence notice and technical limitations for fastmediadownload.",
        "canonical_url": "/disclaimer",
        "content": (
            "<h2>Non-Affiliation Notice</h2>"
            "<p>fastmediadownload is an independent service and is not affiliated with, endorsed by, or connected to "
            "YouTube, Google, Facebook, Instagram, Meta, TikTok, or ByteDance.</p>"
            "<h2>Public Access Limitations</h2>"
            "<p>fastmediadownload does not guarantee that every URL can be inspected or downloaded. Platforms frequently restrict "
            "unauthenticated access, apply rate limits, or gate personal posts and private profiles behind login walls. "
            "fastmediadownload does not bypass those restrictions.</p>"
        ),
    },
]


def _dt_to_iso(value: Any) -> str:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc).isoformat()
        return value.astimezone(timezone.utc).isoformat()
    return str(value)


class PageService:
    """
    CMS page storage supporting MariaDB via SQLAlchemy 2.x (session_factory)
    or SQLite fallback (db_path). Never dual-writes.
    """

    def __init__(self, db_path: Optional[Path] = None, *, session_factory: Any = None) -> None:
        self._session_factory = session_factory
        self._lock = threading.Lock()
        if session_factory is not None:
            self.db_path: Optional[Path] = None
            return
        if db_path is None:
            raise ValueError("PageService requires either db_path or session_factory.")
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS cms_pages (
                        slug TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        description TEXT NOT NULL DEFAULT '',
                        content TEXT NOT NULL,
                        draft_title TEXT,
                        draft_description TEXT,
                        draft_content TEXT,
                        draft_seo_title TEXT,
                        draft_seo_description TEXT,
                        draft_canonical_url TEXT,
                        seo_title TEXT NOT NULL DEFAULT '',
                        seo_description TEXT NOT NULL DEFAULT '',
                        canonical_url TEXT,
                        status TEXT NOT NULL DEFAULT 'published',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        updated_by TEXT NOT NULL DEFAULT 'system'
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS cms_page_audit_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        slug TEXT NOT NULL,
                        action TEXT NOT NULL,
                        actor TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                now = _now_iso()
                for page in DEFAULT_PAGES:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO cms_pages (
                            slug, title, description, content,
                            seo_title, seo_description, canonical_url,
                            status, created_at, updated_at, updated_by
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'published', ?, ?, 'system')
                        """,
                        (
                            page["slug"],
                            page["title"],
                            page["description"],
                            sanitize_rich_html(page["content"]),
                            page["seo_title"],
                            page["seo_description"],
                            page["canonical_url"],
                            now,
                            now,
                        ),
                    )
                conn.commit()
            finally:
                conn.close()

    def _row_to_public(self, row: sqlite3.Row) -> dict:
        return {
            "slug": row["slug"],
            "title": row["title"],
            "description": row["description"],
            "content": row["content"],
            "seo_title": row["seo_title"],
            "seo_description": row["seo_description"],
            "canonical_url": row["canonical_url"],
            "status": row["status"],
            "updated_at": row["updated_at"],
        }

    def _row_to_admin(self, row: sqlite3.Row) -> dict:
        has_draft = row["draft_content"] is not None or row["draft_title"] is not None
        return {
            "slug": row["slug"],
            "title": row["title"],
            "description": row["description"],
            "content": row["content"],
            "seo_title": row["seo_title"],
            "seo_description": row["seo_description"],
            "canonical_url": row["canonical_url"],
            "has_draft": has_draft,
            "draft_title": row["draft_title"],
            "draft_description": row["draft_description"],
            "draft_content": row["draft_content"],
            "draft_seo_title": row["draft_seo_title"],
            "draft_seo_description": row["draft_seo_description"],
            "draft_canonical_url": row["draft_canonical_url"],
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "updated_by": row["updated_by"],
        }

    def _sa_to_public(self, row: Any) -> dict:
        return {
            "slug": row.slug,
            "title": row.title,
            "description": row.description,
            "content": row.content,
            "seo_title": row.seo_title,
            "seo_description": row.seo_description,
            "canonical_url": row.canonical_url,
            "status": row.status,
            "updated_at": _dt_to_iso(row.updated_at),
        }

    def _sa_to_admin(self, row: Any) -> dict:
        has_draft = row.draft_content is not None or row.draft_title is not None
        return {
            "slug": row.slug,
            "title": row.title,
            "description": row.description,
            "content": row.content,
            "seo_title": row.seo_title,
            "seo_description": row.seo_description,
            "canonical_url": row.canonical_url,
            "has_draft": has_draft,
            "draft_title": row.draft_title,
            "draft_description": row.draft_description,
            "draft_content": row.draft_content,
            "draft_seo_title": row.draft_seo_title,
            "draft_seo_description": row.draft_seo_description,
            "draft_canonical_url": row.draft_canonical_url,
            "status": row.status,
            "created_at": _dt_to_iso(row.created_at),
            "updated_at": _dt_to_iso(row.updated_at),
            "updated_by": row.updated_by,
        }

    def list_public_pages(self) -> List[dict]:
        if self._session_factory is not None:
            from sqlalchemy import select
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import CmsPageModel

            try:
                with self._session_factory() as session:
                    rows = session.execute(
                        select(CmsPageModel)
                        .where(CmsPageModel.status == "published")
                        .order_by(CmsPageModel.slug.asc())
                    ).scalars().all()
                    return [self._sa_to_public(r) for r in rows]
            except SQLAlchemyError:
                raise AppError("CMS database is temporarily unavailable.", status_code=503, code="cms_db_unavailable") from None

        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM cms_pages WHERE status = 'published' ORDER BY slug ASC"
                ).fetchall()
                return [self._row_to_public(r) for r in rows]
            finally:
                conn.close()

    def get_public_page(self, slug: str) -> dict:
        clean = (slug or "").strip().lower()
        if self._session_factory is not None:
            from sqlalchemy import select
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import CmsPageModel

            try:
                with self._session_factory() as session:
                    row = session.execute(
                        select(CmsPageModel).where(
                            CmsPageModel.slug == clean, CmsPageModel.status == "published"
                        )
                    ).scalar_one_or_none()
                    if not row:
                        raise AppError("Page not found.", status_code=404, code="page_not_found")
                    return self._sa_to_public(row)
            except AppError:
                raise
            except SQLAlchemyError:
                raise AppError("CMS database is temporarily unavailable.", status_code=503, code="cms_db_unavailable") from None

        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM cms_pages WHERE slug = ? AND status = 'published'",
                    (clean,),
                ).fetchone()
                if not row:
                    raise AppError("Page not found.", status_code=404, code="page_not_found")
                return self._row_to_public(row)
            finally:
                conn.close()

    def list_admin_pages(self) -> List[dict]:
        if self._session_factory is not None:
            from sqlalchemy import select
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import CmsPageModel

            try:
                with self._session_factory() as session:
                    rows = session.execute(select(CmsPageModel).order_by(CmsPageModel.slug.asc())).scalars().all()
                    return [self._sa_to_admin(r) for r in rows]
            except SQLAlchemyError:
                raise AppError("CMS database is temporarily unavailable.", status_code=503, code="cms_db_unavailable") from None

        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("SELECT * FROM cms_pages ORDER BY slug ASC").fetchall()
                return [self._row_to_admin(r) for r in rows]
            finally:
                conn.close()

    def get_admin_page(self, slug: str) -> dict:
        clean = (slug or "").strip().lower()
        if self._session_factory is not None:
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import CmsPageModel

            try:
                with self._session_factory() as session:
                    row = session.get(CmsPageModel, clean)
                    if not row:
                        raise AppError("Page not found.", status_code=404, code="page_not_found")
                    return self._sa_to_admin(row)
            except AppError:
                raise
            except SQLAlchemyError:
                raise AppError("CMS database is temporarily unavailable.", status_code=503, code="cms_db_unavailable") from None

        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM cms_pages WHERE slug = ?", (clean,)).fetchone()
                if not row:
                    raise AppError("Page not found.", status_code=404, code="page_not_found")
                return self._row_to_admin(row)
            finally:
                conn.close()

    def update_page(
        self,
        slug: str,
        *,
        title: str,
        description: str,
        content: str,
        seo_title: str,
        seo_description: str,
        canonical_url: Optional[str],
        mode: str,
        actor: str = "admin",
    ) -> dict:
        clean_slug = (slug or "").strip().lower()
        if not SLUG_RE.match(clean_slug):
            raise AppError("Invalid page slug.", status_code=400, code="invalid_slug")
        if mode not in {"draft", "publish"}:
            raise AppError("Invalid save mode. Expected 'draft' or 'publish'.", status_code=400, code="invalid_mode")

        clean_title = (title or "").strip()
        if not clean_title:
            raise AppError("Page title is required.", status_code=400, code="invalid_title")

        sanitized_html = sanitize_rich_html(content)
        clean_canonical = (canonical_url or "").strip() or None
        if clean_canonical:
            safe_canon = _sanitize_url(clean_canonical)
            if not safe_canon:
                raise AppError("Invalid canonical URL.", status_code=400, code="invalid_canonical_url")
            clean_canonical = safe_canon

        if self._session_factory is not None:
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import CmsPageAuditLogModel, CmsPageModel

            now_dt = datetime.now(timezone.utc).replace(tzinfo=None)
            try:
                with self._session_factory() as session:
                    existing = session.get(CmsPageModel, clean_slug)
                    if not existing:
                        raise AppError("Page not found.", status_code=404, code="page_not_found")
                    if mode == "draft":
                        existing.draft_title = clean_title
                        existing.draft_description = (description or "").strip()
                        existing.draft_content = sanitized_html
                        existing.draft_seo_title = (seo_title or "").strip()
                        existing.draft_seo_description = (seo_description or "").strip()
                        existing.draft_canonical_url = clean_canonical
                        action = "save_draft"
                    else:
                        existing.title = clean_title
                        existing.description = (description or "").strip()
                        existing.content = sanitized_html
                        existing.seo_title = (seo_title or "").strip()
                        existing.seo_description = (seo_description or "").strip()
                        existing.canonical_url = clean_canonical
                        existing.draft_title = None
                        existing.draft_description = None
                        existing.draft_content = None
                        existing.draft_seo_title = None
                        existing.draft_seo_description = None
                        existing.draft_canonical_url = None
                        existing.status = "published"
                        action = "publish"
                    existing.updated_at = now_dt
                    existing.updated_by = actor
                    session.add(
                        CmsPageAuditLogModel(
                            slug=clean_slug,
                            action=action,
                            actor=actor,
                            created_at=now_dt,
                        )
                    )
                    session.commit()
                    session.refresh(existing)
                    return self._sa_to_admin(existing)
            except AppError:
                raise
            except SQLAlchemyError:
                raise AppError("CMS database is temporarily unavailable.", status_code=503, code="cms_db_unavailable") from None

        now = _now_iso()
        with self._lock:
            conn = self._connect()
            try:
                existing = conn.execute("SELECT * FROM cms_pages WHERE slug = ?", (clean_slug,)).fetchone()
                if not existing:
                    raise AppError("Page not found.", status_code=404, code="page_not_found")

                if mode == "draft":
                    conn.execute(
                        """
                        UPDATE cms_pages
                        SET draft_title = ?, draft_description = ?, draft_content = ?,
                            draft_seo_title = ?, draft_seo_description = ?, draft_canonical_url = ?,
                            updated_at = ?, updated_by = ?
                        WHERE slug = ?
                        """,
                        (
                            clean_title,
                            (description or "").strip(),
                            sanitized_html,
                            (seo_title or "").strip(),
                            (seo_description or "").strip(),
                            clean_canonical,
                            now,
                            actor,
                            clean_slug,
                        ),
                    )
                    action = "save_draft"
                else:
                    conn.execute(
                        """
                        UPDATE cms_pages
                        SET title = ?, description = ?, content = ?,
                            seo_title = ?, seo_description = ?, canonical_url = ?,
                            draft_title = NULL, draft_description = NULL, draft_content = NULL,
                            draft_seo_title = NULL, draft_seo_description = NULL, draft_canonical_url = NULL,
                            status = 'published', updated_at = ?, updated_by = ?
                        WHERE slug = ?
                        """,
                        (
                            clean_title,
                            (description or "").strip(),
                            sanitized_html,
                            (seo_title or "").strip(),
                            (seo_description or "").strip(),
                            clean_canonical,
                            now,
                            actor,
                            clean_slug,
                        ),
                    )
                    action = "publish"

                conn.execute(
                    "INSERT INTO cms_page_audit_logs (slug, action, actor, created_at) VALUES (?, ?, ?, ?)",
                    (clean_slug, action, actor, now),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM cms_pages WHERE slug = ?", (clean_slug,)).fetchone()
                return self._row_to_admin(updated)
            finally:
                conn.close()

    def list_audit_logs(self, limit: int = 50) -> List[dict]:
        safe_limit = max(1, min(limit, 200))
        if self._session_factory is not None:
            from sqlalchemy import select
            from sqlalchemy.exc import SQLAlchemyError
            from app.db.models import CmsPageAuditLogModel

            try:
                with self._session_factory() as session:
                    rows = session.execute(
                        select(CmsPageAuditLogModel)
                        .order_by(CmsPageAuditLogModel.id.desc())
                        .limit(safe_limit)
                    ).scalars().all()
                    return [
                        {
                            "id": r.id,
                            "slug": r.slug,
                            "action": r.action,
                            "actor": r.actor,
                            "created_at": _dt_to_iso(r.created_at),
                        }
                        for r in rows
                    ]
            except SQLAlchemyError:
                raise AppError("CMS database is temporarily unavailable.", status_code=503, code="cms_db_unavailable") from None

        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT id, slug, action, actor, created_at FROM cms_page_audit_logs ORDER BY id DESC LIMIT ?",
                    (safe_limit,),
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()
