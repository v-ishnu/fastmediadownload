from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

from app.core.errors import UnsupportedPlatformError
from app.schemas.media import ContentType, Platform
from app.utils.validators import PLATFORM_ALLOWED_HOSTS


@dataclass(frozen=True)
class DetectedURL:
    platform: Platform
    content_type: ContentType
    normalized_url: str
    hostname: str


_YT_SHORTS_RE = re.compile(r"^/shorts/([A-Za-z0-9_-]+)", re.IGNORECASE)
_YT_WATCH_RE = re.compile(r"^/(watch|live|embed|v)(/|$)", re.IGNORECASE)

_FB_REELS_RE = re.compile(r"^/reel(s)?/([A-Za-z0-9_-]+)", re.IGNORECASE)
_FB_VIDEO_RE = re.compile(r"^/(watch|video\.php|[^/]+/videos/\d+|share/v/|share/r/)", re.IGNORECASE)
_FB_COVER_RE = re.compile(r"^/([^/]+/cover|cover\.php)(/|$)", re.IGNORECASE)
_FB_PROFILE_PIC_RE = re.compile(r"^/([^/]+/picture|profile/picture)(/|$)", re.IGNORECASE)
_FB_ALBUM_RE = re.compile(r"^/(media/set/?|[^/]+/media/set/?|[^/]+/albums?/\d+|[^/]+/photos/?$)", re.IGNORECASE)
_FB_IMAGE_RE = re.compile(r"^/(photo(\.php|/)|[^/]+/photos/)", re.IGNORECASE)
_FB_POST_RE = re.compile(r"^/([^/]+/posts/|permalink\.php|story\.php|share/p/)", re.IGNORECASE)
_FB_PROFILE_PHP_RE = re.compile(r"^/profile\.php$", re.IGNORECASE)
_FB_SINGLE_SEG_RE = re.compile(r"^/([A-Za-z0-9._-]{2,100})/?$")
_FB_RESERVED_PATHS = frozenset(
    {
        "watch",
        "reel",
        "reels",
        "video.php",
        "photo",
        "photo.php",
        "photos",
        "share",
        "login",
        "login.php",
        "recover",
        "checkpoint",
        "help",
        "policies",
        "privacy",
        "terms",
        "settings",
        "marketplace",
        "groups",
        "events",
        "gaming",
        "friends",
        "memories",
        "messages",
        "notifications",
        "bookmarks",
        "pages",
        "ads",
        "business",
        "stories",
        "media",
        "permalink.php",
        "story.php",
        "profile.php",
        "sharer",
        "sharer.php",
    }
)

_IG_REEL_RE = re.compile(r"^/(reel|reels)/([A-Za-z0-9_-]+)", re.IGNORECASE)
_IG_SHARE_REEL_RE = re.compile(r"^/share/reel/([A-Za-z0-9_-]+)", re.IGNORECASE)
_IG_SHARE_POST_RE = re.compile(r"^/share/p/([A-Za-z0-9_-]+)", re.IGNORECASE)
_IG_POST_RE = re.compile(r"^/p/([A-Za-z0-9_-]+)", re.IGNORECASE)
_IG_AUDIO_RE = re.compile(r"^/reels/audio/([0-9]+)", re.IGNORECASE)
_IG_TV_RE = re.compile(r"^/tv/([A-Za-z0-9_-]+)", re.IGNORECASE)
_IG_PROFILE_RE = re.compile(r"^/([A-Za-z0-9._]{1,64})/?$")
_IG_RESERVED_PATHS = frozenset(
    {
        "p",
        "reel",
        "reels",
        "tv",
        "share",
        "stories",
        "explore",
        "accounts",
        "direct",
        "about",
        "help",
        "legal",
        "privacy",
        "terms",
        "press",
        "api",
        "developer",
        "developers",
        "directory",
        "topics",
        "tags",
        "locations",
        "audio",
        "settings",
        "login",
        "challenge",
    }
)

_TT_PHOTO_RE = re.compile(r"^/(@[^/]+/)?photo/(\d+)", re.IGNORECASE)
_TT_VIDEO_RE = re.compile(r"^/(@[^/]+/video/|video/|share/video/|embed/|v/|t/)", re.IGNORECASE)
_TT_AUDIO_RE = re.compile(r"^/music/", re.IGNORECASE)
_TT_PROFILE_RE = re.compile(r"^/@([A-Za-z0-9._]{1,64})/?$")

_TW_STATUS_RE = re.compile(r"^/[^/]+/status/(\d+)", re.IGNORECASE)
_RD_GALLERY_RE = re.compile(r"^/gallery/([A-Za-z0-9]+)", re.IGNORECASE)
_RD_COMMENTS_RE = re.compile(r"^/(r/[^/]+/)?comments/([A-Za-z0-9]+)", re.IGNORECASE)
_PIN_PIN_RE = re.compile(r"^/pin/(\d+)", re.IGNORECASE)


def detect_platform(url: str) -> Platform:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    for platform_key, allowed_hosts in PLATFORM_ALLOWED_HOSTS.items():
        if host in allowed_hosts:
            return Platform(platform_key)
    raise UnsupportedPlatformError(
        "Unsupported platform. Please submit a public YouTube, Facebook, Instagram, TikTok, Twitter/X, Reddit, or Pinterest URL."
    )


def detect_content_type(platform: Platform, url: str) -> ContentType:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    path = parsed.path or "/"
    query = parse_qs(parsed.query)

    if platform == Platform.YOUTUBE:
        if _YT_SHORTS_RE.match(path):
            return ContentType.SHORTS
        if host == "music.youtube.com":
            return ContentType.AUDIO
        if host == "youtu.be" or _YT_WATCH_RE.match(path) or "v" in query:
            return ContentType.VIDEO
        return ContentType.VIDEO

    if platform == Platform.FACEBOOK:
        if _FB_REELS_RE.match(path) or path.lower().startswith("/share/r/"):
            return ContentType.REEL
        if _FB_COVER_RE.match(path):
            return ContentType.COVER_PHOTO
        if _FB_PROFILE_PIC_RE.match(path):
            return ContentType.PROFILE_PICTURE
        if _FB_ALBUM_RE.match(path) or ("set" in query and path.lower().startswith("/media/set")):
            return ContentType.ALBUM
        if _FB_IMAGE_RE.match(path):
            return ContentType.IMAGE
        if host == "fb.watch" or _FB_VIDEO_RE.match(path) or "v" in query:
            return ContentType.VIDEO
        if _FB_POST_RE.match(path):
            return ContentType.POST
        if _FB_PROFILE_PHP_RE.match(path) and "id" in query:
            return ContentType.PROFILE
        m_fb_profile = _FB_SINGLE_SEG_RE.match(path)
        if m_fb_profile and m_fb_profile.group(1).lower() not in _FB_RESERVED_PATHS:
            return ContentType.PROFILE
        return ContentType.VIDEO

    if platform == Platform.INSTAGRAM:
        if _IG_AUDIO_RE.match(path):
            return ContentType.AUDIO
        if _IG_REEL_RE.match(path) or _IG_SHARE_REEL_RE.match(path):
            return ContentType.REEL
        if _IG_POST_RE.match(path) or _IG_SHARE_POST_RE.match(path):
            return ContentType.POST
        if _IG_TV_RE.match(path):
            return ContentType.VIDEO
        m_ig_profile = _IG_PROFILE_RE.match(path)
        if m_ig_profile and m_ig_profile.group(1).lower() not in _IG_RESERVED_PATHS:
            return ContentType.PROFILE
        return ContentType.POST

    if platform == Platform.TIKTOK:
        if _TT_PHOTO_RE.match(path):
            return ContentType.IMAGE
        if _TT_AUDIO_RE.match(path):
            return ContentType.AUDIO
        if _TT_PROFILE_RE.match(path):
            return ContentType.PROFILE
        if host in {"vm.tiktok.com", "vt.tiktok.com"} or _TT_VIDEO_RE.match(path):
            return ContentType.VIDEO
        return ContentType.VIDEO

    if platform == Platform.TWITTER:
        if _TW_STATUS_RE.match(path) or host == "t.co":
            return ContentType.POST
        return ContentType.POST

    if platform == Platform.REDDIT:
        if host == "i.redd.it":
            return ContentType.IMAGE
        if host == "v.redd.it":
            return ContentType.VIDEO
        if _RD_GALLERY_RE.match(path):
            return ContentType.ALBUM
        if host == "redd.it" or _RD_COMMENTS_RE.match(path):
            return ContentType.POST
        return ContentType.POST

    if platform == Platform.PINTEREST:
        if host == "pin.it" or _PIN_PIN_RE.match(path):
            return ContentType.POST
        return ContentType.POST

    return ContentType.VIDEO


def detect_url(normalized_url: str) -> DetectedURL:
    parsed = urlparse(normalized_url)
    host = (parsed.hostname or "").lower().rstrip(".")
    platform = detect_platform(normalized_url)
    content_type = detect_content_type(platform, normalized_url)
    return DetectedURL(
        platform=platform,
        content_type=content_type,
        normalized_url=normalized_url,
        hostname=host,
    )
