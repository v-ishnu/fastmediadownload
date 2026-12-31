from __future__ import annotations

import ipaddress
import re
from typing import FrozenSet, Tuple
from urllib.parse import urlparse, urlunparse

from app.core.errors import InvalidURLError, SecurityBlockError

ALLOWED_SCHEMES: FrozenSet[str] = frozenset({"http", "https"})
ALLOWED_PORTS: FrozenSet[int] = frozenset({80, 443})

PLATFORM_ALLOWED_HOSTS: dict[str, FrozenSet[str]] = {
    "youtube": frozenset(
        {
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "music.youtube.com",
            "youtu.be",
            "youtube-nocookie.com",
            "www.youtube-nocookie.com",
        }
    ),
    "facebook": frozenset(
        {
            "facebook.com",
            "www.facebook.com",
            "m.facebook.com",
            "web.facebook.com",
            "fb.watch",
            "fb.com",
            "www.fb.com",
        }
    ),
    "instagram": frozenset(
        {
            "instagram.com",
            "www.instagram.com",
            "m.instagram.com",
        }
    ),
    "tiktok": frozenset(
        {
            "tiktok.com",
            "www.tiktok.com",
            "m.tiktok.com",
            "vm.tiktok.com",
            "vt.tiktok.com",
        }
    ),
    "twitter": frozenset(
        {
            "x.com",
            "www.x.com",
            "mobile.x.com",
            "twitter.com",
            "www.twitter.com",
            "mobile.twitter.com",
            "t.co",
        }
    ),
    "reddit": frozenset(
        {
            "reddit.com",
            "www.reddit.com",
            "old.reddit.com",
            "new.reddit.com",
            "m.reddit.com",
            "redd.it",
            "v.redd.it",
            "i.redd.it",
        }
    ),
    "pinterest": frozenset(
        {
            "pinterest.com",
            "www.pinterest.com",
            "api.pinterest.com",
            "in.pinterest.com",
            "uk.pinterest.com",
            "ca.pinterest.com",
            "au.pinterest.com",
            "de.pinterest.com",
            "fr.pinterest.com",
            "es.pinterest.com",
            "pin.it",
        }
    ),
}

# Strict CDN suffix allowlist for server-side thumbnail fetching
THUMBNAIL_ALLOWED_HOST_SUFFIXES: Tuple[str, ...] = (
    ".ytimg.com",
    "ytimg.com",
    ".ggpht.com",
    "ggpht.com",
    ".googleusercontent.com",
    ".fbcdn.net",
    "fbcdn.net",
    ".fbsbx.com",
    ".cdninstagram.com",
    "cdninstagram.com",
    ".instagram.com",
    "instagram.com",
    ".tiktokcdn.com",
    "tiktokcdn.com",
    ".tiktokcdn-us.com",
    ".tiktokcdn-eu.com",
    ".byteoversea.com",
    ".ibytedtos.com",
    ".muscdn.com",
    ".ttwstatic.com",
    ".tiktokv.com",
    ".twimg.com",
    "twimg.com",
    ".redd.it",
    "redd.it",
    ".redditmedia.com",
    ".pinimg.com",
    "pinimg.com",
)

_WHITESPACE_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f\s]")


def _is_ip_literal(hostname: str) -> bool:
    stripped = hostname.strip("[]")
    try:
        ipaddress.ip_address(stripped)
        return True
    except ValueError:
        return False


def validate_url_syntax(raw_url: str, *, allow_any_public_host: bool = False) -> Tuple[str, str]:
    """
    Validate URL syntax, scheme, port, credentials, and reject raw IP literals.
    Returns (normalized_url, lowercase_hostname).
    """
    if not raw_url or not isinstance(raw_url, str):
        raise InvalidURLError("Please provide a valid URL.")

    url = raw_url.strip()
    if len(url) > 2048:
        raise InvalidURLError("URL exceeds maximum allowed length.")
    if _WHITESPACE_CONTROL_RE.search(url):
        raise InvalidURLError("URL contains invalid whitespace or control characters.")

    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ALLOWED_SCHEMES:
        raise SecurityBlockError("Only http and https URLs are allowed.")

    if parsed.username is not None or parsed.password is not None:
        raise SecurityBlockError("URLs with embedded credentials are not allowed.")

    hostname = (parsed.hostname or "").lower().rstrip(".")
    if not hostname or "." not in hostname:
        raise InvalidURLError("URL must contain a valid domain name.")

    if _is_ip_literal(hostname):
        raise SecurityBlockError("Direct IP address URLs are not allowed.")

    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(
        (".local", ".internal", ".localhost")
    ):
        raise SecurityBlockError("Local or internal hostnames are not allowed.")

    try:
        port = parsed.port
    except ValueError as exc:
        raise InvalidURLError("URL contains an invalid port.") from exc

    if port is not None and port not in ALLOWED_PORTS:
        raise SecurityBlockError("Non-standard ports are not allowed.")

    if not allow_any_public_host and not is_allowed_platform_host(hostname):
        raise InvalidURLError(
            "Unsupported domain. Only public YouTube, Facebook, Instagram, TikTok, Twitter/X, Reddit, and Pinterest URLs are supported."
        )

    # Upgrade to clean canonical netloc without credentials
    netloc = hostname if port is None or (scheme == "http" and port == 80) or (scheme == "https" and port == 443) else f"{hostname}:{port}"
    normalized = urlunparse((scheme, netloc, parsed.path or "/", parsed.params, parsed.query, ""))
    return normalized, hostname


def is_allowed_platform_host(hostname: str) -> bool:
    host = hostname.lower().rstrip(".")
    for hosts in PLATFORM_ALLOWED_HOSTS.values():
        if host in hosts:
            return True
    return False


def is_allowed_thumbnail_host(hostname: str) -> bool:
    host = hostname.lower().rstrip(".")
    if _is_ip_literal(host):
        return False
    return any(host == suffix.lstrip(".") or host.endswith(suffix) for suffix in THUMBNAIL_ALLOWED_HOST_SUFFIXES)
