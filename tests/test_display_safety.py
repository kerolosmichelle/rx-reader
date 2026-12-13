"""سطر العرض ما يعرضش صف قاعدة لمطابقة مش مؤكدة.

التراجع اللي اتصلح هنا: `display_name` كان بياخد صف القاعدة لأي مطابقة فيها
منتج، بما فيها `review` (تشابه حروف أو عيلة اسم). النتيجة إن روشتة فيها
«Amoxicillin/Clavulanic acid 1 gm Tab» كانت تتعرض «Amoxicillin 500MG
Capsule» — مادة واحدة بدل تركيبة، وتركيز من القاعدة مش من الروشتة.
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


def test_review_from_a_brand_family_keeps_the_read_name(db):
    read = "Amoxicillin/Clavulanic acid"
    validation = validate_medicine(read, "1 gm", "Tab", db)
    assert validation["status"] == "review"
    # صف القاعدة لسه موجود للمراجعة، بس مش هو المعروض
    assert any("Amoxicillin" in candidate["name"] for candidate in validation["candidates"])
    shown = display_name(read, validation)
    assert shown == read
    assert "500MG" not in shown
    assert "Capsule" not in shown


def test_fuzzy_review_keeps_the_read_name(db):
    read = "Marcofe"
    validation = validate_medicine(read, "100 mg", "", db)
    assert validation["status"] == "review"
    assert validation["match"]["kind"] == "fuzzy"
    assert any(candidate["name"] == "Marcofen" for candidate in validation["candidates"])
    assert display_name(read, validation) == read


def test_confirmed_match_still_shows_the_database_row(db):
    validation = validate_medicine("Augmentin", "1 gm", "Tab", db)
    assert validation["status"] == "in_db"
    assert validation["strength_choice"] == "matched"
    assert display_name("Augmentin", validation) == "Augmentin 1GM Tablet"


def test_database_strength_is_not_shown_when_the_written_one_differs(db):
    validation = validate_medicine("Augmentin", "500 mg", "Tab", db)
    assert validation["status"] == "in_db"
    assert validation["strength_choice"] == "abstained"
    shown = display_name("Augmentin", validation)
    assert shown == "Augmentin Tablet"
    # 500 mg مش من تركيزات أوجمينتين في القاعدة، فمفيش 1GM يتحط جنبه
    assert "1GM" not in shown


def test_api_shows_the_read_name_for_a_review_match(client):
    reply = (
        '{"medicines":[{"name":"Amoxicillin/Clavulanic acid","strength":"1 gm",'
        '"form":"Tab","dose":"1 tablet","frequency":"1-0-1","duration":"7 days"}],'
        '"unclear":[],"notes":"synthetic"}'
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
    row = response.json()["medicines"][0]
    assert row["read_name"] == "Amoxicillin/Clavulanic acid"
    assert row["name"] == "Amoxicillin/Clavulanic acid"
    assert row["validation"]["status"] == "review"
    assert row["validation"]["candidates"]
    assert "500MG" not in row["name"]
