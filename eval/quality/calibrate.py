"""معايرة بوابة الوضوء على صور مصنّفة، وتوليد `data/quality_gate.json`.

الطريقة:

1. **الصور السليمة (positive):** الـ١٠٠ صورة الاصطناعية في `eval/images` +
   الصور الحقيقية مفتوحة الترخيص في `eval/quality/images` (بتنزل بـ
   `fetch_real.py` من Wikimedia Commons).
2. **الصور السيئة (negative):** نفس الصور بعد تشويه محدد في `degrade.py`
   (اهتزاز، إضاءة ضعيفة، انعكاس، تصوير من بعيد، حبر باهت، تعريض زيادة، صفحة
   فاضية).
3. **الحدود:** لكل مقياس بنختار حد بيسيب كل الصور السليمة تعدي بهامش، وبيمسك
   أكبر عدد من الصور السيئة. القاعدة مكتوبة صريحة في `_choose_thresholds`.
4. **التحقق:** بعد الاختيار بنعيد تشغيل البوابة على المجموعة كلها وبنكتب معدل
   الرفض الكاذب ونسب الالتقاط. `--check` بيفشل لو الأرقام طلعت عن الهدف.

    python eval/quality/calibrate.py            # يعاير ويكتب JSON + التقرير
    python eval/quality/calibrate.py --check    # يتحقق بس (مناسب للـCI)
    python eval/quality/calibrate.py --no-real  # من غير الطبقة الحقيقية (بدون شبكة)
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from app.core.image import prepare_image  # noqa: E402
from app.core import quality_gate  # noqa: E402
from eval.quality import degrade  # noqa: E402

QUALITY_DIR = Path(__file__).resolve().parent
IMAGES_DIR = QUALITY_DIR / "images"
CONFIG_PATH = BASE_DIR / "app" / "data" / "quality_gate.json"
REPORT_PATH = QUALITY_DIR / "report.md"
SOURCES_PATH = QUALITY_DIR / "sources.json"

# الحدود القديمة: نفس أرقام app/core/image.py قبل المعايرة
OLD = {"blur_min": 90.0, "brightness_min": 60.0, "brightness_max": 210.0,
       "glare_max": 0.04, "contrast_min": 40.0}

TARGETS = {"false_reject_max": 0.02, "dark": 0.95, "low_contrast": 0.95,
           "overexposed": 0.90, "blank": 1.0, "blur4.0": 0.90, "blur2.5": 0.50}


def _prepare(path: Path) -> bytes:
    """نفس مسار الإنتاج: تصغير ١٦٠٠، JPEG 85، من غير EXIF."""
    return prepare_image(path.read_bytes()).data


def load_positives(include_real: bool) -> list[tuple[str, str, bytes]]:
    items: list[tuple[str, str, bytes]] = []
    for path in sorted((BASE_DIR / "eval" / "images").glob("*.jpg")):
        items.append(("synthetic", path.name, _prepare(path)))
    if include_real:
        for path in sorted(IMAGES_DIR.glob("*.jpg")):
            items.append(("real", path.name, _prepare(path)))
    return items


def build_rows(positives: list[tuple[str, str, bytes]]) -> list[dict]:
    rows: list[dict] = []
    for group, name, data in positives:
        rows.append({"group": group, "name": name, **quality_gate.measure(data)})
    for group, name, data in positives:
        for kind, payload in degrade.negatives(data).items():
            rows.append({"group": kind, "name": name, **quality_gate.measure(payload)})
    rows.append({"group": "blank", "name": "blank", **quality_gate.measure(degrade.blank())})
    return rows


def _values(rows: list[dict], group: str, key: str) -> list[float]:
    return [row[key] for row in rows if row["group"] == group]


def _round_down(value: float, step: float) -> float:
    return round(int(value / step) * step, 6)


def _round_up(value: float, step: float) -> float:
    return round(-int(-value / step) * step, 6)


def _choose_thresholds(rows: list[dict]) -> tuple[dict, dict]:
    """الحد المانع لكل مقياس، وسبب الاختيار (بيتكتب في التقرير)."""
    positive = [row for row in rows if row["group"] in ("synthetic", "real")]
    evidence: dict[str, str] = {}

    min_contrast = min(row["ink_contrast"] for row in positive)
    ink_contrast_min = _round_down(0.75 * min_contrast, 5.0)
    evidence["ink_contrast_min"] = (
        f"أقل تباين حبر في صورة سليمة {min_contrast:.0f} → ٧٥٪ منها = {ink_contrast_min:.0f}"
    )

    min_ink_ratio = min(row["ink_ratio"] for row in positive)
    ink_ratio_min = max(0.0005, _round_down(0.35 * min_ink_ratio, 0.0005))
    evidence["ink_ratio_min"] = (
        f"أقل نسبة حبر في صورة سليمة {min_ink_ratio:.4f} → ٣٥٪ منها = {ink_ratio_min:.4f}"
    )

    max_dark_paper = max(_values(rows, "dark", "paper_luma") or [0.0])
    min_positive_paper = min(row["paper_luma"] for row in positive)
    paper_luma_min = _round_down((max_dark_paper + min_positive_paper) / 2, 5.0)
    evidence["paper_luma_min"] = (
        f"أغمق ورق في صورة سليمة {min_positive_paper:.0f}، وأفتح ورق في صورة إضاءة ضعيفة "
        f"{max_dark_paper:.0f} → النص بينهم = {paper_luma_min:.0f}"
    )

    max_positive_paper = max(row["paper_luma"] for row in positive)
    paper_luma_max = min(250.0, _round_up(max_positive_paper + 4, 2.0))
    evidence["paper_luma_max"] = (
        f"أفتح ورق في صورة سليمة {max_positive_paper:.0f} → الحد فوقه بـ٤ = {paper_luma_max:.0f}"
    )

    max_positive_clipped = max(row["clipped_bright_ratio"] for row in positive)
    clipped_bright_max = max(0.05, _round_up(2.3 * max_positive_clipped, 0.01))
    evidence["clipped_bright_max"] = (
        f"أكبر نسبة بكسلات محروقة في صورة سليمة {max_positive_clipped:.3f} → "
        f"×٢٫٣ = {clipped_bright_max:.2f}"
    )

    min_positive_blur = min(row["blur_variance"] for row in positive)
    blur_min = _round_up(0.75 * min_positive_blur, 5.0)
    evidence["blur_min"] = (
        f"أقل وضوح في صورة سليمة {min_positive_blur:.0f} → ٧٥٪ منها = {blur_min:.0f}"
    )

    blocking = {
        "ink_contrast_min": ink_contrast_min,
        "ink_ratio_min": ink_ratio_min,
        "paper_luma_min": paper_luma_min,
        "paper_luma_max": paper_luma_max,
        "clipped_bright_max": clipped_bright_max,
        "blur_min": blur_min,
    }
    advisory = {
        "blur_soft_max": _round_up(1.6 * blur_min, 5.0),
        "ink_contrast_soft_min": _round_up(1.35 * ink_contrast_min, 5.0),
        "glare_max": 0.05,
    }
    return {"blocking": blocking, "advisory": advisory}, evidence


def gate_old(row: dict) -> list[str]:
    reasons = []
    if row["blur_variance"] < OLD["blur_min"]:
        reasons.append("blurry")
    if row["brightness"] < OLD["brightness_min"]:
        reasons.append("too_dark")
    elif row["brightness"] > OLD["brightness_max"]:
        reasons.append("too_bright")
    if row["glare_ratio"] > OLD["glare_max"]:
        reasons.append("glare")
    if row["contrast"] < OLD["contrast_min"]:
        reasons.append("low_contrast")
    return reasons


def gate_new(row: dict, thresholds: dict) -> list[str]:
    report = quality_gate.evaluate(row, thresholds)
    return report.blocking


def summarise(rows: list[dict], thresholds: dict) -> dict:
    groups = ["synthetic", "real", "blur1.5", "blur2.5", "blur4.0", "dark", "glare",
              "far", "low_contrast", "overexposed", "blank"]
    summary: dict[str, dict] = {}
    for group in groups:
        subset = [row for row in rows if row["group"] == group]
        if not subset:
            continue
        new_rejected = [gate_new(row, thresholds) for row in subset]
        old_rejected = [gate_old(row) for row in subset]
        summary[group] = {
            "n": len(subset),
            "old_rejected": sum(1 for reasons in old_rejected if reasons),
            "new_rejected": sum(1 for reasons in new_rejected if reasons),
            "reasons": sorted({code for reasons in new_rejected for code in reasons}),
            "rate": sum(1 for reasons in new_rejected if reasons) / len(subset),
        }
    return summary


def _rng(values: list[float]) -> str:
    if not values:
        return "—"
    ordered = sorted(values)
    return f"{ordered[0]:.3g} / {statistics.median(ordered):.3g} / {ordered[-1]:.3g}"


def render_report(rows: list[dict], thresholds: dict, evidence: dict, summary: dict) -> str:
    positives = [row for row in rows if row["group"] in ("synthetic", "real")]
    real_count = sum(1 for row in rows if row["group"] == "real")
    negative_count = sum(summary[group]["n"] for group in summary if group not in ("synthetic", "real"))
    frr = summary["synthetic"]["rate"] if "synthetic" in summary else 0.0
    real_frr = summary["real"]["rate"] if "real" in summary else 0.0

    lines = [
        "# معايرة بوابة الوضوء",
        "",
        "> الملف ده بيتولد من `python eval/quality/calibrate.py`. متعدّلوش بإيد.",
        "",
        "## ليه البوابة اتغيرت",
        "",
        "الحد القديم للتباين كان `p95 − p05`، والرقم ده بيقيس الورق مش الحبر:",
        "الحبر في صفحة مكتوبة أقل من ٢٪ من البكسلات، فـ`p05` بيفضل على الورق.",
        "النتيجة إن كل صورة سليمة كانت بتترفض: ١٠٠ من ١٠٠ اصطناعية، و"
        f"{summary.get('real', {}).get('old_rejected', 0)} من {real_count} حقيقية "
        "بالحدود القديمة (قبل المعايرة).",
        "",
        "البوابة الجديدة بتقيس تباين الحبر/الورق (وسيط الورق − p1) ونسبة بكسلات",
        "الحبر، وبتفصل «رفض» عن «تحذير»: الانعكاس مثلًا بقى تحذير مش رفض لأن فيه",
        "صور حقيقية سليمة فيها انعكاس.",
        "",
        "## المجموعة",
        "",
        f"- صور سليمة اصطناعية: {summary.get('synthetic', {}).get('n', 0)} (من `eval/images`)",
        f"- صور سليمة حقيقية مفتوحة الترخيص: {real_count} (من `eval/quality/sources.json`، "
        "بتنزّل بـ`fetch_real.py`)",
        f"- صور سيئة مشتقة: {negative_count} (تشويهات ثابتة من `degrade.py`)",
        f"- إجمالي الصور السليمة: {len(positives)}",
        "",
        "## الحدود المعايَرة",
        "",
        "| المقياس | الحد | السبب |",
        "| --- | --- | --- |",
    ]
    for key, value in thresholds["blocking"].items():
        lines.append(f"| {key} | {value} | {evidence.get(key, '')} |")
    for key, value in thresholds["advisory"].items():
        lines.append(f"| {key} (تحذير) | {value} | مش مانع |")
    lines += [
        "",
        "## الفصل بين السليم والسيئ",
        "",
        "| المجموعة | n | ink_contrast (أقل/وسيط/أكبر) | paper_luma | blur_variance | clipped |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for group in ["synthetic", "real", "blur1.5", "blur2.5", "blur4.0", "dark", "glare",
                  "far", "low_contrast", "overexposed", "blank"]:
        subset = [row for row in rows if row["group"] == group]
        if not subset:
            continue
        lines.append(
            f"| {group} | {len(subset)} | {_rng([r['ink_contrast'] for r in subset])} | "
            f"{_rng([r['paper_luma'] for r in subset])} | "
            f"{_rng([r['blur_variance'] for r in subset])} | "
            f"{_rng([r['clipped_bright_ratio'] for r in subset])} |"
        )
    lines += [
        "",
        "## نتيجة البوابة",
        "",
        "| المجموعة | n | رفض بالحدود القديمة | رفض بالحدود الجديدة | الأسباب |",
        "| --- | --- | --- | --- | --- |",
    ]
    for group, item in summary.items():
        reasons = "، ".join(item["reasons"]) or "—"
        lines.append(
            f"| {group} | {item['n']} | {item['old_rejected']} | {item['new_rejected']} | {reasons} |"
        )
    lines += [
        "",
        "## الأرقام",
        "",
        f"- الرفض الكاذب على الاصطناعية: {100 * frr:.1f}% (الهدف ≤ {100 * TARGETS['false_reject_max']:.0f}%)",
        f"- الرفض الكاذب على الحقيقية: {100 * real_frr:.1f}%",
        "- نسبة التقاط الصور السيئة: "
        + "، ".join(
            f"{group} {100 * summary[group]['rate']:.0f}%"
            for group in ("blur2.5", "blur4.0", "dark", "low_contrast", "overexposed", "blank", "far")
            if group in summary
        ),
        "",
        "## حدود المعايرة (اقراها قبل أي رقم)",
        "",
        f"- الطبقة الحقيقية {real_count} صور بس، ومصدرها Wikimedia Commons: فيها روشتة",
        "  حقيقية مصوّرة بالموبايل، وصفحات مخطوطات ووثائق طبية، وفورم مطبوع فيه",
        "  انعكاس وميل. مفيش صور روشتات مصرية حديثة بترخيص مفتوح، فالمجموعة دي",
        "  مش بديل عن ٢٠–٣٠ صورة روشتة مصرية بموافقة أصحابها.",
        "- الطبقة السيئة مشتقة (تشويه محسوب)، مش صور سيئة حقيقية. الفصل كبير",
        "  (شوف الجدول)، بس الصور السيئة الحقيقية فيها أشكال مش موجودة هنا زي",
        "  تصوير تحت إضاءة صفراء أو ورق مجعّد.",
        "- الانعكاس مش مانع: البوابة بتنبه بس، لأن صورة حقيقية قابلة للقراءة فيها",
        "  ٠٫١٠٨ من البكسلات محروقة. لو الانعكاس غطّى الكتابة، الـprovider بيرجع",
        "  السطر في `unclear`.",
        "- «صوّر من بعيد» بيتلقط جزئيًا بس (الحروف الصغيرة مش دائمًا blur).",
        "  الفحص الكامل محتاج قياس حجم الحرف، وده مش في النطاق الحالي.",
        "- الصور الحقيقية مش في الريبو: `eval/quality/images/` ممنوع في .gitignore،",
        "  والسكربت بينزّلها من مصدرها المرخّص.",
        "",
    ]
    return "\n".join(lines)


def _check_targets(summary: dict) -> list[str]:
    failures = []
    positives_rate = summary.get("synthetic", {}).get("rate", 0.0)
    real_rate = summary.get("real", {}).get("rate", 0.0)
    if positives_rate > TARGETS["false_reject_max"]:
        failures.append(
            f"الرفض الكاذب على الاصطناعية {100 * positives_rate:.1f}% > {100 * TARGETS['false_reject_max']:.0f}%"
        )
    if real_rate > TARGETS["false_reject_max"]:
        failures.append(f"الرفض الكاذب على الحقيقية {100 * real_rate:.1f}%")
    for group, target in TARGETS.items():
        if group in ("false_reject_max",):
            continue
        if group not in summary:
            continue
        if summary[group]["rate"] < target:
            failures.append(
                f"{group}: التقاط {100 * summary[group]['rate']:.0f}% < {100 * target:.0f}%"
            )
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="تحقق من الأرقام بس، من غير كتابة")
    parser.add_argument("--no-real", action="store_true", help="من غير الصور الحقيقية (بدون شبكة)")
    args = parser.parse_args()

    include_real = not args.no_real
    positives = load_positives(include_real)
    real_found = sum(1 for group, _name, _data in positives if group == "real")
    if include_real and real_found == 0:
        print(
            "! مفيش صور حقيقية في eval/quality/images — الطبقة الحقيقية مش داخلة القياس.\n"
            "  شغّل `python eval/quality/fetch_real.py` الأول. الأرقام اللي هتطلع هنا\n"
            "  بتقيس الاصطناعي والتشويهات بس، ومش بديل عن المعايرة الكاملة.",
            file=sys.stderr,
        )
    if not positives:
        print("مفيش صور — شغّل من جذر المشروع", file=sys.stderr)
        return 2

    rows = build_rows(positives)
    if args.check:
        thresholds = quality_gate.load_thresholds()
    else:
        thresholds, evidence = _choose_thresholds(rows)

    summary = summarise(rows, thresholds)
    failures = _check_targets(summary)

    if not args.check:
        payload = {
            "version": "v2",
            "notes": (
                "المصدر الوحيد لحدود فحص وضوء الصورة. الباك اند بيقراه، والواجهة "
                "بتاخده منه عبر /api/v1/health. بيتولد من eval/quality/calibrate.py."
            ),
            "calibrated_at": _today(),
            "generator": "eval/quality/calibrate.py",
            "dataset": {
                "synthetic": summary.get("synthetic", {}).get("n", 0),
                "real": summary.get("real", {}).get("n", 0),
                "degraded": sum(
                    summary[group]["n"] for group in summary if group not in ("synthetic", "real")
                ),
                "real_sources": "eval/quality/sources.json",
            },
            "blocking": thresholds["blocking"],
            "advisory": thresholds["advisory"],
            "evidence": evidence,
            "results": {
                group: {"n": item["n"], "rejected": item["new_rejected"], "rate": round(item["rate"], 4)}
                for group, item in summary.items()
            },
            "targets": TARGETS,
        }
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        existing = {}
        if CONFIG_PATH.exists():
            try:
                existing = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except ValueError:
                existing = {}
        existing.update(payload)
        CONFIG_PATH.write_text(
            json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        REPORT_PATH.write_text(render_report(rows, thresholds, evidence, summary), encoding="utf-8")
        print(f"wrote {CONFIG_PATH.relative_to(BASE_DIR)} and {REPORT_PATH.relative_to(BASE_DIR)}")

    print(f"طبقات: اصطناعية {summary.get('synthetic', {}).get('n', 0)} · حقيقية {real_found} · "
          f"سيئة {sum(item['n'] for group, item in summary.items() if group not in ('synthetic', 'real'))}")
    print(f"{'group':14s} {'n':>4s} {'old_rej':>8s} {'new_rej':>8s}  reasons")
    for group, item in summary.items():
        print(
            f"{group:14s} {item['n']:4d} {item['old_rejected']:8d} {item['new_rejected']:8d}  "
            f"{', '.join(item['reasons']) or '—'}"
        )
    if failures:
        print("\nFAILED targets:")
        for failure in failures:
            print(f" - {failure}")
        return 1
    print("\nكل الأهداف اتحققت")
    return 0


def _today() -> str:
    import datetime

    return datetime.date.today().isoformat()


if __name__ == "__main__":
    raise SystemExit(main())
