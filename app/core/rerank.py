"""المرحلة التانية: اختيار الاسم من مرشحين القاعدة (اختياري، DB_RERANK).

المرحلة الأولى بتقرا الصورة وبترجّع العقد زي ما هو. المرحلة التانية سؤال
رخيص لنفس الـ provider: «الاسم المقروء ده، والتركيز والشكل، والمرشحين دول —
هو أنهي واحد فيهم، ولا مفيش؟». الهدف إن الموديل يختار من اللي القاعدة
عارفاه بدل ما يخمّن اسم من دماغه.

قواعد صارمة (القسم ٧ من المواصفات):

- ممنوع الاسم يتغير من غير ما القاعدة تأكد الاختيار: لازم الاختيار يكون واحد
  من المرشحين اللي اتبعتوا، والمطابقة بعد كده تعدّي نفس حدود القاعدة
  (auto_accept) والتركيز والشكل يبقوا متوافقين.
- ممنوع المرحلة التانية تخترع منتج مش في القايمة اللي شافتها.
- اللي ما اتحسمش بيفضل زي ما اتقرا، وبيتضاف لصندوق unclear بالمرشحين عشان
  يبقى قدام بني آدم.
- كل ده مقفول بـ DB_RERANK عشان نقدر نقيس الفرق مع/بدون.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.contract import ContractError, parse_reading
from app.core.normalize import name_key
from app.core.validate import validate_medicine

logger = logging.getLogger("roshtaty.rerank")

RERANK_PROMPT = """You are checking one medicine name against a list of real products from an Egyptian medicine database.

Read name: {name}
Read strength: {strength}
Read form: {form}

Candidate products from the database:
{candidates}

Question: which candidate is the same product as the read name?

Rules:
- Choose only from the candidates above. Never write a product that is not in the list.
- If the strength or form contradicts a candidate, do not choose it.
- If none of them is the same product, choose none. Do not guess.

Return ONLY this JSON, nothing before or after it:

{{"medicines":[{{"name":"<exact candidate name, or empty string if none>","strength":"","form":"","dose":"","frequency":"","duration":""}}],"unclear":[],"notes":"<short reason>"}}
"""


@dataclass
class RerankDecision:
    """نتيجة سؤال واحد: مقبول ولا مرفوض، وليه، وأقرب منتج لو مفيش تأكيد."""

    read_name: str
    chosen: str | None = None
    closest: str | None = None
    provider: str | None = None
    candidates: list[str] = field(default_factory=list)
    reason: str = ""
    error: str | None = None

    @property
    def accepted(self) -> bool:
        return self.chosen is not None


def candidate_lines(candidates: list[dict]) -> str:
    lines = []
    for item in candidates:
        strength = item.get("strength") or "?"
        form = item.get("form") or "?"
        lines.append(f"- {item.get('name')} ({strength}, {form})")
    return "\n".join(lines)


def build_prompt(name: str, strength: str, form: str, candidates: list[dict]) -> str:
    return RERANK_PROMPT.format(
        name=name or "(not read)",
        strength=strength or "(not read)",
        form=form or "(not read)",
        candidates=candidate_lines(candidates),
    )


def pick(answer_text: str | None, candidates: list[dict]) -> tuple[str | None, str]:
    """يقرا رد المرحلة التانية ويرجّع (الاسم المختار أو None، سبب)."""
    if not answer_text:
        return None, "رد فاضي من المرحلة التانية"
    try:
        reading = parse_reading(answer_text)
    except ContractError as exc:
        return None, f"رد المرحلة التانية مش عقد صالح: {exc}"

    named = [m.name.strip() for m in reading.medicines if m.name.strip()]
    if not named:
        return None, "المرحلة التانية قالت مفيش اختيار"

    chosen = named[0]
    by_key = {name_key(item.get("name") or ""): item.get("name") or "" for item in candidates}
    key = name_key(chosen)
    if key not in by_key:
        # اخترع حاجة مش في القايمة: مرفوض، ومش بنحاول نظبطه
        return None, f"اختيار مش في قايمة المرشحين: {chosen}"
    return by_key[key], ""


def closest_candidate(validation: dict) -> str | None:
    """أقرب منتج في القاعدة للاسم المقروء (أعلى score)، أو None لو مفيش مرشحين."""
    candidates = validation.get("candidates") or []
    if not candidates:
        return None
    best = max(candidates, key=lambda item: float(item.get("score") or 0.0))
    return best.get("name") or None


def decide(
    read_name: str,
    strength: str,
    form: str,
    validation: dict,
    answer_text: str | None,
    db,
    provider_name: str | None = None,
) -> RerankDecision:
    """قرار واحد من رد واحد. منفصل عن الشبكة عشان يتجرب لوحده."""
    candidates = validation.get("candidates") or []
    decision = RerankDecision(
        read_name=read_name,
        candidates=[item.get("name") or "" for item in candidates],
        provider=provider_name,
    )
    if not candidates:
        decision.reason = "مفيش مرشحين في القاعدة"
        return decision

    # حتى لو المرحلة التانية مااختارتش، الاسم لازم يبقى منتج حقيقي من القاعدة
    decision.closest = closest_candidate(validation)

    chosen, reason = pick(answer_text, candidates)
    if chosen is None:
        decision.reason = reason
        return decision

    # الاختيار لازم يعدّي نفس حدود القاعدة، وإلا يبقى مجرد اقتراح
    check = validate_medicine(chosen, strength, form, db)
    if check.get("status") != "in_db":
        details = "، ".join(check.get("downgrades") or [])
        decision.reason = f"الاختيار {chosen} مش مطابقة مؤكدة في القاعدة"
        if details:
            decision.reason = f"{decision.reason}: {details}"
        return decision
    if not (check.get("strength") or {}).get("ok", True):
        decision.reason = f"التركيز مختلف عن {chosen}"
        return decision
    if not (check.get("form") or {}).get("ok", True):
        decision.reason = f"الشكل مختلف عن {chosen}"
        return decision
    if name_key(chosen) == name_key(read_name):
        decision.reason = "الاسم المقروء هو نفسه الاسم في القاعدة"
        return decision

    decision.chosen = chosen
    decision.reason = ""
    return decision
