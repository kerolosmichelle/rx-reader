"""معمل معالجة قبل القراءة: إيه اللي بيرفع recall من غير ما ينزّل precision؟

الطريقة: نفس قياس التقييم بالظبط (السطر بيتحول لاسم دوا لو طابق القاعدة
مطابقة تامة، والباقي unclear)، بس على صور بمعالجات مختلفة. المقارنة مع ملفات
الإجابة بتطلع precision وrecall لكل معالجة.

    python eval/ocr_lab.py                 # كل المعالجات على ٢٥ صورة
    python eval/ocr_lab.py --limit 0       # على الـ١٠٠ كلها
    python eval/ocr_lab.py --only base,up2

القاعدة: أي معالجة بتنزّل precision ولو ١٪ تتشال، مهما زوّدت recall.
"""

from __future__ import annotations

import argparse
import io
import re
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from PIL import Image, ImageFilter, ImageOps  # noqa: E402

from app.core.validate import MedicineDB, name_key as db_name_key  # noqa: E402
from eval.score import name_key  # noqa: E402

LABELS = BASE_DIR / "eval" / "labels"
IMAGES = BASE_DIR / "eval" / "images"
MEDS_DB = BASE_DIR / "app" / "data" / "medicines.db"
SIDE = 1600


# --- المعالجات ---------------------------------------------------------------
def _gray(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data)).convert("L")
    longest = max(image.size)
    if longest > SIDE:
        ratio = SIDE / float(longest)
        image = image.resize(
            (max(1, int(image.width * ratio)), max(1, int(image.height * ratio))),
            Image.LANCZOS,
        )
    return image


def p_base(image: Image.Image) -> Image.Image:
    return image


def p_autocontrast(image: Image.Image) -> Image.Image:
    return ImageOps.autocontrast(image, cutoff=1)


def p_up2(image: Image.Image) -> Image.Image:
    return image.resize((image.width * 2, image.height * 2), Image.LANCZOS)


def p_denoise(image: Image.Image) -> Image.Image:
    return image.filter(ImageFilter.MedianFilter(3))


def p_sharpen(image: Image.Image) -> Image.Image:
    return image.filter(ImageFilter.UnsharpMask(radius=1.5, percent=150, threshold=3))


def p_autocontrast_sharpen(image: Image.Image) -> Image.Image:
    return p_sharpen(p_autocontrast(image))


def p_autocontrast_up2(image: Image.Image) -> Image.Image:
    return p_up2(p_autocontrast(image))


def _ink_mask(image: Image.Image) -> list[int]:
    histogram = image.histogram()
    total = sum(histogram) or 1
    running = 0
    paper = 255
    for value, count in enumerate(histogram):
        running += count
        if running >= total * 0.8:
            paper = value
            break
    cut = max(0, paper - 40)
    return [count for count in histogram[:cut]]


def _ink_rows(image: Image.Image) -> list[int]:
    """نسبة الحبر في كل صف، بحساب سريع بـPIL (تصغير العرض لـ١ بفلتر BOX)."""
    histogram = image.histogram()
    total = sum(histogram) or 1
    running = 0
    paper = 255
    for value, count in enumerate(histogram):
        running += count
        if running >= total * 0.8:
            paper = value
            break
    mask = image.point(lambda value: 255 if value < paper - 40 else 0)
    column = mask.resize((1, image.height), Image.BOX)
    return [int(value) for value in column.getdata()]


def _projection_spread(image: Image.Image) -> float:
    """تباين مجموع الحبر في كل صف: أعلى ما يكون لما السطور تبقى أفقية."""
    rows = _ink_rows(image)
    if not rows:
        return 0.0
    mean = sum(rows) / len(rows)
    return sum((value - mean) ** 2 for value in rows) / len(rows)


def p_deskew(image: Image.Image) -> Image.Image:
    """تصحيح الميل: ندور على الزاوية اللي بتخلي مجموع الحبر لكل صف أوضح."""
    best = image
    best_score = _projection_spread(image)
    for angle in (-6, -4.5, -3, -1.5, 1.5, 3, 4.5, 6):
        rotated = image.rotate(angle, resample=Image.BICUBIC, fillcolor=255, expand=False)
        score = _projection_spread(rotated)
        if score > best_score * 1.02:
            best, best_score = rotated, score
    return best


def p_autocontrast_deskew(image: Image.Image) -> Image.Image:
    return p_deskew(p_autocontrast(image))


def p_binarize(image: Image.Image) -> Image.Image:
    """عتبة بسيطة: الحبر شديد السواد، والورق أبيض."""
    histogram = image.histogram()
    total = sum(histogram) or 1
    running = 0
    paper = 255
    for value, count in enumerate(histogram):
        running += count
        if running >= total * 0.8:
            paper = value
            break
    cut = paper - 55
    return image.point(lambda value: 0 if value < cut else 255)


def segment_lines(image: Image.Image) -> list[Image.Image]:
    """تقسيم الصفحة لسطور بمجموع الحبر الأفقي، مع هامش صغير حول كل سطر."""
    rows = _ink_rows(image)
    threshold = max(2, int(0.03 * max(rows or [0])))
    bands: list[tuple[int, int]] = []
    start = None
    for index, value in enumerate(rows):
        if value >= threshold and start is None:
            start = index
        elif value < threshold and start is not None:
            if index - start >= 6:
                bands.append((start, index))
            start = None
    if start is not None and len(rows) - start >= 6:
        bands.append((start, len(rows)))
    crops = []
    for top, bottom in bands:
        pad = max(2, (bottom - top) // 4)
        crops.append(
            image.crop((0, max(0, top - pad), image.width, min(image.height, bottom + pad)))
        )
    return crops


VARIANTS = {
    "base": (p_base, 6),
    "auto": (p_autocontrast, 6),
    "up2": (p_up2, 6),
    "denoise": (p_denoise, 6),
    "sharpen": (p_sharpen, 6),
    "auto+sharpen": (p_autocontrast_sharpen, 6),
    "auto+up2": (p_autocontrast_up2, 6),
    "deskew": (p_deskew, 6),
    "auto+deskew": (p_autocontrast_deskew, 6),
    "auto+psm4": (p_autocontrast, 4),
    "auto+psm11": (p_autocontrast, 11),
    "binarize": (p_binarize, 6),
    "binarize+up2": (lambda image: p_up2(p_binarize(image)), 6),
    "lines": (p_base, 7),
    "lines+binarize": (p_binarize, 7),
    "lines+up2": (lambda image: p_up2(image), 7),
    "base+wl": (p_base, 6),
    "up2+wl": (p_up2, 6),
    "auto+up2+wl": (p_autocontrast_up2, 6),
    "lines+up2+wl": (lambda image: p_up2(image), 7),
}


# --- التشغيل والقياس ---------------------------------------------------------
WHITELIST = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 /%.-"


def run_tesseract(
    image: Image.Image, psm: int, language: str = "eng", whitelist: bool = False
) -> list[str]:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as handle:
        image.save(handle.name)
        path = handle.name
    try:
        command = ["tesseract", path, "stdout", "-l", language, "--psm", str(psm)]
        if whitelist:
            command += ["-c", f"tessedit_char_whitelist={WHITELIST}"]
        finished = subprocess.run(  # noqa: S603 - مسار ثابت
            command, capture_output=True, text=True, timeout=60
        )
    finally:
        Path(path).unlink(missing_ok=True)
    return [line.strip() for line in finished.stdout.splitlines() if line.strip()]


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


def name_candidates(line: str) -> list[str]:
    """شكلات ممكنة لاسم الدوا في السطر — كلها لازم تطابق القاعدة بالحرف.

    مفيش تخمين: بنشيل زخرفة السطر (شرطة/نقطة) والتركيز والشكل من الآخر، واللي
    بيفضل لازم يساوي اسم منتج في القاعدة بالحرف، وإلا السطر بيروح unclear.
    """
    candidates = [line.strip()]
    trimmed = line.strip().lstrip(_LEADING).strip()
    candidates.append(trimmed)
    without_strength = _STRENGTH_TAIL.sub("", trimmed).strip()
    candidates.append(without_strength)
    words = without_strength.split()
    while words and words[-1].lower().strip(".") in _FORM_WORDS:
        words.pop()
    candidates.append(" ".join(words))
    joined = " ".join(words).replace(" / ", "/").replace(" /", "/").replace("/ ", "/")
    candidates.append(joined)
    seen: list[str] = []
    for item in candidates:
        if item and item not in seen:
            seen.append(item)
    return seen


def matched_names(lines: list[str], db: MedicineDB, extract: bool = False) -> list[str]:
    """نفس قاعدة المزوّد: مطابقة تامة مع القاعدة بس.

    بنستخدم فهرس `by_key` مباشرة (نفس نتيجة `lookup` بالحرف) لأن `lookup` بيعمل
    فازي على 14,770 منتج لكل سطر، والمعمل بيقيس آلاف السطور.
    """
    found: list[str] = []
    seen: set[str] = set()
    for line in lines:
        for candidate in (name_candidates(line) if extract else [line]):
            key = db_name_key(candidate)
            if not key or key in seen or key not in db.by_key:
                continue
            seen.add(key)
            found.append(key)
            break
    return found


def evaluate(variant: str, images: list[Path], db: MedicineDB, extract: bool = False) -> dict:
    preprocess, psm = VARIANTS[variant]
    true_positive = false_positive = label_total = 0
    per_image = []
    started = time.time()
    for path in images:
        label_path = LABELS / f"{path.stem}.json"
        if not label_path.exists():
            continue
        label = json.loads(label_path.read_text(encoding="utf-8")).get("label") or {}
        expected = [name_key(item.get("name", "")) for item in label.get("medicines") or []]
        expected = [key for key in expected if key]
        label_total += len(expected)
        page = preprocess(_gray(path.read_bytes()))
        if variant.startswith("lines"):
            lines = []
            for crop in segment_lines(page):
                lines.extend(run_tesseract(crop, psm, whitelist=variant.endswith("+wl")))
        else:
            lines = run_tesseract(page, psm, whitelist=variant.endswith("+wl"))
        found = matched_names(lines, db, extract=extract)
        hits = 0
        remaining = list(expected)
        for key in found:
            if key in remaining:
                remaining.remove(key)
                hits += 1
        true_positive += hits
        false_positive += len(found) - hits
        per_image.append((path.stem, hits, len(found), len(expected)))
    return {
        "variant": variant,
        "images": len(per_image),
        "tp": true_positive,
        "fp": false_positive,
        "labels": label_total,
        "seconds": round(time.time() - started, 1),
        "per_image": per_image,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=25, help="0 = كل الصور")
    parser.add_argument("--only", default="", help="قايمة معالجات مفصولة بفواصل")
    parser.add_argument("--json-out", default="")
    parser.add_argument("--extract", action="store_true", help="شيل الزخرفة/التركيز/الشكل قبل المطابقة")
    args = parser.parse_args()

    images = sorted(IMAGES.glob("*.jpg"))
    if args.limit:
        images = images[: args.limit]
    names = [item.strip() for item in args.only.split(",") if item.strip()] or list(VARIANTS)
    db = MedicineDB(MEDS_DB)

    rows = []
    print(f"{'variant':14s} {'imgs':>4s} {'precision':>16s} {'recall':>16s} {'sec':>6s}")
    for variant in names:
        result = evaluate(variant, images, db, extract=args.extract)
        precision = result["tp"] / (result["tp"] + result["fp"]) if (result["tp"] + result["fp"]) else 0.0
        recall = result["tp"] / result["labels"] if result["labels"] else 0.0
        rows.append({**result, "precision": round(precision, 4), "recall": round(recall, 4)})
        print(
            f"{variant:14s} {result['images']:4d} "
            f"{precision * 100:9.1f}% ({result['tp']}/{result['tp'] + result['fp']}) "
            f"{recall * 100:9.1f}% ({result['tp']}/{result['labels']}) "
            f"{result['seconds']:6.1f}"
        )
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
