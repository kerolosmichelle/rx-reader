"""كاش التحقق: نفس السطر ما يتحسبش تاني، والنتيجة ما تتلوثش.

`validate_medicine` على main بيمسح القاعدة كلها (14,770 منتج) لكل سطر، وده
أغلى حاجة في مسار العرض: نفس السطر بيتسأل مرة للعرض ومرة لما المرحلة
التانية تأكد الاسم. الكاش بيحفظ النتيجة على المفتاح الخام.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core import validate as validate_module
from app.core.validate import MedicineDB, validate_medicine
from tests.conftest import make_image

DB_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "medicines.db"


@pytest.fixture
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


def test_second_identical_call_does_not_touch_the_database(db, monkeypatch):
    calls = {"n": 0}
    original = db.lookup

    def counting_lookup(*args, **kwargs):
        calls["n"] += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(db, "lookup", counting_lookup)

    first = validate_medicine("Augmentin", "1 gm", "Tab", db)
    assert calls["n"] == 1
    second = validate_medicine("Augmentin", "1 gm", "Tab", db)
    assert calls["n"] == 1  # من الكاش
    assert second == first
    stats = db.validation_cache_stats()
    assert stats["hits"] == 1 and stats["misses"] == 1


def test_different_strength_or_form_is_a_different_entry(db):
    validate_medicine("Augmentin", "1 gm", "Tab", db)
    validate_medicine("Augmentin", "375 mg", "Tab", db)
    validate_medicine("Augmentin", "1 gm", "Syr", db)
    assert db.validation_cache_stats()["size"] == 3


def test_the_returned_result_is_a_copy(db):
    first = validate_medicine("Augmentin", "1 gm", "Tab", db)
    first["status"] = "tampered"
    first["candidates"].append({"name": "Fake"})
    second = validate_medicine("Augmentin", "1 gm", "Tab", db)
    assert second["status"] == "in_db"
    assert all(candidate["name"] != "Fake" for candidate in second["candidates"])


def test_the_cache_is_bounded(db, monkeypatch):
    monkeypatch.setattr(validate_module, "VALIDATION_CACHE_MAX", 5)
    for index in range(12):
        validate_medicine(f"Name{index}", "", "", db)
    assert len(db.validation_cache) <= 5


def test_two_databases_do_not_share_a_cache(db):
    other = MedicineDB(DB_PATH)
    validate_medicine("Augmentin", "1 gm", "Tab", db)
    assert other.validation_cache_stats()["size"] == 0


def test_a_read_fills_the_cache_and_health_reports_it(client):
    with client("agree") as api:
        before = api.get("/api/v1/health").json()["database"]["validation_cache"]
        assert before["hits"] == 0
        assert api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}
        ).status_code == 200
        after = api.get("/api/v1/health").json()["database"]["validation_cache"]
    # الصفحة فيها 3 سطور، وكل سطر بيتحقق منه مرة على الأقل
    assert after["misses"] >= 3
    assert after["size"] >= 3
