"""تجهيز الصورة وفحص الوضوء (القسم 3 من المواصفات).

الفحص في المتصفح هو الأساس عشان ما ندفعش استدعاء API على صورة وحشة، والباك اند
بيعمل نفس الفحص كخط دفاع تاني (ومنه بيطلع 422 لو الصورة مرفوضة).
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass, field

from PIL import Image, ImageOps, UnidentifiedImageError

from app.providers.ocr.quality_gate import quality_report as _gate_quality_report

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
JPEG_QUALITY = 85

# الحدود بقت في data/quality_gate.json بعد المعايرة على صور مصنّفة
# (eval/quality/calibrate.py). مفيش أرقام ثابتة هنا خلاص.


class ImageRejected(ValueError):
    """الصورة مرفوضة قبل أي استدعاء API."""

    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


@dataclass
class PreparedImage:
    data: bytes
    mime_type: str
    width: int
    height: int
    sha256: str
    original_bytes: int
    original_format: str

    def as_dict(self) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "sha256": self.sha256,
            "bytes": len(self.data),
            "original_bytes": self.original_bytes,
            "mime_type": self.mime_type,
        }


@dataclass
class QualityReport:
    passed: bool
    metrics: dict[str, float] = field(default_factory=dict)
    warnings: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"passed": self.passed, "metrics": self.metrics, "warnings": self.warnings}


def prepare_image(raw: bytes, max_side: int = 1600, max_mb: int = 10) -> PreparedImage:
    """تصحيح الاتجاه، تصغير، JPEG 85، ومسح كل EXIF (ده خصوصية مش تحسين)."""
    if not raw:
        raise ImageRejected("empty_file", "الملف فاضي")
    if len(raw) > max_mb * 1024 * 1024:
        raise ImageRejected(
            "too_large",
            f"الملف أكبر من {max_mb} ميجا. صغّر الصورة أو صوّرها بجودة أقل.",
            {"bytes": len(raw), "max_mb": max_mb},
        )

    try:
        with Image.open(io.BytesIO(raw)) as probe:
            original_format = (probe.format or "").upper()
            if original_format not in ALLOWED_FORMATS:
                raise ImageRejected(
                    "unsupported_format",
                    "الصيغة مش مدعومة. JPEG أو PNG أو WebP بس (لو الصورة HEIC حوّلها الأول).",
                    {"format": original_format or "unknown"},
                )
            image = ImageOps.exif_transpose(probe)
            image = image.convert("RGB")
    except UnidentifiedImageError as exc:
        raise ImageRejected("not_an_image", "الملف مش صورة") from exc
    except ImageRejected:
        raise
    except OSError as exc:
        raise ImageRejected("unreadable_image", f"مش قادرين نقرا الصورة: {exc}") from exc

    longest = max(image.size)
    if longest > max_side:
        ratio = max_side / float(longest)
        image = image.resize(
            (max(1, int(image.width * ratio)), max(1, int(image.height * ratio))),
            Image.LANCZOS,
        )

    buffer = io.BytesIO()
    # من غير exif ولا icc_profile: كل بيانات الجهاز والمكان بتتمسح هنا
    image.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    data = buffer.getvalue()

    return PreparedImage(
        data=data,
        mime_type="image/jpeg",
        width=image.width,
        height=image.height,
        sha256=hashlib.sha256(data).hexdigest(),
        original_bytes=len(raw),
        original_format=original_format,
    )


def quality_report(data: bytes) -> QualityReport:
    """قرار واحد: «كمّل» أو «صوّر تاني» مع سبب مفهوم للمستخدم.

    المنطق والحدود بقوا في `app.providers.ocr.quality_gate` بعد معايرة على صور
    حقيقية مصنّفة (`eval/quality`). الملف ده بيفضل الواجهة اللي المسار بينادي
    عليها، عشان الـroutes والـtests ما تتغيرش.
    """
    report = _gate_quality_report(data)
    return QualityReport(
        passed=report.passed,
        metrics=report.metrics,
        warnings=report.warnings,
    )
