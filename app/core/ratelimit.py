"""حد المعدل في العملية نفسها: دلو توكينات لكل عميل.

الهدف مش حماية مثالية (العملية الواحدة مش موزّعة)، الهدف إن رفع صور ورا
بعضه من نفس الجهاز ما يستهلكش حصة الـ providers كلها، وإن أي محاولة كتابة
متكررة تتقفل. الرد 429 بيقول للمستخدم يستنى قد إيه في `Retry-After`.
"""

from __future__ import annotations

import threading
import time


class RateLimiter:
    """دلو توكينات: `burst` طلب مرة واحدة، وبعدها `per_minute` طلب في الدقيقة."""

    def __init__(self, per_minute: int = 30, burst: int = 10, enabled: bool = True):
        self.per_minute = max(1, int(per_minute))
        self.burst = max(1, int(burst))
        self.enabled = bool(enabled)
        self._buckets: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def _refill(self, tokens: float, last: float, now: float) -> float:
        return min(self.burst, tokens + (now - last) * (self.per_minute / 60.0))

    def check(self, key: str, now: float | None = None) -> tuple[bool, float, int]:
        """بيرجّع (مسموح؟، ثواني الانتظار، التوكينات الفاضلة)."""
        if not self.enabled:
            return True, 0.0, self.burst
        moment = time.monotonic() if now is None else float(now)
        with self._lock:
            bucket = self._buckets.get(key)
            tokens = self.burst if bucket is None else self._refill(bucket[0], bucket[1], moment)
            if tokens >= 1.0:
                self._buckets[key] = (tokens - 1.0, moment)
                self._prune(moment)
                return True, 0.0, int(tokens - 1)
            self._buckets[key] = (tokens, moment)
            wait = (1.0 - tokens) / (self.per_minute / 60.0)
            return False, round(wait, 2), 0

    def _prune(self, now: float) -> None:
        """بيمنع الدلاء إنها تتراكم: اللي ساكت ١٠ دقايق بيتشال."""
        if len(self._buckets) <= 1024:
            return
        for key, (_tokens, last) in list(self._buckets.items()):
            if now - last > 600:
                self._buckets.pop(key, None)

    def status(self) -> dict:
        return {
            "enabled": self.enabled,
            "per_minute": self.per_minute,
            "burst": self.burst,
        }
