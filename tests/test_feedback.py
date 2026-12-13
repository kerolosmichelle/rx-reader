"""المراجعة التانية: اسم مش موجود، وتكرار في العلاج — كلها للصيدلي."""

from __future__ import annotations

import pathlib

import pytest

from app.core.feedback import build_feedback
from app.core.validate import MedicineDB, validate_medicine

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "app" / "data" / "medicines.db"


@pytest.fixture(scope="module")
def db():
    return MedicineDB(DB_PATH)


def entry(db, read_name: str, strength: str = "", form: str = "") -> dict:
    validation = validate_medicine(read_name, strength, form, db)
    product = validation.get("product") or {}
    shown = f"{product.get('name') or read_name} {product.get('strength') or ''}".strip()
    return {"read_name": read_name, "name": shown, "validation": validation}


def test_unknown_name_is_reported_plainly(db):
    items = build_feedback([entry(db, "Xyzzy")], db)
    assert len(items) == 1
    item = items[0]
    assert item["kind"] == "not_a_product"
    assert "مش موجود كمنتج" in item["title"]
    assert "الصيدلي" in item["detail"]
    assert item["needs_pharmacist"] is True


def test_two_antibiotics_are_the_same_class(db):
    first = entry(db, "Amoxil", "500MG", "Tab")
    second = entry(db, "Azithroglob", "500MG", "Tab")
    items = build_feedback([first, second], db)
    assert [item["kind"] for item in items] == ["same_class"]
    assert "Antibiotic" in items[0]["detail"]
    assert "الصيدلي" in items[0]["detail"]


def test_same_active_ingredient_is_a_duplicate(db):
    first = entry(db, "Amoxil", "500MG", "Tab")
    second = entry(db, "Amoxil", "125MG/5ML", "Susp")
    items = build_feedback([first, second], db)
    assert [item["kind"] for item in items] == ["same_ingredient"]
    assert "Amoxicillin" in items[0]["detail"]


def test_duplicate_wins_over_class_and_is_reported_once(db):
    items = build_feedback(
        [
            entry(db, "Amoxil", "500MG", "Tab"),
            entry(db, "Amoxil", "125MG/5ML", "Susp"),
            entry(db, "Azithroglob", "500MG", "Tab"),
        ],
        db,
    )
    kinds = [item["kind"] for item in items]
    assert kinds.count("same_ingredient") == 1
    assert kinds.count("same_class") == 2  # كل واحد من الأموكسيل مع الأزيثرومايسين


def test_single_product_has_nothing_to_review(db):
    assert build_feedback([entry(db, "Amoxil", "500MG", "Tab")], db) == []


def test_every_item_is_worded_as_a_question_for_the_pharmacist(db):
    items = build_feedback(
        [entry(db, "Xyzzy"), entry(db, "Amoxil", "500MG", "Tab"), entry(db, "Azithroglob", "500MG", "Tab")],
        db,
    )
    assert items
    for item in items:
        assert item["needs_pharmacist"] is True
        assert "الصيدلي" in item["detail"]


def test_api_returns_feedback_apart_from_the_table(post_image):
    from tests.conftest import make_image

    body = post_image(make_image(), variant="agree").json()
    assert "feedback" in body
    assert isinstance(body["feedback"], list)
    # المراجعة حاجة لوحدها، مش جوه سطور الجدول
    assert all("feedback" not in row for row in body["medicines"])
    for item in body["feedback"]:
        assert item["needs_pharmacist"] is True
        assert "الصيدلي" in item["detail"]
