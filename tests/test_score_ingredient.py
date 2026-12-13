"""عدّاد ingredient_identified في التقرير: منفصل عن name_resolved ومابيخلطش معاه."""

from __future__ import annotations

import pathlib
import sys

from app.core.validate import MedicineDB, validate_medicine

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.score import aggregate, render_table, score_one  # noqa: E402

DB_PATH = ROOT / "app" / "data" / "medicines.db"


def result_with(validation: dict, name: str = "Cefuroxime") -> dict:
    return {
        "medicines": [
            {
                "name": name,
                "strength": "500 mg",
                "form": "Tab",
                "dose": "",
                "frequency": "",
                "duration": "",
                "validation": validation,
            }
        ],
        "unclear": [],
    }


def test_an_ingredient_line_is_counted_separately():
    db = MedicineDB(DB_PATH)
    validation = validate_medicine("Cefuroxime", "500 mg", "Tab", db)
    assert validation["match"]["kind"] == "ingredient"
    row = score_one({"medicines": [{"name": "Cefuroxime", "strength": "500 mg", "form": "Tab"}]},
                    result_with(validation))
    assert row["ingredient_identified"] == 1
    # ومش بيتحسب إجابة: الحالة review، فـname_resolved مابيزيدش
    assert row["name_resolved"] == 0


def test_an_exact_match_is_not_counted_as_an_ingredient_line():
    db = MedicineDB(DB_PATH)
    validation = validate_medicine("Panadol", "500 mg", "Tab", db)
    row = score_one({"medicines": [{"name": "Panadol", "strength": "500 mg", "form": "Tab"}]},
                    result_with(validation, name="Panadol"))
    assert row["ingredient_identified"] == 0
    assert row["name_resolved"] == 1


def test_the_aggregate_sums_the_counter():
    db = MedicineDB(DB_PATH)
    rows = [
        score_one({"medicines": [{"name": "Cefuroxime"}]},
                  result_with(validate_medicine("Cefuroxime", "500 mg", "Tab", db))),
        score_one({"medicines": [{"name": "Panadol"}]},
                  result_with(validate_medicine("Panadol", "500 mg", "Tab", db), name="Panadol")),
    ]
    total = aggregate(rows)
    assert total["ingredient_identified"] == 1
    assert total["name_resolved"] == 1


def test_the_report_shows_it_next_to_name_resolved_without_mixing():
    total = aggregate(
        [
            score_one(
                {"medicines": [{"name": "Cefuroxime"}]},
                result_with(
                    validate_medicine("Cefuroxime", "500 mg", "Tab", MedicineDB(DB_PATH))
                ),
            )
        ]
    )
    text = "\n".join(render_table("الكل", total))
    assert "ingredient_identified" in text
    assert "أسماء اتحلت لمنتج في القاعدة" in text
    assert "مش داخل اللي فوق" in text
