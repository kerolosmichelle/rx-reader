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
    field_key,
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
# مطابقة على مستوى المادة الفعالة: أقل من AUTO_ACCEPT دايمًا، لأن اسم مادة
# مش اسم منتج، فالثقة مالهاش تطلع فوق review بسببها.
INGREDIENT_MATCH_SCORE = 0.88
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
    ingredient: str = ""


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


_INGREDIENT_SPLIT = re.compile(r"[+/&,\u060c]|\band\b", re.IGNORECASE)
_INGREDIENT_PAREN = re.compile(r"\(([^)]*)\)")


def ingredient_components(text: str) -> frozenset[str]:
    """مكونات المادة الفعالة من نص: «Amoxicillin/Clavulanic acid» -> مكونين.

    الفاصل بين مكونات التركيبة هو / أو + أو & أو «and». القوس بيتعامل كاسم
    بديل لنفس المادة (Paracetamol(Acetaminophen))، مش كمكوّن تاني.
    """
    cleaned = _INGREDIENT_PAREN.sub(" ", text or "")
    parts = [part for part in _INGREDIENT_SPLIT.split(cleaned) if part and part.strip()]
    return frozenset(key for key in (name_key(part) for part in parts) if key)


def ingredient_aliases(name: str) -> list[frozenset[str]]:
    """كل الصيغ اللي الاسم ده بيتكتب بيها في الروشتة، لنفس المادة.

    «Paracetamol(Acetaminophen)» بتتكتب «Paracetamol» أو «Acetaminophen»،
    والتركيبة بتتكتب بمكوناتها.
    """
    aliases = [ingredient_components(name)]
    for match in _INGREDIENT_PAREN.finditer(name or ""):
        for variant in (name[: match.start()], match.group(1)):
            components = ingredient_components(variant)
            if components:
                aliases.append(components)
    return [alias for alias in aliases if alias]


class MedicineDB:
    """بتقرا الملف اللي المشروع بيملكه (MEDS_DB_PATH) وبتفتحه للقراءة بس."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(missing_database_message(self.path))
        self.products: list[Product] = []
        self.by_key: dict[str, list[Product]] = {}
        self._ingredient_index: dict[frozenset[str], tuple[int, str]] | None = None
        self._by_ingredient: dict[int, list[Product]] | None = None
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
            )
            self.products.append(product)
            self.by_key.setdefault(product.name_key, []).append(product)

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

    def _strength_text_matches(self, written: str, product: Product) -> bool:
        """التركيز المكتوب = تركيز المنتج، مع اختلاف المسافات/الحالة بس.

        القاعدة بتكتب «500MG» والروشتة بتكتب «500 mg»؛ ده نفس الرقم ونفس
        الوحدة، مش تخمين. أي اختلاف في الرقم أو الوحدة = مش مطابق.
        """
        if not written.strip() or not product.strength.strip():
            return False
        left = field_key(written).replace(" ", "")
        right = field_key(product.strength).replace(" ", "")
        return bool(left) and left == right

    def _form_matches(self, written: str, product: Product) -> bool:
        code = normalize_form(written)
        return bool(code) and code == product.form_code

    def lookup(self, name: str, strength: str = "", form: str = "") -> Match:
        key = name_key(name)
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

        for product in self.products:
            if product.name_key == key:
                continue
            if is_prefix_family(key, product.name_key):
                add(product, BRAND_FAMILY_SCORE, "brand_family")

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
            ingredient = self.ingredient_match(name, strength, form)
            if ingredient is not None:
                return ingredient
            return self._suggestions(key)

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

    def _load_ingredients(self) -> None:
        """فهرس المادة الفعالة: أسماء/تركيبات -> id، وid -> منتجات.

        الطبقة المجتمعية بس هي اللي فيها تركيب (3,067 صف)، وكل صف فيها مادة
        واحدة (تركيبة زي Amoxicillin+Clavulanic Acid صف واحد).
        """
        if self._ingredient_index is not None:
            return
        index: dict[frozenset[str], tuple[int, str]] = {}
        by_ingredient: dict[int, list[Product]] = {}
        connection = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
        try:
            for ingredient_id, name in connection.execute("SELECT id, name FROM rx_ingredients"):
                for alias in ingredient_aliases(str(name)):
                    index.setdefault(alias, (int(ingredient_id), str(name)))
            by_id = {product.product_id: product for product in self.products if product.tier == "community"}
            rows = connection.execute("SELECT medicine_id, ingredient_id FROM rx_medicine_ingredients")
            for medicine_id, ingredient_id in rows:
                product = by_id.get(int(medicine_id))
                if product is not None:
                    by_ingredient.setdefault(int(ingredient_id), []).append(product)
        except sqlite3.OperationalError:
            pass
        finally:
            connection.close()
        self._ingredient_index = index
        self._by_ingredient = by_ingredient

    def ingredient_match(self, name: str, strength: str = "", form: str = "") -> Match | None:
        """الاسم المكتوب مادة فعالة؟ نرجّع المنتجات اللي فيها المادة دي.

        - منتج واحد بس بنفس التركيز والشكل -> هو المرشح.
        - أكتر من منتج بنفس التركيز والشكل -> غموض حقيقي، مفيش اختيار.
        - مفيش تركيز/شكل مكتوب أو مفيش منتج مطابق -> مفيش اختيار برضه.
        الـauto_accept دايمًا False: ده اسم مادة، مش تأكيد منتج.
        """
        components = ingredient_components(name)
        if not components:
            return None
        self._load_ingredients()
        found = (self._ingredient_index or {}).get(components)
        if found is None:
            return None
        ingredient_id, ingredient_name = found
        products = (self._by_ingredient or {}).get(ingredient_id, [])
        if not products:
            return None

        matching = [
            product
            for product in products
            if self._strength_text_matches(strength, product) and self._form_matches(form, product)
        ]
        matching.sort(key=lambda product: (product.name, product.strength))
        shown = matching or products
        candidates = [
            {
                "name": product.name,
                "tier": product.tier,
                "strength": product.strength,
                "form": product.form_code,
                "ingredients": product.ingredients,
                "score": INGREDIENT_MATCH_SCORE,
                "match": "ingredient",
            }
            for product in shown[:MAX_CANDIDATES]
        ]
        chosen = matching[0] if len(matching) == 1 else None
        return Match(
            kind="ingredient",
            score=INGREDIENT_MATCH_SCORE,
            auto_accept=False,
            needs_review=True,
            canonical_name=chosen.name if chosen is not None else "",
            product=chosen,
            candidates=candidates,
            ambiguous=len(matching) > 1,
            ingredient=ingredient_name,
        )

    def _suggestions(self, key: str) -> Match:
        """الاسم مش موجود: أقرب ٣ أسماء بشرط تشابه ≥ 0.70، كاقتراح بس."""
        scored: list[tuple[float, Product]] = []
        for product in self.products:
            other = product.name_key
            if not other:
                continue
            if abs(len(other) - len(key)) > 4:
                continue
            score = similarity(key, other)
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


def resolve_strength_row(match, written_strength: str, db: MedicineDB):
    """لو المنتج ليه أكتر من تركيز في القاعدة، الرقم المكتوب هو اللي بيختار.

    بيرجّع (product, حالة): matched / only_one / abstained.
    - only_one: مفيش غير تركيز واحد، مفيش اختيار أصلاً.
    - abstained: الرقم مش مقروء أو مش مطابق لأي صف → ممنوع نختار بالظنة.
    """
    product = getattr(match, "product", None)
    if product is None:
        return None, "none"
    siblings = [item for item in db.products if item.name_key == product.name_key]
    strengths = {(item.strength or "").strip().lower() for item in siblings if (item.strength or "").strip()}
    if len(strengths) <= 1:
        return product, "only_one"
    parsed = parse_strength(written_strength)
    if parsed.value is None:
        return None, "abstained"
    for item in siblings:
        candidate = parse_strength(item.strength)
        if candidate.value is not None and candidate.value == parsed.value and (
            candidate.unit or ""
        ) == (parsed.unit or ""):
            return item, "matched"
    return None, "abstained"


def _ingredient_validation(match, strength_check: StrengthCheck, form: str) -> dict:
    """الاسم مادة فعالة: بنرشّح منتج، والحالة review دايمًا.

    ممنوع تطلع in_db: «Paracetamol» مش اسم منتج، فالتأكيد مش بتاعنا. وممنوع
    نختار منتج لو أكتر من واحد مطابق للتركيز والشكل، أو لو التركيز/الشكل
    مش مكتوبين.
    """
    product = match.product
    ingredient = match.ingredient or ""
    if product is not None:
        note = (
            f"الاسم مادة فعالة ({ingredient}) مش اسم منتج: "
            f"المنتج المقترح {product.name} {product.strength}".strip()
        )
    elif match.ambiguous:
        note = (
            f"الاسم مادة فعالة ({ingredient}): فيه أكتر من منتج بنفس التركيز والشكل "
            "— مش بنختار، راجع الروشتة"
        )
    else:
        note = (
            f"الاسم مادة فعالة ({ingredient}): مفيش منتج مطابق للتركيز والشكل "
            "المكتوبين — راجع الروشتة"
        )
    form_check = check_form(form, product)
    if not form_check.ok:
        note = f"{note} · الشكل مختلف عن القاعدة"
    return {
        "status": "review",
        "note": note,
        "match": {
            "kind": "ingredient",
            "score": match.score,
            "canonical_name": match.canonical_name or None,
            "auto_accept": False,
        },
        "product": (
            {
                "product_id": product.product_id,
                "name": product.name,
                "strength": product.strength,
                "form": product.form_code,
                "form_raw": product.form_raw,
                "tier": product.tier,
            }
            if product is not None
            else None
        ),
        "strength_choice": "ingredient" if product is not None else "none",
        "candidates": match.candidates,
        "ambiguous": match.ambiguous,
        "ingredient": ingredient,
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
    if match.kind == "ingredient":
        return _ingredient_validation(match, strength_check, form)
    strength_row, strength_choice = resolve_strength_row(match, strength, db)
    canonical = match.canonical_name
    strength_note = ""
    if strength_choice == "matched" and strength_row is not None:
        canonical = strength_row.name
        strength_note = f"التركيز اتحدد من الرقم المكتوب: {strength_row.strength}"
    elif strength_choice == "abstained" and match.product is not None:
        canonical = base_name(match.product.name, match.product.strength)
        strength_note = (
            "فيه أكتر من تركيز للمنتج ده في القاعدة، والرقم مش مقروء كفاية: "
            "مش بنختار تركيز، راجع الروشتة"
        )
    form_check = check_form(form, strength_row or match.product)

    if match.kind is None:
        status = "not_in_db"
        note = "مش موجود في القاعدة: الاسم بيتكتب زي ما القراءات اتفقت عليه"
    elif match.auto_accept:
        status = "in_db"
        note = "موجود في القاعدة" if match.kind == "exact" else "موجود، عيلة الاسم"
    else:
        status = "review"
        note = "قريب، راجع الاسم"

    if strength_note:
        note = f"{note} · {strength_note}"
    if match.ambiguous:
        note = f"{note} · فيه أكتر من احتمال"
    if not form_check.ok:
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
    """الاسم اللي بيتعرض: صف القاعدة لو الاسم اتطابق، وإلا الاسم المقروء.

    ممنوع نستبدل الاسم المقروء باقتراح من غير ما المستخدم يضغط عليه.
    """
    product = validation.get("product") or {}
    if product.get("name"):
        return display_line(
            product,
            include_strength=validation.get("strength_choice") != "abstained",
        )
    match = validation.get("match") or {}
    if match.get("canonical_name"):
        # نص القاعدة زي ما هو مخزّن، مش صيغة الخط
        return match["canonical_name"]
    return row_name
