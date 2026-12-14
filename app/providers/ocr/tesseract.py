"""مزوّد قراءة محلي بـtesseract: الصورة مش بتطلع من الجهاز.

الفكرة: ده **مزوّد حقيقي** (محرّك OCR فعلي) بيلزمه ولا مفتاح ولا شبكة، عشان
التقييم ما يبقاش كله mock. اللي بيخرج منه هو اللي اتقرا بالحرف:

- السطر اللي بيطابق اسم منتج في قاعدة الأدوية **مطابقة تامة** بيتحوّل لسطر
  دوا. غير كده بيروح `unclear` بنصه زي ما اتقرا.
- التركيز والشكل بيتحطوا **بس لو** نصهم ظاهر في السطر نفسه. مفيش استنتاج.
- الجرعة والتكرار والمدة **دايمًا فاضيين**. المحرّك مش بيقراهم، وتخمينهم
  ممنوع، فالنظام بيعرض السطر بعلامة إن الخانات دي مش مقروءة.

الحدود اللي لازم تتقال: tesseract مش موديل وصفات. على خط اليد نتيجته قريبة من
الصفر، وعلى النص المطبوع بيقرا. الرقم اللي بيطلع منه في التقييم هو **أرضية**
مش سقف، ووجوده بيخلي فيه رقم حقيقي بدل mock.
"""

from __future__ import annotations

import asyncio
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from app.contract import Medicine, Reading, dump_contract
from app.providers.base import ErrorKind, Provider, ProviderResult

DEFAULT_BINARY = "tesseract"
DEFAULT_LANGUAGE = "eng"
# psm 6 = بلوك نص واحد: أقرب حاجة لصفحة روشتة فيها سطور ورا بعض.
DEFAULT_PSM = 6
MAX_LINES = 60
_MAX_LINE_CHARS = 120

_STRENGTH_IN_LINE = re.compile(
    r"\d+(?:[.,]\d+)?\s*(?:mcg|mg|gm|g|iu|%|ml)\b", re.IGNORECASE
)

_LEADING = " \t-–—•*:,.()[]|/\\"
_STRENGTH_TAIL = re.compile(
    r"\s+\d+(?:[.,]\d+)?\s*(?:mcg|mg|gm|g|iu|%|ml)\b.*$", re.IGNORECASE
)
_FORM_WORDS = {
    "tab", "tabs", "tablet", "tablets", "cap", "caps", "capsule", "capsules",
    "syr", "syrup", "susp", "suspension", "drops", "drop", "inj", "injection",
    "supp", "suppository", "inh", "inhaler", "spray", "nasal", "cream", "creme",
    "ointment", "oint",
}


@dataclass
class OcrOutcome:
    text: str
    lines: list[str]


class TesseractProvider(Provider):
    """قراءة محلية بالكامل. `configured()` بيتأكد إن البرنامج موجود."""

    name = "tesseract-local"
    supports_images = True

    def __init__(
        self,
        binary: str = DEFAULT_BINARY,
        language: str = DEFAULT_LANGUAGE,
        timeout_s: int = 30,
        db_path: Path | str | None = None,
        psm: int = DEFAULT_PSM,
    ):
        super().__init__(timeout_s=timeout_s)
        self.binary = binary
        self.language = language
        self.db_path = Path(db_path) if db_path else None
        self.psm = psm
        self.model = f"tesseract/{language}"
        self._db = None

    # --- الحالة ---
    def configured(self) -> bool:
        return shutil.which(self.binary) is not None

    def unavailable_reason(self) -> str | None:
        if not self.configured():
            return (
                f"{self.name}: tesseract مش متثبت على الجهاز. "
                "ثبّته أو شيل OCR_LOCAL من .env."
            )
        return super().unavailable_reason()

    # --- القراءة ---
    async def _call(
        self, image_bytes: bytes, prompt: str, example_images: list[bytes]
    ) -> ProviderResult:
        if not image_bytes:
            return ProviderResult(
                self.name,
                self.model,
                error="tesseract بيقرا صورة بس",
                error_kind=ErrorKind.REQUEST,
            )
        try:
            outcome = await self._ocr(image_bytes)
        except FileNotFoundError:
            return ProviderResult(
                self.name,
                self.model,
                error="tesseract مش موجود في PATH",
                error_kind=ErrorKind.KEY,
            )
        except asyncio.TimeoutError:
            return ProviderResult(
                self.name,
                self.model,
                error="tesseract خد وقت أطول من المسموح",
                error_kind=ErrorKind.NETWORK,
            )

        reading = build_reading(outcome.lines, self._database())
        if not reading.medicines and not reading.unclear:
            return ProviderResult(
                self.name,
                self.model,
                error="tesseract مرجّعش نص",
                error_kind=ErrorKind.PARSE,
            )
        return ProviderResult(self.name, self.model, raw_text=dump_contract(reading))

    async def _ocr(self, image_bytes: bytes) -> OcrOutcome:
        with tempfile.TemporaryDirectory(prefix="rx-ocr-") as folder:
            prepared = preprocess(image_bytes)
            if prepared is None:
                image_path = Path(folder) / "page.jpg"
                image_path.write_bytes(image_bytes)
            else:
                image_path = Path(folder) / "page.png"
                prepared.save(image_path)
            process = await asyncio.create_subprocess_exec(
                self.binary,
                str(image_path),
                "stdout",
                "-l",
                self.language,
                "--psm",
                str(self.psm),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, _stderr = await asyncio.wait_for(
                    process.communicate(), timeout=self.timeout_s
                )
            except asyncio.TimeoutError:
                process.kill()
                raise
        text = stdout.decode("utf-8", errors="replace")
        return OcrOutcome(text=text, lines=clean_lines(text))

    def _database(self):
        """قاعدة الأدوية بتتحمّل مرة واحدة، ولو مش موجودة المزوّد بيشتغل من غيرها."""
        if self._db is not None or self.db_path is None:
            return self._db
        try:
            from app.core.validate import MedicineDB  # noqa: PLC0415 - تجنّب دورة استيراد

            if self.db_path.exists():
                self._db = MedicineDB(self.db_path)
        except Exception:  # noqa: BLE001 - قاعدة مش موجودة مش سبب لوقف المزوّد
            self._db = None
        return self._db


def _paper_level(histogram: list[int], total: int) -> int:
    running = 0
    for value, count in enumerate(histogram):
        running += count
        if running >= total * 0.8:
            return value
    return 255


def _ink_rows(image: Image.Image) -> list[int]:
    """نسبة الحبر في كل صف، بحساب سريع بـPIL (تصغير العرض لـ١ بفلتر BOX)."""
    histogram = image.histogram()
    total = sum(histogram) or 1
    paper = _paper_level(histogram, total)
    mask = image.point(lambda value: 255 if value < paper - 40 else 0)
    column = mask.resize((1, image.height), Image.BOX)
    return [int(value) for value in column.getdata()]


def _projection_spread(image: Image.Image) -> float:
    rows = _ink_rows(image)
    if not rows:
        return 0.0
    mean = sum(rows) / len(rows)
    return sum((value - mean) ** 2 for value in rows) / len(rows)


def deskew(image: Image.Image, angles: tuple[float, ...] = (-6, -4.5, -3, -1.5, 1.5, 3, 4.5, 6)):
    """تصحيح الميل: الزاوية اللي بتخلي مجموع الحبر لكل صف أوضح."""
    best = image
    best_score = _projection_spread(image)
    for angle in angles:
        rotated = image.rotate(angle, resample=Image.BICUBIC, fillcolor=255, expand=False)
        score = _projection_spread(rotated)
        if score > best_score * 1.02:
            best, best_score = rotated, score
    return best


def preprocess(image_bytes: bytes) -> Image.Image | None:
    """تجهيز بسيط قبل الـOCR: رمادي وتصحيح ميل.

    اتقاس على الـ١٠٠ صورة: تصحيح الميل زوّد الاسترجاع ١٩٫١٪ → ١٩٫٦٪ بتكلفة
    ٠٫٣ ثانية للصفحة، والـprecision فضل ١٠٠٪. اللي مالوش فايدة مقاسة (تكبير،
    عتبة ثنائية، تصفية ضوضاء، تجميع سطور) اتشال.
    """
    import io  # noqa: PLC0415 - محلي وخفيف

    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("L")
    except Exception:  # noqa: BLE001 - الصورة نفسها بتترفض قبل كده
        return None
    longest = max(image.size)
    if longest > 1600:
        ratio = 1600 / float(longest)
        image = image.resize(
            (max(1, int(image.width * ratio)), max(1, int(image.height * ratio))),
            Image.LANCZOS,
        )
    return deskew(image)


def name_candidates(line: str) -> list[str]:
    """شكلات ممكنة لاسم الدوا في السطر — كلها لازم تطابق القاعدة بالحرف."""
    candidates = [line.strip()]
    trimmed = line.strip().lstrip(_LEADING).strip()
    candidates.append(trimmed)
    without_strength = _STRENGTH_TAIL.sub("", trimmed).strip()
    candidates.append(without_strength)
    words = without_strength.split()
    while words and words[-1].lower().strip(".") in _FORM_WORDS:
        words.pop()
    candidates.append(" ".join(words))
    candidates.append(" ".join(words).replace(" / ", "/").replace(" /", "/").replace("/ ", "/"))
    seen: list[str] = []
    for item in candidates:
        if item and item not in seen:
            seen.append(item)
    return seen


def clean_lines(text: str) -> list[str]:
    """سطور نظيفة: من غير فراغات زيادة، وبحد أقصى معقول للصفحة."""
    lines: list[str] = []
    for raw in (text or "").splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if not line:
            continue
        lines.append(line[:_MAX_LINE_CHARS])
        if len(lines) >= MAX_LINES:
            break
    return lines


def build_reading(lines: list[str], db) -> Reading:
    """تحويل سطور الـOCR لعقد القراءة، بأقل استنتاج ممكن.

    مطابقة تامة بس: أي شك بيروح `unclear`. مفيش أي استنتاج لجرعة أو تكرار أو مدة.
    """
    medicines: list[Medicine] = []
    unclear: list[str] = []
    seen: set[str] = set()

    for line in lines:
        product = None
        for candidate in name_candidates(line):
            product = _exact_product(candidate, db)
            if product is not None:
                break
        if product is None:
            unclear.append(line)
            continue
        key = product.name_key
        if key in seen:
            continue
        seen.add(key)
        strength = ""
        if product.strength and product.strength.lower() in line.lower():
            strength = product.strength
        elif _STRENGTH_IN_LINE.search(line) and product.strength:
            # رقم تركيز في السطر بس مش مطابق للي في القاعدة: منسجّلوش
            strength = ""
        medicines.append(
            Medicine(
                name=product.name,
                strength=strength,
                form=product.form_code if _form_mentioned(line, product) else "",
                dose="",
                frequency="",
                duration="",
            )
        )

    notes = f"tesseract: {len(lines)} سطر مقروء، {len(medicines)} سطر اتطابق مع القاعدة"
    return Reading(medicines=medicines, unclear=unclear, notes=notes)


def _exact_product(line: str, db):
    if db is None:
        return None
    try:
        match = db.lookup(line)
    except Exception:  # noqa: BLE001 - سطر غريب مايوقفش الصفحة
        return None
    if match is None or getattr(match, "kind", None) != "exact":
        return None
    return getattr(match, "product", None)


def _form_mentioned(line: str, product) -> bool:
    raw = (getattr(product, "form_raw", "") or "").strip().lower()
    if not raw:
        return False
    return raw in line.lower()
