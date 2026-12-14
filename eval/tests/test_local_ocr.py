"""تستات مزوّد الـOCR المحلي: بيقرا، ومش بيخمّن.

أهم حاجة هنا: المزوّد ما يطلعش أي جرعة أو تكرار أو مدة من عنده، وما يحوّلش
سطر لاسم دوا إلا لو طابق القاعدة مطابقة تامة.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from app.core.validate import MedicineDB  # noqa: E402
from app.providers.ocr import TesseractProvider, build_reading, clean_lines  # noqa: E402

MEDS_DB = BASE_DIR / "app" / "data" / "medicines.db"
IMAGES = sorted((BASE_DIR / "eval" / "images").glob("*.jpg"))


def test_clean_lines_drops_blanks_and_limits_length():
    lines = clean_lines("  Rx  \n\n  Augmentin   1 gm \n" + "x" * 500)
    assert lines[0] == "Rx"
    assert lines[1] == "Augmentin 1 gm"
    assert len(lines[2]) <= 120


def test_exact_database_name_becomes_a_medicine_line():
    db = MedicineDB(MEDS_DB)
    reading = build_reading(["Bromhexine"], db)
    assert [m.name for m in reading.medicines] == ["Bromhexine"]


def test_unknown_line_goes_to_unclear_instead_of_guessing():
    db = MedicineDB(MEDS_DB)
    reading = build_reading(["S?rdal?? 2mg"], db)
    assert reading.medicines == []
    assert reading.unclear == ["S?rdal?? 2mg"]


def test_dose_frequency_duration_are_never_filled():
    db = MedicineDB(MEDS_DB)
    reading = build_reading(["Bromhexine 8 mg", "Augmentin 1 gm"], db)
    for medicine in reading.medicines:
        assert medicine.dose == ""
        assert medicine.frequency == ""
        assert medicine.duration == ""


def test_duplicate_lines_collapse_to_one_row():
    db = MedicineDB(MEDS_DB)
    reading = build_reading(["Bromhexine", "Bromhexine"], db)
    assert len(reading.medicines) == 1


def test_provider_reports_missing_binary(monkeypatch):
    provider = TesseractProvider(binary="tesseract-not-installed")
    assert provider.configured() is False
    assert "مش متثبت" in (provider.unavailable_reason() or "")


@pytest.mark.skipif(not IMAGES, reason="مجموعة الصور مش موجودة")
def test_provider_reads_a_synthetic_prescription_without_network():
    provider = TesseractProvider(db_path=MEDS_DB)
    if not provider.configured():
        pytest.skip("tesseract مش متثبت")
    result = asyncio.run(provider.read(IMAGES[0].read_bytes(), "prompt"))
    assert result.ok, result.error
    assert "RX_BEGIN" in (result.raw_text or "")


def test_decorated_line_still_matches_by_name():
    """شرطة/تركيز/شكل حوالين الاسم ما يمنعوش المطابقة، والمطابقة نفسها بالحرف."""
    db = MedicineDB(MEDS_DB)
    for line in ("- Bromhexine 8 mg", "Bromhexine Tab", "• Bromhexine"):
        reading = build_reading([line], db)
        assert [m.name for m in reading.medicines] == ["Bromhexine"], line


def test_unknown_name_is_not_guessed_even_with_decoration():
    """تشيل الزخرفة ما تحوّلش كلمة غلط لدوا: لازم تطابق القاعدة بالحرف."""
    db = MedicineDB(MEDS_DB)
    reading = build_reading(["- Bromhexinee 8 mg"], db)
    assert reading.medicines == []


def test_deskew_keeps_a_straight_page_unchanged():
    from app.providers.ocr.tesseract import deskew

    if not IMAGES:
        pytest.skip("مجموعة الصور مش موجودة")
    from PIL import Image
    import io as _io

    image = Image.open(_io.BytesIO(IMAGES[0].read_bytes())).convert("L")
    straightened = deskew(image)
    assert straightened.size == image.size
