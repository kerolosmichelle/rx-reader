"""الفهرسة الجديدة لازم تدّي نفس نتيجة المسح القديم بالحرف.

الفهرسة (perf/db-lookup-index) بتشيل مسح الـ 14,770 منتج من كل سطر. الخطر
الوحيد في تحسين زي ده إنه يغيّر مطابقة أو ترتيب مرشح من غير ما حد ياخد باله.
عشان كده المرجع القديم (المسح الكامل) منسوخ هنا حرفيًا، والاختبار بيقارن
النتيجتين على أسماء حقيقية من القاعدة، وأسماء متغيرة، وأسماء مش موجودة.
"""

from __future__ import annotations

import pytest

from app.core.normalize import (
    is_prefix_family,
    levenshtein,
    name_key,
    similarity,
)
from app.core.validate import (
    BRAND_FAMILY_SCORE,
    EXACT_SCORE,
    FORM_BONUS,
    FUZZY_MIN,
    MAX_CANDIDATES,
    STRENGTH_BONUS,
    SUGGESTION_MIN,
    Match,
    MedicineDB,
    Product,
)
from tests.conftest import MEDS_DB


@pytest.fixture(scope="module")
def db() -> MedicineDB:
    return MedicineDB(MEDS_DB)


# --- المرجع: نفس كود main قبل الفهرسة، منسوخ حرفيًا -------------------------


def _legacy_rank(db: MedicineDB, scored: dict[int, tuple[float, str, Product]]) -> Match:
    ranked = sorted(
        scored.values(),
        key=lambda item: (-item[0], 0 if item[2].tier == "community" else 1, item[2].name),
    )
    best_score, best_kind, best_product = ranked[0]

    candidates: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    for score, kind, product in ranked:
        fingerprint = (product.name_key, product.strength, product.form_code)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        candidates.append(
            {
                "name": product.name,
                "tier": product.tier,
                "strength": product.strength,
                "form": product.form_code,
                "ingredients": product.ingredients,
                "score": round(score, 3),
                "match": kind,
            }
        )
        if len(candidates) >= MAX_CANDIDATES:
            break

    top_keys = {
        product.name_key for score, _kind, product in ranked if abs(score - best_score) < 1e-9
    }
    return Match(
        kind=best_kind,
        score=round(best_score, 3),
        auto_accept=best_score >= 0.92,
        needs_review=FUZZY_MIN <= best_score < 0.92,
        canonical_name=best_product.name,
        product=best_product,
        candidates=candidates,
        ambiguous=len(top_keys) > 1,
    )


def _legacy_suggestions(db: MedicineDB, key: str) -> Match:
    scored: list[tuple[float, Product]] = []
    for product in db.products:
        other = product.name_key
        if not other:
            continue
        if abs(len(other) - len(key)) > 4:
            continue
        score = similarity(key, other)
        if score >= SUGGESTION_MIN:
            scored.append((score, product))
    scored.sort(key=lambda item: -item[0])
    seen_keys: set[str] = set()
    candidates = []
    for score, product in scored:
        if product.name_key in seen_keys:
            continue
        seen_keys.add(product.name_key)
        candidates.append(
            {
                "name": product.name,
                "tier": product.tier,
                "strength": product.strength,
                "form": product.form_code,
                "ingredients": product.ingredients,
                "score": round(score, 3),
                "match": "suggestion",
            }
        )
        if len(candidates) >= 3:
            break
    return Match(kind=None, score=0.0, candidates=candidates)


def legacy_lookup(db: MedicineDB, name: str, strength: str = "", form: str = "") -> Match:
    key = name_key(name)
    if not key:
        return Match()

    scored: dict[int, tuple[float, str, Product]] = {}

    def add(product: Product, score: float, kind: str) -> None:
        bonus = 0.0
        if db._strength_matches(strength, product):
            bonus += STRENGTH_BONUS
        if db._form_matches(form, product):
            bonus += FORM_BONUS
        total = min(1.0, score + bonus)
        current = scored.get(id(product))
        if current is None or total > current[0]:
            scored[id(product)] = (total, kind, product)

    for product in db.by_key.get(key, []):
        add(product, EXACT_SCORE, "exact")

    for product in db.products:
        if product.name_key == key:
            continue
        if is_prefix_family(key, product.name_key):
            add(product, BRAND_FAMILY_SCORE, "brand_family")

    for product in db.products:
        other = product.name_key
        if not other or other == key:
            continue
        if abs(len(other) - len(key)) > 3:
            continue
        if other[:1] != key[:1]:
            continue
        score = 1.0 - levenshtein(key, other) / max(len(key), len(other))
        if score >= FUZZY_MIN:
            add(product, min(0.99, score), "fuzzy")

    if not scored:
        return _legacy_suggestions(db, key)
    return _legacy_rank(db, scored)


# --- مقارنة ----------------------------------------------------------------


def _shape(match: Match) -> tuple:
    return (
        match.kind,
        match.score,
        match.auto_accept,
        match.needs_review,
        match.canonical_name,
        match.product.product_id if match.product else None,
        match.ambiguous,
        [(item["name"], item["strength"], item["form"], item["score"], item["match"]) for item in match.candidates],
    )


def _names(db: MedicineDB) -> list[tuple[str, str, str]]:
    """أسماء حقيقية + أسماء متغيرة + أسماء مش موجودة، بتركيز وشكل متنوعين."""
    cases: list[tuple[str, str, str]] = []
    sample = db.products[::137][:26]
    for product in sample:
        cases.append((product.name, "", ""))
    for product in sample[:8]:
        cases.append((product.name, product.strength, product.form_code))
    for product in sample[:8]:
        # تعديل حرف واحد: أقرب اسم للفازي
        name = product.name
        if len(name) > 4:
            cases.append((name[:-1], "", ""))
            cases.append((name[:3] + "x" + name[4:], "", ""))
    cases.append(("PANADOL ADVANCE", "", ""))
    cases.append(("panadol extra", "", ""))
    cases.append(("Augmentin", "1 gm", "Tab"))
    cases.append(("كونجستال", "", ""))
    cases.append(("XYZNOTREAL", "", ""))
    cases.append(("Zzzzz", "", ""))
    cases.append(("A", "", ""))
    return cases


def test_indexed_lookup_matches_full_scan(db):
    cases = _names(db)
    mismatches = []
    for name, strength, form in cases:
        old = legacy_lookup(db, name, strength, form)
        new = db.lookup(name, strength, form)
        if _shape(old) != _shape(new):
            mismatches.append((name, strength, form, _shape(old), _shape(new)))
    assert not mismatches, f"{len(mismatches)} من {len(cases)} اختلفوا: {mismatches[:2]}"


def test_indexed_lookup_is_much_faster_than_full_scan(db):
    import time

    names = [product.name for product in db.products[::500][:10]]

    started = time.perf_counter()
    for name in names:
        legacy_lookup(db, name)
    legacy_ms = (time.perf_counter() - started) * 1000 / len(names)

    started = time.perf_counter()
    for name in names:
        db.lookup(name)
    indexed_ms = (time.perf_counter() - started) * 1000 / len(names)

    # مش بنقيس رقم مطلق (الجهاز بيختلف)، بس الفرق لازم يبقى واضح
    assert indexed_ms < legacy_ms / 10, f"indexed={indexed_ms:.2f}ms legacy={legacy_ms:.2f}ms"


def test_product_by_id_and_siblings_use_the_index(db):
    product = db.products[100]
    assert db.product_by_id(product.product_id) is product
    assert db.product_by_id(-1) is None
    assert db.siblings(product) == [
        item for item in db.products if item.name_key == product.name_key
    ]
