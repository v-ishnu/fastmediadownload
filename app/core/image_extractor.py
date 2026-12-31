from __future__ import annotations

import asyncio
import html
import json
import logging
import re
import struct
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.core.errors import AccessRestrictedError, ExtractionError, FileTooLargeError, SecurityBlockError
from app.core.security import validate_public_url
from app.core.storage import TempStorage
from app.utils.helpers import sanitize_filename

logger = logging.getLogger(__name__)

IMAGE_MIME_TO_EXT: Dict[str, str] = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
    "image/avif": "avif",
}

IMAGE_EXT_TO_MIME: Dict[str, str] = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "gif": "image/gif",
    "avif": "image/avif",
}

ALLOWED_IMAGE_EXTS: FrozenSet[str] = frozenset(IMAGE_EXT_TO_MIME.keys())

_BROWSER_LIKE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

_LOGIN_PATH_PREFIXES = ("/login", "/accounts/login", "/checkpoint/", "/challenge/")


def sniff_image_type(header: bytes) -> Optional[str]:
    """Detect image format strictly from magic bytes. Returns normalized ext or None."""
    if len(header) >= 3 and header[:3] == b"\xff\xd8\xff":
        return "jpg"
    if len(header) >= 8 and header[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if len(header) >= 6 and header[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    if len(header) >= 12 and header[4:8] == b"ftyp" and header[8:12] in (b"avif", b"avis"):
        return "avif"
    return None


def parse_image_dimensions(data: bytes) -> Tuple[Optional[int], Optional[int]]:
    """
    Pure-Python image dimension parser for PNG, GIF, WebP, and JPEG headers.
    Returns (width, height) or (None, None) if dimensions cannot be determined.
    """
    try:
        # PNG
        if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
            w, h = struct.unpack(">II", data[16:24])
            return (w, h) if w > 0 and h > 0 else (None, None)

        # GIF
        if len(data) >= 10 and data[:6] in (b"GIF87a", b"GIF89a"):
            w, h = struct.unpack("<HH", data[6:10])
            return (w, h) if w > 0 and h > 0 else (None, None)

        # WebP
        if len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            chunk = data[12:16]
            if chunk == b"VP8X" and len(data) >= 30:
                w = int.from_bytes(data[24:27], "little") + 1
                h = int.from_bytes(data[27:30], "little") + 1
                return (w, h) if w > 0 and h > 0 else (None, None)
            if chunk == b"VP8 " and len(data) >= 30:
                w, h = struct.unpack("<HH", data[26:30])
                w &= 0x3FFF
                h &= 0x3FFF
                return (w, h) if w > 0 and h > 0 else (None, None)
            if chunk == b"VP8L" and len(data) >= 25:
                bits = struct.unpack("<I", data[21:25])[0]
                w = (bits & 0x3FFF) + 1
                h = ((bits >> 14) & 0x3FFF) + 1
                return (w, h) if w > 0 and h > 0 else (None, None)

        # JPEG
        if len(data) >= 4 and data[:2] == b"\xff\xd8":
            i = 2
            n = len(data)
            while i < n - 1:
                if data[i] != 0xFF:
                    i += 1
                    continue
                while i < n and data[i] == 0xFF:
                    i += 1
                if i >= n:
                    break
                marker = data[i]
                i += 1
                if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                    continue
                if i + 2 > n:
                    break
                seg_len = struct.unpack(">H", data[i : i + 2])[0]
                if seg_len < 2 or i + seg_len > n:
                    break
                if marker in (0xC0, 0xC1, 0xC2) and seg_len >= 7:
                    h, w = struct.unpack(">HH", data[i + 3 : i + 7])
                    return (w, h) if w > 0 and h > 0 else (None, None)
                i += seg_len
    except (struct.error, ValueError):
        return None, None
    return None, None


def dedupe_image_urls(urls: Iterable[str]) -> List[str]:
    """Deduplicate image URLs while preserving original order."""
    seen: set[str] = set()
    result: List[str] = []
    for raw in urls:
        if not isinstance(raw, str):
            continue
        cleaned = html.unescape(raw).strip()
        if not cleaned.startswith(("https://", "http://")):
            continue
        if cleaned in seen:
            continue
        seen.add(cleaned)
        result.append(cleaned)
    return result


def upgrade_image_url_ext(url: str, fallback: str = "jpg") -> str:
    path = (urlparse(url).path or "").lower()
    for ext in ("jpeg", "jpg", "png", "webp", "gif", "avif"):
        if path.endswith(f".{ext}"):
            return "jpg" if ext == "jpeg" else ext
    return fallback


class _MetaTagParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.meta: Dict[str, List[str]] = {}
        self.title_parts: List[str] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = True
            return
        if t != "meta":
            return
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        key = (attr_map.get("property") or attr_map.get("name") or "").strip().lower()
        content = attr_map.get("content")
        if key and content:
            self.meta.setdefault(key, []).append(html.unescape(content.strip()))

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title and data:
            self.title_parts.append(data)


def extract_meta_tags(html_text: str) -> Tuple[Dict[str, List[str]], Optional[str]]:
    parser = _MetaTagParser()
    try:
        parser.feed(html_text)
    except Exception:  # noqa: BLE001
        pass
    title = html.unescape("".join(parser.title_parts)).strip() or None
    return parser.meta, title


def extract_script_json_by_id(html_text: str, script_id: str) -> Optional[Dict[str, Any]]:
    pattern = re.compile(
        rf'<script[^>]*id=["\']{re.escape(script_id)}["\'][^>]*>(.*?)</script>',
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(html_text)
    if not match:
        return None
    raw = match.group(1).strip()
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


def extract_json_ld_blocks(html_text: str) -> List[Dict[str, Any]]:
    pattern = re.compile(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        re.IGNORECASE | re.DOTALL,
    )
    blocks: List[Dict[str, Any]] = []
    for match in pattern.finditer(html_text):
        raw = html.unescape(match.group(1)).strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            blocks.append(data)
        elif isinstance(data, list):
            blocks.extend(item for item in data if isinstance(item, dict))
    return blocks


async def fetch_public_html(
    url: str,
    *,
    allowed_hosts: FrozenSet[str],
    timeout: float = 15.0,
    max_redirects: int = 5,
    max_bytes: int = 3 * 1024 * 1024,
    user_agent: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Fetch HTML from a public platform URL with strict SSRF checks, DNS validation,
    per-hop redirect allowlisting, size cap, and login-wall detection.
    Returns (final_url, html_text).
    """
    current_url = url
    headers = dict(_BROWSER_LIKE_HEADERS)
    if user_agent:
        headers["User-Agent"] = user_agent
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(timeout, connect=5.0),
        follow_redirects=False,
        headers=headers,
    ) as client:
        for _ in range(max_redirects + 1):
            normalized, hostname, _ips = await validate_public_url(
                current_url,
                allow_thumbnail_cdn=False,
            )
            if hostname not in allowed_hosts:
                raise SecurityBlockError("Target URL is outside the permitted platform domain allowlist.")

            try:
                async with client.stream("GET", normalized) as resp:
                    if resp.status_code in {301, 302, 303, 307, 308}:
                        location = resp.headers.get("location")
                        if not location:
                            raise ExtractionError("Received an incomplete redirect from the platform.")
                        next_url = str(resp.url.join(location))
                        next_parsed = urlparse(next_url)
                        next_path = (next_parsed.path or "").lower()
                        if any(next_path.startswith(p) for p in _LOGIN_PATH_PREFIXES):
                            raise AccessRestrictedError(
                                "This content requires logging in. Only publicly accessible media is supported.",
                            ) if False else ExtractionError(
                                "This content requires logging in. Only publicly accessible media is supported.",
                                status_code=403,
                                code="login_required",
                            )
                        next_host = (next_parsed.hostname or "").lower().rstrip(".")
                        if next_host not in allowed_hosts:
                            raise SecurityBlockError("Redirect destination is outside the permitted platform allowlist.")
                        current_url = next_url
                        continue

                    if resp.status_code in {401, 403}:
                        raise AccessRestrictedError(
                            "The platform denied public access to this page. Only publicly accessible content is supported."
                        )
                    if resp.status_code == 429:
                        raise ExtractionError(
                            "The platform temporarily rate-limited this request. Please try again later.",
                            status_code=429,
                            code="rate_limited",
                        )
                    if resp.status_code == 404:
                        raise ExtractionError(
                            "The requested public page could not be found.",
                            status_code=404,
                            code="media_unavailable",
                        )
                    if resp.status_code >= 400:
                        raise ExtractionError(
                            f"Platform returned HTTP {resp.status_code} while loading public metadata.",
                            status_code=502,
                            code="upstream_http_error",
                        )

                    raw_ct = (resp.headers.get("content-type") or "").lower()
                    if raw_ct and "html" not in raw_ct and "xhtml" not in raw_ct:
                        raise ExtractionError("Platform did not return a readable public HTML page.")

                    buf = bytearray()
                    async for chunk in resp.aiter_bytes(chunk_size=64 * 1024):
                        buf.extend(chunk)
                        if len(buf) > max_bytes:
                            break

                    encoding = resp.encoding or "utf-8"
                    text = buf.decode(encoding, errors="replace")
                    return normalized, text
            except httpx.TimeoutException as exc:
                raise ExtractionError(
                    "Timed out while contacting the platform. Please try again.",
                    status_code=504,
                    code="extraction_timeout",
                ) from exc
            except httpx.HTTPError as exc:
                raise ExtractionError(
                    "Temporary upstream error while contacting the platform. Please try again.",
                    status_code=502,
                    code="extraction_failed",
                ) from exc

    raise ExtractionError("Too many redirects while fetching public page metadata.")


async def stream_image_to_file(
    url: str,
    dest_path: Path,
    *,
    max_bytes: int = 25 * 1024 * 1024,
    timeout: float = 20.0,
    max_redirects: int = 4,
) -> Tuple[Path, str, str, Optional[int], Optional[int], int]:
    """
    Stream an image from an allowlisted public CDN directly to disk.
    Validates SSRF, redirect hops, MIME type, magic bytes, and file size cap.
    Returns (final_path, ext, mime_type, width, height, size_bytes).
    """
    current_url = url
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(timeout, connect=5.0),
        follow_redirects=False,
        headers={
            "User-Agent": _BROWSER_LIKE_HEADERS["User-Agent"],
            "Accept": "image/avif,image/webp,image/png,image/jpeg,image/gif,*/*;q=0.5",
        },
    ) as client:
        for _ in range(max_redirects + 1):
            validated_url, _host, _ips = await validate_public_url(
                current_url,
                allow_thumbnail_cdn=True,
            )
            async with client.stream("GET", validated_url) as resp:
                if resp.status_code in {301, 302, 303, 307, 308}:
                    location = resp.headers.get("location")
                    if not location:
                        raise ExtractionError("Image redirect missing Location header.")
                    current_url = str(resp.url.join(location))
                    continue

                if resp.status_code in {401, 403}:
                    raise AccessRestrictedError("Image resource denied public access.")
                if resp.status_code == 404:
                    raise ExtractionError("Image resource was not found.", status_code=404, code="media_unavailable")
                if resp.status_code != 200:
                    raise ExtractionError(
                        f"Could not download image (HTTP {resp.status_code}).",
                        status_code=502,
                        code="image_download_failed",
                    )

                raw_ct = (resp.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
                if raw_ct and raw_ct not in IMAGE_MIME_TO_EXT and raw_ct != "application/octet-stream":
                    raise ExtractionError(
                        f"Rejected non-image response content-type: {raw_ct}.",
                        status_code=400,
                        code="invalid_image_type",
                    )

                cl = resp.headers.get("content-length")
                if cl and cl.isdigit() and int(cl) > max_bytes:
                    raise FileTooLargeError("Image exceeds the maximum permitted file size.")

                header_buf = bytearray()
                total_bytes = 0
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                with open(dest_path, "wb") as fh:
                    async for chunk in resp.aiter_bytes(chunk_size=64 * 1024):
                        total_bytes += len(chunk)
                        if total_bytes > max_bytes:
                            fh.close()
                            dest_path.unlink(missing_ok=True)
                            raise FileTooLargeError("Image exceeds the maximum permitted file size.")
                        if len(header_buf) < 64 * 1024:
                            take = min(len(chunk), 64 * 1024 - len(header_buf))
                            header_buf.extend(chunk[:take])
                        fh.write(chunk)

                if total_bytes == 0:
                    dest_path.unlink(missing_ok=True)
                    raise ExtractionError("Downloaded image was empty.")

                sniffed_ext = sniff_image_type(bytes(header_buf[:32]))
                ct_ext = IMAGE_MIME_TO_EXT.get(raw_ct)
                ext = sniffed_ext or ct_ext
                if not ext:
                    dest_path.unlink(missing_ok=True)
                    raise ExtractionError(
                        "Downloaded file did not match a valid image signature.",
                        status_code=400,
                        code="invalid_image_signature",
                    )

                mime_type = IMAGE_EXT_TO_MIME.get(ext, "image/jpeg")
                width, height = parse_image_dimensions(bytes(header_buf))
                final_path = dest_path.with_suffix(f".{ext}")
                if final_path != dest_path:
                    await asyncio.to_thread(dest_path.replace, final_path)
                return final_path, ext, mime_type, width, height, total_bytes

    raise ExtractionError("Too many redirects while downloading image.")


async def fetch_and_cache_image_preview(
    url: Optional[str],
    storage: TempStorage,
    *,
    title: str = "image",
    max_bytes: int = 10 * 1024 * 1024,
    timeout: float = 12.0,
) -> Optional[Tuple[str, str, str, str, Optional[int], Optional[int], int]]:
    """
    Safely download and cache a preview image in TempStorage.
    Returns (token, preview_url, ext, mime_type, width, height, size_bytes) or None.
    """
    if not url:
        return None
    temp_dir = storage.base_dir / "thumbnails"
    temp_dir.mkdir(parents=True, exist_ok=True)
    import secrets

    tmp_path = temp_dir / f".tmp_{secrets.token_hex(8)}"
    try:
        final_path, ext, mime_type, width, height, size_bytes = await stream_image_to_file(
            url,
            tmp_path,
            max_bytes=max_bytes,
            timeout=timeout,
        )
        data = await asyncio.to_thread(final_path.read_bytes)
        final_path.unlink(missing_ok=True)
        safe_name = sanitize_filename(title)
        artifact = await storage.register_thumbnail(
            data,
            ext=ext,
            mime_type=mime_type,
            filename=safe_name,
        )
        return (
            artifact.token,
            f"/api/media/thumbnail/{artifact.token}",
            ext,
            mime_type,
            width,
            height,
            size_bytes,
        )
    except SecurityBlockError as exc:
        logger.warning("Blocked image preview fetch: %s", exc.message)
        tmp_path.unlink(missing_ok=True)
        return None
    except Exception as exc:  # noqa: BLE001
        logger.debug("Could not cache image preview for %s: %s", url, exc)
        tmp_path.unlink(missing_ok=True)
        return None
