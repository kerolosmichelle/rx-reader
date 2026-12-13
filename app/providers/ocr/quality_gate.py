"""بوابة وضوء الصورة — معايَرة على صور مصنّفة.

## المشكلة اللي البوابة دي اتعملت عشانها

الحدود القديمة (`BLUR_MIN=90`, `CONTRAST_MIN=40`) كان التباين فيها محسوب
`p95 − p05` على الصورة الرمادية. الرقم ده بيقيس **الورق** مش **الحبر**: في
صفحة فيها كتابة رفيعة، الحبر أقل من 2% من البكسلات، فـ`p05` بيفضل واقع على
الورق. النتيجة: صفحة سليمة تمامًا بتطلع تباينها 11–36، والحد 40 بيرفضها.

القياس على `eval/images` (١٠٠ صورة اصطناعية) و٧ صور حقيقية مفتوحة الترخيص:

| الصورة | p95−p05 (القديم) | وسيط الورق − p1 (الجديد) |
| --- | --- | --- |
| اصطناعية | 11–36 | 61–183 |
| حقيقية | 24–204 | 106–186 |

فالبوابة الجديدة بتقيس **تباين الحبر/الورق**: الورق من الوسيط/الـp80، والحبر
من الـp1، والفرق بينهم هو اللي بيتقارن بالحد. وكمان:

- `brightness` بقى على **الورق** (`paper_luma`) مش على متوسط الصورة، لأن الحبر
  والظل بيجرفوا المتوسط.
- `ink_ratio` (نسبة بكسلات الحبر) بيكشف الصفحة الفاضية والصورة المحروقة.
- الانعكاس (glare) بقى **تحذير مش رفض**: في صور حقيقية سليمة فيه انعكاس على
  الحرف (٠٫١٠٨ من البكسلات في صورة `Dispensario` اللي قابلة للقراءة)، فمنعه
  كان بيرفض صور كويسة.
- الحدود بتتقرا من `data/quality_gate.json` اللي بيطلع من
  `eval/quality/calibrate.py`، ولو الملف مش موجود بترجع للقيم الافتراضية اللي
  في الملف ده (نفس المعايَرة).

## الفرق بين «رفض» و«تحذير»

`passed` بيبقى `False` بس لما فيه سبب **مانع** (blocking). التحذيرات
(advisory) بتتكتب في الرد وبيكمل، عشان المستخدم ما يتقفلش برسالة «صوّر تاني»
على صورة ممكن تتقرا.
"""

from __future__ import annotations

import io
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

# جذر المشروع: app/providers/ocr/quality_gate.py → app/providers/ocr → app/providers → app → root
BASE_DIR = Path(__file__).resolve().parents[3]
CONFIG_PATH = BASE_DIR / "data" / "quality_gate.json"

_QUALITY_SIDE = 800
_LAPLACIAN = (0, 1, 0, 1, -4, 1, 0, 1, 0)

# القيم دي لازم تبقى **مطابقة** لـdata/quality_gate.json: هي نفسها اللي بتطلع
# من eval/quality/calibrate.py، وبتتستخدم لو الملف مش موجود أو فيه مفتاح ناقص.
# فيه تست (eval/tests/test_quality_gate.py) بيفشل لو الاتنين اختلفوا.
DEFAULT_THRESHOLDS: dict[str, dict[str, float]] = {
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


@dataclass
class QualityReport:
    """قرار واحد: «كمّل» أو «صوّر تاني» مع سبب مفهوم للمستخدم."""

    passed: bool
    metrics: dict[str, float] = field(default_factory=dict)
    warnings: list[dict] = field(default_factory=list)

    @property
    def blocking(self) -> list[str]:
        return [item["code"] for item in self.warnings if item.get("blocking")]

    def as_dict(self) -> dict:
        return {
            "passed": self.passed,
            "metrics": self.metrics,
            "warnings": self.warnings,
            "blocking": self.blocking,
        }


def load_thresholds(path: Path | None = None) -> dict[str, dict[str, float]]:
    """الحدود من ملف المعايرة، مع رجوع آمن للافتراضي لو الملف ناقص أو خربان."""
    thresholds = {
        section: dict(values) for section, values in DEFAULT_THRESHOLDS.items()
    }
    target = Path(path) if path is not None else CONFIG_PATH
    if not target.exists():
        return thresholds
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return thresholds
    for section in ("blocking", "advisory"):
        loaded = raw.get(section)
        if not isinstance(loaded, dict):
            continue
        for key, value in loaded.items():
            if key in thresholds[section] and isinstance(value, (int, float)):
                thresholds[section][key] = float(value)
    return thresholds


def _percentile(histogram: list[int], fraction: float) -> float:
    total = sum(histogram)
    if total == 0:
        return 0.0
    target = total * fraction
    running = 0
    for value, count in enumerate(histogram):
        running += count
        if running >= target:
            return float(value)
    return 255.0


def measure(data: bytes) -> dict[str, float]:
    """المقاييس الخام لأي صورة JPEG/PNG (بتتصغّر لـ٨٠٠ بكسل زي القديم)."""
    with Image.open(io.BytesIO(data)) as image:
        gray = image.convert("L")
        longest = max(gray.size)
        if longest > _QUALITY_SIDE:
            ratio = _QUALITY_SIDE / float(longest)
            gray = gray.resize(
                (max(1, int(gray.width * ratio)), max(1, int(gray.height * ratio))),
                Image.LANCZOS,
            )

        histogram = gray.histogram()
        total = sum(histogram) or 1
        paper = _percentile(histogram, 0.80)
        ink = _percentile(histogram, 0.01)
        ink_cut = max(0, int(paper - 40))
        ink_pixels = sum(histogram[:ink_cut])
        clipped_bright = sum(histogram[250:]) / total

        # offset=128 عشان لابلاسيان فيه قيم سالبة، والحواف تتقري صح
        edges = gray.filter(ImageFilter.Kernel((3, 3), _LAPLACIAN, scale=1, offset=128))
        blur = float(ImageStat.Stat(edges).var[0])
        brightness = float(ImageStat.Stat(gray).mean[0])

    return {
        "blur_variance": round(blur, 2),
        "paper_luma": round(paper, 2),
        "ink_luma": round(ink, 2),
        "ink_contrast": round(paper - ink, 2),
        "ink_ratio": round(ink_pixels / total, 5),
        "clipped_bright_ratio": round(clipped_bright, 4),
        "glare_ratio": round(clipped_bright, 4),
        # الاحتفاظ بالاسم القديم للتقرير والمقارنة قبل/بعد
        "brightness": round(brightness, 2),
        "contrast": round(_percentile(histogram, 0.95) - _percentile(histogram, 0.05), 2),
    }


def evaluate(metrics: dict[str, float], thresholds: dict | None = None) -> QualityReport:
    """تطبيق الحدود على المقاييس: المانع بيرفض، والتحذير بيكمّل."""
    limits = thresholds or load_thresholds()
    blocking = limits["blocking"]
    advisory = limits["advisory"]

    warnings: list[dict] = []

    def add(code: str, message: str, value: float, is_blocking: bool) -> None:
        warnings.append(
            {"code": code, "message": message, "value": value, "blocking": is_blocking}
        )

    ink_ratio = metrics.get("ink_ratio", 0.0)
    paper = metrics.get("paper_luma", 0.0)
    ink_contrast = metrics.get("ink_contrast", 0.0)
    blur = metrics.get("blur_variance", 0.0)
    clipped = metrics.get("clipped_bright_ratio", 0.0)

    if ink_ratio < blocking["ink_ratio_min"]:
        add(
            "no_ink",
            "مفيش كتابة واضحة في الصورة. قرّب الورقة من الكاميرا وصوّرها تاني.",
            ink_ratio,
            True,
        )
    if paper < blocking["paper_luma_min"]:
        add("too_dark", "الإضاءة ضعيفة. صوّر في نور أحسن.", paper, True)
    elif paper > blocking["paper_luma_max"] or clipped > blocking["clipped_bright_max"]:
        add("too_bright", "الإضاءة قوية أوي والورق محروق. بعّد الإضاءة عن الورق.", paper, True)
    if ink_contrast < blocking["ink_contrast_min"]:
        add(
            "low_contrast",
            "تباين ضعيف بين الحبر والورق. صوّر في نور أحسن أو من غير فلاش.",
            ink_contrast,
            True,
        )
    if blur < blocking["blur_min"]:
        add(
            "blurry",
            "الصورة مش واضحة، صوّر تاني في نور أحسن وثبّت الإيد.",
            blur,
            True,
        )

    # --- تحذيرات مش مانعة: بتتنبأ للمستخدم من غير ما تقفل الطريق ---
    if blocking["blur_min"] <= blur < advisory["blur_soft_max"]:
        add(
            "soft_focus",
            "الصورة طرية شوية. لو القراءة طلعت ناقصة جرّب صورة تانية.",
            blur,
            False,
        )
    if blocking["ink_contrast_min"] <= ink_contrast < advisory["ink_contrast_soft_min"]:
        add("faint_ink", "الكتابة باهتة شوية، راجع النتيجة قبل ما تعتمدها.", ink_contrast, False)
    if metrics.get("glare_ratio", 0.0) > advisory["glare_max"]:
        add("glare", "فيه انعكاس على الورق، راجع النتيجة قبل ما تعتمدها.", metrics["glare_ratio"], False)

    return QualityReport(passed=not any(w["blocking"] for w in warnings), metrics=metrics, warnings=warnings)


def quality_report(data: bytes, thresholds: dict | None = None) -> QualityReport:
    """نفس مدخل القديم: بايتات الصورة، ونفس شكل الخرج."""
    return evaluate(measure(data), thresholds)


def _main(argv: list[str]) -> int:
    if not argv:
        print("usage: python -m app.providers.ocr.quality_gate <image> [...]", file=sys.stderr)
        return 2
    thresholds = load_thresholds()
    print(f"thresholds: {json.dumps(thresholds, ensure_ascii=False)}")
    for path in argv:
        report = quality_report(Path(path).read_bytes(), thresholds)
        print(f"\n{path}: passed={report.passed} blocking={report.blocking}")
        print(f"  {json.dumps(report.metrics, ensure_ascii=False)}")
        for warning in report.warnings:
            print(f"  - {warning['code']}: {warning['message']} ({warning['value']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
