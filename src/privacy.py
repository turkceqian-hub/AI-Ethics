"""Privacy utilities: in-memory EXIF / GPS metadata stripping for uploaded plant images."""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import BinaryIO

from PIL import Image, ImageOps


# Standard EXIF tag ID for GPSInfo IFD
EXIF_GPS_TAG_ID = 34853


@dataclass
class PrivacyAuditResult:
    """Result of sanitizing an uploaded image in memory."""

    clean_image: Image.Image
    clean_bytes: bytes
    had_exif: bool
    had_gps: bool
    removed_tag_count: int
    original_size: tuple[int, int]


def sanitize_image(file_or_bytes: bytes | BinaryIO) -> PrivacyAuditResult:
    """Load an image in memory, fix orientation, and strip ALL EXIF/GPS metadata.

    The original image is never written to disk; all processing happens in RAM.
    """
    if isinstance(file_or_bytes, (bytes, bytearray)):
        raw_bytes = bytes(file_or_bytes)
    else:
        raw_bytes = file_or_bytes.read()

    with Image.open(io.BytesIO(raw_bytes)) as img:
        exif = img.getexif()
        removed_tag_count = len(exif) if exif else 0
        had_exif = removed_tag_count > 0
        had_gps = bool(exif and EXIF_GPS_TAG_ID in exif)

        # Apply EXIF orientation BEFORE discarding metadata so phone photos stay upright
        transposed = ImageOps.exif_transpose(img)
        rgb_image = transposed.convert("RGB")
        original_size = rgb_image.size

        # Create a brand-new pixel-only Image object with zero metadata/info blocks
        clean_image = Image.new("RGB", rgb_image.size)
        clean_image.putdata(list(rgb_image.getdata()))

    out_buf = io.BytesIO()
    clean_image.save(out_buf, format="JPEG", quality=92)
    clean_bytes = out_buf.getvalue()

    return PrivacyAuditResult(
        clean_image=clean_image,
        clean_bytes=clean_bytes,
        had_exif=had_exif,
        had_gps=had_gps,
        removed_tag_count=removed_tag_count,
        original_size=original_size,
    )
