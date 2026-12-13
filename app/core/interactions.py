"""فحص التداخل: قراءة جداول القاعدة وتصنيفها، من غير أي عرض للمستخدم.

القاعدة فيها `rx_pairs_avoid` (13) و`rx_pairs_caution` (225) مستخرجة من نشرات
FDA. الجداول دي **مش جاهزة للعرض**:

- 12 من 13 صف في `rx_pairs_avoid` معلَّمين في القاعدة نفسها (`context_flag`)
  إنهم مش منع صريح — مثال: Omeprazole + Amoxicillin، وده علاج ثلاثي معتاد.
- صفوف `caution` كتير منها الاقتباس مش بيذكر الدوا التاني أصلًا، أو صياغته
  نفي («has not been studied»)، أو اقتباس عن دوا تالت.

فالمديول ده **مابيعرضش حاجة**: بيقرا، ويفلتر آليًا، ويطلّع ملف مراجعة لبني
آدم. أي عرض في الواجهة محتاج تصنيف بشري الأول.
"""

from __future__ import annotations

import re
from typing import Any

AVOID = "avoid"
CAUTION = "caution"

# صياغة نفي/غياب دليل: الاقتباس بيقول «مفيش دراسة/مفيش تفاعل»، مش تحذير.
_NEGATION = re.compile(
    r"(not been (studied|established|evaluated|formally)|no formal|no significant|"
    r"no clinically (significant|relevant)|there is no|not known|no evidence|"
    r"has not been|have not been|not been reported)",
    re.IGNORECASE,
)


def _name_variants(name: str) -> list[str]:
    """أشكال اسم المادة اللي ممكن تظهر في الاقتباس.

    «Paracetamol(Acetaminophen)» → paracetamol و acetaminophen.
    """
    text = (name or "").strip()
    variants = {text.lower()}
    for part in re.split(r"[()/,]+", text):
        part = part.strip().lower()
        if len(part) >= 4:
            variants.add(part)
    return [variant for variant in variants if len(variant) >= 4]


def quote_mentions(quote: str, name: str) -> bool:
    text = (quote or "").lower()
    return any(variant in text for variant in _name_variants(name))


def is_negation(quote: str) -> bool:
    return bool(_NEGATION.search(quote or ""))


def classify(pair: dict[str, Any]) -> str:
    """تصنيف صف واحد: excluded / review.

    - avoid: مستبعد دايمًا — القاعدة نفسها بتقول إنه مش منع صريح
      (`context_flag`)، والكود مش بيقراه، فمفيش صف avoid صالح للعرض النهاردة.
    - caution: بيتقبل للمراجعة البشرية بس لو الاقتباس بيذكر الدوا التاني
      بالاسم ومش صياغة نفي.
    """
    if str(pair.get("tier") or "") == AVOID:
        return "excluded"
    quote = str(pair.get("quote") or "")
    if not quote_mentions(quote, str(pair.get("second") or "")):
        return "excluded"
    if is_negation(quote):
        return "excluded"
    return "review"


def review_rows(pairs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """الصفوف اللي محتاجة مراجعة بشرية، بلا تكرار وبالاقتباس الكامل."""
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for pair in pairs:
        if classify(pair) != "review":
            continue
        first, second = str(pair.get("first") or ""), str(pair.get("second") or "")
        if not first or not second:
            continue
        quote = " ".join(str(pair.get("quote") or "").split())
        key = (first, second, quote)
        if key in seen:
            continue
        seen.add(key)
        rows.append(pair)
    return rows


def pair_count(pairs: list[dict[str, Any]]) -> int:
    return len({tuple(sorted((str(p.get("first") or ""), str(p.get("second") or "")))) for p in pairs})


def summary(pairs: list[dict[str, Any]]) -> dict[str, int]:
    counts = {"total": len(pairs), "avoid": 0, "caution": 0, "excluded": 0, "review": 0}
    for pair in pairs:
        tier = str(pair.get("tier") or CAUTION)
        if tier in counts:
            counts[tier] += 1
        counts[classify(pair)] += 1
    return counts
