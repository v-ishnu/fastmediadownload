from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from app.schemas.media import AudioOption, ConversionType, MediaFormat, ResolutionOption

_IMAGE_EXTS = {"jpg", "jpeg", "png", "webp", "gif", "avif"}
_IGNORED_EXTS = {"mhtml"}


def _clean_codec(value: Optional[str]) -> Optional[str]:
    if not value or value == "none":
        return None
    return str(value)


def _positive_int(value: Any) -> Optional[int]:
    try:
        iv = int(value)
        return iv if iv > 0 else None
    except (TypeError, ValueError):
        return None


def _positive_float(value: Any) -> Optional[float]:
    try:
        fv = float(value)
        return round(fv, 2) if fv > 0 else None
    except (TypeError, ValueError):
        return None


def _extract_filesize(fmt: Dict[str, Any]) -> Tuple[Optional[int], bool]:
    exact = _positive_int(fmt.get("filesize"))
    if exact is not None:
        return exact, False
    approx = _positive_int(fmt.get("filesize_approx"))
    if approx is not None:
        return approx, True
    return None, False


def _is_usable_format(fmt: Dict[str, Any]) -> bool:
    fmt_id = fmt.get("format_id")
    if not fmt_id:
        return False
    ext = str(fmt.get("ext") or "").lower()
    if ext in _IGNORED_EXTS:
        return False
    # Skip storyboard / manifest-only pseudo-formats
    note = str(fmt.get("format_note") or "").lower()
    if "storyboard" in note:
        return False
    vcodec = _clean_codec(fmt.get("vcodec"))
    acodec = _clean_codec(fmt.get("acodec"))
    if vcodec is None and acodec is None and ext not in _IMAGE_EXTS:
        return False
    return True


@dataclass
class ParsedFormatCatalog:
    formats: List[MediaFormat]
    resolutions: List[ResolutionOption]
    audio_options: List[AudioOption]
    available_conversions: List[ConversionType]
    is_image_only: bool


def parse_format_catalog(info: Dict[str, Any]) -> ParsedFormatCatalog:
    """
    Parse real formats returned by yt-dlp without inventing or hardcoding
    resolutions, codecs, or file sizes.
    """
    raw_formats = info.get("formats") or []
    media_formats: List[MediaFormat] = []
    video_candidates: List[MediaFormat] = []
    audio_candidates: List[MediaFormat] = []
    image_candidates: List[MediaFormat] = []

    best_audio_size: Optional[int] = None
    best_audio_approx = False
    for fmt in raw_formats:
        if not isinstance(fmt, dict):
            continue
        vcodec = _clean_codec(fmt.get("vcodec"))
        acodec = _clean_codec(fmt.get("acodec"))
        if acodec and not vcodec:
            sz, ap = _extract_filesize(fmt)
            if sz and (best_audio_size is None or sz > best_audio_size):
                best_audio_size = sz
                best_audio_approx = ap

    seen_ids = set()
    for fmt in raw_formats:
        if not isinstance(fmt, dict) or not _is_usable_format(fmt):
            continue

        format_id = str(fmt["format_id"])
        if format_id in seen_ids:
            continue
        seen_ids.add(format_id)

        ext = str(fmt.get("ext") or "bin").lower()
        vcodec = _clean_codec(fmt.get("vcodec"))
        acodec = _clean_codec(fmt.get("acodec"))
        width = _positive_int(fmt.get("width"))
        height = _positive_int(fmt.get("height"))
        fps = _positive_float(fmt.get("fps"))
        abr = _positive_float(fmt.get("abr"))
        vbr = _positive_float(fmt.get("vbr"))
        tbr = _positive_float(fmt.get("tbr"))
        size_bytes, size_approx = _extract_filesize(fmt)

        is_image = ext in _IMAGE_EXTS and vcodec is None and acodec is None
        has_video = vcodec is not None
        has_audio = acodec is not None
        requires_merge = has_video and not has_audio

        if is_image:
            kind = "image"
            resolution = f"{width}x{height}" if width and height else None
            label = f"{ext.upper()} Image" + (f" ({resolution})" if resolution else "")
        elif has_video:
            kind = "video"
            if height:
                resolution = f"{height}p"
            elif width and height:
                resolution = f"{width}x{height}"
            else:
                resolution = str(fmt.get("resolution") or fmt.get("format_note") or "").strip() or None
            parts = [resolution or ext.upper()]
            if fps and fps > 30:
                parts.append(f"{int(round(fps))}fps")
            parts.append(ext.upper())
            if requires_merge:
                parts.append("video only")
            label = " • ".join(parts)
            # If video-only and we know best audio size, reflect combined estimate cleanly
            if requires_merge and size_bytes and best_audio_size:
                size_bytes = size_bytes + best_audio_size
                size_approx = True
        else:
            kind = "audio"
            resolution = None
            bitrate_label = f"{int(round(abr))} kbps" if abr else (f"{int(round(tbr))} kbps" if tbr else None)
            parts = ["Audio", ext.upper()]
            if bitrate_label:
                parts.append(bitrate_label)
            label = " • ".join(parts)

        mf = MediaFormat(
            format_id=format_id,
            ext=ext,
            label=label,
            resolution=resolution,
            width=width,
            height=height,
            fps=fps,
            vcodec=vcodec,
            acodec=acodec,
            abr_kbps=abr,
            vbr_kbps=vbr,
            tbr_kbps=tbr,
            filesize_bytes=size_bytes,
            filesize_approx=size_approx,
            has_video=has_video,
            has_audio=has_audio,
            requires_merge=requires_merge,
            media_kind=kind,
        )
        media_formats.append(mf)
        if kind == "video":
            video_candidates.append(mf)
        elif kind == "audio":
            audio_candidates.append(mf)
        else:
            image_candidates.append(mf)

    # Sort video formats: highest height desc, then fps desc, prefer mp4/muxed, then bitrate/size desc
    video_candidates.sort(
        key=lambda f: (
            f.height or 0,
            1 if (f.has_video and f.has_audio) else 0,
            1 if f.ext == "mp4" else 0,
            f.fps or 0,
            f.tbr_kbps or f.vbr_kbps or 0,
            f.filesize_bytes or 0,
        ),
        reverse=True,
    )

    audio_candidates.sort(
        key=lambda f: (
            f.abr_kbps or f.tbr_kbps or 0,
            1 if f.ext == "m4a" else 0,
            f.filesize_bytes or 0,
        ),
        reverse=True,
    )

    # Handle single-format entries (common for direct Facebook/Instagram posts or images)
    if not media_formats and info.get("url"):
        ext = str(info.get("ext") or "mp4").lower()
        is_image = ext in _IMAGE_EXTS
        height = _positive_int(info.get("height"))
        width = _positive_int(info.get("width"))
        size_bytes, size_approx = _extract_filesize(info)
        mf = MediaFormat(
            format_id=str(info.get("format_id") or "default"),
            ext=ext,
            label=f"{ext.upper()} Image" if is_image else (f"{height}p • {ext.upper()}" if height else f"Original • {ext.upper()}"),
            resolution=f"{height}p" if height else (f"{width}x{height}" if width and height else None),
            width=width,
            height=height,
            has_video=not is_image,
            has_audio=not is_image,
            filesize_bytes=size_bytes,
            filesize_approx=size_approx,
            media_kind="image" if is_image else "video",
        )
        media_formats.append(mf)
        if is_image:
            image_candidates.append(mf)
        else:
            video_candidates.append(mf)

    # Deduplicate resolution options (one best real format per actual source height)
    resolutions: List[ResolutionOption] = []
    seen_heights = set()
    for vf in video_candidates:
        if not vf.height or vf.height in seen_heights:
            continue
        seen_heights.add(vf.height)
        resolutions.append(
            ResolutionOption(
                resolution=f"{vf.height}p",
                height=vf.height,
                fps=vf.fps,
                best_format_id=vf.format_id,
                filesize_bytes=vf.filesize_bytes,
                filesize_approx=vf.filesize_approx,
                ext=vf.ext,
                requires_merge=vf.requires_merge,
            )
        )

    # Build audio options strictly from real available audio tracks
    audio_options: List[AudioOption] = []
    has_any_audio = bool(audio_candidates) or any(f.has_audio for f in video_candidates)
    if audio_candidates:
        for af in audio_candidates[:6]:
            audio_options.append(
                AudioOption(
                    format_id=af.format_id,
                    label=af.label,
                    ext=af.ext,
                    conversion=ConversionType.ORIGINAL,
                    abr_kbps=af.abr_kbps or af.tbr_kbps,
                    acodec=af.acodec,
                    filesize_bytes=af.filesize_bytes,
                    filesize_approx=af.filesize_approx,
                )
            )
        best_audio = audio_candidates[0]
        mp3_label = "MP3 Audio (converted via FFmpeg)"
        if best_audio.abr_kbps:
            mp3_label = f"MP3 Audio (~{min(320, int(round(best_audio.abr_kbps)))} kbps source)"
        audio_options.insert(
            0,
            AudioOption(
                format_id=best_audio.format_id,
                label=mp3_label,
                ext="mp3",
                conversion=ConversionType.MP3,
                abr_kbps=best_audio.abr_kbps or best_audio.tbr_kbps,
                acodec="mp3",
                filesize_bytes=None,
                filesize_approx=True,
            ),
        )
    elif has_any_audio:
        best_muxed = next((f for f in video_candidates if f.has_audio), None)
        if best_muxed:
            audio_options.append(
                AudioOption(
                    format_id=best_muxed.format_id,
                    label="MP3 Audio (extracted from video via FFmpeg)",
                    ext="mp3",
                    conversion=ConversionType.MP3,
                    abr_kbps=best_muxed.abr_kbps,
                    acodec="mp3",
                    filesize_bytes=None,
                    filesize_approx=True,
                )
            )

    is_image_only = bool(image_candidates) and not video_candidates and not audio_candidates

    conversions: List[ConversionType] = []
    if video_candidates:
        conversions.append(ConversionType.MP4)
    if has_any_audio:
        conversions.append(ConversionType.MP3)
    if media_formats:
        conversions.append(ConversionType.ORIGINAL)

    # Return ordered formats list: videos, then audios, then images
    ordered_formats = video_candidates + audio_candidates + image_candidates

    return ParsedFormatCatalog(
        formats=ordered_formats,
        resolutions=resolutions,
        audio_options=audio_options,
        available_conversions=conversions,
        is_image_only=is_image_only,
    )
