"""تحقق مفتاح الـ API (اختياري، ومقفول افتراضيًا في التطوير).

القراءة من صورة مش بتعدّل حاجة، لكن `POST /api/v1/corrections` بيكتب في
مكتبة الأمثلة، والمكتبة دي بتتحقن في الـ prompt كأمثلة لكل قراءة بعدها. يعني
أي حد يقدر يكتب تصحيح يقدر يوجّه القراءة اللي بعدها. عشان كده الكتابة بتتقفل
بمفتاح لما `API_KEYS` يبقى متظبط، والقراءة بتتقفل بمفتاح بس لما
`REQUIRE_API_KEY_FOR_READ=true` (الصفحة الواحدة بترفع من غير مفتاح).

المفتاح بيتقبل في `X-API-Key` أو `Authorization: Bearer <key>`. المقارنة
بـ `hmac.compare_digest` عشان التوقيت ما يسرّبش حرف من المفتاح.
"""

from __future__ import annotations

import hmac
from typing import Iterable

from fastapi import HTTPException, Request

API_KEY_HEADER = "x-api-key"
AUTH_HEADER = "authorization"

_UNAUTHORIZED = {
    "code": "unauthorized",
    "message": "العملية دي محتاجة مفتاح. ابعت X-API-Key أو Authorization: Bearer.",
}
_FORBIDDEN = {
    "code": "invalid_api_key",
    "message": "المفتاح مش صح.",
}


class ApiKeys:
    """المفاتيح المقبولة. قايمة فاضية = مفيش تحقق (وضع تطوير محلي)."""

    def __init__(self, keys: Iterable[str] = ()):
        self._keys = tuple(key for key in keys if key)

    @property
    def required(self) -> bool:
        return bool(self._keys)

    @staticmethod
    def presented(request: Request) -> str:
        header = (request.headers.get(API_KEY_HEADER) or "").strip()
        if header:
            return header
        authorization = (request.headers.get(AUTH_HEADER) or "").strip()
        if authorization.lower().startswith("bearer "):
            return authorization[7:].strip()
        return ""

    def check(self, request: Request) -> None:
        """بيرفع 401 لو المفتاح ناقص، و403 لو غلط، ويسيب الطلب يعدي لو مفيش مفاتيح."""
        if not self._keys:
            return
        presented = self.presented(request)
        if not presented:
            raise HTTPException(
                status_code=401,
                detail=dict(_UNAUTHORIZED),
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not any(hmac.compare_digest(presented, key) for key in self._keys):
            raise HTTPException(status_code=403, detail=dict(_FORBIDDEN))

    def status(self) -> dict:
        return {"configured": len(self._keys), "required": self.required}
