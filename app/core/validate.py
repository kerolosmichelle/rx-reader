"""التحقق من قاعدة الأدوية المصرية (القسم 7 من المواصفات).

دور القاعدة واحد: تقول الاسم اللي اتقرا ده موجود في مصر ولا لأ، وإيه شكله
وتركيزاته المتاحة. مش بتدرب الموديل، ومش بتصحح الاسم من غير اتفاق، وممنوع
تستبدل الاسم المقروء باقتراح من غير ما المستخدم يضغط عليه.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from app.core.normalize import (
    DOSE_WORDS,
    ascii_digits,
    field_key,
    fold_arabic,
    form_from_raw,
    is_prefix_family,
    levenshtein,
    name_key,
    normalize_form,
    similarity,
)

# حدود المطابقة (القسم 7)
EXACT_SCORE = 1.00
BRAND_FAMILY_SCORE = 0.90
FUZZY_MIN = 0.86
AUTO_ACCEPT = 0.92
STRENGTH_BONUS = 0.03
FORM_BONUS = 0.03
SUGGESTION_MIN = 0.70
MAX_CANDIDATES = 5

# الوحدات المسموحة لكل شكل دوائي
_FORM_UNITS = {
    "Tab": {"mg", "g", "gm", "mcg", "iu", "%"},
    "Cap": {"mg", "g", "gm", "mcg", "iu"},
    "Syr": {"mg", "mg/ml", "mg/5ml", "g", "%"},
    "Susp": {"mg", "mg/ml", "mg/5ml", "g", "%"},
    "Oint": {"%", "mg/g", "g"},
    "Creme": {"%", "mg/g", "g"},
    "Drops": {"%", "mg/ml", "iu"},
    "Inj": {"mg", "mg/ml", "g", "iu"},
    "Supp": {"mg", "g", "gm"},
    "Inh": {"mcg", "mg", "iu"},
}

_UNIT_WORDS = {
    "ميكروجرام": "mcg",
    "مليجرام": "mg",
    "ملجم": "mg",
    "مجم": "mg",
    "جرامات": "g",
    "جرام": "g",
    "جم": "g",
    "مليلتر": "ml",
    "مل": "ml",
    "وحدة دولية": "iu",
    "وحدة": "iu",
    "وحده": "iu",
}

_STRENGTH_RE = re.compile(
    r"^\s*(\d+(?:[.,]\d+)?)\s*(mcg|mg|gm|g|iu|%|units?)\s*(?:/\s*(\d+(?:[.,]\d+)?)?\s*(ml|g|gm|dose|puff)?)?\s*$",
    re.IGNORECASE,
)

# حدود المنطقية: صفر أو رقم ضخم معناه خطأ قراءة مش دواء
MAX_SANE_STRENGTH_MG = 20000.0

# رقم + وحدة، وبعده كسر زي 156 MG/5ML. بيستخدم لاستخراج التركيز من اسم المنتج.
_STRENGTH_IN_NAME = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(mcg|mg|gm|g|iu|%|units?)"
    r"(?:\s*/\s*(\d+(?:[.,]\d+)?)?\s*(ml|g|gm|dose|puff))?",
    re.IGNORECASE,
)

# علامات بتغيّر المنتج نفسه (إطلاق ممتد، تركيبة زيادة) ومش من كلمات الشكل
_LINE_MARKERS = {
    "sr", "mr", "xr", "cr", "forte", "plus", "duo", "retard",
    "max", "junior", "baby", "infant", "adult", "adults", "d", "t", "hct",
}


_BARE_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


def strength_from_name(name: str) -> str:
    """التركيز المدفون في اسم المنتج، أو "" لو مش مقروء.

    طبقة هيئة الدواء عندها 11,742 منتج (79.5% من القاعدة) بتركيز فاضي،
    والتركيز مدفون في الاسم: `KETOFAN 200 SR`، `AUGMENTIN 1 GM TAB`. من غير
    الاستخراج ده، أي مقارنة تركيز على الطبقة دي بتتخطى.
    """
    text = name or ""
    match = _STRENGTH_IN_NAME.search(text)
    if match:
        candidate = f"{match.group(1)} {match.group(2)}"
        if match.group(4):
            candidate = f"{candidate}/{match.group(3) or ''}{match.group(4)}"
        if parse_strength(candidate).value is not None:
            return candidate

    tokens = text.split()
    for index, token in enumerate(tokens):
        if not _BARE_NUMBER.fullmatch(token):
            continue
        following = tokens[index + 1].lower().strip(".,()") if index + 1 < len(tokens) else ""
        if following in _LINE_MARKERS or index == len(tokens) - 1:
            candidate = f"{token} mg"
            if parse_strength(candidate).value is not None:
                return candidate
    return ""


_ARABIC_LETTER = re.compile(r"[\u0600-\u06FF]")


_ARABIC_ABBREVIATION = re.compile(
    r"[\u0600-\u06FF]\.[\u0600-\u06FF](?:\.[\u0600-\u06FF])*\.?"
)


def arabic_key(text: str) -> str:
    """مفتاح الاسم العربي للفهرسة، أو "" لو الاسم مش صالح.

    name_ar في القاعدة مش نظيف (كلمات شكل ملزوقة وحروف مفردة)، وفهرسة نص زي
    ده بتخلي المطابقة العشوائية ممكنة. بنفلتر قبل الفهرسة: ٣ حروف عربية على
    الأقل، الحروف العربية ≥ 60% من المفتاح، ومش أكتر من حرف مفرد واحد.
    """
    cleaned = _ARABIC_ABBREVIATION.sub(" ", text or "")
    key = name_key(cleaned)
    if not key:
        return ""
    letters = [char for char in key if _ARABIC_LETTER.match(char)]
    if len(letters) < 3:
        return ""
    compact = key.replace(" ", "")
    if len(letters) / max(1, len(compact)) < 0.6:
        return ""
    # حرف عربي مفرد بعد شيل الاختصار المنقوط (س.ج -> س) مش بيمطابق حاجة وبيخلي
    # المفتاح كله بلا فايدة. بنشيله من مفتاح العربي بس: name_key العامة بتفضل
    # زي ما هي عشان المسار اللاتيني ما يتأثرش.
    tokens = [
        token
        for token in key.split()
        if not (len(token) == 1 and _ARABIC_LETTER.match(token))
    ]
    return " ".join(tokens)


_ARABIC_PUNCT = re.compile(r"[^\w\u0600-\u06FF]+", re.UNICODE)


def _arabic_compact(text: str) -> str:
    """الاسم العربي مضغوط للمقارنة الكاملة: من غير مسافات ولا ترقيم."""
    folded = ascii_digits(fold_arabic((text or "").strip()))
    return _ARABIC_PUNCT.sub("", folded)


def _is_arabic(text: str) -> bool:
    return bool(_ARABIC_LETTER.search(text or ""))


def _unit_family(unit: str) -> str:
    unit = (unit or "").strip().lower()
    return "g" if unit in {"g", "gm"} else unit


def _same_number(first: StrengthCheck, second: StrengthCheck) -> bool:
    if first.value is None or second.value is None:
        return False
    return (
        first.value == second.value
        and _unit_family(first.unit) == _unit_family(second.unit)
    )


def effective_strength(product: Product | None) -> str:
    """تركيز المنتج: العمود لو مليان، وإلا اللي في الاسم."""
    if product is None:
        return ""
    return (product.strength or "").strip() or (product.strength_from_name or "").strip()


_NAME_TOKEN = re.compile(r"[a-z0-9\u0600-\u06FF]+")
_DOSE_TOKEN_SET = {word.lower() for word in DOSE_WORDS}


def _name_tokens(text: str) -> set[str]:
    folded = ascii_digits(fold_arabic((text or "").lower()))
    return {token for token in _NAME_TOKEN.findall(folded) if token not in _DOSE_TOKEN_SET}


def _number_token(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else str(value)


def name_detail_mismatch(read_name: str, product: Product | None) -> list[str]:
    """تفاصيل في الاسم المقروء مش موجودة في المنتج: 50، SR، Forte، D.

    الاسم ممكن يكون عيلة اسم واحدة والمنتج مختلف (Sirdalud مقابل Sirdalud MR،
    Ketofan مقابل Ketofan Plus)، والمقروء فيه رقم أو علامة مش في المنتج يعني
    السطر مش مطابقة مؤكدة.
    """
    if product is None:
        return []
    if _is_arabic(read_name) and product.arabic_key == name_key(read_name):
        # مطابقة عربية مؤكدة: التفاصيل بتتقارن بنفس الاسم، مفيش حاجة ناقصة
        return []
    read = _name_tokens(read_name)
    # الاسم العربي للمنتج جزء من هويته: روشتة عربية لازم تتقارن باسمه العربي
    known = _name_tokens(product.name) | _name_tokens(product.name_ar)
    known_numbers = {token for token in known if token.isdigit()}
    for text in (product.strength, product.strength_from_name):
        parsed = parse_strength(text or "")
        if parsed.value is not None:
            known_numbers.add(_number_token(parsed.value))
    missing = {token for token in read - known if token not in known_numbers}
    markers = sorted((read & _LINE_MARKERS) - known)
    return sorted(missing | set(markers))


@dataclass(frozen=True)
class Product:
    tier: str
    product_id: int
    name: str
    name_key: str
    strength: str
    form_code: str
    form_raw: str
    ingredients: str | None
    # تركيز مدفون في اسم المنتج (KETOFAN 200 SR → 200 mg). فاضي لو مش مقروء.
    strength_from_name: str = ""
    # الاسم العربي (name_ar) ومفتاحه المطبع: روشتات كتير بتتكتب بالعربي
    name_ar: str = ""
    arabic_key: str = ""

    def as_dict(self) -> dict:
        return {
            "tier": self.tier,
            "name": self.name,
            "strength": self.strength,
            "form": self.form_code,
            "ingredients": self.ingredients,
        }


@dataclass
class Match:
    kind: str | None = None
    score: float = 0.0
    auto_accept: bool = False
    needs_review: bool = False
    canonical_name: str = ""
    product: Product | None = None
    candidates: list[dict] = field(default_factory=list)
    ambiguous: bool = False


@dataclass
class StrengthCheck:
    value: float | None = None
    unit: str = ""
    ok: bool = True
    note: str = ""


@dataclass
class FormCheck:
    written: str = ""
    db_form: str = ""
    ok: bool = True
    note: str = ""


# مكان القاعدة الحقيقية جوه الريبو (نسبة لجذر المشروع، مش لمجلد التشغيل)
PACKAGED_DB = "app/data/medicines.db"


def missing_database_message(path: Path) -> str:
    """رسالة دقيقة: بتقول المسار اللي اتجرب، وفين الملف الحقيقي، وإزاي يترجع."""
    return (
        f"medicine database not found: {path}\n"
        f"قاعدة الأدوية الحقيقية جوه الريبو في {PACKAGED_DB}، والمسار الافتراضي "
        f"بيتحسب من جذر المشروع مش من المجلد اللي شغّلت منه.\n"
        f"لو MEDS_DB_PATH متظبط في .env على مسار قديم، شيله أو صلّحه.\n"
        f"ولو الملف نفسه اتمسح من الشغل: git checkout -- {PACKAGED_DB}"
    )


class MedicineDB:
    """بتقرا الملف اللي المشروع بيملكه (MEDS_DB_PATH) وبتفتحه للقراءة بس."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(missing_database_message(self.path))
        self.products: list[Product] = []
        self.by_key: dict[str, list[Product]] = {}
        # فهرس الاسم العربي: نفس المفتاح المطبع، عشان «أوجمينتين» توصل Augmentin
        self.by_arabic_key: dict[str, list[Product]] = {}
        self._load()

    def product_by_id(self, product_id: int) -> Product | None:
        """المنتج بالـ id: بنستخدمه لما نكمّل التركيز من القاعدة."""
        for product in self.products:
            if product.product_id == int(product_id):
                return product
        return None

    def _load(self) -> None:
        """بيقرا v_rx_products من غير ما يفترض أسماء أعمدة واحدة.

        الملف الحقيقي بيسمي الأعمدة strength_text / form_code / product_id،
        والملف الصغير بتاع التطوير بيسميها strength / form_raw / id. الاتنين
        شغالين، والمفتاح المطبع (name_key) بيتحسب هنا لو مش موجود في الملف.
        """
        connection = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
        try:
            columns = [row[1] for row in connection.execute("PRAGMA table_info(v_rx_products)")]
            if not columns:
                raise sqlite3.OperationalError("v_rx_products is missing")

            def pick(*names: str) -> str | None:
                for name in names:
                    if name in columns:
                        return name
                return None

            col_tier = pick("tier")
            col_id = pick("product_id", "id")
            col_name = pick("name", "brand_name", "trade_name")
            col_key = pick("name_key")
            col_strength = pick("strength_text", "strength")
            col_form = pick("form_code")
            col_form_raw = pick("form_name", "form_raw")
            col_ingredients = pick("ingredients", "has_composition")
            col_name_ar = pick("name_ar")
            if not (col_id and col_name):
                raise sqlite3.OperationalError("v_rx_products has no id/name columns")

            select = ", ".join(
                f"{name} AS {alias}"
                for alias, name in (
                    ("tier", col_tier),
                    ("pid", col_id),
                    ("name", col_name),
                    ("key", col_key),
                    ("strength", col_strength),
                    ("form_code", col_form),
                    ("form_raw", col_form_raw),
                    ("ingredients", col_ingredients),
                    ("name_ar", col_name_ar),
                )
                if name
            )
            rows = connection.execute(f"SELECT {select} FROM v_rx_products").fetchall()
            names = [d[0] for d in connection.execute(f"SELECT {select} FROM v_rx_products LIMIT 0").description]
        finally:
            connection.close()

        for row in rows:
            record = dict(zip(names, row))
            raw_form = str(record.get("form_code") or "")
            display_form = normalize_form(raw_form) or normalize_form(str(record.get("form_raw") or ""))
            name_text = str(record.get("name") or "")
            product = Product(
                tier=str(record.get("tier") or ""),
                product_id=int(record["pid"]),
                name=str(record.get("name") or ""),
                name_key=str(record.get("key") or "") or name_key(str(record.get("name") or "")),
                strength=str(record.get("strength") or ""),
                form_code=display_form or raw_form,
                form_raw=str(record.get("form_raw") or raw_form),
                ingredients=(
                    None
                    if record.get("ingredients") in (None, "", 0, "0")
                    else str(record.get("ingredients"))
                ),
                strength_from_name=strength_from_name(name_text),
                name_ar=str(record.get("name_ar") or "").strip(),
                arabic_key=arabic_key(str(record.get("name_ar") or "")),
            )
            self.products.append(product)
            self.by_key.setdefault(product.name_key, []).append(product)
            if product.arabic_key:
                self.by_arabic_key.setdefault(product.arabic_key, []).append(product)

    def ingredients_for(self, product_id: int) -> list[dict]:
        """مكوّنات منتج من الطبقة المجتمعية: الاسم والمجموعة العلاجية.

        الطبقة الرسمية (EDA) عندها اسم وشكل بس، فبترجع فاضية.
        """
        connection = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
        try:
            rows = connection.execute(
                "SELECT i.name, i.drug_class FROM rx_medicine_ingredients mi "
                "JOIN rx_ingredients i ON i.id = mi.ingredient_id "
                "WHERE mi.medicine_id = ? ORDER BY i.name",
                (int(product_id),),
            ).fetchall()
        except sqlite3.OperationalError:
            rows = []
        finally:
            connection.close()
        return [{"name": str(row[0]), "drug_class": str(row[1] or "")} for row in rows]

    @property
    def size(self) -> int:
        return len(self.products)

    def data_gaps(self) -> list[str]:
        connection = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
        try:
            columns = [row[1] for row in connection.execute("PRAGMA table_info(rx_data_gaps)")]
            for column in ("note", "gap", "description", "notes", "detail"):
                if column in columns:
                    return [str(r[0]) for r in connection.execute(f"SELECT {column} FROM rx_data_gaps")]
            if not columns:
                return []
            return [str(r[0]) for r in connection.execute(f"SELECT * FROM rx_data_gaps")]
        except sqlite3.Error:
            return []
        finally:
            connection.close()

    # --- المطابقة ---
    def _strength_matches(self, written: str, product: Product) -> bool:
        if not written.strip() or not product.strength.strip():
            return False
        return field_key(written) == field_key(product.strength)

    def _form_matches(self, written: str, product: Product) -> bool:
        code = normalize_form(written)
        return bool(code) and code == product.form_code

    def lookup(self, name: str, strength: str = "", form: str = "") -> Match:
        key = name_key(name)
        # الاسم العربي ليه مفتاحه المنظّف: «بروفوسول 30 س.ج» -> «بروفوسول»
        arabic = arabic_key(name) if _is_arabic(name) else ""
        if not key:
            return Match()

        scored: dict[int, tuple[float, str, Product]] = {}

        def add(product: Product, score: float, kind: str) -> None:
            bonus = 0.0
            if self._strength_matches(strength, product):
                bonus += STRENGTH_BONUS
            if self._form_matches(form, product):
                bonus += FORM_BONUS
            total = min(1.0, score + bonus)
            current = scored.get(id(product))
            if current is None or total > current[0]:
                scored[id(product)] = (total, kind, product)

        for product in self.by_key.get(key, []):
            add(product, EXACT_SCORE, "exact")
        if arabic:
            # الاسم العربي مطابقة كاملة كمان: نفس القواعد ونفس الحدود.
            # المفتاح العربي بيتحسب بنفس التنظيف اللي الفهرس اتبنى بيه، وأكتر من
            # منتج ممكن يتشاركوا نفس المفتاح (Profusol 10/20/30)، فبنفضّل اللي
            # اسمه العربي الكامل هو اللي اتقرا بالظبط.
            read_compact = _arabic_compact(name)
            for product in self.by_arabic_key.get(arabic, []):
                same_full_name = _arabic_compact(product.name_ar) == read_compact
                add(product, EXACT_SCORE if same_full_name else 0.99, "exact")

        for product in self.products:
            if product.name_key == key:
                continue
            if is_prefix_family(key, product.name_key):
                add(product, BRAND_FAMILY_SCORE, "brand_family")

        # fuzzy عربي: نفس الفلترة بس على المفتاح العربي (لو الاسم المقروء عربي)
        if arabic:
            for product in self.products:
                other = product.arabic_key
                if not other or other == arabic:
                    continue
                if abs(len(other) - len(arabic)) > 3:
                    continue
                if other[:1] != arabic[:1]:
                    continue
                score = 1.0 - levenshtein(arabic, other) / max(len(arabic), len(other))
                if score >= FUZZY_MIN:
                    add(product, min(0.99, score), "fuzzy")

        # fuzzy: بنفلتر قبل حساب المسافة عشان القاعدة الكبيرة تفضل سريعة
        for product in self.products:
            other = product.name_key
            if not other or other == key:
                continue
            if abs(len(other) - len(key)) > 3:
                continue
            if other[:1] != key[:1]:
                continue
            score = 1.0 - levenshtein(key, other) / max(len(key), len(other))
            if score >= FUZZY_MIN:
                add(product, min(0.99, score), "fuzzy")

        if not scored:
            return self._suggestions(key, arabic)

        # الطبقة المجتمعية أولا عند التعادل، لأنها اللي فيها التركيب
        ranked = sorted(
            scored.values(),
            key=lambda item: (-item[0], 0 if item[2].tier == "community" else 1, item[2].name),
        )
        best_score, best_kind, best_product = ranked[0]

        candidates: list[dict] = []
        seen: set[tuple[str, str, str]] = set()
        for score, kind, product in ranked:
            fingerprint = (product.name_key, product.strength, product.form_code)
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            candidates.append(
                {
                    "name": product.name,
                    "tier": product.tier,
                    "strength": product.strength,
                    "form": product.form_code,
                    "ingredients": product.ingredients,
                    "score": round(score, 3),
                    "match": kind,
                }
            )
            if len(candidates) >= MAX_CANDIDATES:
                break

        # «فيه أكتر من احتمال» بس لما يكون فيه اسمين مختلفين بنفس الدرجة،
        # مش لما نفس المنتج موجود في الطبقتين
        top_keys = {
            product.name_key
            for score, _kind, product in ranked
            if abs(score - best_score) < 1e-9
        }
        ambiguous = len(top_keys) > 1
        return Match(
            kind=best_kind,
            score=round(best_score, 3),
            auto_accept=best_score >= AUTO_ACCEPT,
            needs_review=FUZZY_MIN <= best_score < AUTO_ACCEPT,
            canonical_name=best_product.name,
            product=best_product,
            candidates=candidates,
            ambiguous=ambiguous,
        )

    def _suggestions(self, key: str, arabic: str = "") -> Match:
        """الاسم مش موجود: أقرب ٣ أسماء بشرط تشابه ≥ 0.70، كاقتراح بس."""
        scored: list[tuple[float, Product]] = []
        for product in self.products:
            other = product.arabic_key if arabic else product.name_key
            if not other:
                continue
            if abs(len(other) - len(key)) > 4:
                continue
            score = similarity(arabic or key, other)
            if score >= SUGGESTION_MIN:
                scored.append((score, product))
        scored.sort(key=lambda item: -item[0])
        seen_keys: set[str] = set()
        candidates = []
        for score, product in scored:
            if product.name_key in seen_keys:
                continue
            seen_keys.add(product.name_key)
            candidates.append(
                {
                    "name": product.name,
                    "tier": product.tier,
                    "strength": product.strength,
                    "form": product.form_code,
                    "ingredients": product.ingredients,
                    "score": round(score, 3),
                    "match": "suggestion",
                }
            )
            if len(candidates) >= 3:
                break
        return Match(kind=None, score=0.0, candidates=candidates)


def parse_strength(text: str) -> StrengthCheck:
    """التركيز بيتفكك لرقم + وحدة. صفر أو رقم ضخم = خطأ قراءة."""
    raw = (text or "").strip()
    if not raw:
        return StrengthCheck(value=None, unit="", ok=True, note="التركيز مش مكتوب")
    cleaned = (
        raw.replace("٠", "0").replace("١", "1").replace("٢", "2").replace("٣", "3")
        .replace("٤", "4").replace("٥", "5").replace("٦", "6").replace("٧", "7")
        .replace("٨", "8").replace("٩", "9").replace(",", ".")
    )
    for word, unit in sorted(_UNIT_WORDS.items(), key=lambda item: -len(item[0])):
        cleaned = cleaned.replace(word, f" {unit} ")
    cleaned = cleaned.replace("٪", "%")
    compact = cleaned.replace(" ", "").replace("MG/5ML", "mg/5ml")
    match = _STRENGTH_RE.match(compact) or _STRENGTH_RE.match(cleaned)
    if not match:
        # مش قادرين نفككه: بنسجله ومش بنغيّر الاسم
        return StrengthCheck(value=None, unit="", ok=True, note="التركيز مش مقروء بشكل واضح")
    value = float(match.group(1))
    unit = (match.group(2) or "").lower()
    if match.group(4):
        unit = f"{unit}/{match.group(3) or ''}{match.group(4)}".lower()
    if value <= 0:
        return StrengthCheck(value=value, unit=unit, ok=False, note="تركيز صفر: خطأ قراءة")
    mg_equivalent = value * 1000 if unit in {"g", "gm"} else value
    if unit in {"mg", "g", "gm", "mcg"} and mg_equivalent > MAX_SANE_STRENGTH_MG:
        return StrengthCheck(value=value, unit=unit, ok=False, note="التركيز رقم مش منطقي: خطأ قراءة")
    return StrengthCheck(value=value, unit=unit, ok=True, note="")


def check_strength_unit(strength: str, form_code: str) -> StrengthCheck:
    parsed = parse_strength(strength)
    if not parsed.ok or not parsed.unit or not form_code:
        return parsed
    allowed = _FORM_UNITS.get(form_code)
    if allowed and parsed.unit not in allowed:
        return StrengthCheck(
            value=parsed.value,
            unit=parsed.unit,
            ok=False,
            note=f"الوحدة {parsed.unit} مش مناسبة للشكل {form_code}",
        )
    return parsed


def check_form(written: str, product: Product | None) -> FormCheck:
    code = normalize_form(written)
    if not written.strip():
        return FormCheck(written="", db_form=product.form_code if product else "", ok=True)
    if product is None:
        return FormCheck(written=code or written, db_form="", ok=True)
    return FormCheck(
        written=code or written,
        db_form=product.form_code,
        ok=(code == product.form_code) if code else True,
        note="" if (code == product.form_code or not code) else "الشكل المكتوب مختلف عن القاعدة",
    )


def base_name(name: str, strength: str) -> str:
    """اسم المنتج من غير التركيز اللي في آخره (لما نرفض نختار تركيز)."""
    text = (name or "").strip()
    token = (strength or "").strip()
    if token and text.lower().endswith(token.lower()):
        trimmed = text[: -len(token)].strip(" -،,")
        if trimmed:
            return trimmed
    return text


def resolve_strength_row(match, written_strength: str, db: MedicineDB, written_form: str = ""):
    """الرقم المكتوب هو اللي بيختار صف التركيز، والشكل بيفلتر الاختيار.

    بيرجّع (product, حالة): matched / only_one / abstained.
    - matched: صف بنفس الرقم ونفس الوحدة (ونفس الشكل لو الشكل اتعرّف).
    - only_one: المنتج ملوش أي رقم تركيز في القاعدة، فمفيش اختيار أصلًا.
    - abstained: فيه أرقام في القاعدة والرقم المكتوب مش منها (أو مش مقروء)
      → ممنوع نختار بالظنة.

    التركيز بيتقرا من العمود أو من الاسم (`strength_from_name`)، عشان طبقة
    هيئة الدواء اللي تركيزها في العمود فاضي (79.5% من القاعدة) تتحسب.
    """
    product = getattr(match, "product", None)
    if product is None:
        return None, "none"
    family = [item for item in db.products if item.name_key == product.name_key]
    form_code = normalize_form(written_form)
    if form_code:
        same_form = [item for item in family if item.form_code == form_code]
        if same_form:
            # نفس الشكل الأول: مش بنختار لبوس لمكتوب أقراص
            family = same_form
    known = [(item, parse_strength(effective_strength(item))) for item in family]
    known = [(item, parsed) for item, parsed in known if parsed.value is not None]
    if not known:
        return product, "only_one"
    written = parse_strength(written_strength)
    if written.value is None:
        return None, "abstained"
    for item, parsed in known:
        if _same_number(written, parsed):
            return item, "matched"
    return None, "abstained"


def validate_medicine(row_name: str, strength: str, form: str, db: MedicineDB) -> dict:
    """حالة التحقق اللي بتتعرض جنب كل اسم في الجدول."""
    strength_check = check_strength_unit(strength, normalize_form(form))
    if not strength_check.ok and "خطأ قراءة" in strength_check.note:
        return {
            "status": "reading_error",
            "note": strength_check.note,
            "match": None,
            "candidates": [],
            "ambiguous": False,
            "strength": {"value": strength_check.value, "unit": strength_check.unit, "ok": False,
                         "note": strength_check.note},
            "form": {"written": normalize_form(form), "db": "", "ok": True, "note": ""},
        }

    match = db.lookup(row_name, strength, form)
    strength_row, strength_choice = resolve_strength_row(match, strength, db, form)
    canonical = match.canonical_name
    strength_note = ""
    if strength_choice == "matched" and strength_row is not None:
        canonical = strength_row.name
        matched_strength = effective_strength(strength_row)
        if matched_strength:
            strength_note = f"التركيز اتحدد من الرقم المكتوب: {matched_strength}"
    elif strength_choice == "abstained" and match.product is not None:
        canonical = base_name(match.product.name, effective_strength(match.product))
        strength_note = (
            "التركيز المكتوب مش من تركيزات المنتج ده في القاعدة (أو مش مقروء): "
            "مش بنختار تركيز، راجع الروشتة"
        )
    form_check = check_form(form, strength_row or match.product)

    # --- تنزيل الحالة: مطابقة الاسم لوحدها مش تأكيد للسطر ---
    downgrades: list[str] = []
    written_check = parse_strength(strength)
    chosen_product = strength_row or match.product
    if written_check.value is not None:
        known_strength = effective_strength(chosen_product)
        if not known_strength:
            # الصف المطابق من غير تركيز في القاعدة (79.5% من القاعدة كده)
            downgrades.append(f"المكتوب {strength.strip()} والمنتج في القاعدة من غير تركيز")
            strength_choice = "abstained"
        elif strength_choice != "matched":
            downgrades.append(f"المكتوب {strength.strip()} والمنتج {known_strength}")
            strength_choice = "abstained"
    if not form_check.ok:
        downgrades.append(
            f"الشكل المكتوب {form_check.written or form.strip()} وشكل المنتج {form_check.db_form}"
        )
    details = name_detail_mismatch(row_name, chosen_product)
    if details:
        downgrades.append("تفصيل في الاسم مش في المنتج: " + "، ".join(details))

    if match.kind is None:
        status = "not_in_db"
        note = "مش موجود في القاعدة: الاسم بيتكتب زي ما القراءات اتفقت عليه"
    elif match.auto_accept and not downgrades:
        status = "in_db"
        note = "موجود في القاعدة" if match.kind == "exact" else "موجود، عيلة الاسم"
    else:
        status = "review"
        note = "قريب، راجع الاسم" if not downgrades else "راجع السطر: " + " · ".join(downgrades)

    if strength_note:
        note = f"{note} · {strength_note}"
    if match.ambiguous:
        note = f"{note} · فيه أكتر من احتمال"
    if not form_check.ok and "الشكل" not in note:
        note = f"{note} · الشكل مختلف عن القاعدة"

    return {
        "status": status,
        "note": note,
        "match": {
            "kind": match.kind,
            "score": match.score,
            "canonical_name": canonical or None,
            "auto_accept": match.auto_accept,
        },
        "product": (
            {
                "product_id": (strength_row or match.product).product_id,
                "name": (strength_row or match.product).name,
                "strength": (strength_row or match.product).strength,
                "form": (strength_row or match.product).form_code,
                "form_raw": (strength_row or match.product).form_raw,
                "tier": (strength_row or match.product).tier,
            }
            if match.product is not None
            else None
        ),
        "strength_choice": strength_choice,
        "downgrades": downgrades,
        "candidates": match.candidates,
        "ambiguous": match.ambiguous,
        "strength": {
            "value": strength_check.value,
            "unit": strength_check.unit,
            "ok": strength_check.ok,
            "note": strength_check.note,
        },
        "form": {
            "written": form_check.written,
            "db": form_check.db_form,
            "ok": form_check.ok,
            "note": form_check.note,
        },
    }


def display_line(product: dict, include_strength: bool = True) -> str:
    """سطر العرض: صف القاعدة مكتوب في سطر واحد، بكلام القاعدة نفسه.

    الاسم والتركيز والشكل مخزّنين في أعمدة منفصلة، بنجمعهم بنفس spelling
    الجدول (مش بنحوّل التركيز ولا الشكل لاختصارات). لو التركيز مش مقروء
    (abstained) بنسيب التركيز بره السطر بدل ما نأكّد تركيز مش على الروشتة.
    """
    parts = [str(product.get("name") or "").strip()]
    if include_strength:
        parts.append(str(product.get("strength") or "").strip())
    parts.append(str(product.get("form_raw") or "").strip())
    return " ".join(part for part in parts if part)


def display_name(row_name: str, validation: dict) -> str:
    """الاسم اللي بيتعرض: صف القاعدة في `in_db` بس، وإلا الاسم المقروء.

    `in_db` معناها إن الاسم والتركيز والشكل والتفاصيل كلهم متوافقين. `review`
    معناها فيه حاجة مش متأكدة (تركيز مش من المنتج، شكل مختلف، أو تفصيل في
    الاسم زي SR/Forte)، فبيتعرض اللي اتقرا وصف القاعدة بيفضل في المرشحين.
    ممنوع نستبدل الاسم المقروء باقتراح من غير ما المستخدم يضغط عليه.
    """
    product = validation.get("product") or {}
    if product.get("name") and validation.get("status") == "in_db":
        return display_line(
            product,
            include_strength=validation.get("strength_choice") != "abstained",
        )
    return row_name
