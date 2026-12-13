"""المطابقة بالاسم العربي: الروشتة المصرية بتتكتب عربي كتير.

القاعدة فيها name_ar لـ3,067 منتج، وlookup كان بيبص على الاسم اللاتيني بس،
فأي روشتة عربية كانت ترجع «مش في القاعدة» وتنزل لمسار «أقرب منتج» بتخمين.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.normalize import name_key
from app.core.validate import MedicineDB, display_name, validate_medicine
from app.providers.mock import MockProvider
from tests.conftest import make_image

DB_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "medicines.db"


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


def test_the_arabic_database_name_is_indexed(db):
    assert len(db.by_arabic_key) > 1000
    assert db.by_arabic_key.get(name_key("أوجمينتين"))


def test_an_arabic_read_reaches_the_latin_product(db):
    validation = validate_medicine("أوجمينتين", "1 جم", "Tab", db)
    assert validation["status"] == "in_db"
    assert validation["strength_choice"] == "matched"
    assert display_name("أوجمينتين", validation) == "Augmentin 1GM Tablet"


def test_alef_and_hamza_spellings_match_the_same_product(db):
    for spelling in ("أوجمينتين", "اوجمينتين", "إوجمينتين"):
        validation = validate_medicine(spelling, "1 جم", "Tab", db)
        assert validation["status"] == "in_db", spelling


def test_diacritics_and_tatweel_are_ignored(db):
    assert name_key("أوجمينتيــن") == name_key("أوجمينتين")
    assert name_key("أَوْجِمِينْتِين") == name_key("اوجمينتين")
    assert name_key("  أوجمينتين  ") == name_key("اوجمينتين")


def test_ta_marbuta_and_ya_are_folded():
    assert name_key("كبسولة") == name_key("كبسوله")
    assert name_key("مستشفى") == name_key("مستشفي")


def test_a_wrong_arabic_strength_is_not_confirmed(db):
    validation = validate_medicine("أوجمينتين", "500 mg", "Tab", db)
    assert validation["status"] != "in_db"
    assert display_name("أوجمينتين", validation) == "أوجمينتين"


def test_an_arabic_typo_does_not_become_exact(db):
    validation = validate_medicine("اوجميتين", "1 جم", "Tab", db)
    assert validation["status"] != "in_db"


def test_the_full_read_reports_high_confidence_for_an_arabic_exact_match(client):
    read = (
        '{"medicines":[{"name":"أوجمينتين","strength":"1 جم","form":"Tab","dose":"1 tablet",'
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
    assert response.status_code == 200
    row = response.json()["medicines"][0]
    assert row["read_name"] == "أوجمينتين"
    assert row["name"] == "Augmentin 1GM Tablet"
    assert row["validation"]["status"] == "in_db"
    assert row["confidence"] == "high"


def test_latin_lookups_are_unchanged(db):
    validation = validate_medicine("Augmentin", "1 gm", "Tab", db)
    assert validation["status"] == "in_db"
    assert display_name("Augmentin", validation) == "Augmentin 1GM Tablet"
