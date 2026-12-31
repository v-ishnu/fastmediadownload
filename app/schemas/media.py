from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class Platform(str, Enum):
    YOUTUBE = "youtube"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    TWITTER = "twitter"
    REDDIT = "reddit"
    PINTEREST = "pinterest"


class ContentType(str, Enum):
    VIDEO = "video"
    SHORTS = "shorts"
    REEL = "reel"
    POST = "post"
    AUDIO = "audio"
    IMAGE = "image"
    CAROUSEL = "carousel"
    ALBUM = "album"
    PROFILE = "profile"
    PROFILE_PICTURE = "profile_picture"
    COVER_PHOTO = "cover_photo"


class ConversionType(str, Enum):
    ORIGINAL = "original"
    MP4 = "mp4"
    MP3 = "mp3"
    ZIP = "zip"


class MediaFormat(BaseModel):
    format_id: str
    ext: str
    label: str
    resolution: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None
    vcodec: Optional[str] = None
    acodec: Optional[str] = None
    abr_kbps: Optional[float] = None
    vbr_kbps: Optional[float] = None
    tbr_kbps: Optional[float] = None
    filesize_bytes: Optional[int] = None
    filesize_approx: bool = False
    has_video: bool = False
    has_audio: bool = False
    requires_merge: bool = False
    media_kind: str = "video"  # "video" | "audio" | "image"


class ResolutionOption(BaseModel):
    resolution: str
    height: int
    fps: Optional[float] = None
    best_format_id: str
    filesize_bytes: Optional[int] = None
    filesize_approx: bool = False
    ext: str
    requires_merge: bool = False


class AudioOption(BaseModel):
    format_id: str
    label: str
    ext: str
    conversion: ConversionType
    abr_kbps: Optional[float] = None
    acodec: Optional[str] = None
    filesize_bytes: Optional[int] = None
    filesize_approx: bool = False


class ThumbnailInfo(BaseModel):
    url: Optional[str] = None
    token: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None


class ImageAsset(BaseModel):
    index: int
    media_id: Optional[str] = None
    url: str
    preview_url: Optional[str] = None
    preview_token: Optional[str] = None
    filename: str
    ext: str = "jpg"
    mime_type: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    filesize_bytes: Optional[int] = None
    is_profile_picture: bool = False
    is_cover_photo: bool = False
    resolution_note: Optional[str] = None
    resolution_tier: Optional[str] = None  # "high" | "standard" | "unknown"
    extraction_method: Optional[str] = None


class ProfileInfo(BaseModel):
    username: Optional[str] = None
    display_name: Optional[str] = None
    profile_url: str
    avatar: Optional[ImageAsset] = None
    cover_photo: Optional[ImageAsset] = None
    resolution_note: Optional[str] = None
    profile_status: Optional[str] = None  # "public" | "private" | "not_found" | "unknown"
    extraction_available: bool = True
    resolution_tier: Optional[str] = None  # "high" | "standard" | "unknown"
    extraction_method: Optional[str] = None


class CarouselItem(BaseModel):
    index: int
    media_id: Optional[str] = None
    title: str
    content_type: ContentType = ContentType.IMAGE
    duration_seconds: Optional[float] = None
    thumbnail: Optional[ThumbnailInfo] = None
    formats: List[MediaFormat] = Field(default_factory=list)
    resolutions: List[ResolutionOption] = Field(default_factory=list)
    audio_options: List[AudioOption] = Field(default_factory=list)
    available_conversions: List[ConversionType] = Field(default_factory=list)
    is_image_only: bool = False


class InspectRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2048, description="Public media URL to inspect.")


class InspectResponse(BaseModel):
    platform: Platform
    content_type: ContentType
    source_url: str
    media_id: Optional[str] = None
    title: str
    uploader: Optional[str] = None
    duration_seconds: Optional[float] = None
    thumbnail: Optional[ThumbnailInfo] = None
    resolutions: List[ResolutionOption] = Field(default_factory=list)
    formats: List[MediaFormat] = Field(default_factory=list)
    audio_options: List[AudioOption] = Field(default_factory=list)
    available_conversions: List[ConversionType] = Field(default_factory=list)
    is_image_only: bool = False
    is_carousel: bool = False
    media_items: List[CarouselItem] = Field(default_factory=list)
    image_count: int = 0
    images: List[ImageAsset] = Field(default_factory=list)
    profile: Optional[ProfileInfo] = None
    caption: Optional[str] = None
    supports_zip: bool = False
    watermark_free: Optional[bool] = None
    warnings: List[str] = Field(default_factory=list)
