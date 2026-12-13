"""الصور السيئة اللي البوابة لازم ترفضها، مشتقة من صور سليمة.

الصور السالبة في المعايرة **مشتقة**: نفس الصورة الحقيقية أو الاصطناعية بعد
تشويه محدد (اهتزاز، إضاءة ضعيفة، انعكاس، تصوير من بعيد، ورق محروق). كده
الفروق بين الطبقتين محصورة في التشويه نفسه مش في المحتوى.

كل الدوال ثابتة (مفيش عشوائية) عشان نفس الأرقام تطلع على أي جهاز.
"""

from __future__ import annotations

import io
import math

from PIL import Image, ImageDraw, ImageFilter


def _save(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


def _open(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data)).convert("RGB")


def blur(data: bytes, radius: float) -> bytes:
    """اهتزاز إيد: كل ما الرقم كبر، الحروف بتسيح أكتر."""
    return _save(_open(data).filter(ImageFilter.GaussianBlur(radius)))


def dark(data: bytes, factor: float = 0.35) -> bytes:
    """إضاءة ضعيفة: الورق نفسه بيغمق."""
    image = _open(data)
    return _save(image.point(lambda value: int(min(255, value * factor))))


def glare(data: bytes, radius_ratio: float = 0.18) -> bytes:
    """انعكاس لمبة/فلاش: بقعة بيضا على الورق."""
    image = _open(data)
    width, height = image.size
    overlay = Image.new("L", (width, height), 0)
    radius = min(width, height) * radius_ratio
    centre = (int(width * 0.5), int(height * 0.25))
    draw = ImageDraw.Draw(overlay)
    steps = 24
    for step in range(steps, 0, -1):
        value = int(220 * (1 - step / steps) ** 0.6)
        r = int(radius * step / steps)
        draw.ellipse(
            (centre[0] - r, centre[1] - r, centre[0] + r, centre[1] + r), fill=value
        )
    return _save(Image.composite(Image.new("RGB", (width, height), (255, 255, 255)), image, overlay))


def far(data: bytes, factor: int = 6) -> bytes:
    """صوّر الورقة من بعيد: الحروف بقت صغيرة جدًا."""
    image = _open(data)
    small = image.resize(
        (max(40, image.width // factor), max(40, image.height // factor)), Image.LANCZOS
    )
    return _save(small.resize(image.size, Image.BICUBIC))


def low_contrast(data: bytes, factor: float = 0.18) -> bytes:
    """حبر باهت أو إضاءة مسلّطة: الحبر والورق قرّبوا من بعض."""
    image = _open(data)
    return _save(image.point(lambda value: int(180 + (value - 180) * factor)))


def overexposed(data: bytes, gain: float = 1.35, lift: int = 40) -> bytes:
    """تعريض زيادة: الورق بيتحرق والتفاصيل بتضيع."""
    image = _open(data)
    return _save(image.point(lambda value: int(min(255, value * gain + lift))))


def blank(size: tuple[int, int] = (900, 1200)) -> bytes:
    """صفحة فاضية: مفيش كتابة أصلًا."""
    return _save(Image.new("RGB", size, (252, 252, 250)))


def negatives(data: bytes, blur_radii: tuple[float, ...] = (1.5, 2.5, 4.0)) -> dict[str, bytes]:
    """كل الطبقات السالبة لصورة واحدة، بأسامي ثابتة للتقرير."""
    produced: dict[str, bytes] = {}
    for radius in blur_radii:
        produced[f"blur{radius}"] = blur(data, radius)
    produced["dark"] = dark(data)
    produced["glare"] = glare(data)
    produced["far"] = far(data)
    produced["low_contrast"] = low_contrast(data)
    produced["overexposed"] = overexposed(data)
    return produced


def severity_note(kind: str) -> str:
    """وصف قصير لكل نوع في التقرير."""
    notes = {
        "blur1.5": "اهتزاز خفيف — لسه بيتقري غالبًا",
        "blur2.5": "اهتزاز متوسط",
        "blur4.0": "اهتزاز واضح — غالبًا مش بيتقري",
        "dark": "إضاءة ضعيفة (×٠٫٣٥)",
        "glare": "انعكاس على الورق",
        "far": "تصوير من بعيد (÷٦)",
        "low_contrast": "حبر باهت (تباين ×٠٫١٨)",
        "overexposed": "تعريض زيادة",
        "blank": "صفحة فاضية",
    }
    return notes.get(kind, kind)


def log_scale(value: float) -> float:
    return round(math.log10(max(value, 1e-6)), 3)
