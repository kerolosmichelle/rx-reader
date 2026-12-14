"""اختيار الـ providers اللي هتشتغل.

مفيش أي مفتاح في الكود. كل provider ليه متغير بيئة خاص بيه، ولو المفتاح مش
موجود الـ adapter بيفشل برسالة واضحة والسيرفر بيفضل شغال.

`PROVIDERS` (اختياري) بيحدد مين يشتغل بالاسم: `gemini,groq,cloudflare,openrouter`.
لو فاضي، كل provider له مفتاح بيشتغل. لو متحدد، الباقي بيتشال حتى لو مفتاحه
موجود، والاتفاق بيتحسب على اللي اتحدد بس.
"""

from __future__ import annotations

import logging

from app.config import Settings
from app.providers.base import ErrorKind, Provider, ProviderResult
from app.providers.cloudflare import CloudflareProvider
from app.providers.gemini import GeminiProvider
from app.providers.groq import GroqProvider
from app.providers.mock import MockProvider, mock_providers
from app.providers.ocr import TesseractProvider
from app.providers.openrouter import OpenRouterProvider

logger = logging.getLogger("roshtaty.providers")

__all__ = [
    "Provider",
    "ProviderResult",
    "ErrorKind",
    "GeminiProvider",
    "GroqProvider",
    "OpenRouterProvider",
    "CloudflareProvider",
    "MockProvider",
    "mock_providers",
    "build_providers",
    "local_ocr_requested",
    "provider_status",
    "PROVIDER_FAMILIES",
]

PROVIDER_FAMILIES = ("gemini", "groq", "cloudflare", "openrouter", "tesseract")


def family_of(name: str) -> str:
    """`openrouter:model` عيلته `openrouter`."""
    return (name or "").split(":", 1)[0]


def _configured_providers(settings: Settings) -> list[Provider]:
    providers: list[Provider] = []
    if settings.gemini_api_key:
        providers.append(
            GeminiProvider(settings.gemini_api_key, settings.gemini_model, settings.request_timeout_s)
        )
    if settings.groq_api_key:
        providers.append(
            GroqProvider(settings.groq_api_key, settings.groq_model, settings.request_timeout_s)
        )
    if settings.cloudflare_account_id and settings.cloudflare_api_token:
        providers.append(
            CloudflareProvider(
                settings.cloudflare_account_id,
                settings.cloudflare_api_token,
                settings.cloudflare_vision_model,
                settings.request_timeout_s,
            )
        )
    if settings.openrouter_api_key:
        models = settings.openrouter_models
        for model in models:
            provider = OpenRouterProvider(
                settings.openrouter_api_key, model, settings.request_timeout_s
            )
            if len(models) > 1:
                # موديلين من OpenRouter = قراءتين مختلفتين، فلازم اسمين مختلفين
                # عشان المقارنة ما تدمجهمش كأنهم provider واحد
                provider.name = f"openrouter:{model}"
            providers.append(provider)
    return providers


def local_ocr_requested() -> bool:
    """هل المستخدم طلب قراءة محلية؟ (OCR_LOCAL=on)"""
    import os  # noqa: PLC0415 - محلي وخفيف

    return (os.environ.get("OCR_LOCAL") or "").strip().lower() in {"1", "true", "yes", "on"}


def _local_ocr(settings: Settings) -> list[Provider]:
    """مزوّد OCR محلي (tesseract) لو OCR_LOCAL=on.

    بيتقري من البيئة مباشرة عشان ما نلمسش app/config.py من غير داعي؛ أول ما
    الإعداد ده يستقر مكانه الطبيعي في Settings.
    """
    if not local_ocr_requested():
        return []
    provider = TesseractProvider(db_path=settings.meds_db_path)
    if not provider.configured():
        logger.warning("OCR_LOCAL=on بس tesseract مش متثبت — المزوّد مش هيشارك")
        return []
    return [provider]


def build_providers(settings: Settings) -> list[Provider]:
    """الـ providers الجاهزة. الترتيب ثابت عشان اللوج والتقييم يبقوا مقروئين."""
    providers = _configured_providers(settings) + _local_ocr(settings)

    wanted = [family_of(name) for name in settings.providers]
    unknown = [name for name in wanted if name not in PROVIDER_FAMILIES]
    if unknown:
        logger.warning(
            "PROVIDERS فيه أسماء مش معروفة: %s (المعروف: %s)",
            ", ".join(unknown),
            ", ".join(PROVIDER_FAMILIES),
        )
    if wanted:
        before = {family_of(provider.name) for provider in providers}
        providers = [provider for provider in providers if family_of(provider.name) in wanted]
        missing = sorted(set(wanted) - before - set(unknown))
        if missing:
            logger.warning(
                "PROVIDERS طلب %s ومفيش مفتاح ليهم، فمش هيشاركوا في القراءة",
                ", ".join(missing),
            )

    # طلب قراءة محلية صريح ما ينفعش ينتهي بقراءة وهمية: لو tesseract مش متثبت
    # بنرجّع قايمة فاضية، والمسار بيرد 503 برسالة تقول ثبّته أو شيل OCR_LOCAL.
    use_mock = settings.mock_mode == "on" or (
        settings.mock_mode == "auto" and not providers and not local_ocr_requested()
    )
    if use_mock:
        return mock_providers(settings.mock_variant)
    return providers


def provider_status(providers: list[Provider]) -> list[dict]:
    return [provider.health() for provider in providers]
