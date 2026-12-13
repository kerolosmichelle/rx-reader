"""Google Gemini API: صورة inline كـ base64 ونفس الـ prompt (القسم 4).

ثلاث حاجات في المسار ده اتظبطت بعد ما Gemini بقى بيرجّع 200 من غير JSON صالح
على كل صورة تقريبًا:

1. **أجزاء التفكير**: الموديل بيرجّع أجزاء `thought: true` قبل الجواب. الكود
   القديم كان بيلزق كل الأجزاء في نص واحد، فالنص بيبقى «تفكير + JSON» ومفيش
   JSON صالح في أوله. دلوقتي أجزاء التفكير بتتشال.
2. **سقف التوكينات**: ١٥٠٠ كان قليل مع التفكير، فالرد بيتقطع في النص
   (`finishReason: MAX_TOKENS`) — وده اللي بيطلع «RX_END مش موجود». السقف بقى
   ٤٠٩٦، والقطع بقى بيتقال صريح في الخطأ بدل ما يتلبس على البارس.
3. **شكل الإخراج**: بنطلب JSON mode (`responseMimeType: application/json`) مع
   `thinkingBudget: 0`، ولو نسخة الـ API رفضت أي إعداد منهم بندخل في إعداد
   أبسط بدل ما الـ provider يقع. ولو الرد طلع من غير JSON خالص، بنسأل مرة
   تانية بصيغة أضيق.

مفيش `responseSchema`: شكل الـ schema في الـ API اتغير (responseSchema بالـ
OpenAPI مقابل responseJsonSchema بالـ JSON Schema) ومفيش مفتاح حقيقي هنا
نتأكد بيه.
"""

from __future__ import annotations

import base64
from typing import Any

from app.contract import _json_objects
from app.providers.base import ErrorKind, Provider, ProviderResult

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

# ١٥٠٠ كان بيقطع الرد مع التفكير. ٤٠٩٦ بياخد صفحة بخمس أدوية وملاحظاتها براحة.
MAX_OUTPUT_TOKENS = 4096

# الـ prompt المشترك بيطلب بلوك RX_BEGIN/RX_END. في JSON mode الرد لازم يبقى
# JSON صريح، فبنقول للموديل ده في آخر الـ prompt بدل ما نغيّر الملف المشترك.
JSON_ONLY_SUFFIX = (
    "\n\nReturn only one complete JSON object with the keys medicines, unclear and notes. "
    "No RX_BEGIN, no RX_END, no markdown, no commentary before or after it."
)

# لما الرد يطلع من غير JSON خالص: محاولة تانية بصيغة أضيق، مرة واحدة بس.
STRICT_RETRY_SUFFIX = (
    "\n\nYour previous answer was not usable JSON. Answer again with only this object: "
    '{"medicines":[{"name":"","strength":"","form":"","dose":"","frequency":"","duration":""}],'
    '"unclear":[],"notes":""} — nothing else, and close every brace.'
)

# إعدادات بتتجرب بالترتيب: الأفضل الأول، وأبسط واحد في الآخر
_CONFIG_FIELDS = ("responseMimeType", "thinkingConfig", "generationConfig")


def _generation_configs() -> list[dict[str, Any]]:
    base = {"temperature": 0, "maxOutputTokens": MAX_OUTPUT_TOKENS}
    return [
        {**base, "responseMimeType": "application/json", "thinkingConfig": {"thinkingBudget": 0}},
        {**base, "responseMimeType": "application/json"},
        dict(base),
    ]


def extract_text(payload: Any) -> tuple[str, str | None]:
    """نص الجواب من غير أجزاء التفكير، ومعاه سبب إنهاء الموديل."""
    if not isinstance(payload, dict):
        return "", None
    candidates = payload.get("candidates") or []
    if not candidates:
        return "", None
    candidate = candidates[0] if isinstance(candidates[0], dict) else {}
    finish = candidate.get("finishReason")
    parts = ((candidate.get("content") or {}).get("parts")) or []
    text = "".join(
        part.get("text", "")
        for part in parts
        if isinstance(part, dict) and not part.get("thought")
    )
    return text, finish


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout_s: int = 60):
        super().__init__(timeout_s=timeout_s)
        self.api_key = api_key.strip()
        self.model = model
        self.quota_hits = 0
        # بيتسجّل لو الـ API رفض JSON mode أو إعداد التفكير، عشان يبان في التشخيص
        self.json_mode_rejected = False
        self.thinking_disabled = True

    def configured(self) -> bool:
        return bool(self.api_key)

    def _parts(self, prompt: str, example_images: list[bytes], image_bytes: bytes) -> list[dict]:
        parts: list[dict[str, Any]] = [{"text": prompt}]
        for example in example_images:
            parts.append(
                {
                    "inline_data": {
                        "mime_type": "image/jpeg",
                        "data": base64.b64encode(example).decode("ascii"),
                    }
                }
            )
        if image_bytes:
            parts.append(
                {
                    "inline_data": {
                        "mime_type": "image/jpeg",
                        "data": base64.b64encode(image_bytes).decode("ascii"),
                    }
                }
            )
        return parts

    async def _ask(
        self, url: str, headers: dict[str, str], parts: list[dict]
    ) -> tuple[int | None, Any, str | None, str | None, dict]:
        """بيرسل بأفضل إعداد ممكن، وبيتبسط لو الـ API رفض الإعداد نفسه."""
        last: tuple[int | None, Any, str | None, str | None] = (None, None, "no attempt", None)
        used: dict = {}
        for config in _generation_configs():
            body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": config}
            status, payload, error, kind = await self._post(url, body, headers)
            last = (status, payload, error, kind)
            used = config
            if not error:
                return status, payload, error, kind, used
            rejected_config = status == 400 and any(
                name in (error or "") for name in _CONFIG_FIELDS
            )
            if not rejected_config:
                return status, payload, error, kind, used
            self.json_mode_rejected = True
            self.thinking_disabled = False
        return (*last, used)

    async def _call(
        self, image_bytes: bytes, prompt: str, example_images: list[bytes]
    ) -> ProviderResult:
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        url = ENDPOINT.format(model=self.model)

        status, payload, error, kind, used = await self._ask(
            url, headers, self._parts(prompt + JSON_ONLY_SUFFIX, example_images, image_bytes)
        )
        if error:
            if kind == ErrorKind.QUOTA:
                self.quota_hits += 1
            return ProviderResult(
                self.name, self.model, error=error, error_kind=kind, http_status=status
            )

        text, finish = extract_text(payload)
        if finish == "MAX_TOKENS":
            return ProviderResult(
                self.name,
                self.model,
                error=(
                    "Gemini reply was cut off at maxOutputTokens "
                    f"({MAX_OUTPUT_TOKENS} tokens, finishReason MAX_TOKENS)"
                ),
                error_kind=ErrorKind.SERVICE,
                http_status=status,
            )

        if not _json_objects(text):
            # مفيش JSON خالص: محاولة تانية أضيق، مرة واحدة
            status2, payload2, error2, kind2, _used = await self._ask(
                url,
                headers,
                self._parts(prompt + STRICT_RETRY_SUFFIX, example_images, image_bytes),
            )
            if error2:
                return ProviderResult(
                    self.name,
                    self.model,
                    error=error2,
                    error_kind=kind2,
                    http_status=status2,
                )
            text2, finish2 = extract_text(payload2)
            if finish2 == "MAX_TOKENS":
                return ProviderResult(
                    self.name,
                    self.model,
                    error=(
                        "Gemini reply was cut off at maxOutputTokens "
                        f"({MAX_OUTPUT_TOKENS} tokens, finishReason MAX_TOKENS)"
                    ),
                    error_kind=ErrorKind.SERVICE,
                    http_status=status2,
                )
            if _json_objects(text2):
                return ProviderResult(
                    self.name, self.model, raw_text=text2, http_status=status2
                )
            return ProviderResult(
                self.name,
                self.model,
                error=(
                    "Gemini answered twice with no JSON object "
                    f"(finishReason={finish2 or 'none'}, {len(text2)} chars)"
                ),
                error_kind=ErrorKind.PARSE,
                http_status=status2,
            )

        if not text.strip():
            return ProviderResult(
                self.name,
                self.model,
                error="empty text from Gemini",
                error_kind=ErrorKind.SERVICE,
                http_status=status,
            )
        return ProviderResult(self.name, self.model, raw_text=text, http_status=status)
