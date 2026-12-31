from __future__ import annotations

import asyncio
import logging
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence

from app.core.errors import ExtractionError, FileTooLargeError
from app.core.image_extractor import dedupe_image_urls, stream_image_to_file
from app.schemas.media import ImageAsset
from app.utils.helpers import sanitize_filename

logger = logging.getLogger(__name__)


@dataclass
class ProcessedImageResult:
    output_path: Path
    filename: str
    mime_type: str
    size_bytes: int
    image_count: int = 1
    skipped_count: int = 0


def _unique_arcname(base_name: str, ext: str, used: set[str]) -> str:
    candidate = sanitize_filename(base_name, ext=ext, max_length=100)
    if candidate not in used:
        used.add(candidate)
        return candidate
    stem = candidate.rsplit(".", 1)[0]
    counter = 2
    while True:
        alt = sanitize_filename(f"{stem}_{counter}", ext=ext, max_length=100)
        if alt not in used:
            used.add(alt)
            return alt
        counter += 1


async def download_single_image(
    asset: ImageAsset,
    job_dir: Path,
    *,
    title: str,
    max_image_bytes: int,
    timeout: float,
) -> ProcessedImageResult:
    """Stream a single validated image asset directly to job_dir without FFmpeg."""
    dest_tmp = job_dir / "image.download"
    final_path, ext, mime_type, _w, _h, size_bytes = await stream_image_to_file(
        asset.url,
        dest_tmp,
        max_bytes=max_image_bytes,
        timeout=timeout,
    )
    preferred_stem = Path(asset.filename).stem if asset.filename else title
    filename = sanitize_filename(preferred_stem or title, ext=ext)
    return ProcessedImageResult(
        output_path=final_path,
        filename=filename,
        mime_type=mime_type,
        size_bytes=size_bytes,
        image_count=1,
        skipped_count=0,
    )


async def build_image_zip(
    assets: Sequence[ImageAsset],
    job_dir: Path,
    *,
    title: str,
    max_image_count: int = 30,
    max_image_bytes: int = 25 * 1024 * 1024,
    max_zip_bytes: int = 150 * 1024 * 1024,
    timeout: float = 20.0,
) -> ProcessedImageResult:
    """
    Download accessible images sequentially to disk and append them into a
    disk-backed ZIP archive (ZIP_STORED) so memory usage stays bounded.
    Removes each intermediate image file immediately after archiving.
    """
    if not assets:
        raise ExtractionError("No downloadable images were found for this post.")

    unique_urls = set(dedupe_image_urls(a.url for a in assets))
    filtered: List[ImageAsset] = []
    seen: set[str] = set()
    for asset in assets:
        if asset.url in unique_urls and asset.url not in seen:
            seen.add(asset.url)
            filtered.append(asset)
        if len(filtered) >= max_image_count:
            break

    zip_path = job_dir / "media_images.zip"
    used_names: set[str] = set()
    added_count = 0
    skipped_count = 0
    cumulative_bytes = 0

    def _add_to_zip(zf: zipfile.ZipFile, path: Path, arcname: str) -> None:
        zf.write(path, arcname=arcname, compress_type=zipfile.ZIP_STORED)

    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
        for idx, asset in enumerate(filtered, start=1):
            remaining_budget = max_zip_bytes - cumulative_bytes
            if remaining_budget <= 0:
                skipped_count += 1
                logger.warning("ZIP size budget reached; stopping at %d images.", added_count)
                break

            tmp_dest = job_dir / f"item_{idx:03d}.download"
            final_item_path: Optional[Path] = None
            try:
                final_item_path, ext, _mime, _w, _h, size_bytes = await stream_image_to_file(
                    asset.url,
                    tmp_dest,
                    max_bytes=min(max_image_bytes, remaining_budget),
                    timeout=timeout,
                )
                stem = Path(asset.filename).stem if asset.filename else f"{title}_{idx:02d}"
                arcname = _unique_arcname(stem, ext, used_names)
                await asyncio.to_thread(_add_to_zip, zf, final_item_path, arcname)
                cumulative_bytes += size_bytes
                added_count += 1
            except FileTooLargeError:
                skipped_count += 1
                logger.warning("Skipped oversized image %d in ZIP build: %s", idx, asset.url)
            except Exception as exc:  # noqa: BLE001
                skipped_count += 1
                logger.warning("Skipped inaccessible image %d in ZIP build: %s", idx, exc)
            finally:
                if final_item_path and final_item_path.exists():
                    final_item_path.unlink(missing_ok=True)
                if tmp_dest.exists():
                    tmp_dest.unlink(missing_ok=True)

    if added_count == 0:
        zip_path.unlink(missing_ok=True)
        raise ExtractionError("Could not download any of the requested images.")

    zip_filename = sanitize_filename(f"{title}_images", ext="zip")
    zip_size = zip_path.stat().st_size
    return ProcessedImageResult(
        output_path=zip_path,
        filename=zip_filename,
        mime_type="application/zip",
        size_bytes=zip_size,
        image_count=added_count,
        skipped_count=skipped_count,
    )
