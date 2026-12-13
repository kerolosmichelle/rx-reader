"""وحدات قراءة الصور: بوابة الوضوء ومزوّد الـOCR المحلي.

المجلد ده بيحتوي على الحاجة اللي بتتأكد إن الصورة تستاهل تتبعت لموديل
(`quality_gate`)، واللي بيقرا الصورة محليًا من غير أي شبكة (`tesseract`).
الاتنين مالهمش أي اتصال بمزود خارجي، فالصورة الحقيقية ما بتطلعش من الجهاز.
"""

from __future__ import annotations

from app.providers.ocr.quality_gate import (
    DEFAULT_THRESHOLDS,
    QualityReport,
    evaluate,
    load_thresholds,
    measure,
    quality_report,
)

__all__ = [
    "DEFAULT_THRESHOLDS",
    "QualityReport",
    "evaluate",
    "load_thresholds",
    "measure",
    "quality_report",
]
