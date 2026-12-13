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

# image_id هو uuid4().hex اللي بيتولد في /api/v1/read. أي حاجة تانية مش
# معرّف جلسة، وممنوع تدخل في مسار ملف (ده كان بيسمح بقراءة أي ملف .json
# على الجهاز عبر image_id زي ../../x).
_SESSION_ID = re.compile(r"[0-9a-f]{32}")


def _session_path(sessions_dir: Path, image_id: str) -> Path:
    """مسار جلسة آمن: المعرّف بس، ومفيش خروج من مجلد الجلسات."""
    if not _SESSION_ID.fullmatch(image_id or ""):
        raise HTTPException(
            status_code=404,
            detail={"code": "unknown_image", "message": "مفيش قراءة بالـ image_id ده"},
        )
    path = (sessions_dir / f"{image_id}.json").resolve()
    if path.parent != sessions_dir.resolve():
        raise HTTPException(
            status_code=404,
            detail={"code": "unknown_image", "message": "مفيش قراءة بالـ image_id ده"},
        )
    return path


def _pending_image_path(session: dict[str, Any], store) -> Path | None:
    """مسار الصورة اللي اتخزنت في الجلسة، بس لو جوّه مجلد pending فعلًا.

    الجلسة ملف على الديسك، فمسارها مش محل ثقة عند إعادة الاستخدام: من غير
    الفحص ده، جلسة فيها مسار لبرّه كانت بتخلّي الـ API ينقل أي ملف على
    الجهاز لمكتبة الأمثلة.
    """
    raw = session.get("image_path")
    if not raw:
        return None
    pending = (store.directory / "pending").resolve()
    path = Path(raw).resolve()
    if path.parent != pending or not path.exists():
        return None
    return path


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

    session_path = _session_path(settings.sessions_dir, body.image_id)
    if not session_path.exists():
        raise HTTPException(
            status_code=404,
            detail={"code": "unknown_image", "message": "مفيش قراءة بالـ image_id ده"},
        )
    session = json.loads(session_path.read_text(encoding="utf-8"))

    corrected_plain = body.corrected_result.as_plain()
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
        # الصورة بتتنقل من pending لمكتبة الأمثلة، بس لو جوّه pending
        source = _pending_image_path(session, store)
        image_path = None
        if source is not None:
            target = store.directory / f"{example_id}.jpg"
            try:
                source.replace(target)
                image_path = str(target)
            except OSError:
                image_path = None

    record = {
        "id": example_id,
        "created_at": now_iso(),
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
