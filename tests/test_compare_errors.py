"""أخطاء المقارنة: مزوّدين واقعين = 502، وعيب في الكود = 500.

`except Exception` حوالين `compare()` كان بيحوّل أي bug لـ«كل الـproviders
فشلت» (502)، فالعيوب بتختفي في شكل «السيرفر تعبان». في أداة طبية لازم نعرف
الفرق: مزوّد واقع ولا كود غلط.
"""

from __future__ import annotations

import pytest

from app.core.consensus import NoReadings
from app.providers.mock import MockProvider
from tests.conftest import make_image

REPLY = (
    '{"medicines":['
    '{"name":"Panadol","strength":"500 mg","form":"Tab","dose":"1","frequency":"1-0-1","duration":"3 days"}'
    '],"unclear":[],"notes":"synthetic"}'
)


def _read(api):
    return api.post("/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={})


def test_all_providers_failed_is_still_a_502(client):
    with client("agree") as api:
        api.app.state.providers = []
        response = _read(api)
    # مفيش providers أصلاً → 503 no_providers، مش 502
    assert response.status_code == 503


def test_no_valid_reading_is_502_with_the_provider_code(client, monkeypatch):
    import app.routes.read as read_route

    def boom(*args, **kwargs):
        raise NoReadings("no provider returned a valid reading")

    monkeypatch.setattr(read_route, "compare", boom)
    with client("agree") as api:
        api.app.state.providers = [MockProvider("mock-a", raw=REPLY)]
        response = _read(api)
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "all_providers_failed"


def test_a_code_bug_in_compare_is_a_500_not_a_provider_failure(client, monkeypatch):
    """أي استثناء تاني من compare عيب في الكود: لازم يبان 500 مش 502."""
    from fastapi.testclient import TestClient

    import app.routes.read as read_route
    from app.main import app as fastapi_app

    def bug(*args, **kwargs):
        raise AttributeError("'NoneType' object has no attribute 'medicines'")

    monkeypatch.setattr(read_route, "compare", bug)
    with client("agree") as _warm:
        pass
    with TestClient(fastapi_app, raise_server_exceptions=False) as api:
        api.app.state.providers = [MockProvider("mock-a", raw=REPLY)]
        response = _read(api)
    assert response.status_code == 500
    assert "all_providers_failed" not in response.text
