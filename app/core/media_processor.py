from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.core.errors import MediaProcessingError
from app.core.ffmpeg import FFmpegWrapper
from app.schemas.media import ConversionType
from app.utils.helpers import guess_mime_type, sanitize_filename


@dataclass
class ProcessedMedia:
    output_path: Path
    filename: str
    mime_type: str
    size_bytes: int


class MediaProcessor:
    """
    Shared media-processing pipeline responsible for FFmpeg conversions,
    audio extraction, container validation, and thumbnail generation.
    """

    def __init__(self, ffmpeg: FFmpegWrapper) -> None:
        self.ffmpeg = ffmpeg

    async def process(
        self,
        source_path: Path,
        output_dir: Path,
        *,
        title: str,
        conversion: ConversionType,
        source_abr_kbps: Optional[float] = None,
    ) -> ProcessedMedia:
        if not source_path.is_file():
            raise MediaProcessingError("Downloaded source file is missing.")

        if conversion == ConversionType.MP3:
            if not self.ffmpeg.has_ffmpeg:
                raise MediaProcessingError(
                    "MP3 conversion requires FFmpeg, which is not installed on the server.",
                    code="ffmpeg_unavailable",
                )
            bitrate = None
            if source_abr_kbps:
                # Cap output bitrate to a clean standard step without wildly upsampling
                candidates = [96, 128, 160, 192, 256, 320]
                bitrate = next((b for b in candidates if b >= source_abr_kbps), 320)

            output_path = output_dir / "processed.mp3"
            await self.ffmpeg.extract_mp3(source_path, output_path, bitrate_kbps=bitrate)
            if source_path.resolve() != output_path.resolve():
                source_path.unlink(missing_ok=True)
            filename = sanitize_filename(title, ext="mp3")
            return ProcessedMedia(
                output_path=output_path,
                filename=filename,
                mime_type="audio/mpeg",
                size_bytes=output_path.stat().st_size,
            )

        if conversion == ConversionType.MP4:
            if source_path.suffix.lower() == ".mp4":
                # Remux with faststart if ffmpeg is present, otherwise serve directly
                if self.ffmpeg.has_ffmpeg:
                    output_path = output_dir / "processed.mp4"
                    try:
                        await self.ffmpeg.convert_to_mp4(source_path, output_path, fast_remux=True)
                        if output_path.is_file() and output_path.stat().st_size > 0:
                            source_path.unlink(missing_ok=True)
                            target = output_path
                        else:
                            target = source_path
                    except MediaProcessingError:
                        target = source_path
                else:
                    target = source_path
                filename = sanitize_filename(title, ext="mp4")
                return ProcessedMedia(
                    output_path=target,
                    filename=filename,
                    mime_type="video/mp4",
                    size_bytes=target.stat().st_size,
                )

            if not self.ffmpeg.has_ffmpeg:
                raise MediaProcessingError(
                    "MP4 conversion requires FFmpeg, which is not installed on the server.",
                    code="ffmpeg_unavailable",
                )
            output_path = output_dir / "processed.mp4"
            await self.ffmpeg.convert_to_mp4(source_path, output_path, fast_remux=True)
            source_path.unlink(missing_ok=True)
            filename = sanitize_filename(title, ext="mp4")
            return ProcessedMedia(
                output_path=output_path,
                filename=filename,
                mime_type="video/mp4",
                size_bytes=output_path.stat().st_size,
            )

        # ConversionType.ORIGINAL: keep exact downloaded container
        ext = source_path.suffix.lstrip(".").lower() or "bin"
        filename = sanitize_filename(title, ext=ext)
        return ProcessedMedia(
            output_path=source_path,
            filename=filename,
            mime_type=guess_mime_type(source_path),
            size_bytes=source_path.stat().st_size,
        )
