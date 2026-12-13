"""فحص التداخل من جداول القاعدة: كانت موجودة ومحدش بيقراها.

rx_pairs_avoid (13) و rx_pairs_caution (225) أزواج مواد من نشرات FDA، وكل
صف فيه الاقتباس. الفحص بيرجّع بنود للمراجعة (needs_pharmacist=True)، مش حكم.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.interactions import build_interaction_feedback
from app.core.validate import MedicineDB
from app.providers.mock import MockProvider
from tests.conftest import make_image

DB_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "medicines.db"


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


def product_id(db: MedicineDB, name: str) -> int:
    return next(product.product_id for product in db.products if product.name == name)


def entry(db: MedicineDB, name: str) -> dict:
    return {"name": name, "validation": {"product": {"product_id": product_id(db, name)}}}


def test_the_database_pairs_are_reachable(db):
    pairs = db.interaction_pairs([product_id(db, "Alphafen"), product_id(db, "Aggrex")])
    assert pairs
    first = pairs[0]
    assert {first["first"], first["second"]} == {"Ibuprofen", "Acetylsalicylic Acid"}
    assert first["tier"] == "avoid"
    assert first["quote"]


def test_a_pair_in_the_prescription_becomes_a_review_item(db):
    items = build_interaction_feedback(
        [entry(db, "Alphafen"), entry(db, "Aggrex")], db
    )
    assert len(items) == 1
    item = items[0]
    assert item["kind"] == "interaction"
    assert item["tier"] == "avoid"
    assert item["needs_pharmacist"] is True
    assert item["quote"]
    assert "Ibuprofen" in item["names"]


def test_a_single_medicine_has_no_interaction(db):
    assert build_interaction_feedback([entry(db, "Alphafen")], db) == []


def test_two_unrelated_medicines_have_no_interaction(db):
    assert build_interaction_feedback(
        [entry(db, "Alphafen"), entry(db, "Allergetone")], db
    ) == []


def test_an_entry_without_a_product_is_skipped(db):
    entries = [entry(db, "Alphafen"), {"name": "Unknown", "validation": {}}]
    assert build_interaction_feedback(entries, db) == []


def test_the_same_pair_is_reported_once(db):
    entries = [entry(db, "Alphafen"), entry(db, "Aggrex"), entry(db, "Aggrex")]
    assert len(build_interaction_feedback(entries, db)) == 1


def test_the_read_response_carries_the_interaction_item(client):
    reply = (
        '{"medicines":['
        '{"name":"Alphafen","strength":"600 mg","form":"Tab","dose":"1","frequency":"1-0-1","duration":"3 days"},'
        '{"name":"Aggrex","strength":"75 mg","form":"Tab","dose":"1","frequency":"1-0-0","duration":"30 days"}'
        '],"unclear":[],"notes":"synthetic"}'
    )
    with client("agree") as api:
        api.app.state.providers = [
            MockProvider("mock-a", raw=reply),
            MockProvider("mock-b", raw=reply),
            MockProvider("mock-c", raw=reply),
        ]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )
    assert response.status_code == 200
    body = response.json()
    interactions = [item for item in body["feedback"] if item["kind"] == "interaction"]
    assert len(interactions) == 1
    assert interactions[0]["tier"] == "avoid"
