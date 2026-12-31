from __future__ import annotations

import asyncio
import ipaddress
import socket
import time
from collections import defaultdict, deque
from typing import Deque, Dict, FrozenSet, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
from fastapi import Request

from app.config import Settings
from app.core.errors import AccessRestrictedError, RateLimitExceededError, SecurityBlockError
from app.utils.validators import is_allowed_thumbnail_host, validate_url_syntax


_NAT64_WELL_KNOWN_NETWORK = ipaddress.IPv6Network("64:ff9b::/96")


def _normalize_ip(ip_str: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    addr = ipaddress.ip_address(ip_str.strip())
    if isinstance(addr, ipaddress.IPv6Address):
        if addr.ipv4_mapped is not None:
            return addr.ipv4_mapped
        # Unwrap RFC 6052 well-known NAT64 prefix (64:ff9b::/96) so the underlying
        # IPv4 address is strictly evaluated against all public/private/loopback rules.
        if addr in _NAT64_WELL_KNOWN_NETWORK:
            return ipaddress.IPv4Address(int(addr) & 0xFFFFFFFF)
    return addr


def is_public_ip(ip_str: str) -> bool:
    """Return True strictly for globally routable public unicast IP addresses."""
    try:
        addr = _normalize_ip(ip_str)
    except ValueError:
        return False
    return bool(
        addr.is_global
        and not addr.is_private
        and not addr.is_loopback
        and not addr.is_link_local
        and not addr.is_multicast
        and not addr.is_reserved
        and not addr.is_unspecified
    )


def resolve_and_validate_host(hostname: str, port: int = 443) -> List[str]:
    """
    Resolve hostname via DNS and assert EVERY returned IP is globally routable.
    Protects against SSRF and private-IP DNS rebinding.
    """
    try:
        addrinfo = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SecurityBlockError(f"Could not resolve hostname '{hostname}'.") from exc

    ips: List[str] = []
    seen = set()
    for _family, _socktype, _proto, _canonname, sockaddr in addrinfo:
        ip_str = sockaddr[0]
        if ip_str in seen:
            continue
        seen.add(ip_str)
        if not is_public_ip(ip_str):
            raise SecurityBlockError("Target hostname resolves to a non-public IP address.")
        ips.append(ip_str)

    if not ips:
        raise SecurityBlockError("Target hostname resolved to no usable addresses.")
    return ips


async def validate_public_url(
    raw_url: str,
    *,
    allow_thumbnail_cdn: bool = False,
) -> Tuple[str, str, List[str]]:
    """
    Full SSRF validation pipeline:
    1. Syntax, scheme, credential, port, IP-literal, and domain allowlist validation
    2. Async DNS resolution verifying every returned IP is globally public
    Returns (normalized_url, hostname, resolved_public_ips).
    """
    normalized_url, hostname = validate_url_syntax(
        raw_url,
        allow_any_public_host=allow_thumbnail_cdn,
    )
    if allow_thumbnail_cdn and not is_allowed_thumbnail_host(hostname):
        raise SecurityBlockError("Thumbnail host is not on the permitted CDN allowlist.")

    parsed = urlparse(normalized_url)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    loop = asyncio.get_running_loop()
    resolved_ips = await loop.run_in_executor(None, resolve_and_validate_host, hostname, port)
    return normalized_url, hostname, resolved_ips


async def resolve_safe_share_redirect(
    raw_url: str,
    *,
    allowed_hosts: FrozenSet[str],
    max_redirects: int = 5,
    timeout: float = 10.0,
) -> str:
    """
    Safely resolve public short/share URL redirects (e.g. fb.watch, facebook.com/share/*,
    instagram.com/share/*, vm.tiktok.com, vt.tiktok.com) without blindly following
    arbitrary redirects. Validates scheme, domain allowlist, and public DNS resolution
    on every single hop.
    """
    current_url = raw_url
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(timeout, connect=5.0),
        follow_redirects=False,
        headers={
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    ) as client:
        for _ in range(max_redirects):
            normalized, hostname, _ips = await validate_public_url(
                current_url,
                allow_thumbnail_cdn=False,
            )
            if hostname not in allowed_hosts:
                raise SecurityBlockError(
                    "Redirect destination is outside the permitted platform domains."
                )

            try:
                resp = await client.head(normalized)
                if resp.status_code in {405, 403, 400}:
                    resp = await client.get(normalized)
            except httpx.HTTPError:
                # If the share endpoint cannot be pre-resolved, fall back to the validated URL
                return normalized

            if resp.status_code not in {301, 302, 303, 307, 308}:
                return normalized

            location = resp.headers.get("location")
            if not location:
                return normalized

            next_url = str(resp.url.join(location))
            next_parsed = urlparse(next_url)
            next_host = (next_parsed.hostname or "").lower().rstrip(".")
            next_path = (next_parsed.path or "").lower()

            if next_path.startswith(("/login", "/accounts/login", "/checkpoint/")):
                raise AccessRestrictedError(
                    "This link redirects to a login or verification page. Only publicly accessible content is supported."
                )

            if next_host not in allowed_hosts:
                raise SecurityBlockError(
                    "Share URL redirected to a domain outside the permitted platform allowlist."
                )

            next_norm, _nh, _nips = await validate_public_url(next_url, allow_thumbnail_cdn=False)
            if next_norm == normalized:
                return normalized
            current_url = next_norm

    return current_url


def _ip_in_networks(ip_str: str, networks: Iterable[ipaddress.IPv4Network | ipaddress.IPv6Network]) -> bool:
    try:
        addr = _normalize_ip(ip_str)
    except ValueError:
        return False
    return any(addr in net for net in networks)


def get_client_ip(request: Request, trusted_proxies: List[str]) -> str:
    """
    Extract client IP safely. Only honors X-Forwarded-For / X-Real-IP when the
    immediate peer IP is explicitly listed in trusted_proxies.
    """
    peer_ip = request.client.host if request.client and request.client.host else "unknown"
    if peer_ip == "unknown" or not trusted_proxies:
        return peer_ip

    networks = []
    for entry in trusted_proxies:
        try:
            networks.append(ipaddress.ip_network(entry, strict=False))
        except ValueError:
            continue

    if not _ip_in_networks(peer_ip, networks):
        return peer_ip

    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        # Walk right-to-left skipping trusted proxies to find the originating client
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        for candidate in reversed(parts):
            try:
                _normalize_ip(candidate)
            except ValueError:
                continue
            if not _ip_in_networks(candidate, networks):
                return candidate
        if parts:
            return parts[0]

    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()

    return peer_ip


class SlidingWindowRateLimiter:
    """Thread/async-safe in-memory IP sliding-window rate limiter."""

    def __init__(self, window_seconds: int = 60) -> None:
        self.window_seconds = window_seconds
        self._buckets: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check(self, key: str, scope: str, limit: int) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        bucket_key = (scope, key)

        async with self._lock:
            dq = self._buckets[bucket_key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(self.window_seconds - (now - dq[0])) + 1)
                raise RateLimitExceededError(retry_after=retry_after)
            dq.append(now)

    async def prune(self) -> int:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        removed = 0
        async with self._lock:
            empty_keys = []
            for bucket_key, dq in self._buckets.items():
                while dq and dq[0] <= cutoff:
                    dq.popleft()
                    removed += 1
                if not dq:
                    empty_keys.append(bucket_key)
            for k in empty_keys:
                del self._buckets[k]
        return removed


class RateLimitService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.limiter = SlidingWindowRateLimiter(window_seconds=60)

    async def enforce(self, request: Request, scope: str) -> str:
        ip = get_client_ip(request, self.settings.trusted_proxy_list)
        # Global burst cap across all routes
        await self.limiter.check(ip, "global", self.settings.rate_limit_global_per_minute)

        limits = {
            "inspect": self.settings.rate_limit_inspect_per_minute,
            "download": self.settings.rate_limit_download_per_minute,
            "poll": self.settings.rate_limit_poll_per_minute,
            "admin": self.settings.rate_limit_admin_per_minute,
        }
        scope_limit = limits.get(scope, self.settings.rate_limit_poll_per_minute)
        await self.limiter.check(ip, scope, scope_limit)
        return ip
