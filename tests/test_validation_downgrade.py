"""مطابقة الاسم مش تأكيد للسطر: التركيز والشكل وتفاصيل الاسم بتنزّل الحالة لـreview.

الأصل واحد: `status=in_db` كان بيتحسب من مطابقة الاسم بس، والتركيز والشكل
بيتسجلوا كملاحظة. فسطر زي `Ketofan · 50 mg · Supp` كان يرجع
`KETOFAN 200 SR Capsule` بـ`in_db` وثقة `high`.

الاتجاه كله تنزيل: مفيش حالة بتترفع لـin_db أو لثقة أعلى.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.validate import MedicineDB, display_name, validate_medicine
from app.providers.mock import MockProvider
from tests.conftest import make_image

DB_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "medicines.db"


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


# --- 1. التركيز المكتوب مش من تركيزات المنتج ---


def test_ketofan_50mg_suppository_is_not_confirmed_as_200mg_capsule(db):
    validation = validate_medicine("Ketofan", "50 mg", "Supp", db)
    assert validation["status"] != "in_db"
    shown = display_name("Ketofan", validation)
    assert "200" not in shown
    assert "Capsule" not in shown
    assert shown == "Ketofan"


def test_a_strength_that_is_not_in_the_product_is_not_confirmed(db):
    validation = validate_medicine("Augmentin", "500 mg", "Tab", db)
    assert validation["status"] != "in_db"
    assert validation["strength_choice"] == "abstained"
    assert "1GM" not in display_name("Augmentin", validation)


def test_panadol_250mg_does_not_show_500mg(db):
    validation = validate_medicine("Panadol", "250 mg", "Tab", db)
    assert validation["status"] != "in_db"
    assert "500" not in display_name("Panadol", validation)


def test_an_eda_row_without_a_strength_column_is_not_confirmed_against_a_number(db):
    # طبقة هيئة الدواء تركيزها في العمود فاضي (79.5% من القاعدة)
    validation = validate_medicine("Nexium", "80 mg", "Tab", db)
    assert validation["status"] != "in_db"


def test_the_note_names_the_written_value_and_the_product_value(db):
    # شرط القبول: الملاحظة تقول «المكتوب X والمنتج Y»
    strength = validate_medicine("Augmentin", "500 mg", "Tab", db)
    assert strength["status"] == "review"
    assert "المكتوب 500 mg" in strength["note"]
    assert "1GM" in strength["note"]

    form = validate_medicine("Augmentin", "1 gm", "Syr", db)
    assert form["status"] == "review"
    assert "الشكل المكتوب Syr" in form["note"]
    assert "Tab" in form["note"]


def test_a_rerank_candidate_with_a_different_number_is_refused(db):
    from app.core.rerank import decide

    validation = validate_medicine("Panadl", "250 mg", "Tab", db)
    answer = (
        '{"medicines":[{"name":"Panadol 500 mg","strength":"","form":"","dose":"",'
        '"frequency":"","duration":""}],"unclear":[],"notes":""}'
    )
    decision = decide("Panadl", "250 mg", "Tab", validation, answer, db, "mock-a")
    assert decision.accepted is False
    assert "المكتوب 250 mg" in decision.reason


# --- 2. الشكل ---


def test_a_different_form_is_not_confirmed(db):
    validation = validate_medicine("Augmentin", "1 gm", "Syr", db)
    assert validation["status"] != "in_db"
    assert validation["form"]["ok"] is False
    assert "Tablet" not in display_name("Augmentin", validation)


def test_the_same_form_and_strength_is_still_confirmed(db):
    validation = validate_medicine("Augmentin", "1 gm", "Tab", db)
    assert validation["status"] == "in_db"
    assert validation["strength_choice"] == "matched"
    assert display_name("Augmentin", validation) == "Augmentin 1GM Tablet"


# --- 3. تفصيل في الاسم مش في المنتج ---


def test_a_marker_in_the_read_name_blocks_exactness(db):
    validation = validate_medicine("Sirdalud MR", "4 mg", "Cap", db)
    assert validation["status"] != "in_db"


def test_a_number_in_the_read_name_missing_from_the_product_blocks_exactness(db):
    validation = validate_medicine("Concor Plus 5 mg", "5 mg", "Tab", db)
    assert validation["status"] != "in_db"


# --- 4. الثقة ---


def test_high_confidence_needs_a_product_that_matches_what_was_read(client):
    read = (
        '{"medicines":[{"name":"Ketofan","strength":"50 mg","form":"Supp","dose":"1",'
        '"frequency":"1-0-1","duration":"5 days"}],"unclear":[],"notes":"synthetic"}'
    )
    with client("agree") as api:
        api.app.state.providers = [
            MockProvider("mock-a", raw=read),
            MockProvider("mock-b", raw=read),
            MockProvider("mock-c", raw=read),
        ]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )
    assert response.status_code == 200
    row = response.json()["medicines"][0]
    assert row["validation"]["status"] != "in_db"
    assert row["confidence"] != "high"
    assert row["name"] == "Ketofan"
    assert row["strength"] == "50 mg"


def test_an_exact_match_is_still_high_confidence(client):
    read = (
        '{"medicines":[{"name":"Augmentin","strength":"1 gm","form":"Tab","dose":"1 tablet",'
        '"frequency":"1-0-1","duration":"7 days"}],"unclear":[],"notes":"synthetic"}'
    )
    with client("agree") as api:
        api.app.state.providers = [
            MockProvider("mock-a", raw=read),
            MockProvider("mock-b", raw=read),
            MockProvider("mock-c", raw=read),
        ]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )
    row = response.json()["medicines"][0]
    assert row["validation"]["status"] == "in_db"
    assert row["confidence"] == "high"
