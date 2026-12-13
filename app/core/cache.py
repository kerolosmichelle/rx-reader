"""الكاش عشان الصورة ما تدفعش مرتين (القسم 9).

المفتاح = SHA-256 لبايتات الصورة بعد التجهيز + PROMPT_VERSION + provider + model.
الكاش يخزن نص رد المزود الخام، لذلك يتطلب موافقة صريحة ومقفول افتراضيًا.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any

TTL_DAYS = 30


class Cache:
    def __init__(self, directory: str | Path, ttl_days: int = TTL_DAYS, enabled: bool = True):
        self.directory = Path(directory)
        self.ttl_seconds = ttl_days * 24 * 3600
        self.enabled = enabled
        if self.enabled:
            self.directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def make_key(image_sha256: str, prompt_version: str, provider: str, model: str) -> str:
        material = "|".join([image_sha256, prompt_version, provider, model])
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def _path(self, key: str) -> Path:
        return self.directory / f"{key}.json"

    @staticmethod
    def _read_payload(path: Path) -> dict[str, Any] | None:
        """Return only a well-formed cache record; discard corrupt files."""
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            stored_at = float(payload["stored_at"])
            value = payload["value"]
            if not math.isfinite(stored_at) or not isinstance(value, dict):
                raise ValueError("invalid cache record")
            return {"stored_at": stored_at, "value": value}
        except (json.JSONDecodeError, OSError, KeyError, TypeError, ValueError):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
            return None

    def get(self, key: str) -> dict[str, Any] | None:
        if not self.enabled:
            return None
        path = self._path(key)
        if not path.exists():
            return None
        payload = self._read_payload(path)
        if payload is None:
            return None
        if time.time() - payload["stored_at"] > self.ttl_seconds:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
            return None
        return payload.get("value")

    def set(self, key: str, value: dict[str, Any]) -> None:
        if not self.enabled:
            return
        payload = {"stored_at": time.time(), "value": value}
        self._path(key).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def purge_expired(self) -> int:
        if not self.enabled:
            return 0
        removed = 0
        now = time.time()
        for path in self.directory.glob("*.json"):
            payload = self._read_payload(path)
            if payload is None:
                removed += 1
                continue
            if now - payload["stored_at"] > self.ttl_seconds:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    continue
                removed += 1
        return removed
