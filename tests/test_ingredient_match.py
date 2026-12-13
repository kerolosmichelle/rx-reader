"""الأسماء العامة (اسم المادة الفعالة) مش أسماء منتجات.

11 من 29 اسم في مجموعة التقييم مش أسماء منتجات، منهم 8 أسماء مواد فعالة
(Paracetamol, Amoxicillin, ...). النظام كان بيقول «مش موجود في القاعدة» مع إن
المادة موجودة في 3,067 صف تركيب.

القواعد اللي التستات دي بتثبتها:
- الاسم مادة فعالة → بنجيب المنتجات اللي فيها المادة.
- منتج واحد بس بنفس التركيز والشكل → هو المرشح.
- أكتر من منتج بنفس التركيز والشكل → غموض حقيقي → review، ومفيش اختيار.
- مفيش تركيز أو شكل مطابق → review، ومفيش اختيار.
- الحالة review دايمًا: اسم مادة مش تأكيد منتج، فمفيش in_db ولا رفع ثقة.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.validate import (
    AUTO_ACCEPT,
    INGREDIENT_MATCH_SCORE,
    MedicineDB,
    ingredient_components,
    validate_medicine,
)

DB_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "medicines.db"


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


def test_a_combination_is_split_into_its_ingredients():
    assert ingredient_components("Amoxicillin/Clavulanic acid") == {"AMOXICILLIN", "CLAVULANIC ACID"}
    assert ingredient_components("Paracetamol + Pseudoephedrine") == {"PARACETAMOL", "PSEUDOEPHEDRINE"}
    assert ingredient_components("Paracetamol") == {"PARACETAMOL"}


def test_the_parenthetical_alias_points_to_the_same_ingredient(db):
    db._load_ingredients()
    ingredient_id, name = db._ingredient_index[ingredient_components("Acetaminophen")]
    assert name == "Paracetamol(Acetaminophen)"
    assert db._ingredient_index[ingredient_components("Paracetamol")][0] == ingredient_id


def test_an_ingredient_with_one_matching_product_is_suggested(db):
    """Xylometazoline 0.1% Nasal Spray: منتج واحد مطابق → مرشح واحد."""
    match = db.ingredient_match("Xylometazoline", "0.1%", "Nasal Spray")
    assert match is not None
    assert match.kind == "ingredient"
    assert match.product is not None
    assert match.ambiguous is False


def test_more_than_one_product_with_the_same_strength_and_form_is_ambiguous(db):
    """Cefuroxime 500 mg Tab: 4 منتجات بنفس التركيز والشكل → غموض، مفيش اختيار."""
    match = db.ingredient_match("Cefuroxime", "500 mg", "Tab")
    assert match is not None
    assert match.ambiguous is True
    assert match.product is None
    assert len(match.candidates) >= 2


def test_the_ingredient_match_never_auto_accepts(db):
    match = db.ingredient_match("Xylometazoline", "0.1%", "Nasal Spray")
    assert match is not None
    assert match.auto_accept is False
    assert match.needs_review is True
    assert match.score == INGREDIENT_MATCH_SCORE
    assert INGREDIENT_MATCH_SCORE < AUTO_ACCEPT


def test_an_ingredient_without_a_matching_strength_or_form_gets_no_product(db):
    """Pseudoephedrine 60 mg Tab: المنتجات الموجودة 120MG كبسولة وسيرب."""
    validation = validate_medicine("Pseudoephedrine", "60 mg", "Tab", db)
    assert validation["status"] == "review"
    assert validation["product"] is None
    assert validation["match"]["kind"] == "ingredient"
    assert "مفيش منتج مطابق" in validation["note"]


def test_a_missing_strength_never_picks_a_product(db):
    """من غير تركيز مكتوب مفيش اختيار، حتى لو المنتج موجود."""
    validation = validate_medicine("Cefuroxime", "", "Tab", db)
    assert validation["status"] == "review"
    assert validation["product"] is None
    assert validation["strength_choice"] == "none"


def test_an_ambiguous_ingredient_says_so_in_the_note(db):
    validation = validate_medicine("Cefuroxime", "500 mg", "Tab", db)
    assert validation["status"] == "review"
    assert validation["ambiguous"] is True
    assert "أكتر من منتج" in validation["note"]
    assert validation["status"] != "in_db"


def test_an_ingredient_name_that_is_also_a_product_keeps_the_exact_path(db):
    """Ambroxol اسم مادة واسم منتج في القاعدة: المطابقة الحرفية هي اللي تتحسب."""
    validation = validate_medicine("Ambroxol", "30 mg", "Tab", db)
    assert validation["status"] == "in_db"
    assert validation["match"]["kind"] in {"exact", "brand_family"}


def test_a_brand_name_is_untouched(db):
    validation = validate_medicine("Panadol", "500 mg", "Tab", db)
    assert validation["status"] == "in_db"
    assert validation["match"]["kind"] == "exact"


def test_an_unknown_name_is_still_not_in_the_database(db):
    validation = validate_medicine("Zzzzunknownium", "5 mg", "Tab", db)
    assert validation["status"] == "not_in_db"
    assert validation["match"]["kind"] is None


def test_no_ingredient_match_ever_returns_in_db(db):
    for name, strength, form in (
        ("Cefuroxime", "500 mg", "Tab"),
        ("Desloratadine", "5 mg", "Tab"),
        ("Pseudoephedrine", "60 mg", "Tab"),
        ("Xylometazoline", "0.05%", "Nasal Spray"),
        ("Xylometazoline", "0.1%", "Nasal Spray"),
    ):
        validation = validate_medicine(name, strength, form, db)
        assert validation["match"]["kind"] == "ingredient", name
        assert validation["status"] == "review", name
        assert validation["match"]["auto_accept"] is False, name
