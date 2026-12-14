"""Groq: موديل بياخد صور، متوافق مع OpenAI في شكل الطلب (القسم 4).

المواصفات الأصلية استبعدت Groq على أساس إن مفيهاش موديل بياخد صور. ده كان
صحيح وقت كتابة المواصفات، وبقى غلط: Groq عندها `qwen/qwen3.8-27b` في الطبقة
المجانية.

المصادر (اتقروا 2026-12-13):
- الشكل والصور: https://console.groq.com/docs/vision — الموديل بياخد لحد ٣
  صور في الطلب، وكل صورة بتتحسب ٢٠٤٨ توكن.
- الحدود: https://console.groq.com/docs/rate-limits — `qwen/qwen3.8-27b`
  عنده ٣٠ طلب في الدقيقة، ١٠٠٠ في اليوم، ٨ آلاف توكن في الدقيقة، و٢٠٠ ألف في
  اليوم. التوكينات هي الحد الحقيقي هنا: صفحة واحدة = صورة ٢٠٤٨ توكن + الـ
  prompt، يعني ٣-٤ صور في الدقيقة قبل ما الـ TPM يقفل، مش ٣٠. الحدود دي
  بتتغير، والرقم المضبوط لحسابك في صفحة limits في إعدادات الحساب، والـ headers
  في كل رد (`x-ratelimit-remaining-tokens` وغيرها) هي المرجع أثناء التشغيل.

الـ adapter ده **متجربش على مفتاح حقيقي**: شكل الطلب والرد متطابقين مع توثيقهم
الحالي، ومفيش ولا استدعاء اتعمل بمفتاح فعلي.
"""

from __future__ import annotations

import base64
from typing import Any

from app.providers.base import ErrorKind, Provider, ProviderResult

ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"

# توثيقهم: أقصى عدد صور في الطلب الواحد ٣
MAX_IMAGES_PER_REQUEST = 3

# ١٥٠٠ كان بيقطع الرد على الصفحات الطويلة (نفس علة Gemini مع التفكير).
MAX_OUTPUT_TOKENS = 4096


class GroqProvider(Provider):
    name = "groq"

    def __init__(self, api_key: str, model: str, timeout_s: int = 60):
        super().__init__(timeout_s=timeout_s)
        self.api_key = api_key.strip()
        self.model = model
        self.quota_hits = 0

    def configured(self) -> bool:
        return bool(self.api_key)

    async def _call(
        self, image_bytes: bytes, prompt: str, example_images: list[bytes]
    ) -> ProviderResult:
        def data_url(chunk: bytes) -> str:
            return "data:image/jpeg;base64," + base64.b64encode(chunk).decode("ascii")

        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        # الأمثلة بتتبعت بعدد محدود: الصورة نفسها لازم تلاقي مكان في الـ ٣
        for example in example_images[: MAX_IMAGES_PER_REQUEST - 1]:
            content.append({"type": "image_url", "image_url": {"url": data_url(example)}})
        if image_bytes:
            content.append({"type": "image_url", "image_url": {"url": data_url(image_bytes)}})

        body: dict[str, Any] = {
            "model": self.model,
            "temperature": 0,
            # ١٥٠٠ كان بيقطع الرد لما الموديل بيفكر (نفس علة Gemini): صفحة
            # بخمس أدوية + ملاحظات محتاجة مساحة أكبر. ٤٠٩٦ بيسيب مساحة للتفكير
            # والجواب، والقطع لو حصل بيظهر كخطأ parse صريح مش كجدول ناقص.
            "max_completion_tokens": MAX_OUTPUT_TOKENS,
            "messages": [{"role": "user", "content": content}],
        }
        status, payload, error, kind = await self._post(
            ENDPOINT,
            body,
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        if error:
            if kind == ErrorKind.QUOTA:
                self.quota_hits += 1
            return ProviderResult(
                self.name, self.model, error=error, error_kind=kind, http_status=status
            )

        try:
            choice = payload["choices"][0]
            text = choice["message"]["content"]
            finish = choice.get("finish_reason")
        except (KeyError, IndexError, TypeError):
            return ProviderResult(
                self.name,
                self.model,
                error="unexpected Groq response shape",
                error_kind=ErrorKind.SERVICE,
                http_status=status,
            )
        if isinstance(text, list):
            text = "".join(part.get("text", "") for part in text if isinstance(part, dict))
        if finish == "length":
            # الرد اتقطع عند السقف: السبب معروف، فبنقوله بدل «JSON مش مفهوم»
            return ProviderResult(
                self.name,
                self.model,
                error=(
                    "Groq reply was cut off at max_completion_tokens "
                    f"({MAX_OUTPUT_TOKENS} tokens, finish_reason=length)"
                ),
                error_kind=ErrorKind.SERVICE,
                http_status=status,
            )
        if not text or not str(text).strip():
            return ProviderResult(
                self.name,
                self.model,
                error="empty text from Groq",
                error_kind=ErrorKind.SERVICE,
                http_status=status,
            )
        return ProviderResult(self.name, self.model, raw_text=str(text), http_status=status)
