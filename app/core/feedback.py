"""مراجعة تانية بعد القراءة: اسم مش موجود، وتكرار في العلاج.

الفحص كله من قاعدة الأدوية اللي عندنا، من غير أي بحث على الإنترنت وقت
الطلب. كل بند هنا اقتراح للصيدلي يراجعه، مش حكم على الروشتة.
"""

from __future__ import annotations

from typing import Any


def _row_name(entry: dict) -> str:
    return str(entry.get("name") or entry.get("read_name") or "").strip()


def _product(entry: dict) -> dict:
    return (entry.get("validation") or {}).get("product") or {}


def _ingredients(entry: dict, db: Any) -> list[dict]:
    product = _product(entry)
    if db is None or not product or product.get("tier") != "community":
        return []
    try:
        return db.ingredients_for(int(product.get("product_id")))
    except (TypeError, ValueError, AttributeError):
        return []


def build_feedback(entries: list[dict], db: Any = None) -> list[dict]:
    """بيرجّع بنود المراجعة، وكلها محتاجة تأكيد الصيدلي."""
    items: list[dict] = []

    # ١. الاسم مش موجود كمنتج
    for entry in entries:
        status = (entry.get("validation") or {}).get("status") or ""
        if status != "not_in_db":
            continue
        name = _row_name(entry)
        items.append(
            {
                "kind": "not_a_product",
                "title": f"«{name}» مش موجود كمنتج في القاعدة",
                "detail": (
                    "مفيش منتج بالاسم ده في قاعدة الأدوية المصرية اللي بنقرا منها. "
                    "ممكن يكون الاسم مكتوب غلط أو المنتج مش مسجّل. راجع مع الصيدلي."
                ),
                "names": [name],
                "products": [],
                "needs_pharmacist": True,
            }
        )

    # ٢ و٣. نفس المادة الفعالة، أو نفس المجموعة العلاجية
    resolved: list[tuple[dict, dict, list[dict]]] = []
    for entry in entries:
        product = _product(entry)
        if product.get("name"):
            resolved.append((entry, product, _ingredients(entry, db)))

    for first in range(len(resolved)):
        for second in range(first + 1, len(resolved)):
            entry_a, product_a, ingredients_a = resolved[first]
            entry_b, product_b, ingredients_b = resolved[second]
            name_a, name_b = _row_name(entry_a), _row_name(entry_b)
            shown_a = f"{product_a.get('name')} {product_a.get('strength') or ''}".strip()
            shown_b = f"{product_b.get('name')} {product_b.get('strength') or ''}".strip()

            names_b = {item["name"] for item in ingredients_b}
            shared = [item["name"] for item in ingredients_a if item["name"] in names_b]
            if shared:
                items.append(
                    {
                        "kind": "same_ingredient",
                        "title": "نفس المادة الفعالة في سطرين",
                        "detail": (
                            f"«{name_a}» و«{name_b}» فيهم نفس المادة الفعالة "
                            f"({' + '.join(shared)})، يعني جرعة مكررة من نفس الدوا. "
                            "راجع مع الصيدلي قبل ما تمشي على الروشتة."
                        ),
                        "names": [name_a, name_b],
                        "products": [shown_a, shown_b],
                        "needs_pharmacist": True,
                    }
                )
                continue

            classes_b = {item.get("drug_class") for item in ingredients_b if item.get("drug_class")}
            same_class = sorted(
                {
                    item["drug_class"]
                    for item in ingredients_a
                    if item.get("drug_class") and item["drug_class"] in classes_b
                }
            )
            if same_class:
                items.append(
                    {
                        "kind": "same_class",
                        "title": "نفس المجموعة العلاجية",
                        "detail": (
                            f"«{name_a}» و«{name_b}» من نفس المجموعة "
                            f"({' + '.join(same_class)}). لو الاتنين مطلوبين مع بعض، "
                            "خد رأي الصيدلي قبل ما تكمل."
                        ),
                        "names": [name_a, name_b],
                        "products": [shown_a, shown_b],
                        "needs_pharmacist": True,
                    }
                )

    return items
