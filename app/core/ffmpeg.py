from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.errors import MediaProcessingError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MediaProbe:
    format_name: str
    duration_seconds: Optional[float]
    size_bytes: Optional[int]
    has_video: bool
    has_audio: bool
    video_codec: Optional[str]
    audio_codec: Optional[str]
    width: Optional[int]
    height: Optional[int]


class FFmpegWrapper:
    """
    Safe async subprocess wrapper around FFmpeg and FFprobe.
    Always invokes binaries with explicit argument arrays (never shell=True).
    """

    def __init__(
        self,
        ffmpeg_bin: Optional[str],
        ffprobe_bin: Optional[str],
        timeout_seconds: int = 180,
    ) -> None:
        self.ffmpeg_bin = ffmpeg_bin
        self.ffprobe_bin = ffprobe_bin
        self.timeout_seconds = timeout_seconds

    @property
    def has_ffmpeg(self) -> bool:
        return bool(self.ffmpeg_bin)

    @property
    def has_ffprobe(self) -> bool:
        return bool(self.ffprobe_bin)

    def _require_ffmpeg(self) -> str:
        if not self.ffmpeg_bin:
            raise MediaProcessingError(
                "FFmpeg is not installed or unavailable on the server.",
                code="ffmpeg_unavailable",
            )
        return self.ffmpeg_bin

    def _require_ffprobe(self) -> str:
        if not self.ffprobe_bin:
            raise MediaProcessingError(
                "FFprobe is not installed or unavailable on the server.",
                code="ffprobe_unavailable",
            )
        return self.ffprobe_bin

    async def _run(self, args: List[str], timeout: Optional[int] = None) -> tuple[bytes, bytes]:
        effective_timeout = timeout or self.timeout_seconds
        try:
            proc = await asyncio.create_subprocess_exec(
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as exc:
            raise MediaProcessingError(
                "Failed to launch media processor.",
                code="ffmpeg_launch_error",
                details=str(exc),
            ) from exc

        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=effective_timeout)
        except asyncio.TimeoutError as exc:
            proc.kill()
            await proc.communicate()
            raise MediaProcessingError(
                "Media processing timed out.",
                code="ffmpeg_timeout",
            ) from exc

        if proc.returncode != 0:
            err_tail = stderr.decode("utf-8", errors="replace")[-500:].strip()
            logger.warning("FFmpeg command failed (rc=%s): %s", proc.returncode, err_tail)
            raise MediaProcessingError(
                "Media processing failed while converting the file.",
                code="ffmpeg_error",
                details=err_tail or None,
            )
        return stdout, stderr

    async def probe(self, input_path: Path) -> MediaProbe:
        ffprobe = self._require_ffprobe()
        stdout, _ = await self._run(
            [
                ffprobe,
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                "--",
                str(input_path),
            ],
            timeout=30,
        )
        try:
            data: Dict[str, Any] = json.loads(stdout.decode("utf-8", errors="replace"))
        except json.JSONDecodeError as exc:
            raise MediaProcessingError("Could not parse media metadata.") from exc

        fmt = data.get("format") or {}
        streams = data.get("streams") or []
        video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

        duration = None
        if fmt.get("duration") is not None:
            try:
                duration = float(fmt["duration"])
            except (TypeError, ValueError):
                duration = None

        size_bytes = None
        if fmt.get("size") is not None:
            try:
                size_bytes = int(fmt["size"])
            except (TypeError, ValueError):
                size_bytes = None

        return MediaProbe(
            format_name=str(fmt.get("format_name") or ""),
            duration_seconds=duration,
            size_bytes=size_bytes,
            has_video=video_stream is not None,
            has_audio=audio_stream is not None,
            video_codec=video_stream.get("codec_name") if video_stream else None,
            audio_codec=audio_stream.get("codec_name") if audio_stream else None,
            width=int(video_stream["width"]) if video_stream and video_stream.get("width") else None,
            height=int(video_stream["height"]) if video_stream and video_stream.get("height") else None,
        )

    async def convert_to_mp4(self, input_path: Path, output_path: Path, *, fast_remux: bool = True) -> Path:
        """Remux to MP4 if compatible, otherwise transcode cleanly to H.264/AAC MP4."""
        ffmpeg = self._require_ffmpeg()
        if fast_remux:
            try:
                await self._run(
                    [
                        ffmpeg,
                        "-y",
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-i",
                        str(input_path),
                        "-c",
                        "copy",
                        "-movflags",
                        "+faststart",
                        str(output_path),
                    ]
                )
                return output_path
            except MediaProcessingError:
                logger.info("Stream-copy MP4 remux failed for %s; falling back to transcode.", input_path.name)

        await self._run(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(input_path),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        )
        return output_path

    async def merge_to_mp4(self, video_path: Path, audio_path: Path, output_path: Path) -> Path:
        """Merge separate video and audio streams into a single faststart MP4."""
        ffmpeg = self._require_ffmpeg()
        try:
            await self._run(
                [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(video_path),
                    "-i",
                    str(audio_path),
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-movflags",
                    "+faststart",
                    "-shortest",
                    str(output_path),
                ]
            )
            return output_path
        except MediaProcessingError:
            await self._run(
                [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(video_path),
                    "-i",
                    str(audio_path),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "23",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-movflags",
                    "+faststart",
                    "-shortest",
                    str(output_path),
                ]
            )
            return output_path

    async def extract_mp3(
        self,
        input_path: Path,
        output_path: Path,
        *,
        bitrate_kbps: Optional[int] = None,
    ) -> Path:
        """Extract/transcode audio stream to MP3 using libmp3lame."""
        ffmpeg = self._require_ffmpeg()
        cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(input_path),
            "-vn",
            "-acodec",
            "libmp3lame",
        ]
        if bitrate_kbps and 64 <= bitrate_kbps <= 320:
            cmd.extend(["-b:a", f"{bitrate_kbps}k"])
        else:
            cmd.extend(["-q:a", "2"])
        cmd.append(str(output_path))
        await self._run(cmd)
        return output_path

    async def generate_thumbnail(
        self,
        input_path: Path,
        output_path: Path,
        *,
        timestamp_seconds: float = 1.0,
    ) -> Path:
        ffmpeg = self._require_ffmpeg()
        safe_ts = max(0.0, timestamp_seconds)
        await self._run(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                f"{safe_ts:.2f}",
                "-i",
                str(input_path),
                "-vframes",
                "1",
                "-q:v",
                "2",
                str(output_path),
            ],
            timeout=30,
        )
        return output_path
