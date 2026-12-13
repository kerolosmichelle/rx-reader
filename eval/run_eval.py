"""تشغيل مجموعة التقييم على الـ pipeline نفسه.

بياخد كل صورة في `eval/images/`، بيبعتها على `POST /api/v1/read` (نفس المسار
اللي التطبيق بيستخدمه، مش دالة داخلية)، وبيحفظ الرد زي ما هو في
`eval/results/<name>.json`. بعد كده `eval/score.py` بيحسب.

    # mock: من غير مفتاح ومن غير شبكة — بيتأكد إن المسار كله شغال
    python eval/run_eval.py --mode mock

    # live: بمفاتيح الـ providers اللي في .env
    python eval/run_eval.py --mode live

بـ `--mode mock` الأرقام اللي بتطلع بتقيس التوصيلات (تحويل الصورة، البارس،
الاتفاق، التحقق من القاعدة، الحساب) مش جودة القراءة، لأن الـ mock بيرجع نفس
القراءة الثابتة لكل صورة.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))


def run(client, images: list[Path], out_dir: Path, strict_quality: bool) -> int:
    settings = getattr(client.app.state, "settings", None)
    rerank_totals = {"asked": 0, "accepted": 0, "rejected": 0}
    done = 0
    failed = 0
    rejected = 0
    quality_failed = 0
    latencies: list[int] = []

    for path in images:
        started = time.monotonic()
        response = client.post(
            "/api/v1/read",
            files={"image": (path.name, path.read_bytes(), "image/jpeg")},
            data={"allow_low_quality": "false" if strict_quality else "true"},
        )
        elapsed_ms = int((time.monotonic() - started) * 1000)
        latencies.append(elapsed_ms)

        try:
            body = response.json()
        except ValueError:
            body = {"error": response.text[:500]}

        if response.status_code == 422:
            rejected += 1
        elif response.status_code != 200:
            failed += 1
        else:
            done += 1
            if not (body.get("quality") or {}).get("passed", True):
                quality_failed += 1
            counters = ((body.get("stats") or {}).get("rerank") or {})
            for key in rerank_totals:
                rerank_totals[key] += int(counters.get(key) or 0)

        (out_dir / f"{path.stem}.json").write_text(
            json.dumps(
                {
                    "image": path.name,
                    "http_status": response.status_code,
                    "elapsed_ms": elapsed_ms,
                    "result": body,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    mean_ms = int(sum(latencies) / len(latencies)) if latencies else 0
    print(
        f"{len(images)} صور · 200: {done} · 422 (مرفوضة من فحص الوضوء): {rejected} · "
        f"أخطاء: {failed} · متوسط الزمن: {mean_ms} ms"
    )
    if done:
        print(f"عدّت المسار وفيها تحذير وضوء: {quality_failed} من {done}")
    # بيانات التشغيل: عشان التقرير يقول الأرقام دي طلعت من إيه
    meta = {
        "mode": os.environ.get("MOCK_MODE"),
        "mock_variant": os.environ.get("MOCK_VARIANT"),
        "db_rerank": getattr(settings, "db_rerank", None),
        "providers": [provider.name for provider in getattr(client.app.state, "providers", [])],
        "images": len(images),
        "http_200": done,
        "rejected_422": rejected,
        "errors": failed,
        "mean_ms": mean_ms,
        "rerank": rerank_totals,
    }
    (out_dir / "_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"النتايج في {out_dir}")
    return 0


def main() -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", default=str(BASE_DIR / "eval" / "images"))
    parser.add_argument("--out", default=str(BASE_DIR / "eval" / "results"))
    parser.add_argument("--mode", choices=("mock", "live"), default="mock")
    parser.add_argument(
        "--strict-quality",
        action="store_true",
        help="اقفل بوابة الوضوء: الصور اللي مش بتعدي الفحص تترفض بـ 422 زي التطبيق",
    )
    args = parser.parse_args()

    images_dir = Path(args.images)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    images = sorted(images_dir.glob("*.jpg"))
    if not images:
        raise SystemExit(f"no images under {images_dir}")

    # الإعدادات بتتقري وقت الاستيراد، فالمتغيرات لازم تتظبط قبله
    workdir = Path(tempfile.mkdtemp(prefix="rx-eval-"))
    os.environ["MOCK_MODE"] = "on" if args.mode == "mock" else "off"
    os.environ["CACHE_DIR"] = str(workdir / "cache")
    os.environ["SESSIONS_DIR"] = str(workdir / "sessions")
    os.environ["EXAMPLES_DIR"] = str(workdir / "examples")

    from fastapi.testclient import TestClient  # noqa: PLC0415

    from app.main import app  # noqa: PLC0415

    # TestClient كـ context manager: بيشغّل lifespan اللي بيبني الإعدادات والـ providers والقاعدة
    with TestClient(app) as client:
        return run(client, images, out_dir, args.strict_quality)


def _configure_stdio() -> None:
    """Force UTF-8 so Arabic CLI help and summaries work in Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    raise SystemExit(main())
