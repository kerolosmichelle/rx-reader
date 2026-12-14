"""بند degraded في رد /read: محرك وقع ولا لأ، ومن غير ما يلمس الثقة.

الثقة بتتحسب من عدد اللي ردّ فعلًا (confidence_for)، فالبند ده بيوصف الحالة
للمستهلك بس: «شغال ٢ من ٣ محركات، والثالث مش شغال».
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


class DeadProvider(Provider):
    name = "dead-engine"
    model = "none"

    async def _call(self, image_bytes, prompt, example_images):
        from app.providers.base import ErrorKind, ProviderResult

        return ProviderResult(
            provider=self.name, model=self.model, error="HTTP 500", error_kind=ErrorKind.SERVICE
        )


def _read(api):
    return api.post("/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={})


def test_all_engines_working_is_not_degraded(client):
    with client("agree") as api:
        api.app.state.providers = [MockProvider("mock-a", raw=REPLY), MockProvider("mock-b", raw=REPLY)]
        response = _read(api)
    assert response.status_code == 200
    body = response.json()
    assert body["degraded"] is False
    assert body["degraded_reason"] is None
    assert body["stats"]["engines_total"] == 2
    assert body["stats"]["engines_failed"] == []


def test_one_engine_down_marks_the_reading_degraded(client):
    with client("agree") as api:
        api.app.state.providers = [
            MockProvider("mock-a", raw=REPLY),
            MockProvider("mock-b", raw=REPLY),
            DeadProvider(timeout_s=1),
        ]
        response = _read(api)
    assert response.status_code == 200
    body = response.json()
    assert body["degraded"] is True
    assert "2 من 3" in body["degraded_reason"]
    assert "dead-engine" in body["degraded_reason"]
    assert body["stats"]["engines_failed"] == ["dead-engine"]
    # الثقة مرفوعة من البند ده: القراءتين اللي اتفقوا لسه بيدّوا سطر
    assert body["medicines"]


def test_a_degraded_reading_is_still_200_not_an_error(client):
    with client("agree") as api:
        api.app.state.providers = [MockProvider("mock-a", raw=REPLY), DeadProvider(timeout_s=1)]
        response = _read(api)
    assert response.status_code == 200
    assert response.json()["degraded"] is True
