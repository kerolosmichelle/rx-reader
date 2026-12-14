"""الإقلاع والـproviders: ملف prompt ناقص = فشل إقلاع، واستثناء adapter = فشل مزود.

قبل الإصلاح:
- PROMPT_VERSION غلط كان بيدي FileNotFoundError من جوه راوت /read → 500 على كل روشتة.
- أي استثناء من adapter (bug، تفكيك رد غلط) كان بيطلع من asyncio.gather → 500 للطلب كله.
"""

from __future__ import annotations

import pytest

from app.providers.base import Provider
from app.providers.mock import MockProvider
from tests.conftest import make_image

REPLY = (
    '{"medicines":['
    '{"name":"Panadol","strength":"500 mg","form":"Tab","dose":"1","frequency":"1-0-1","duration":"3 days"}'
    '],"unclear":[],"notes":"synthetic"}'
)


class ExplodingProvider(Provider):
    """adapter بيقع في أي استدعاء، زي bug في تفكيك الرد."""

    name = "exploding"
    model = "boom"

    async def _call(self, image_bytes, prompt, example_images):
        raise KeyError("unexpected payload shape")


def test_a_missing_prompt_fails_at_startup(monkeypatch):
    """الإقلاع نفسه يفشل، مش أول روشتة."""
    from fastapi.testclient import TestClient

    from app.main import app as fastapi_app

    monkeypatch.setenv("MOCK_MODE", "on")
    monkeypatch.setenv("PROMPT_VERSION", "does_not_exist")
    with pytest.raises(RuntimeError) as caught:
        with TestClient(fastapi_app):
            pass
    assert "PROMPT_VERSION=does_not_exist" in str(caught.value)


def test_the_normal_prompt_still_starts_and_reads(client):
    with client("agree") as api:
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )
    assert response.status_code == 200


def test_a_provider_exception_is_a_failed_reading_not_a_500(client):
    with client("agree") as api:
        api.app.state.providers = [
            ExplodingProvider(timeout_s=1),
            MockProvider("mock-a", raw=REPLY),
            MockProvider("mock-b", raw=REPLY),
        ]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )
    assert response.status_code == 200
    body = response.json()
    failed = [p for p in body["providers"] if p["name"] == "exploding"]
    assert failed and failed[0]["ok"] is False
    assert failed[0]["error_kind"] == "unknown"
    assert "adapter error: KeyError" in failed[0]["error"]
    assert body["medicines"], "القراءتين التانيين المفروض ينتجوا سطر"


def test_all_providers_exploding_is_a_clean_502_not_a_500(client):
    with client("agree") as api:
        api.app.state.providers = [ExplodingProvider(timeout_s=1)]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "all_providers_failed"
