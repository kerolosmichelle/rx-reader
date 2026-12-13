"""POST /api/v1/read: صورة واحدة داخلة، جدول أدوية خارج.

الرحلة سبع خطوات (القسم 2): رفع، تجهيز، فحص جودة، قراءة بثلاث providers في
نفس الوقت، مقارنة، تحقق من القاعدة، عرض. أي شك بينتهي بـ unclear.
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from app.config import read_prompt
from app.contract import ContractError, parse_reading
from app.core.cache import Cache
from app.core.consensus import (
    NoReadings,
    ProviderAnswer,
    UnclearItem,
    compare,
    confidence_for,
)
from app.core.examples import IMAGE_CONSENTS, build_prompt, now_iso, select_examples
from app.core.image import ImageRejected, prepare_image, quality_report
from app.core.rerank import build_prompt as build_rerank_prompt
from app.core.rerank import decide as rerank_decide
from app.core.feedback import build_feedback
from app.core.validate import MedicineDB, display_name, validate_medicine

logger = logging.getLogger("roshtaty.read")

router = APIRouter(tags=["read"])

_ERROR_MESSAGES = {
    "quota": "حد الاستخدام اليومي خلص في الخدمات اللي بنقرا بيها",
    "network": "مشكلة في الشبكة",
    "service": "خطأ في الخدمة",
    "key": "مفتاح الخدمة مش مظبوط",
    "request": "الطلب نفسه فيه مشكلة",
    "parse": "الرد جه بشكل مش مفهوم",
    "unknown": "خطأ غير متوقع",
}


def answer_dict(answer: ProviderAnswer, include_raw: bool = False) -> dict:
    data = {
        "name": answer.provider,
        "model": answer.model,
        "ok": answer.ok,
        "latency_ms": answer.latency_ms,
        "error": answer.error,
        "error_kind": answer.error_kind,
    }
    if include_raw and answer.reading is not None:
        data["raw"] = answer.reading.raw
    return data


def strength_from_validation(validation: dict) -> str:
    """التركيز اللي بيتكمّل من القاعدة: من صف التحقق نفسه.

    `product_id` مش فريد في القاعدة (٣٠٦٧ id متكرر بين طبقة المجتمع وطبقة
    الهيئة، و٣٠٢٨ منهم تركيزهم مختلف)، فالبحث بالـ id كان ممكن يرجّع صف
    تركيزه مختلف. صف التحقق (`validation["product"]`) هو اللي اتحسب من الاسم
    والرقم المكتوب، فبناخد تركيزه هو.
    """
    product = validation.get("product") or {}
    return str(product.get("strength") or "").strip()


def unique_unclear(items: list[UnclearItem]) -> list[UnclearItem]:
    """صندوق unclear من غير تكرار: نفس النص بنفس السبب مرة واحدة."""
    seen: set[tuple[str, str]] = set()
    unique: list[UnclearItem] = []
    for item in items:
        key = (item.text, item.reason)
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def _summarise_failure(answers: list[ProviderAnswer]) -> str:
    kinds = [a.error_kind for a in answers if a.error_kind]
    if not kinds:
        return _ERROR_MESSAGES["unknown"]
    if all(kind == "quota" for kind in kinds):
        return _ERROR_MESSAGES["quota"]
    if all(kind == "network" for kind in kinds):
        return _ERROR_MESSAGES["network"]
    return _ERROR_MESSAGES["service"]


async def _ask_one(
    provider,
    prompt: str,
    image_bytes: bytes,
    example_images: list[bytes],
    cache: Cache,
    prompt_version: str,
    image_sha: str,
) -> tuple[ProviderAnswer, bool]:
    """قراءة واحدة: من الكاش لو موجودة، وإلا استدعاء الـ provider."""
    key = Cache.make_key(image_sha, prompt_version, provider.name, provider.model)
    cached = cache.get(key)
    if cached is not None:
        try:
            reading = parse_reading(cached["raw"])
        except (ContractError, KeyError):
            reading = None
        if reading is not None:
            return (
                ProviderAnswer(
                    provider=provider.name,
                    model=provider.model,
                    reading=reading,
                    latency_ms=int(cached.get("latency_ms", 0)),
                ),
                True,
            )

    result = await provider.read(image_bytes, prompt, example_images)
    if not result.ok:
        return (
            ProviderAnswer(
                provider=provider.name,
                model=provider.model,
                error=result.error,
                error_kind=result.error_kind,
                latency_ms=result.latency_ms,
            ),
            False,
        )

    try:
        reading = parse_reading(result.raw_text or "")
    except ContractError as exc:
        # مفيش JSON صالح: الاستجابة بتتحسب فاشلة ومش بتدخل المقارنة.
        # الرد الخام بيتحفظ معاها عشان الشكل يتشخص، واللوج بيوصف الشكل بس
        # من غير أي نص روشتة.
        logger.warning("%s returned an invalid contract: %s", provider.name, exc)
        return (
            ProviderAnswer(
                provider=provider.name,
                model=provider.model,
                error=f"invalid contract: {exc}",
                error_kind="parse",
                latency_ms=result.latency_ms,
                raw=result.raw_text,
            ),
            False,
        )

    if reading.stripped_keys:
        logger.info("%s extra keys removed: %s", provider.name, reading.stripped_keys)

    cache.set(key, {"raw": result.raw_text, "latency_ms": result.latency_ms})
    return (
        ProviderAnswer(
            provider=provider.name,
            model=provider.model,
            reading=reading,
            latency_ms=result.latency_ms,
        ),
        False,
    )


@router.post("/api/v1/read")
async def read_prescription(
    request: Request,
    image: UploadFile = File(...),
    allow_low_quality: bool = Form(False),
    save_example: bool = Form(False),
    consent: str = Form("none"),
    doctor_style: str = Form(""),
):
    settings = request.app.state.settings
    providers = request.app.state.providers
    db: MedicineDB | None = request.app.state.db
    store = request.app.state.store
    cache: Cache = request.app.state.cache

    raw = await image.read()
    try:
        prepared = prepare_image(raw, settings.image_max_side, settings.image_max_mb)
    except ImageRejected as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": exc.code, "message": exc.message, "details": exc.details},
        ) from exc

    quality = quality_report(prepared.data)
    if not quality.passed and not allow_low_quality:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "low_quality",
                "message": "الصورة مش واضحة، صوّر تاني في نور أحسن",
                "warnings": quality.warnings,
                "metrics": quality.metrics,
                "can_continue": True,
            },
        )

    if not providers:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "no_providers",
                "message": (
                    "مفيش provider جاهز. ضيف مفتاح واحد على الأقل في .env "
                    "أو خلي MOCK_MODE=auto عشان تجرب من غير مفاتيح."
                ),
            },
        )

    base_prompt = read_prompt(settings.prompt_version)
    # مفيش features للصورة الجديدة قبل القراءة، فبناخد آخر الأمثلة اللي فيها تصحيح
    features = {
        "lines": 0,
        "arabic_ratio": 0.0,
        "layout": "unknown",
        "doctor_style": doctor_style or None,
    }
    examples = select_examples(
        store.records(), features, settings.max_examples, use_features=False
    )
    prompt, example_images = build_prompt(base_prompt, examples, store)

    tasks = [
        asyncio.create_task(
            _ask_one(
                provider,
                prompt,
                prepared.data,
                example_images,
                cache,
                settings.prompt_version,
                prepared.sha256,
            )
        )
        for provider in providers
    ]
    try:
        collected = await asyncio.wait_for(
            asyncio.gather(*tasks), timeout=settings.total_timeout_s
        )
    except asyncio.TimeoutError:
        for task in tasks:
            task.cancel()
        raise HTTPException(
            status_code=504,
            detail={
                "code": "timeout",
                "message": "القراءة خدت وقت أطول من المسموح. جرّب تاني.",
            },
        ) from None

    answers = [answer for answer, _cached in collected]
    from_cache = any(cached for _answer, cached in collected)

    try:
        consensus = compare(answers, settings.consensus_min, settings.prompt_version)
    except NoReadings:
        # كل الـ providers فشلت: 502 برسالة مفهومة وسبب كل واحد
        logger.warning(
            "all providers failed: %s",
            [(a.provider, a.error_kind) for a in answers],
        )
        raise HTTPException(
            status_code=502,
            detail={
                "code": "all_providers_failed",
                "message": _summarise_failure(answers),
                "providers": [answer_dict(a) for a in answers],
            },
        ) from None
    except Exception:
        # خطأ في الكود نفسه مش في الـ providers: بيتسجل كامل ويتطلع 500،
        # مش بيتلبس على «كل الـ providers فشلت» ويفضل من غير أثر في اللوج
        logger.exception("consensus failed unexpectedly")
        raise

    validations: dict[int, dict] = {}
    for index, row in enumerate(consensus.medicines):
        if db is not None:
            validation = validate_medicine(row.name, row.strength, row.form, db)
        else:
            validation = {
                "status": "db_unavailable",
                "note": (
                    "قاعدة الأدوية مش موجودة: الاسم بيتعرض زي ما اتقرا. "
                    "الملف المفروض في app/data/medicines.db، وشوف MEDS_DB_PATH في .env"
                ),
                "match": None,
                "candidates": [],
                "ambiguous": False,
                "strength": {"value": None, "unit": "", "ok": True, "note": ""},
                "form": {"written": "", "db": "", "ok": True, "note": ""},
            }
        validations[index] = validation

        if validation["status"] == "reading_error":
            # التركيز مش منطقي: السطر كله بيروح unclear ومش بيتغير
            consensus.unclear.append(
                UnclearItem(
                    text=row.name,
                    reason=validation["note"],
                    readings=row.field_values.get("strength", {}),
                )
            )

    # --- المرحلة التانية (اختيارية): اختيار الاسم من مرشحين القاعدة ---
    rerank_stats = {"enabled": bool(settings.db_rerank), "asked": 0, "accepted": 0, "rejected": 0}
    decisions: dict[int, object] = {}
    if settings.db_rerank and db is not None:
        providers_by_name = {provider.name: provider for provider in providers}
        pending = []
        for index, row in enumerate(consensus.medicines):
            validation = validations[index]
            if validation["status"] not in {"review", "not_in_db"}:
                # exact مؤكد خلاص: مفيش سؤال يتسأل
                continue
            if not (validation.get("candidates") or []):
                continue
            provider_name = next(
                (name for name in row.providers if name in providers_by_name), None
            )
            if provider_name is None:
                continue
            pending.append((index, row, validation, providers_by_name[provider_name]))

        async def _ask_rerank(index, row, validation, provider):
            prompt = build_rerank_prompt(row.name, row.strength, row.form, validation["candidates"])
            try:
                result = await provider.ask(prompt)
            except Exception as exc:  # noqa: BLE001 - سؤال زيادة مايوقعش الطلب
                logger.warning("rerank call failed for %s: %s", row.name, exc.__class__.__name__)
                result = None
            answer = result.raw_text if result is not None and result.ok else None
            return index, row, validation, provider.name, answer

        if pending:
            gathered = await asyncio.gather(
                *(_ask_rerank(*item) for item in pending), return_exceptions=True
            )
            for item in gathered:
                if isinstance(item, BaseException):
                    logger.warning("rerank task failed: %s", item.__class__.__name__)
                    continue
                index, row, validation, provider_name, answer = item
                rerank_stats["asked"] += 1
                decisions[index] = rerank_decide(
                    row.name, row.strength, row.form, validation, answer, db, provider_name
                )

    medicines: list[dict] = []
    for index, row in enumerate(consensus.medicines):
        validation = validations[index]
        if validation["status"] == "reading_error":
            continue

        decision = decisions.get(index)
        note = None
        accepted = decision is not None and decision.accepted
        if accepted:
            # الاسم من القاعدة، بس مش سرًا: المقروء بيفضل في read_name والسبب في note
            confirmed = validate_medicine(decision.chosen or row.name, row.strength, row.form, db)
            if confirmed.get("status") == "in_db":
                rerank_stats["accepted"] += 1
                validation = confirmed
                note = f"الاسم اتأكد من القاعدة: {decision.chosen} (كان مقروء: {row.name})"
            else:
                accepted = False
        closest_note = None
        if decision is not None and not accepted and decision.closest:
            # مفيش تأكيد، بس السطر ده اسم دوا: بيدخل بأقرب منتج حقيقي في القاعدة،
            # والاسم المقروء بيفضل ظاهر، والثقة تبقى low
            confirmed = validate_medicine(decision.closest, row.strength, row.form, db)
            rerank_stats["rejected"] += 1
            rerank_stats["closest"] = rerank_stats.get("closest", 0) + 1
            validation = confirmed
            closest_note = (
                f"أقرب منتج في القاعدة: {decision.closest} — مش تأكيد، راجعه "
                f"(المرحلة التانية: {decision.reason})"
            )
        elif decision is not None and not accepted:
            rerank_stats["rejected"] += 1
            candidates = "، ".join(decision.candidates[:5])
            consensus.unclear.append(
                UnclearItem(
                    text=f"{row.name}: الاسم",
                    reason=(
                        f"مش متأكد من القاعدة ({decision.reason}) — "
                        f"المرشحين: {candidates or 'مفيش'}"
                    ),
                    readings=row.field_values.get("name", {}),
                )
            )

        match_kind = (validation.get("match") or {}).get("kind")
        # عدد اللي ردّ فعلاً، مش عدد اللي اتبعتلهم الطلب
        row.confidence = confidence_for(row, match_kind, consensus.providers_ok)
        if closest_note:
            row.confidence = "low"
        entry = row.as_dict()
        entry["read_name"] = row.name
        if accepted:
            shown = decision.chosen or row.name
        elif closest_note:
            shown = decision.closest or row.name
        else:
            shown = row.name
        entry["name"] = display_name(shown, validation)
        entry["validation"] = validation

        # التركيز: لو مش مكتوب والمنتج اللي في القاعدة ليه تركيز، بنكمله من القاعدة
        if not entry["strength"].strip() and validation.get("strength_choice") != "abstained":
            filled = strength_from_validation(validation)
            if filled:
                entry["strength"] = filled
                entry["strength_source"] = "database"
                note = (note + " · ") if note else ""
                note = f"{note}التركيز من القاعدة: {filled}"

        notes = [item for item in (note, closest_note) if item]
        if notes:
            entry["note"] = " · ".join(notes)
        medicines.append(entry)

    # المراجعة التانية: وجود الاسم وتكرار العلاج — من القاعدة، مش من الإنترنت
    feedback = build_feedback(medicines, db)

    image_id = uuid.uuid4().hex
    image_path: str | None = None
    if save_example and consent in IMAGE_CONSENTS:
        # الصورة بتتخزن بس لو synthetic أو بموافقة مكتوبة
        pending_dir = store.directory / "pending"
        pending_dir.mkdir(parents=True, exist_ok=True)
        path = pending_dir / f"{image_id}.jpg"
        path.write_bytes(prepared.data)
        image_path = str(path)

    model_result = {
        "medicines": [
            {
                key: value
                for key, value in row.as_dict().items()
                if key not in {"confidence", "providers", "fields_agreed"}
            }
            for row in consensus.medicines
        ],
        "unclear": [item.text for item in unique_unclear(consensus.unclear)],
        "notes": " / ".join(
            answer.reading.notes
            for answer in answers
            if answer.reading is not None and answer.reading.notes
        ),
    }

    session = {
        "image_id": image_id,
        "created_at": now_iso(),
        "prompt_version": settings.prompt_version,
        "image": prepared.as_dict(),
        "image_path": image_path,
        "quality": quality.as_dict(),
        "consent": consent,
        "doctor_style": doctor_style or None,
        "providers": [answer_dict(answer, include_raw=settings.store_raw) for answer in answers],
        "model_result": model_result,
        "examples_used": [record.get("id") for record in examples],
        "feedback": feedback,
    }
    settings.sessions_dir.mkdir(parents=True, exist_ok=True)
    (settings.sessions_dir / f"{image_id}.json").write_text(
        json.dumps(session, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # الرد الخام للـ providers اللي البارس رفضه — للتشخيص بس، وبيتسجل على
    # الديسك لو STORE_RAW=true. القراءة اللي نجحت مش بترجع هنا.
    raw_replies = {
        answer.provider: answer.raw
        for answer in answers
        if answer.error_kind == "parse" and answer.raw
    }

    unclear_items = unique_unclear(consensus.unclear)
    return {
        "image_id": image_id,
        "prompt_version": settings.prompt_version,
        "cached": from_cache,
        "medicines": medicines,
        "unclear": [item.as_dict() for item in unclear_items],
        "notes": consensus.notes,
        "feedback": feedback,
        "providers": [answer_dict(answer) for answer in answers],
        "stats": {
            "providers_ok": consensus.providers_ok,
            "providers_failed": consensus.providers_failed,
            "rerank": rerank_stats,
        },
        "quality": quality.as_dict(),
        "image": prepared.as_dict(),
        "examples_used": [record.get("id") for record in examples],
        "raw_replies": raw_replies,
        "created_at": session["created_at"],
    }
