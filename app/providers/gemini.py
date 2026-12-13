"""Google Gemini API: صورة inline كـ base64 ونفس الـ prompt (القسم 4).

الفرق الوحيد عن الـ prompt المشترك: بنطلب من Gemini JSON mode
(`generationConfig.responseMimeType = application/json`)، عشان الرد يبقى JSON
صح بالبناء مش بالرجاء. Gemini ساعتها بيرجّع JSON عريان من غير علامات
RX_BEGIN/RX_END، والبارس بيقبل الشكلين.

مش بنبعت responseSchema: شكل الـ schema في الـ API اتغير (responseSchema
بالـ OpenAPI dialect مقابل responseJsonSchema بالـ JSON Schema)، ومفتاح
حقيقي مش متاح هنا نجرب عليه، فبنبعت الـ mime type بس — وهو اللي بيضمن JSON
صالح. ولو نسخة الـ API ما قبلتش المفتاح ده، بنعيد المحاولة مرة واحدة من غيره
بدل ما الـ provider يقع كله.
"""

from __future__ import annotations

import base64
from typing import Any

from app.providers.base import ErrorKind, Provider, ProviderResult

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout_s: int = 60):
        super().__init__(timeout_s=timeout_s)
        self.api_key = api_key.strip()
        self.model = model
        self.quota_hits = 0
        # بيتسجل لو الـ API رفض JSON mode، عشان يبان في التشخيص
        self.json_mode_rejected = False

    def configured(self) -> bool:
        return bool(self.api_key)

    async def _call(
        self, image_bytes: bytes, prompt: str, example_images: list[bytes]
    ) -> ProviderResult:
        # نص الـ prompt أولا، بعدين صور الأمثلة (لو فيه)، بعدين الصورة نفسها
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
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        url = ENDPOINT.format(model=self.model)
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": 0,
                "maxOutputTokens": 1500,
                "responseMimeType": "application/json",
            },
        }
        status, payload, error, kind = await self._post(url, body, headers)

        # لو الـ API رفض الإعداد نفسه (مش الطلب)، نجرّب مرة واحدة من غير JSON mode
        if error and status == 400 and (
            "responseMimeType" in error or "generationConfig" in error
        ):
            self.json_mode_rejected = True
            body["generationConfig"] = {"temperature": 0, "maxOutputTokens": 1500}
            status, payload, error, kind = await self._post(url, body, headers)

        if error:
            if kind == ErrorKind.QUOTA:
                self.quota_hits += 1
            return ProviderResult(self.name, self.model, error=error, error_kind=kind, http_status=status)

        try:
            candidates = payload.get("candidates") or []
            parts = candidates[0]["content"]["parts"]
            text = "".join(part.get("text", "") for part in parts)
        except (KeyError, IndexError, TypeError, AttributeError):
            return ProviderResult(
                self.name, self.model, error="unexpected Gemini response shape",
                error_kind=ErrorKind.SERVICE, http_status=status,
            )
        if not text.strip():
            return ProviderResult(
                self.name, self.model, error="empty text from Gemini",
                error_kind=ErrorKind.SERVICE, http_status=status,
            )
        return ProviderResult(self.name, self.model, raw_text=text, http_status=status)
