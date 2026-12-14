"""تستات مطابقة السطور بالاسم في eval/score.py.

قبل التعديل كانت المطابقة بالترتيب: أي اختلاف في ترتيب السطور كان بيحسب كل
السطور غلط، والأرقام كانت بتطلع أسوأ من الحقيقة.
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from eval.score import align, score_one  # noqa: E402


def _labels(*names: str) -> list[dict]:
    return [{"name": name, "strength": "", "form": ""} for name in names]


def _predicted(*names: str) -> list[dict]:
    return [{"name": name, "strength": "", "form": ""} for name in names]


def test_order_does_not_matter():
    pairs = align(_labels("Augmentin", "Panadol", "Ventolin"),
                  _predicted("Ventolin", "Augmentin", "Panadol"))
    assert all(index is not None for _position, index in pairs)


def test_shuffled_order_scores_all_names_correct():
    row = score_one(
        {"medicines": _labels("Augmentin", "Panadol", "Ventolin")},
        {"medicines": _predicted("Ventolin", "Augmentin", "Panadol")},
    )
    assert row["name_exact"] == 3
    assert row["true_positive"] == 3
    assert row["false_positive"] == 0
    assert row["false_negative"] == 0


def test_wrong_name_is_a_false_positive_and_a_miss():
    row = score_one(
        {"medicines": _labels("Augmentin", "Panadol")},
        {"medicines": _predicted("Augmentin", "Stopadol")},
    )
    assert row["true_positive"] == 1
    assert row["false_positive"] == 1
    assert row["false_negative"] == 1


def test_missing_line_counts_as_miss_only():
    row = score_one(
        {"medicines": _labels("Augmentin", "Panadol")},
        {"medicines": _predicted("Augmentin")},
    )
    assert (row["true_positive"], row["false_positive"], row["false_negative"]) == (1, 0, 1)


def test_arabic_spelling_variants_still_match():
    row = score_one(
        {"medicines": _labels("أموكسيسيلين")},
        {"medicines": _predicted("اموكسيسيلين")},
    )
    assert row["true_positive"] == 1
