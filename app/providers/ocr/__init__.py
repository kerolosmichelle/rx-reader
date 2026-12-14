"""قراءة محلية للصور: مزوّد OCR بيشتغل من غير شبكة.

بوابة الوضوء مش هنا: هي منطق صورة في الـcore، ومكانها
`app/core/quality_gate.py`.
"""

from __future__ import annotations

from app.providers.ocr.tesseract import TesseractProvider, build_reading, clean_lines

__all__ = ["TesseractProvider", "build_reading", "clean_lines"]
