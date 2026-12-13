"""اختيار الـ providers: القايمة الصريحة، وGroq ورا نفس الواجهة."""

from __future__ import annotations

import asyncio
import base64

from app.config import Settings
from app.providers import build_providers, family_of
from app.providers.gemini import GeminiProvider
from app.providers.groq import ENDPOINT, MAX_IMAGES_PER_REQUEST, GroqProvider
from app.providers.mock import MockProvider


def make_settings(**overrides) -> Settings:
    base = Settings(
        gemini_api_key="",
        groq_api_key="",
        openrouter_api_key="",
        openrouter_models=[],
        cloudflare_account_id="",
        cloudflare_api_token="",
        providers=[],
        mock_mode="off",
    )
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


def names(providers) -> list[str]:
    return [provider.name for provider in providers]


def test_every_key_that_exists_runs_when_providers_is_empty():
    settings = make_settings(
        gemini_api_key="g",
        groq_api_key="q",
        openrouter_api_key="o",
        openrouter_models=["model/one"],
        cloudflare_account_id="a",
        cloudflare_api_token="t",
    )
    assert names(build_providers(settings)) == ["gemini", "groq", "cloudflare", "openrouter"]


def test_providers_list_forces_a_subset():
    settings = make_settings(
        gemini_api_key="g",
        groq_api_key="q",
        openrouter_api_key="o",
        openrouter_models=["model/one"],
        providers=["groq"],
    )
    assert names(build_providers(settings)) == ["groq"]


def test_two_openrouter_models_are_two_readers_not_one():
    settings = make_settings(openrouter_api_key="o", openrouter_models=["m/one", "m/two"])
    providers = build_providers(settings)
    assert names(providers) == ["openrouter:m/one", "openrouter:m/two"]
    assert {family_of(provider.name) for provider in providers} == {"openrouter"}
    # فلتر العيلة بيشمل الموديلين
    filtered = build_providers(
        make_settings(
            openrouter_api_key="o", openrouter_models=["m/one", "m/two"], providers=["openrouter"]
        )
    )
    assert names(filtered) == ["openrouter:m/one", "openrouter:m/two"]


def test_requested_provider_without_a_key_is_simply_absent():
    settings = make_settings(gemini_api_key="g", providers=["groq"])
    assert build_providers(settings) == []


def test_mock_still_takes_over_when_nothing_is_configured():
    settings = make_settings(mock_mode="auto")
    providers = build_providers(settings)
    assert providers and all(isinstance(provider, MockProvider) for provider in providers)


def test_groq_builds_an_openai_style_body_with_at_most_three_images():
    provider = GroqProvider("key", "qwen/qwen3.8-27b", timeout_s=5)
    captured: dict = {}

    async def fake_post(url, json_body, headers):
        captured["url"] = url
        captured["body"] = json_body
        captured["headers"] = headers
        return 200, {"choices": [{"message": {"content": "RX_BEGIN\n{}\nRX_END"}}]}, None, None

    provider._post = fake_post  # type: ignore[method-assign]
    image = b"\xff\xd8\xff\xe0fake-jpeg"
    examples = [b"ex1", b"ex2", b"ex3", b"ex4"]
    result = asyncio.run(provider.read(image, "prompt text", examples))

    assert result.ok and result.raw_text == "RX_BEGIN\n{}\nRX_END"
    assert captured["url"] == ENDPOINT
    assert captured["headers"]["Authorization"] == "Bearer key"
    body = captured["body"]
    assert body["model"] == "qwen/qwen3.8-27b"
    assert "max_completion_tokens" in body and "max_tokens" not in body
    parts = body["messages"][0]["content"]
    image_parts = [part for part in parts if part["type"] == "image_url"]
    assert len(image_parts) == MAX_IMAGES_PER_REQUEST
    # آخر صورة في الطلب هي صورة الروشتة نفسها
    assert image_parts[-1]["image_url"]["url"].endswith(base64.b64encode(image).decode("ascii"))
    assert parts[0] == {"type": "text", "text": "prompt text"}


def test_groq_reports_a_quota_error_as_quota():
    provider = GroqProvider("key", "qwen/qwen3.8-27b", timeout_s=5)

    async def fake_post(url, json_body, headers):
        return 429, None, "HTTP 429: rate limit", "quota"

    provider._post = fake_post  # type: ignore[method-assign]
    result = asyncio.run(provider.read(b"img", "p", []))
    assert not result.ok
    assert result.error_kind == "quota"
    # إعادة المحاولة في الـ base بتعمل لحد ٣ محاولات، وكل 429 بيتحسب
    assert provider.quota_hits >= 1


def test_groq_without_a_key_fails_clearly_and_calls_nothing():
    provider = GroqProvider("", "qwen/qwen3.8-27b", timeout_s=5)
    assert provider.configured() is False
    result = asyncio.run(provider.read(b"img", "p", []))
    assert not result.ok and result.error_kind == "key"


def test_gemini_uses_schema_constrained_json_output():
    provider = GeminiProvider("key", "gemini-3.8-flash", timeout_s=5)
    captured: dict = {}

    async def fake_post(url, json_body, headers):
        captured["body"] = json_body
        return 200, {"candidates": [{"content": {"parts": [{"text": '{"medicines":[],"unclear":[],"notes":""}'}]}}]}, None, None

    provider._post = fake_post  # type: ignore[method-assign]
    result = asyncio.run(provider.read(b"image", "transcribe", []))

    assert result.ok
    config = captured["body"]["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert config["responseSchema"]["properties"]["medicines"]["items"]["required"] == [
        "name", "strength", "form", "dose", "frequency", "duration"
    ]
