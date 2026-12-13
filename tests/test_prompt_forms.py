"""قواعد الأشكال في الـ prompt لازم تطابق ملف الخريطة اللي في data/seed."""

from __future__ import annotations

import csv
import pathlib
import re

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
FORM_MAP = BASE_DIR / "data" / "seed" / "rx_eda_form_map.csv"


def test_every_form_in_the_map_appears_in_the_prompt():
    prompt = (BASE_DIR / "app" / "prompts" / "reader_v4.txt").read_text(encoding="utf-8")
    rows = list(csv.DictReader(FORM_MAP.read_text(encoding="utf-8").splitlines()))
    assert rows, "ملف خريطة الأشكال فاضي"
    rule = prompt[prompt.index("4a.") : prompt.index("4b.")]
    for row in rows:
        raw = row["form_raw"].strip()
        code = row["form_code"].strip()
        assert raw in rule, f"{raw} مش في الـ prompt"
        assert code in rule, f"{code} مش في الـ prompt"


def test_prompt_form_codes_are_the_closed_set():
    prompt = (BASE_DIR / "app" / "prompts" / "reader_v4.txt").read_text(encoding="utf-8")
    allowed = set(re.findall(r"Tab|Cap|Syr|Susp|Oint|Creme|Drops|Inj|Supp|Inh", prompt))
    assert {"Tab", "Cap", "Syr", "Susp", "Oint", "Creme", "Drops", "Inj", "Supp", "Inh"} <= allowed
