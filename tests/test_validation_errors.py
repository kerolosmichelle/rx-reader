"""أخطاء التحقق والرسائل: mcg، product_id مش فريد، المقارنة، والتكرار.

كل حالة هنا كانت بتطلع نتيجة غلط في صمت: تركيز بالميكروجرام بيتحسب «خطأ
قراءة»، تركيز بيتكمّل من صف قاعدة غلط، وقراءتين في نفس الوقت بياخدوا نفس
الـ id ويكتبوا فوق بعض.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

import pytest

from app.core.examples import ExampleStore
from app.core.validate import MedicineDB, parse_strength, validate_medicine
from app.routes.read import strength_from_validation, unique_unclear
from app.core.consensus import UnclearItem
from tests.conftest import make_image

DB_PATH = Path(__file__).resolve().parent.parent / "app" / "data" / "medicines.db"


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


# --- الميكروجرام ---


def test_micrograms_are_compared_after_conversion():
    assert parse_strength("20001 mcg").ok is True  # 20 مجم، منطقي
    assert parse_strength("25000000 mcg").ok is False  # 25 جرام، خطأ قراءة
    assert parse_strength("20000 mg").ok is True


def test_microgram_strength_is_not_a_reading_error(db):
    validation = validate_medicine("Sirdalud", "20001 mcg", "Tab", db)
    assert validation["status"] != "reading_error"
    assert validation["strength"]["ok"] is True


# --- product_id مش فريد ---


class _FakeDB:
    """قاعدة بتعمل الحاجة الغلط: نفس الـ id لصفين بتركيزين مختلفين."""

    def product_by_id(self, product_id):
        raise AssertionError("ممنوع البحث بالـ id: الـ id مش فريد")


def test_strength_comes_from_the_validated_row_not_the_id(db):
    validation = validate_medicine("Augmentin", "1 gm", "Tab", db)
    assert validation["product"]["strength"].upper().replace(" ", "") == "1GM"
    assert strength_from_validation(validation) == validation["product"]["strength"]
    # الدالة مبتحتاجش القاعدة أصلًا، فمفيش بحث بالـ id
    assert strength_from_validation({"product": {"strength": "375MG"}}) == "375MG"
    assert strength_from_validation({"product": None}) == ""


def test_read_fills_strength_without_looking_up_by_id(client, db, monkeypatch):
    import app.routes.read as read_route

    monkeypatch.setattr(read_route, "validate_medicine", lambda *args, **kwargs: {
        "status": "in_db",
        "note": "موجود في القاعدة",
        "match": {"kind": "exact", "score": 1.0, "canonical_name": "Panadol 500 mg", "auto_accept": True},
        "product": {"product_id": 1, "name": "Panadol 500 mg", "strength": "500 mg", "form": "Tab", "tier": "official_eda"},
        "strength_choice": "only_one",
        "strength_written": "",
        "candidates": [],
        "ambiguous": False,
        "strength": {"value": None, "unit": "", "ok": True, "note": ""},
        "form": {"written": "", "db": "Tab", "ok": True, "note": ""},
    })
    reply = (
        '{"medicines":[{"name":"Panadol","strength":"","form":"","dose":"","frequency":"",'
        '"duration":""}],"unclear":[],"notes":""}'
    )
    from app.providers.mock import MockProvider

    with client("agree") as api:
        api.app.state.providers = [MockProvider("mock-a", raw=reply), MockProvider("mock-b", raw=reply)]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )
    assert response.status_code == 200
    row = response.json()["medicines"][0]
    assert row["strength"] == "500 mg"
    assert row["strength_source"] == "database"


# --- المقارنة ---


def test_an_unexpected_error_in_compare_is_not_reported_as_provider_failure(client, monkeypatch):
    import app.routes.read as read_route

    def boom(*args, **kwargs):
        raise RuntimeError("bug in compare")

    monkeypatch.setattr(read_route, "compare", boom)
    with client("agree") as api:
        with pytest.raises(RuntimeError):
            api.post("/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={})


def test_all_providers_failing_is_still_a_502(client):
    from app.providers.mock import MockProvider

    with client("agree") as api:
        api.app.state.providers = [
            MockProvider("mock-a", raw="not json at all"),
            MockProvider("mock-b", raw="still not json"),
        ]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "all_providers_failed"


# --- التكرار والـ id ---


def test_unclear_box_has_no_duplicate_items():
    items = [
        UnclearItem(text="S?rdal 2mg", reason="مش مقروء"),
        UnclearItem(text="S?rdal 2mg", reason="مش مقروء"),
        UnclearItem(text="S?rdal 2mg", reason="سبب تاني"),
    ]
    unique = unique_unclear(items)
    assert len(unique) == 2


def test_two_threads_never_take_the_same_id(tmp_path):
    store = ExampleStore(tmp_path / "examples")
    ids: list[str] = []
    lock = threading.Lock()

    def grab():
        for _ in range(20):
            value = store.next_id()
            with lock:
                ids.append(value)

    threads = [threading.Thread(target=grab) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(ids) == 160
    assert len(set(ids)) == 160


def test_concurrent_saves_write_separate_records(tmp_path):
    store = ExampleStore(tmp_path / "examples")

    def save_one(index: int):
        store.save({"id": store.next_id(), "created_at": f"2026-12-13T10:00:{index:02d}+02:00"})

    threads = [threading.Thread(target=save_one, args=(index,)) for index in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    files = sorted((tmp_path / "examples").glob("ex-*.json"))
    assert len(files) == 20
    assert len({json.loads(path.read_text(encoding="utf-8"))["id"] for path in files}) == 20
