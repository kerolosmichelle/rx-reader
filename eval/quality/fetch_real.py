"""تنزيل صور المعايرة الحقيقية من Wikimedia Commons.

الصور الحقيقية مش في الريبو: ده بيفضل صريح ومتكرر، والصور بتيجي من مصدر
مرخّص. السكربت بيقرا `eval/quality/sources.json`، بيتأكد إن الترخيص اللي
رجّعه API هو نفسه اللي في الملف، بينزّل نسخة بعرض ١٦٠٠، وبيحفظ sha256 في
`eval/quality/images/manifest.lock.json` عشان المعايرة تبقى على نفس البكسلات.

    python eval/quality/fetch_real.py            # ينزّل الناقص
    python eval/quality/fetch_real.py --check    # يتأكد إن الموجود مطابق
    python eval/quality/fetch_real.py --force    # ينزّل تاني من الأول

مفيش أي رفع: السكربت بينزّل بس، ومش بيبعت أي صورة لأي خدمة.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
SOURCES = Path(__file__).resolve().parent / "sources.json"
IMAGES_DIR = Path(__file__).resolve().parent / "images"
LOCK = IMAGES_DIR / "manifest.lock.json"
API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "rx-reader-eval/1.0 (quality-gate calibration; local script)"


# Wikimedia بترفض الطلبات الكتير بـ429. الباك أوف ده جزء من الاستخدام المحترم.
_BACKOFF_SECONDS = (5, 15, 30, 60)


def _open_with_retry(url: str, timeout: int):
    """طلب واحد مع إعادة محاولة على 429 و5xx، والـUA فيه اسم السكربت."""
    last: Exception | None = None
    for attempt, wait in enumerate((0,) + _BACKOFF_SECONDS):
        if wait:
            print(f"  ... انتظار {wait}ث بعد رفض مؤقت", file=sys.stderr)
            time.sleep(wait)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            return urllib.request.urlopen(request, timeout=timeout)  # noqa: S310 - ثابت
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code not in (429, 500, 502, 503, 504):
                raise
        except urllib.error.URLError as exc:
            last = exc
    raise RuntimeError(f"تعذّر التنزيل بعد {len(_BACKOFF_SECONDS) + 1} محاولات: {last}")


def _get_json(params: dict) -> dict:
    url = API + "?" + urllib.parse.urlencode(params)
    with _open_with_retry(url, 60) as response:
        return json.loads(response.read().decode("utf-8"))


def _download(url: str, target: Path) -> bytes:
    with _open_with_retry(url, 120) as response:
        data = response.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return data


def fetch(sources: dict, force: bool = False) -> list[str]:
    allowed = set(sources["policy"]["allowed_licenses"])
    width = int(sources["policy"]["max_width"])
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    lock = json.loads(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else {}
    problems: list[str] = []

    for entry in sources["images"]:
        slug = entry["slug"]
        target = IMAGES_DIR / f"{slug}.jpg"
        if target.exists() and not force and slug in lock:
            continue
        info = _get_json(
            {
                "action": "query",
                "format": "json",
                "titles": entry["title"],
                "prop": "imageinfo",
                "iiprop": "url|size|extmetadata",
                "iiurlwidth": width,
            }
        )
        pages = (info.get("query") or {}).get("pages") or {}
        page = next(iter(pages.values()), {})
        imageinfo = (page.get("imageinfo") or [{}])[0]
        metadata = imageinfo.get("extmetadata") or {}
        license_name = (metadata.get("LicenseShortName") or {}).get("value", "")
        if license_name not in allowed or license_name != entry["license"]:
            problems.append(
                f"{slug}: الترخيص على Commons هو «{license_name}» مش «{entry['license']}» — مش هينزل"
            )
            continue
        url = imageinfo.get("thumburl") or imageinfo.get("url")
        if not url:
            problems.append(f"{slug}: مفيش رابط صورة")
            continue
        data = _download(url, target)
        lock[slug] = {
            "title": entry["title"],
            "license": license_name,
            "creator": entry.get("creator", ""),
            "page": entry["page"],
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        LOCK.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"ok {slug}: {len(data)} bytes, {license_name}")
        time.sleep(2.0)  # احترام حدود Commons API

    return problems


def check(sources: dict) -> list[str]:
    if not LOCK.exists():
        return ["مفيش manifest.lock.json — شغّل السكربت من غير --check الأول"]
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    problems = []
    for entry in sources["images"]:
        slug = entry["slug"]
        target = IMAGES_DIR / f"{slug}.jpg"
        if not target.exists():
            problems.append(f"{slug}: الصورة مش موجودة")
            continue
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if lock.get(slug, {}).get("sha256") not in (None, digest):
            problems.append(f"{slug}: البايتات اتغيرت عن اللي في manifest.lock.json")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="تحقق من الموجود بس، من غير تنزيل")
    parser.add_argument("--force", action="store_true", help="نزّل كل حاجة من جديد")
    args = parser.parse_args()

    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    problems = check(sources) if args.check else fetch(sources, force=args.force)
    for problem in problems:
        print(f"! {problem}", file=sys.stderr)
    print(f"{len(sources['images'])} صور في المانيفست · مشاكل: {len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
