"""فحص التداخل بين مواد الروشتة من جداول القاعدة.

القاعدة فيها `rx_pairs_avoid` (13) و`rx_pairs_caution` (225): أزواج مواد
مستخرجة من نشرات FDA (الاقتباس محفوظ مع كل صف)، ومحدش كان بيقراها في أي
مسار. الفحص هنا بيقارن مواد الروشتة بالأزواج دي ويرجّع بنود للمراجعة.

قواعد صريحة:

- البند اقتراح للمراجعة، مش حكم: `needs_pharmacist` دايمًا True، والاقتباس
  الإنجليزي بيتحفظ زي ما هو مع مصدره.
- مفيش تخمين على مستوى الاسم التجاري: المطابقة على `rx_medicine_ingredients`
  (طبقة المجتمع بس، لأن طبقة الهيئة مفيهاش تركيب).
- لو الروشتة فيها مادة واحدة، مفيش تداخل أصلًا.
"""

from __future__ import annotations

from typing import Any

AVOID = "avoid"
CAUTION = "caution"

_LABELS = {
    AVOID: "تداخل لازم يتجنب (من نشرة الدواء)",
    CAUTION: "تداخل يحتاج حذر (من نشرة الدواء)",
}


def _product_ids(entries: list[dict]) -> list[int]:
    ids: list[int] = []
    for entry in entries:
        product = (entry.get("validation") or {}).get("product") or {}
        try:
            product_id = int(product.get("product_id"))
        except (TypeError, ValueError):
            continue
        if product_id not in ids:
            ids.append(product_id)
    return ids


def build_interaction_feedback(entries: list[dict], db: Any) -> list[dict]:
    """بنود التداخل بين مواد الروشتة، أو [] لو مفيش بيانات كافية."""
    if db is None or len(entries) < 2:
        return []
    product_ids = _product_ids(entries)
    if len(product_ids) < 2:
        return []
    try:
        pairs = db.interaction_pairs(product_ids)
    except Exception:  # noqa: BLE001 - الفحص الإضافي مايوقعش الطلب
        return []

    items: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for pair in pairs:
        names = tuple(sorted((str(pair.get("first") or ""), str(pair.get("second") or ""))))
        if not all(names) or names in seen:
            continue
        seen.add(names)
        tier = str(pair.get("tier") or CAUTION)
        items.append(
            {
                "kind": "interaction",
                "title": f"«{names[0]}» و«{names[1]}»: {_LABELS.get(tier, _LABELS[CAUTION])}",
                "detail": (
                    "الزوج ده موجود في جداول التداخل اللي جوه القاعدة، والاقتباس تحت "
                    "من النشرة نفسها. راجع مع الصيدلي قبل الصرف."
                ),
                "names": [names[0], names[1]],
                "products": [],
                "tier": tier,
                "quote": str(pair.get("quote") or ""),
                "label_section": str(pair.get("label_section") or ""),
                "needs_pharmacist": True,
            }
        )
    return items
