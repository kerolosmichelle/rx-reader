"""تنظيف الاسم العربي قبل الفهرسة: name_ar مش نظيف في القاعدة.

فيه أسماء فيها اختصارات ملزوقة بنقط (س.ر / إ.ك / س.ج) وكلمات شكل عربية
(سوبب، تاب، بودر)، وفيه اسم واحد بايظ خالص. فهرسة النص زي ما هو بتخلي
المطابقة العشوائية ممكنة، فبننضّفه قبل الفهرسة — من غير ما نخسر أسماء حقيقية.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.validate import MedicineDB, arabic_key

DB_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "medicines.db"


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


def test_dotted_abbreviations_are_stripped_before_indexing():
    assert arabic_key("دولفين ك س.ر") == "دولفين ك"
    assert arabic_key("بروفوسول 10 س.ج") == "بروفوسول"


def test_arabic_form_words_are_stripped_like_the_latin_ones():
    assert arabic_key("أسيتامينوفين سوبب") == arabic_key("أسيتامينوفين")


def test_latin_or_empty_names_are_not_indexed_as_arabic():
    assert arabic_key("Panadol") == ""
    assert arabic_key("") == ""
    assert arabic_key("أ ب") == ""


def test_almost_every_arabic_name_is_still_indexed(db):
    named = [product for product in db.products if product.name_ar]
    dropped = [product for product in named if not product.arabic_key]
    assert len(named) > 3000
    # التنظيف مش بيخسر الأسماء الحقيقية: الباقي بلا مفتاح أقل من ٥
    assert len(dropped) <= 5
