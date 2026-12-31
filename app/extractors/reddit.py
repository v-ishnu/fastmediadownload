from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, urlunparse

import httpx

from app.core.errors import AccessRestrictedError, ExtractionError
from app.core.image_extractor import dedupe_image_urls, upgrade_image_url_ext
from app.core.security import resolve_safe_share_redirect, validate_public_url
from app.extractors.base import BasePlatformExtractor, ExtractedImageCollection
from app.schemas.media import ContentType, ImageAsset, Platform
from app.utils.helpers import sanitize_filename
from app.utils.validators import PLATFORM_ALLOWED_HOSTS

logger = logging.getLogger(__name__)

_RD_POST_ID_RE = re.compile(r"/(?:comments|gallery)/([A-Za-z0-9]+)", re.IGNORECASE)
_RD_SHARE_RE = re.compile(r"^/r/[^/]+/s/[A-Za-z0-9_-]+/?$", re.IGNORECASE)
_IMAGE_EXTS = {"jpg", "jpeg", "png", "webp", "gif"}


class RedditExtractor(BasePlatformExtractor):
    """
    Platform adapter for publicly accessible Reddit videos (with FFmpeg DASH
    video+audio merging via yt-dlp), image posts, GIFs, and multi-image galleries.
    """

    platform = Platform.REDDIT
    allow_multiple_entries = True

    def can_handle(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
        return host in PLATFORM_ALLOWED_HOSTS["reddit"]

    def _allowed_extractors(self) -> list[str]:
        return [r"(?i)^Reddit$"]

    def _strip_share_tracking(self, url: str) -> str:
        parsed = urlparse(url)
        return urlunparse((parsed.scheme, parsed.netloc, parsed.path or "/", "", "", ""))

    async def resolve_url(self, url: str, timeout: int = 10) -> str:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        path = parsed.path or "/"
        if host == "redd.it" or _RD_SHARE_RE.match(path):
            resolved = await resolve_safe_share_redirect(
                url,
                allowed_hosts=PLATFORM_ALLOWED_HOSTS["reddit"],
                max_redirects=5,
                timeout=min(float(timeout), 12.0),
            )
            cleaned = self._strip_share_tracking(resolved)
            logger.debug("Resolved Reddit share URL %s -> %s", url, cleaned)
            return cleaned
        return url

    def detect_content_type(self, url: str, info: Optional[Dict[str, Any]] = None) -> ContentType:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        path = (parsed.path or "").lower()
        if host == "i.redd.it":
            return ContentType.IMAGE
        if host == "v.redd.it":
            return ContentType.VIDEO
        if path.startswith("/gallery/"):
            return ContentType.ALBUM
        if info:
            formats = info.get("formats") or []
            if any(
                isinstance(f, dict) and f.get("vcodec") not in (None, "none")
                for f in formats
            ):
                return ContentType.VIDEO
        return ContentType.POST

    def _parse_reddit_post_json(self, post_url: str, data: Any) -> Optional[ExtractedImageCollection]:
        if not isinstance(data, list) or not data:
            return None
        children = ((data[0] or {}).get("data") or {}).get("children") or []
        if not children:
            return None
        post = (children[0] or {}).get("data") or {}
        if not isinstance(post, dict):
            return None

        title = str(post.get("title") or "Reddit Post").strip()[:200]
        post_id = str(post.get("id") or "reddit_post")
        author = str(post.get("author") or "").strip() or None
        urls: List[str] = []

        # 1. Reddit gallery posts (media_metadata + gallery_data)
        gallery_items = (post.get("gallery_data") or {}).get("items") or []
        media_meta = post.get("media_metadata") or {}
        if gallery_items and isinstance(media_meta, dict):
            for item in gallery_items:
                mid = item.get("media_id") if isinstance(item, dict) else None
                entry = media_meta.get(mid) if mid else None
                if not isinstance(entry, dict) or entry.get("status") != "valid":
                    continue
                src = (entry.get("s") or {})
                img_url = src.get("u") or src.get("gif")
                if isinstance(img_url, str) and img_url.startswith("http"):
                    urls.append(img_url.replace("&amp;", "&"))

        # 2. Direct single image / GIF URL (i.redd.it or direct image extension)
        if not urls:
            direct = post.get("url_overridden_by_dest") or post.get("url")
            if isinstance(direct, str) and direct.startswith("http"):
                d_parsed = urlparse(direct)
                d_host = (d_parsed.hostname or "").lower()
                d_ext = (d_parsed.path or "").rsplit(".", 1)[-1].lower()
                if d_host == "i.redd.it" or d_ext in _IMAGE_EXTS:
                    urls.append(direct.replace("&amp;", "&"))

        deduped = dedupe_image_urls(urls)
        if not deduped:
            return None

        assets = [
            ImageAsset(
                index=idx,
                media_id=f"{post_id}_{idx + 1}",
                url=img_url,
                filename=sanitize_filename(f"reddit_{post_id}_{idx + 1:02d}", ext=upgrade_image_url_ext(img_url, "jpg")),
                ext=upgrade_image_url_ext(img_url, "jpg"),
                resolution_note="Original publicly accessible Reddit image quality.",
            )
            for idx, img_url in enumerate(deduped[:30])
        ]
        ctype = ContentType.ALBUM if len(assets) > 1 else ContentType.IMAGE
        return ExtractedImageCollection(
            platform=Platform.REDDIT,
            content_type=ctype,
            source_url=post_url,
            media_id=post_id,
            title=title,
            uploader=author,
            images=assets,
        )

    async def extract_images(self, url: str, timeout: int = 15) -> Optional[ExtractedImageCollection]:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if host == "i.redd.it":
            ext = upgrade_image_url_ext(url, "jpg")
            stem = sanitize_filename(parsed.path.strip("/").split(".")[0] or "reddit_image", ext=ext)
            return ExtractedImageCollection(
                platform=Platform.REDDIT,
                content_type=ContentType.IMAGE,
                source_url=url,
                media_id=stem,
                title="Reddit Image",
                images=[
                    ImageAsset(
                        index=0,
                        media_id=stem,
                        url=url,
                        filename=stem,
                        ext=ext,
                        resolution_note="Direct i.redd.it image URL.",
                    )
                ],
            )

        post_id_match = _RD_POST_ID_RE.search(parsed.path or "")
        if not post_id_match:
            return None

        json_path = parsed.path.rstrip("/") + ".json"
        json_url = urlunparse(("https", "www.reddit.com", json_path, "", "", ""))
        validated_url, _h, _ips = await validate_public_url(json_url, allow_thumbnail_cdn=False)

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(min(float(timeout), 15.0), connect=5.0),
                follow_redirects=False,
                headers={"User-Agent": "fastmediadownload/1.0 (public media utility)"},
            ) as client:
                resp = await client.get(validated_url)
        except httpx.TimeoutException as exc:
            raise ExtractionError("Timed out while contacting Reddit.", status_code=504, code="extraction_timeout") from exc
        except httpx.HTTPError as exc:
            raise ExtractionError("Could not reach Reddit public metadata.", status_code=502, code="extraction_failed") from exc

        if resp.status_code in {401, 403}:
            raise AccessRestrictedError(
                "Reddit denied unauthenticated public access to this post. Only publicly accessible content is supported."
            )
        if resp.status_code == 404:
            raise ExtractionError("This Reddit post could not be found.", status_code=404, code="media_unavailable")
        if resp.status_code == 429:
            raise ExtractionError("Reddit temporarily rate-limited this request.", status_code=429, code="platform_rate_limited")
        if resp.status_code != 200:
            raise ExtractionError(
                f"Reddit returned HTTP {resp.status_code} while loading public metadata.",
                status_code=502,
                code="extraction_failed",
            )

        try:
            payload = resp.json()
        except ValueError as exc:
            raise ExtractionError("Reddit did not return valid JSON metadata.", status_code=502, code="extraction_failed") from exc

        collection = self._parse_reddit_post_json(url, payload)
        if not collection:
            raise ExtractionError(
                "No publicly downloadable image or gallery media was found in this Reddit post.",
                status_code=502,
                code="extraction_failed",
            )
        return collection
