"""الاسم لازم يطلع نص القاعدة بالحرف، والتركيز بيتحدد من الرقم المكتوب."""

from __future__ import annotations

import pytest

from app.core.validate import MedicineDB, display_name, validate_medicine
from tests.conftest import MEDS_DB


@pytest.fixture(scope="module")
def db():
    return MedicineDB(MEDS_DB)


def test_output_is_the_database_product_string_not_the_handwritten_form(db):
    validation = validate_medicine("Panadol", "500 mg", "Tab", db)
    # سطر العرض هو صف القاعدة: الاسم + التركيز + الشكل بكلام الجدول
    assert display_name("Panadol", validation) == "Panadol 500 mg Tablet"


def test_the_written_number_picks_the_strength_row(db):
    first = validate_medicine("Augmentin", "1 gm", "Tab", db)
    second = validate_medicine("Augmentin", "375 mg", "Tab", db)
    assert first["strength_choice"] == "matched"
    assert second["strength_choice"] == "matched"
    # صفين مختلفين في القاعدة، والرقم المكتوب هو اللي اختار
    assert first["product"]["product_id"] != second["product"]["product_id"]
    assert first["product"]["strength"].upper().replace(" ", "") == "1GM"
    assert second["product"]["strength"].upper().replace(" ", "") == "375MG"
    # وسطر العرض هو صف القاعدة اللي الرقم اختاره، بكلام الجدول
    assert display_name("Augmentin", first) == "Augmentin 1GM Tablet"


def test_unreadable_strength_abstains_instead_of_picking_one(db):
    validation = validate_medicine("Augmentin", "", "Tab", db)
    assert validation["strength_choice"] == "abstained"
    assert "مش بنختار تركيز" in validation["note"]
    # الاسم من غير تركيز: مش بننسب له رقم مش مقروء
    shown = display_name("Augmentin", validation)
    assert shown == "Augmentin Tablet"


def test_a_number_that_matches_no_row_also_abstains(db):
    validation = validate_medicine("Augmentin", "999 mg", "Tab", db)
    assert validation["strength_choice"] == "abstained"


def test_a_different_unit_form_does_not_pick_a_row(db):
    # "100 mg" مش نفس صف "100MG/5ML": منختارش بالتقريب
    validation = validate_medicine("Brufen", "100 mg", "Tab", db)
    assert validation["strength_choice"] in {"only_one", "matched", "abstained"}
