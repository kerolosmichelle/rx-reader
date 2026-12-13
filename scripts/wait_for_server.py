"""يستنى لحد ما السيرفر يرد، عشان سكربتات التشغيل تفتح المتصفح في الوقت الصح.

    python scripts/wait_for_server.py http://127.0.0.1:8000 --timeout 60

بيجرّب /api/v1/health كل نص ثانية. خروج بكود 0 لو رد، وكود 1 لو الوقت خلص.
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request


def wait_for_server(base_url: str, timeout: float, path: str = "/api/v1/health") -> bool:
    url = base_url.rstrip("/") + path
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, OSError, ValueError):
            pass
        time.sleep(0.5)
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="انتظر لحد ما روشتي يرد على /api/v1/health")
    parser.add_argument("url", help="عنوان السيرفر، مثال http://127.0.0.1:8000")
    parser.add_argument("--timeout", type=float, default=45.0, help="أقصى وقت بالثواني (افتراضي 45)")
    parser.add_argument("--path", default="/api/v1/health", help="المسار اللي بيتفحص")
    args = parser.parse_args(argv)

    if wait_for_server(args.url, args.timeout, args.path):
        print(f"السيرفر جاهز: {args.url}")
        return 0

    print(f"السيرفر مش بيرد على {args.url}{args.path} بعد {args.timeout:g} ثانية", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
