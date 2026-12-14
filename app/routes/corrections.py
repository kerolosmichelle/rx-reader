"""POST /api/v1/corrections و GET /api/v1/examples/stats (القسم 8)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from app.contract import FIELDS, coerce_reading
from app.core.examples import (
    ALLOWED_CONSENTS,
    compute_features,
    diff_results,
    now_iso,
    stats,
)

router = APIRouter(tags=["corrections"])

# حروف تحكم مش مكانها في تصحيح: بتتخزن في الـ JSON وبتتحقن في الـ prompt
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


# المعرّف اللي /read بيرجّعه 32 حرف hex، بس أي معرّف من [A-Za-z0-9_-] مقبول.
# المهم إنه مافيهوش / ولا \ ولا . — كان "../../../../x" بيتحول لمسار ويقرا
# أي ملف JSON على الديسك، ومحتواه يدخل الـ prompt كـ«مثال تصحيح».
_IMAGE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _reject(code: str, message: str) -> None:
    raise HTTPException(status_code=422, detail={"code": code, "message": message})


def _session_path(settings, image_id: str) -> Path:
    """مسار ملف الجلسة، بعد التحقق إن المعرّف معرّف وإن المسار جوه المجلد."""
    if not _IMAGE_ID.fullmatch(image_id or ""):
        _reject(
            "invalid_image_id",
            "image_id مش مسموح: حروف وأرقام و- و_ بس، زي اللي بيرجع من /read",
        )
    root = settings.sessions_dir.resolve()
    path = (root / f"{image_id}.json").resolve()
    if path.parent != root:
        _reject("invalid_image_id", "image_id مش مسموح")
    return path


def _inside(path: Path, root: Path) -> bool:
    """الملف جوه المجلد ده؟ (بعد حل الرموز والمسارات النسبية)"""
    try:
        resolved = path.resolve()
    except OSError:
        return False
    return resolved == root or root in resolved.parents


def _load_session(path: Path) -> dict[str, Any]:
    """قراءة الجلسة: ملف تالف أو مش UTF-8 أو مسار مجلد = 422 برسالة واضحة.

    كانت كلها بترجع 500 لأن json.loads بيرمي على طول. والجلسات بتتكتب
    بـwrite_text مش atomic، فأي قطع أثناء الكتابة بيعمل جلسة تالفة.
    """
    try:
        session = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        _reject("unreadable_session", "ملف الجلسة مش مقروء (تالف أو مش UTF-8)")
        raise AssertionError from exc
    if not isinstance(session, dict):
        _reject("unreadable_session", "ملف الجلسة مش بالشكل المتوقع")
    for key, expected in (("model_result", dict), ("providers", list), ("image", dict)):
        if session.get(key) is not None and not isinstance(session.get(key), expected):
            _reject("unreadable_session", f"الجلسة فيها {key} بالشكل الغلط")
    # الجلسة اللي بتتحول لمثال لازم تكون جلسة قراءة حقيقية: صورة ببصمة
    # ونتيجة قراءة. ملف JSON أي كلام مش مثال.
    image = session.get("image") or {}
    if not isinstance(image.get("sha256"), str) or not image["sha256"].strip():
        _reject("unreadable_session", "الجلسة مفيهاش بصمة صورة: مش جلسة قراءة")
    if not isinstance(session.get("model_result"), dict):
        _reject("unreadable_session", "الجلسة مفيهاش نتيجة قراءة")
    return session


def _validate_correction(plain: dict[str, Any], settings) -> None:
    """حدود التصحيح: المكتبة بتغذّي الـ prompt، فالحجم والاسم والتحكم محدودين.

    الحدود هنا مش تجميل: سطر اسمه فاضي بيدخل الـ prompt كسطر عديم المعنى،
    ورد بآلاف السطور بيستهلك ميزانية كل طلب بعده.
    """
    max_rows = max(1, settings.corrections_max_medicines)
    max_chars = max(20, settings.correction_field_max_chars)
    medicines = plain.get("medicines") or []
    if len(medicines) > max_rows:
        _reject(
            "too_many_medicines",
            f"التصحيح فيه {len(medicines)} سطر، والحد {max_rows}. صحّح الصفحة على أجزاء.",
        )
    for index, item in enumerate(medicines, start=1):
        for field in FIELDS:
            value = item.get(field) or ""
            if len(value) > max_chars:
                _reject(
                    "field_too_long",
                    f"السطر {index}: خانة {field} أطول من {max_chars} حرف.",
                )
            if _CONTROL_CHARS.search(value):
                _reject(
                    "invalid_characters",
                    f"السطر {index}: خانة {field} فيها حروف تحكم مش مسموحة.",
                )
        if not (item.get("name") or "").strip():
            _reject(
                "empty_name",
                f"السطر {index} من غير اسم دوا. اكتب الاسم أو شيل السطر.",
            )
    unclear = plain.get("unclear") or []
    if len(unclear) > max_rows * 2:
        _reject(
            "too_many_unclear",
            f"صندوق unclear فيه {len(unclear)} سطر، والحد {max_rows * 2}.",
        )
    for text in unclear:
        if len(text) > max_chars:
            _reject("field_too_long", f"سطر في unclear أطول من {max_chars} حرف.")
        if _CONTROL_CHARS.search(text):
            _reject("invalid_characters", "سطر في unclear فيه حروف تحكم مش مسموحة.")
    notes = plain.get("notes") or ""
    if len(notes) > max_chars * 10:
        _reject("notes_too_long", f"الملاحظات أطول من {max_chars * 10} حرف.")


class MedicineIn(BaseModel):
    name: str = ""
    strength: str = ""
    form: str = ""
    dose: str = ""
    frequency: str = ""
    duration: str = ""


class CorrectionResult(BaseModel):
    medicines: list[MedicineIn] = Field(default_factory=list)
    unclear: list[str] = Field(default_factory=list)
    notes: str = ""

    def as_plain(self) -> dict[str, Any]:
        return {
            "medicines": [{field: getattr(m, field) for field in FIELDS} for m in self.medicines],
            "unclear": list(self.unclear),
            "notes": self.notes,
        }


class CorrectionIn(BaseModel):
    image_id: str
    corrected_result: CorrectionResult
    consent: str = "none"
    doctor_style: str | None = None
    layout: str | None = None

    @field_validator("consent")
    @classmethod
    def _check_consent(cls, value: str) -> str:
        if value not in ALLOWED_CONSENTS:
            raise ValueError(f"consent must be one of {sorted(ALLOWED_CONSENTS)}")
        return value


@router.post("/api/v1/corrections", status_code=201)
async def create_correction(request: Request, body: CorrectionIn):
    settings = request.app.state.settings
    store = request.app.state.store

    # الكتابة بتتقفل بالمفتاح لما API_KEYS متظبط: التصحيح بيدخل الـ prompt
    request.app.state.api_keys.check(request)

    session_path = _session_path(settings, body.image_id)
    if not session_path.exists():
        raise HTTPException(
            status_code=404,
            detail={"code": "unknown_image", "message": "مفيش قراءة بالـ image_id ده"},
        )
    session = _load_session(session_path)

    corrected_plain = body.corrected_result.as_plain()
    _validate_correction(corrected_plain, settings)
    try:
        corrected_reading = coerce_reading(corrected_plain)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_result", "message": str(exc)},
        ) from exc

    features = compute_features(
        corrected_reading,
        layout=body.layout or "unknown",
        doctor_style=body.doctor_style or session.get("doctor_style"),
    )
    diff = diff_results(session.get("model_result") or {}, corrected_plain)

    example_id = store.next_id()
    image_path = session.get("image_path")
    if body.consent not in {"synthetic", "written_by_colleague"}:
        # الصورة بتتمسح، الـ JSON بس هو اللي بيفضل
        image_path = None
    elif image_path:
        # الصورة بتتنقل من pending لمكتبة الأمثلة — بس لو مصدرها جوه مجلدات
        # المشروع المعروفة. مسار بره (من جلسة مصنوعة) بيتمسك كأنه مش موجود،
        # وإلا كان أي ملف على الديسك بيتحرك لمكتبة الأمثلة.
        source = Path(str(session["image_path"]))
        allowed = (settings.sessions_dir.resolve(), (store.directory / "pending").resolve())
        if not any(_inside(source, root) for root in allowed):
            # مسار بره مجلد الرفع: ممنوع نلمسه، والطلب يترفض بوضوح
            _reject("invalid_image_path", "مسار الصورة في الجلسة بره مجلد الرفع")
        else:
            target = store.directory / f"{example_id}.jpg"
            try:
                source.replace(target)
                image_path = str(target)
            except OSError:
                image_path = None

    record = {
        "id": example_id,
        "created_at": now_iso(),
        "origin": "api",
        "authenticated": bool(request.app.state.api_keys.required),
        "image_sha256": (session.get("image") or {}).get("sha256", ""),
        "image_path": image_path,
        "consent": body.consent,
        "prompt_version": session.get("prompt_version", settings.prompt_version),
        "providers": [
            {
                "name": provider.get("name"),
                "model": provider.get("model"),
                "raw": provider.get("raw", ""),
                "latency_ms": provider.get("latency_ms", 0),
            }
            for provider in session.get("providers", [])
        ],
        "model_result": session.get("model_result") or {},
        "corrected_result": corrected_plain,
        "diff": diff,
        "features": features,
    }
    store.save(record)
    return record


@router.get("/api/v1/examples/stats")
async def examples_stats(request: Request):
    store = request.app.state.store
    return stats(store.records())
