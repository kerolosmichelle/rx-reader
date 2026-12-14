"""سقف البكسلات قبل فك الصورة: 9000×9000 تترفض من غير ما الذاكرة تطلع.

صورة 9000×9000 (252 كيلو PNG) كانت بتتفك كاملة في الذاكرة (peak RSS ~948 ميجا)
وبعدين تتصغّر. التصغير بعد التفكيك مش حماية: الحماية إن السقف يتحسب من هيدر
الصورة قبل أي تفكيك.

قياس الذاكرة بيتعمل في عملية لوحدها، عشان توليد الصورة نفسها بياخد ذاكرة
ويفسد القياس لو حصل في نفس العملية.
"""

from __future__ import annotations

import io
import pathlib
import subprocess
import sys
import textwrap

import pytest
from PIL import Image

from app.core.image import MAX_PIXELS, ImageRejected, prepare_image
from tests.conftest import make_image

ROOT = pathlib.Path(__file__).resolve().parent.parent

_GENERATE = """
import sys
from PIL import Image
width, height, path = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
Image.new("RGB", (width, height), (210, 205, 195)).save(path, format="PNG", optimize=True)
"""

_MEASURE = """
import resource, sys
sys.path.insert(0, sys.argv[2])
from app.core.image import ImageRejected, prepare_image
raw = open(sys.argv[1], "rb").read()
before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
try:
    prepare_image(raw, max_side=1600, max_mb=10)
    outcome = "ok"
except ImageRejected as exc:
    outcome = exc.code
after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
print(f"{outcome} {after - before:.1f} {after:.1f} {len(raw)}")
"""


def build_png(tmp_path: pathlib.Path, width: int, height: int) -> pathlib.Path:
    path = tmp_path / f"{width}x{height}.png"
    subprocess.run([sys.executable, "-c", _GENERATE, str(width), str(height), str(path)], check=True)
    return path


def measure_in_subprocess(path: pathlib.Path) -> tuple[str, float, float, int]:
    done = subprocess.run(
        [sys.executable, "-c", _MEASURE, str(path), str(ROOT)],
        capture_output=True,
        text=True,
        check=True,
    )
    outcome, delta, peak, size = done.stdout.split()
    return outcome, float(delta), float(peak), int(size)


def test_a_9000_by_9000_png_is_rejected_before_it_is_decoded(tmp_path):
    path = build_png(tmp_path, 9000, 9000)
    outcome, delta_mb, peak_mb, size = measure_in_subprocess(path)
    assert size < 400_000, "الملف نفسه صغير، الضرر كله في التفكيك"
    assert outcome == "too_many_pixels", outcome
    assert delta_mb < 200, f"الذاكرة طلعت {delta_mb:.0f} ميجا قبل الرفض (peak {peak_mb:.0f})"


def test_a_1200_by_900_png_passes_in_the_same_measurement(tmp_path):
    path = build_png(tmp_path, 1200, 900)
    outcome, delta_mb, _peak, _size = measure_in_subprocess(path)
    assert outcome == "ok"
    assert delta_mb < 200


def test_the_pixel_cap_is_counted_from_the_header():
    buffer = io.BytesIO()
    Image.new("RGB", (9000, 9000), (210, 205, 195)).save(buffer, format="PNG", optimize=True)
    with pytest.raises(ImageRejected) as caught:
        prepare_image(buffer.getvalue(), max_side=1600, max_mb=10)
    assert caught.value.code == "too_many_pixels"
    assert caught.value.details["pixels"] == 81_000_000
    assert caught.value.details["max_pixels"] == MAX_PIXELS


def test_a_normal_prescription_photo_passes():
    prepared = prepare_image(make_image(), max_side=1600, max_mb=10)
    assert prepared.width == 1200 and prepared.height == 900
    assert prepared.mime_type == "image/jpeg"


def test_an_absurd_png_is_a_clean_rejection_not_a_crash(tmp_path):
    """20000×20000 كان بيرمي DecompressionBombError ويطلع 500."""
    path = build_png(tmp_path, 20000, 20000)
    outcome, delta_mb, _peak, _size = measure_in_subprocess(path)
    assert outcome == "too_many_pixels"
    assert delta_mb < 200


def test_the_api_answers_422_for_a_huge_pixel_count(client, tmp_path):
    path = build_png(tmp_path, 9000, 9000)
    with client() as api:
        response = api.post(
            "/api/v1/read", files={"image": ("big.png", path.read_bytes(), "image/png")}, data={}
        )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_pixels"
