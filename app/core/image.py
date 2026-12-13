"""تجهيز الصورة وفحص الوضوء (القسم 3 من المواصفات).

حدود الفحص مصدرها واحد: `data/quality_gate.json`. الباك اند بيقراه من هنا،
والواجهة بتاخد نفس الحدود من `/api/v1/health`، فمفيش رقمين مختلفين في مكانين.
الباك اند هو اللي بيقول الكلمة الأخيرة: أي 422 بيطلع من هنا.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
import pathlib
from dataclasses import dataclass, field

from PIL import Image, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
JPEG_QUALITY = 85

GATE_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "quality_gate.json"

logger = logging.getLogger("roshtaty.image")

# الحدود الافتراضية: نسخة من data/quality_gate.json وقت الكتابة. لازم تساوي
# الملف بالحرف (فيه تست بيثبت كده) عشان لو الملف ناقص في الصورة السلوك يبقى
# هو هو بدل ما الخدمة تموت.
DEFAULT_QUALITY_GATE: dict = {
    "version": "v2",
    "calibrated": "2026-12-13",
    "notes": (
        "المصدر الوحيد لحدود فحص وضوء الصورة. الباك اند بيقراه، والواجهة بتاخده "
        "منه عبر /api/v1/health. أي تغيير هنا بيمشي على الاتنين."
    ),
    "blocking": {
        "ink_contrast_min": 45.0,
        "ink_ratio_min": 0.004,
        "paper_luma_min": 100.0,
        "paper_luma_max": 246.0,
        "clipped_bright_max": 0.24,
        "blur_min": 80.0,
    },
    "advisory": {
        "blur_soft_max": 125.0,
        "ink_contrast_soft_min": 60.0,
        "glare_max": 0.05,
    },
}

_QUALITY_SIDE = 800
_LAPLACIAN = (0, 1, 0, 1, -4, 1, 0, 1, 0)
_GATE: dict | None = None
_GATE_STATUS: dict = {"source": "file", "error": None}


def quality_gate() -> dict:
    """حدود الفحص من الملف الوحيد. بتتقري مرة واحدة في التشغيل.

    لو الملف مش موجود أو مش صالح (زي صورة Docker من غير `data/`)، بنرجع
    للحدود الافتراضية ونسجل تحذير: خدمة شغالة بحدود افتراضية أحسن من 500.
    المستهلك بيعرف من `quality_gate_status()` إن الحدود مش من الملف.
    """
    global _GATE, _GATE_STATUS
    if _GATE is None:
        try:
            _GATE = json.loads(GATE_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            error = f"حدود الفحص مش محمّلة من {GATE_PATH}: {exc}"
            logger.warning("%s — شغال بالحدود الافتراضية (%s)", error, DEFAULT_QUALITY_GATE["version"])
            _GATE = DEFAULT_QUALITY_GATE
            _GATE_STATUS = {"source": "defaults", "error": error}
        else:
            _GATE_STATUS = {"source": "file", "error": None}
    return _GATE


def quality_gate_status() -> dict:
    """مصدر الحدود الحالية: `file` أو `defaults`، وسبب الفشل لو فيه."""
    quality_gate()
    return dict(_GATE_STATUS)


def set_quality_gate(gate: dict | None) -> None:
    """للاختبارات: تثبيت حدود معينة أو الرجوع للملف."""
    global _GATE, _GATE_STATUS
    _GATE = gate
    if gate is None:
        _GATE_STATUS = {"source": "file", "error": None}
    else:
        _GATE_STATUS = {"source": "pinned", "error": None}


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


def _percentile(histogram: list[int], fraction: float) -> int:
    total = sum(histogram)
    if total == 0:
        return 0
    target = total * fraction
    running = 0
    for value, count in enumerate(histogram):
        running += count
        if running >= target:
            return value
    return 255


def measure_quality(gray: Image.Image) -> dict:
    """نفس القياس اللي في الواجهة بالحرف.

    الورق = الوسيط العلوي (p80)، الحبر = p1، والتباين = الفرق بينهم، ونسبة
    الحبر على البكسلات الأغمق من (الورق - 40).
    """
    histogram = gray.histogram()
    total = sum(histogram) or 1

    # offset=128 عشان لابلاسيان فيه قيم سالبة، والحواف تتقري صح
    edges = gray.filter(ImageFilter.Kernel((3, 3), _LAPLACIAN, scale=1, offset=128))
    blur = float(ImageStat.Stat(edges).var[0])

    paper = float(_percentile(histogram, 0.80))
    ink = float(_percentile(histogram, 0.01))
    ink_cut = max(0, int(paper - 40))
    ink_pixels = sum(histogram[:ink_cut])
    clipped_bright = sum(histogram[250:])
    brightness = float(ImageStat.Stat(gray).mean[0])
    contrast = float(_percentile(histogram, 0.95) - _percentile(histogram, 0.05))

    return {
        "blur_variance": round(blur, 2),
        "paper_luma": round(paper, 2),
        "ink_luma": round(ink, 2),
        "ink_contrast": round(paper - ink, 2),
        "ink_ratio": round(ink_pixels / total, 5),
        "clipped_bright_ratio": round(clipped_bright / total, 4),
        "glare_ratio": round(clipped_bright / total, 4),
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
    }


def evaluate_quality(metrics: dict, gate: dict | None = None) -> list[dict]:
    """المانع بيرفض، والتحذير بيكمّل. الرسائل هنا بس، والواجهة بتعرضها زي ما هي."""
    gate = gate or quality_gate()
    blocking = gate["blocking"]
    advisory = gate["advisory"]
    warnings: list[dict] = []

    def add(code: str, message: str, value: float, is_blocking: bool) -> None:
        warnings.append(
            {"code": code, "message": message, "value": value, "blocking": is_blocking}
        )

    if metrics["ink_ratio"] < blocking["ink_ratio_min"]:
        add(
            "no_ink",
            "مفيش كتابة واضحة في الصورة. قرّب الورقة من الكاميرا وصوّرها تاني.",
            metrics["ink_ratio"],
            True,
        )
    if metrics["paper_luma"] < blocking["paper_luma_min"]:
        add("too_dark", "الإضاءة ضعيفة. صوّر في نور أحسن.", metrics["paper_luma"], True)
    elif (
        metrics["paper_luma"] > blocking["paper_luma_max"]
        or metrics["clipped_bright_ratio"] > blocking["clipped_bright_max"]
    ):
        add(
            "too_bright",
            "الإضاءة قوية أوي والورق محروق. بعّد الإضاءة عن الورق.",
            metrics["paper_luma"],
            True,
        )
    if metrics["ink_contrast"] < blocking["ink_contrast_min"]:
        add(
            "low_contrast",
            "تباين ضعيف بين الحبر والورق. صوّر في نور أحسن أو من غير فلاش.",
            metrics["ink_contrast"],
            True,
        )
    if metrics["blur_variance"] < blocking["blur_min"]:
        add(
            "blurry",
            "الصورة مش واضحة، صوّر تاني في نور أحسن وثبّت الإيد.",
            metrics["blur_variance"],
            True,
        )

    if blocking["blur_min"] <= metrics["blur_variance"] < advisory["blur_soft_max"]:
        add(
            "soft_focus",
            "الصورة طرية شوية. لو القراءة طلعت ناقصة جرّب صورة تانية.",
            metrics["blur_variance"],
            False,
        )
    if blocking["ink_contrast_min"] <= metrics["ink_contrast"] < advisory["ink_contrast_soft_min"]:
        add("faint_ink", "الكتابة باهتة شوية، راجع النتيجة قبل ما تعتمدها.", metrics["ink_contrast"], False)
    if metrics["glare_ratio"] > advisory["glare_max"]:
        add("glare", "فيه انعكاس على الورق، راجع النتيجة قبل ما تعتمدها.", metrics["glare_ratio"], False)

    return warnings


def quality_report(data: bytes) -> QualityReport:
    """قرار واحد: «كمّل» أو «صوّر تاني» مع سبب مفهوم للمستخدم."""
    with Image.open(io.BytesIO(data)) as image:
        gray = image.convert("L")
        longest = max(gray.size)
        if longest > _QUALITY_SIDE:
            ratio = _QUALITY_SIDE / float(longest)
            gray = gray.resize(
                (max(1, int(gray.width * ratio)), max(1, int(gray.height * ratio))),
                Image.LANCZOS,
            )
        metrics = measure_quality(gray)

    warnings = evaluate_quality(metrics)
    passed = not any(warning["blocking"] for warning in warnings)
    return QualityReport(passed=passed, metrics=metrics, warnings=warnings)
