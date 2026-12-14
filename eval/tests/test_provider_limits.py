"""قطع الرد عند سقف التوكنات: لازم يتقال صريح مش يتلبس على البارس.

الفرق بين مزود بيقطع الرد ومزود بيرجع JSON وحش: الأول سببه معروف (سقف
التوكنات) والتاني مش معروف. لو الاتنين طلعوا «JSON مش مفهوم» المستخدم
واللوجالات ما بيعرفوش إن الحل سقف أعلى.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from app.providers.groq import MAX_OUTPUT_TOKENS as GROQ_MAX, GroqProvider  # noqa: E402
from app.providers.openrouter import (  # noqa: E402
    MAX_OUTPUT_TOKENS as OPENROUTER_MAX,
    OpenRouterProvider,
)


def _chat_payload(text: str, finish: str | None) -> dict:
    message: dict = {"content": text}
    choice: dict = {"message": message}
    if finish is not None:
        choice["finish_reason"] = finish
    return {"choices": [choice]}


def test_groq_says_the_reply_was_cut_off():
    provider = GroqProvider("key", "qwen/qwen3.8-27b", timeout_s=5)
    payload = _chat_payload('{"medicines":[{"name":"Pan', finish="length")

    async def fake_post(url, json_body, headers):
        return 200, payload, None, None

    provider._post = fake_post  # type: ignore[method-assign]
    result = asyncio.run(provider.read(b"img", "prompt", []))
    assert not result.ok
    assert result.error_kind == "service"
    assert "cut off" in (result.error or "")
    assert "length" in (result.error or "")
    assert str(GROQ_MAX) in (result.error or "")


def test_openrouter_says_the_reply_was_cut_off():
    provider = OpenRouterProvider("key", "nvidia/nemotron-3.5-super-vl:free", timeout_s=5)
    payload = _chat_payload('{"medicines":[{"name":"Pan', finish="length")

    async def fake_post(url, json_body, headers):
        return 200, payload, None, None

    provider._post = fake_post  # type: ignore[method-assign]
    result = asyncio.run(provider.read(b"img", "prompt", []))
    assert not result.ok
    assert result.error_kind == "service"
    assert "cut off" in (result.error or "")
    assert str(OPENROUTER_MAX) in (result.error or "")


def test_a_complete_reply_still_parses():
    provider = GroqProvider("key", "qwen/qwen3.8-27b", timeout_s=5)
    body = json.dumps({"medicines": [], "unclear": [], "notes": ""})
    payload = _chat_payload("RX_BEGIN\n" + body + "\nRX_END", finish="stop")

    async def fake_post(url, json_body, headers):
        return 200, payload, None, None

    provider._post = fake_post  # type: ignore[method-assign]
    result = asyncio.run(provider.read(b"img", "prompt", []))
    assert result.ok
    assert "RX_BEGIN" in (result.raw_text or "")


def test_the_token_ceiling_is_the_same_as_gemini():
    """السقف المنخفض (١٥٠٠) هو اللي كان بيقطع الرد. لازم يبقى ٤٠٩٦."""
    assert GROQ_MAX == 4096
    assert OPENROUTER_MAX == 4096
