"""تحويل مجموعة Roshtaty الاصطناعية لمجموعة التقييم المقفولة.

المصدر: `Roshtaty_Dataset` (١٠٠ صفحة PNG ١٢٤٠×١٧٥٤ + ١٠٠ ملف annotation).
المخرج: `eval/images/<id>.jpg` و`eval/labels/<id>.json` بالشكل اللي
`eval/score.py` بيقراه وموثّق في `eval/labels/README.md`.

قراران مهمين في التحويل:

1. الصور بتعدي على `app.core.image.prepare_image` بنفس الإعدادات اللي التطبيق
   بيستخدمها (أطول ضلع ١٦٠٠، JPEG جودة ٨٥، من غير EXIF). يعني اللي في
   `eval/images/` هو بالظبط اللي الـ pipeline بيستقبله، مش نسخة أنضف منه.
2. المجموعة بتتقسم على `hand_easy` و`hand_hard`: الصفحة تبقى `hand_hard` لو
   فيها سطر متعمّد إنه يبقى مش مقروء (`[UNCLEAR]` في الـ annotation). مفيش
   `printed` هنا، لأن كل الصفحات مرسومة بخطوط handwriting.

    python eval/convert_dataset.py --dataset /path/to/Roshtaty_Dataset
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.core.image import prepare_image  # noqa: E402


def load_annotation(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def convert_label(annotation: dict, image_name: str) -> dict:
    medicines = []
    unclear: list[str] = []
    for item in annotation.get("medication_names") or []:
        name = (item.get("name") or "").strip()
        if not name or "[UNCLEAR]" in name:
            # السطر ده متعمّد إنه يبقى مش مقروء: مفيش نص صح يتقارن بيه،
            # فبيتحول لخانة unclear بدل ما يبقى سطر في الجدول.
            continue
        medicines.append(
            {
                "name": name,
                "strength": (item.get("strength") or "").strip(),
                "form": (item.get("form") or "").strip(),
                "dose": "",
                "frequency": "",
                "duration": "",
            }
        )

    if any((item.get("field") or "") == "med" for item in annotation.get("unclear") or []):
        unclear.append("[UNCLEAR]")

    group = "hand_hard" if annotation.get("unclear") else "hand_easy"
    return {
        "image": image_name,
        "group": group,
        "label": {
            "medicines": medicines,
            "unclear": unclear,
            "notes": " / ".join(annotation.get("notes") or []),
        },
        "source": {
            "dataset": "Roshtaty_Dataset",
            "image_id": annotation.get("image_id"),
            "style_id": (annotation.get("style") or {}).get("style_id"),
            "latin_font": (annotation.get("style") or {}).get("latin_font"),
            "synthetic": bool(annotation.get("synthetic")),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, help="مجلد فيه images/ و annotations/")
    parser.add_argument("--images-out", default=str(BASE_DIR / "eval" / "images"))
    parser.add_argument("--labels-out", default=str(BASE_DIR / "eval" / "labels"))
    args = parser.parse_args()

    dataset = Path(args.dataset)
    images_out = Path(args.images_out)
    labels_out = Path(args.labels_out)
    images_out.mkdir(parents=True, exist_ok=True)
    labels_out.mkdir(parents=True, exist_ok=True)

    annotations = sorted((dataset / "annotations").glob("*.json"))
    if not annotations:
        raise SystemExit(f"no annotations under {dataset / 'annotations'}")

    total_bytes = 0
    for path in annotations:
        annotation = load_annotation(path)
        image_id = annotation.get("image_id") or path.stem
        source_image = dataset / (annotation.get("file_name") or f"images/{image_id}.png")
        prepared = prepare_image(source_image.read_bytes())
        image_name = f"{image_id}.jpg"
        (images_out / image_name).write_bytes(prepared.data)
        total_bytes += len(prepared.data)
        label = convert_label(annotation, image_name)
        (labels_out / f"{image_id}.json").write_text(
            json.dumps(label, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    print(
        f"wrote {len(annotations)} pages: {images_out} "
        f"({total_bytes / 1024 / 1024:.1f} MB of JPEG) and {labels_out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
