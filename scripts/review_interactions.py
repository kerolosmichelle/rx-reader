"""يطلّع ملف مراجعة بشرية لصفوف التداخل اللي عدّت الفلتر الآلي.

بيتقرا من `app/data/medicines.db` مباشرة، مابيلمسش الكود ولا الواجهة:

    python3 scripts/review_interactions.py            # يكتب docs/rx-interactions-review.md
    python3 scripts/review_interactions.py --check    # يفشل لو الملف مختلف عن القاعدة

الفكرة: جداول `rx_pairs_avoid` / `rx_pairs_caution` مستخرجة من نشرات FDA بس
مش متحقق منها سريريًا. أي عرض للمستخدم لازم يبقى بعد مراجعة بشرية، فالملف ده
هو قائمة المراجعة نفسها.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.core.interactions import classify, pair_count, review_rows, summary  # noqa: E402

DB = ROOT / "app" / "data" / "medicines.db"
OUT = ROOT / "docs" / "rx-interactions-review.md"

AVOID_COLUMNS = "generic_a, generic_b, quote, label_section, context_flag, retrieved_date, label_set_id, query_url"
CAUTION_COLUMNS = "generic_a, generic_b, quote, label_section, NULL, retrieved_date, label_set_id, query_url"


def load_pairs(path: Path = DB) -> list[dict]:
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    pairs: list[dict] = []
    try:
        for table, tier, columns in (
            ("rx_pairs_avoid", "avoid", AVOID_COLUMNS),
            ("rx_pairs_caution", "caution", CAUTION_COLUMNS),
        ):
            rows = connection.execute(
                f"SELECT {columns} FROM {table} ORDER BY generic_a, generic_b"
            ).fetchall()
            for row in rows:
                pairs.append(
                    {
                        "first": str(row[0]),
                        "second": str(row[1]),
                        "quote": str(row[2] or ""),
                        "label_section": str(row[3] or ""),
                        "context_flag": str(row[4] or ""),
                        "retrieved_date": str(row[5] or ""),
                        "label_set_id": str(row[6] or ""),
                        "query_url": str(row[7] or ""),
                        "tier": tier,
                    }
                )
    finally:
        connection.close()
    return pairs


def _reason(pair: dict) -> str:
    if pair["tier"] == "avoid":
        return f"صف avoid (context_flag: {pair['context_flag'] or '—'}) — مش منع صريح"
    if classify(pair) == "excluded":
        from app.core.interactions import is_negation, quote_mentions

        if not quote_mentions(pair["quote"], pair["second"]):
            return "الاقتباس مش بيذكر الدوا التاني بالاسم"
        if is_negation(pair["quote"]):
            return "صياغة نفي/غياب دليل"
        return "مستبعد"
    return ""


def render(pairs: list[dict]) -> str:
    counts = summary(pairs)
    rows = review_rows(pairs)
    lines = [
        "# مراجعة أزواج التداخل — rx_pairs_avoid / rx_pairs_caution",
        "",
        "ملف مولَّد من القاعدة بـ`python3 scripts/review_interactions.py`. مافيش أي حاجة",
        "من الصفوف دي معروضة للمستخدم في التطبيق، والكود مابيعرضش تحذير تداخل خالص.",
        "الملف ده قائمة المراجعة البشرية قبل أي عرض.",
        "",
        "## الأرقام",
        "",
        f"- إجمالي الصفوف في القاعدتين: {counts['total']}",
        f"- avoid: {counts['avoid']} (كلها مستبعدة)",
        f"- caution: {counts['caution']}",
        f"- مستبعد آليًا: {counts['excluded']}",
        f"- محتاج مراجعة بشرية: {counts['review']} صف (بعد شيل الاقتباسات المكررة حرفيًا)",
        f"- أزواج فريدة في قايمة المراجعة: {pair_count(rows)}",
        "",
        "## فلتر آلي (مش تشخيص)",
        "",
        "الصف بيفضل للمراجعة لو الاقتباس بيذكر الدوا التاني بالاسم **و** مش صياغة",
        "نفي زي «has not been studied» أو «no formal studies». الصفوف المستبعدة",
        "مدرجة تحت بسبابها، والفلتر ده تقريبي: المراجع يقدر يرجّع أي صف.",
        "",
        "## الصفوف المحتاجة مراجعة",
        "",
    ]
    for index, pair in enumerate(rows, 1):
        quote = " ".join(pair["quote"].split())
        lines += [
            f"### {index}. {pair['first']} + {pair['second']} ({pair['tier']})",
            "",
            f"- الاقتباس: {quote}",
            f"- القسم في النشرة: {pair['label_section']}",
            f"- label_set: {pair['label_set_id']} — تاريخ السحب: {pair['retrieved_date']}",
            f"- المصدر: {pair['query_url']}",
            "- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال",
            "",
        ]
    excluded = [pair for pair in pairs if classify(pair) != "review"]
    lines += ["## الصفوف المستبعدة آليًا", "", "| الدوا | مع | الدرجة | السبب |", "| --- | --- | --- | --- |"]
    for pair in excluded:
        lines.append(f"| {pair['first']} | {pair['second']} | {pair['tier']} | {_reason(pair)} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="يفشل لو الملف مش مطابق")
    args = parser.parse_args()
    text = render(load_pairs())
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("docs/rx-interactions-review.md مش مطابق للقاعدة — شغّل السكربت")
            return 1
        print("الملف مطابق")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    counts = summary(load_pairs())
    print(f"كتب {OUT} — مراجعة: {counts['review']} / مستبعد: {counts['excluded']} / إجمالي: {counts['total']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
