"""سطر العرض لازم يكون صف القاعدة زي ما هو، مش صيغة الخط."""

from __future__ import annotations

import pathlib

from app.core.validate import MedicineDB, display_line, display_name, validate_medicine

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "app" / "data" / "medicines.db"


def test_line_is_the_table_row_with_the_tables_own_spelling():
    row = {"name": "Voltaren", "strength": "50MG", "form_raw": "Tablet"}
    assert display_line(row) == "Voltaren 50MG Tablet"


def test_line_skips_missing_strength():
    row = {"name": "Voltaren", "strength": "", "form_raw": "Tablet"}
    assert display_line(row) == "Voltaren Tablet"


def test_line_keeps_the_table_strength_text_without_respacing():
    row = {"name": "Augmentin", "strength": "1GM", "form_raw": "Tablet"}
    assert display_line(row) == "Augmentin 1GM Tablet"


def test_abstained_strength_is_not_put_in_the_line():
    validation = {
        "status": "in_db",
        "strength_choice": "abstained",
        "product": {"name": "Voltaren", "strength": "50MG", "form_raw": "Tablet"},
    }
    assert display_name("فولتارين", validation) == "Voltaren Tablet"


def test_display_matches_the_database_row():
    db = MedicineDB(DB_PATH)
    validation = validate_medicine("Voltaren", "50MG", "Tab", db)
    product = validation["product"]
    assert product and product["name"] == "Voltaren"
    shown = display_name("فولتارين", validation)
    assert shown == display_line(product)
    assert shown.startswith("Voltaren ")
    assert product["strength"] in shown
    assert product["form_raw"] in shown


def test_name_not_in_db_keeps_the_read_name():
    db = MedicineDB(DB_PATH)
    validation = validate_medicine("Xyzzy", "", "", db)
    assert display_name("Xyzzy", validation) == "Xyzzy"
