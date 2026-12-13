import struct
import zlib

import pytest

from app.core.image import ImageRejected, MAX_INPUT_PIXELS, prepare_image


def _png_header(width: int, height: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        payload = kind + data
        return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", b"") + chunk(b"IEND", b"")


def test_rejects_extreme_image_dimensions_before_decoding_pixels():
    width = MAX_INPUT_PIXELS + 1

    with pytest.raises(ImageRejected) as exc_info:
        prepare_image(_png_header(width, 1))

    assert exc_info.value.code == "image_dimensions_too_large"
    assert exc_info.value.details["width"] == width
