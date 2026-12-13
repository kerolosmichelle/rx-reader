"""تصنيف جداول التداخل: مفيش أي صف بيتعرض للمستخدم.

`rx_pairs_avoid` (13) و`rx_pairs_caution` (225) مستخرجة آليًا من نشرات FDA.
12 من 13 صف avoid معلَّمين في القاعدة نفسها إنهم مش منع صريح، وصفوف caution
كتير اقتباسها مش بيذكر الدوا التاني أو صياغته نفي. فالاختبارات هنا بتثبت إن:

- ولا صف avoid بيعدّي للعرض؛
- الفلتر بيشيل الاقتباس اللي مش بيذكر الدوا التاني أو اللي صياغته نفي؛
- اللي بيعدّي بيروح ملف مراجعة بشرية، مش للواجهة؛
- رد `/api/v1/read` مافيهوش أي بند تداخل.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.core.interactions import (
    classify,
    is_negation,
    pair_count,
    quote_mentions,
    review_rows,
    summary,
)
from app.core.validate import MedicineDB
from app.providers.mock import MockProvider
from scripts.review_interactions import load_pairs, render
from tests.conftest import make_image

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "app" / "data" / "medicines.db"
REVIEW_PATH = ROOT / "docs" / "rx-interactions-review.md"


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(DB_PATH)


@pytest.fixture(scope="module")
def pairs() -> list[dict]:
    return load_pairs(DB_PATH)


def product_id(db: MedicineDB, name: str) -> int:
    return next(product.product_id for product in db.products if product.name == name)


def test_the_database_pairs_are_reachable(db):
    found = db.interaction_pairs([product_id(db, "Alphafen"), product_id(db, "Aggrex")])
    assert found
    first = found[0]
    assert {first["first"], first["second"]} == {"Ibuprofen", "Acetylsalicylic Acid"}
    assert first["tier"] == "avoid"
    assert first["quote"]


def test_no_avoid_row_is_ever_classified_for_display(pairs):
    avoid = [pair for pair in pairs if pair["tier"] == "avoid"]
    assert len(avoid) == 13
    assert [pair for pair in avoid if classify(pair) != "excluded"] == []


def test_the_avoid_rows_are_flagged_in_the_database_itself(pairs):
    flagged = [pair for pair in pairs if pair["tier"] == "avoid" and pair["context_flag"]]
    assert len(flagged) == 12


def test_a_quote_that_does_not_name_the_other_drug_is_excluded():
    pair = {
        "first": "Diclofenac Sodium",
        "second": "Furosemide",
        "tier": "caution",
        "quote": "Diuretics: Clinical studies showed reduced natriuretic effect.",
    }
    assert quote_mentions(pair["quote"], pair["second"]) is False
    assert classify(pair) == "excluded"


def test_negation_wording_is_excluded():
    pair = {
        "first": "Paracetamol(Acetaminophen)",
        "second": "Warfarin",
        "tier": "caution",
        "quote": "The interaction of warfarin with acetaminophen has not been studied.",
    }
    assert quote_mentions(pair["quote"], pair["second"]) is True
    assert is_negation(pair["quote"]) is True
    assert classify(pair) == "excluded"


def test_a_quote_naming_the_other_drug_goes_to_review():
    pair = {
        "first": "Albendazole",
        "second": "Dexamethasone",
        "tier": "caution",
        "quote": "Dexamethasone: albendazole sulfoxide concentrations were about 56% higher.",
    }
    assert classify(pair) == "review"
    assert review_rows([pair]) == [pair]


def test_the_parenthetical_name_is_matched_too():
    assert quote_mentions("Acetaminophen increases INR.", "Paracetamol(Acetaminophen)")


def test_the_summary_accounts_for_every_row(pairs):
    counts = summary(pairs)
    assert counts["total"] == 238
    assert counts["avoid"] == 13
    assert counts["caution"] == 225
    assert counts["excluded"] + counts["review"] == counts["total"]
    assert counts["review"] < counts["caution"]


def test_the_review_file_matches_the_database(pairs):
    assert REVIEW_PATH.exists(), "شغّل python3 scripts/review_interactions.py"
    assert REVIEW_PATH.read_text(encoding="utf-8") == render(pairs)


def test_the_review_file_covers_every_row_that_passed_the_filter(pairs):
    text = REVIEW_PATH.read_text(encoding="utf-8")
    rows = review_rows(pairs)
    assert f"محتاج مراجعة بشرية: {len(rows)} صف" in text
    assert f"أزواج فريدة في قايمة المراجعة: {pair_count(rows)}" in text
    assert text.count("### ") >= len(rows)


def test_the_review_rows_come_from_the_caution_table_only(pairs):
    assert {pair["tier"] for pair in review_rows(pairs)} == {"caution"}


def test_the_read_response_carries_no_interaction_item(client, pairs):
    """الصف avoid اللي في القاعدة موجود فعلًا، وبرضه مابيوصلش للرد."""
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
    assert [item for item in body["feedback"] if item.get("kind") == "interaction"] == []


def test_the_read_route_does_not_import_the_interaction_module():
    source = (ROOT / "app" / "routes" / "read.py").read_text(encoding="utf-8")
    assert "interactions" not in source


def test_the_caution_table_has_no_context_flag_column():
    """الفلتر شغال على النص، مش على عمود مش موجود."""
    connection = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        columns = [row[1] for row in connection.execute("PRAGMA table_info(rx_pairs_caution)")]
    finally:
        connection.close()
    assert "context_flag" not in columns
