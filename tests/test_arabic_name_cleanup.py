"""تنظيف الاسم العربي قبل الفهرسة: name_ar مش نظيف في القاعدة.

فيه أسماء فيها اختصارات ملزوقة بنقط (س.ر / إ.ك / س.ج) وكلمات شكل عربية
(سوبب، تاب، بودر)، وفيه اسم واحد بايظ خالص. فهرسة النص زي ما هو بتخلي
المطابقة العشوائية ممكنة، فبننضّفه قبل الفهرسة — من غير ما نخسر أسماء حقيقية.

الحرف العربي المفرد اللي بيفضل بعد شيل الاختصار (س.ج -> س) بيتشال من مفتاح
العربي بس، لأن `name_key` العامة بتستخدمها المسار اللاتيني كمان.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.normalize import name_key
from app.core.validate import MedicineDB, arabic_key, display_name, validate_medicine

DB_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "medicines.db"


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


def test_dotted_abbreviations_are_stripped_before_indexing():
    assert arabic_key("دولفين ك س.ر") == "دولفين"
    assert arabic_key("بروفوسول 10 س.ج") == "بروفوسول"
    assert arabic_key("ميبافلام 20 إ.ك") == "ميبافلام"


def test_a_leftover_single_letter_is_dropped_from_the_arabic_key_only():
    assert arabic_key("بروفوسول 30 س.ج") == "بروفوسول"
    # المفتاح اللاتيني العام ما اتغيرش: الحرف المفرد بيفضل فيه
    assert name_key("Dolphin K") == "DOLPHIN K"


def test_arabic_form_words_are_stripped_like_the_latin_ones():
    assert arabic_key("أسيتامينوفين سوبب") == arabic_key("أسيتامينوفين")


def test_latin_or_empty_names_are_not_indexed_as_arabic():
    assert arabic_key("Panadol") == ""
    assert arabic_key("") == ""
    assert arabic_key("أ ب") == ""


def test_the_twelve_abbreviated_names_now_reach_their_products(db):
    # أسماء عربية فيها اختصار منقوط: كانت كلها not_in_db قبل التنظيف
    cases = {
        "بروفوسول 30 س.ج": "Profusol",
        "دولفين ك س.ر": "Dolphin K",
        "أدويفلام إ.ر": "Adwiflam",
        "ميبافلام 20 إ.ك": "Mipaflam",
        "ديكلوفين فاست جر. أورال": "Declophen Fast",
        "بروفين 10 إفف. جر. إن ساتشيتس": "Brufen",
        "ستوبادول فورتي 10 إفف. ساتشيتس": "Stopadol Forte",
        "ماركوفين 5 بايد. سوبب": "Marcofen",
        "ماكسيبروفين ريتارد س.ر": "Maxiprofen Retard",
        "سبيديدول 12 إفف. جر. إن ساتشيتس": "Spididol",
        "باراسيتامول-موب ب.ب": "Paracetamol-Mup",
        "ستوبادول جوينت 30 إكست. ريل": "Stopadol Joint",
    }
    for arabic_name, latin in cases.items():
        validation = validate_medicine(arabic_name, "", "", db)
        assert validation["status"] == "in_db", arabic_name
        assert display_name(arabic_name, validation).startswith(latin), arabic_name


def test_almost_every_arabic_name_is_still_indexed(db):
    named = [product for product in db.products if product.name_ar]
    dropped = [product for product in named if not product.arabic_key]
    assert len(named) > 3000
    assert len(dropped) <= 5


def test_no_arabic_key_keeps_a_single_letter_token(db):
    offenders = [
        product.arabic_key
        for product in db.products
        if product.arabic_key and any(len(token) == 1 for token in product.arabic_key.split())
    ]
    assert offenders == []
