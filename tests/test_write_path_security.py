"""حماية مسار الكتابة: مفاتيح، حد معدل، حدود التصحيح، وأبعاد الصورة.

التصحيح بيتحول لمثال في الـ prompt، فكتابة تصحيح من غير تحقق معناها إن أي حد
يوجّه القراءة اللي بعده. الاختبارات دي بتثبت إن الكتابة بتتقفل بالمفتاح لما
يتظبط، وإن حدود الحجم والأبعاد بترفض قبل أي استهلاك.
"""

from __future__ import annotations

import pytest

from app.core.ratelimit import RateLimiter
from tests.conftest import make_image


def _read(api, image: bytes | None = None, headers: dict | None = None, **form):
    return api.post(
        "/api/v1/read",
        files={"image": ("rx.png", image or make_image(), "image/png")},
        data=form,
        headers=headers or {},
    )


def _correction(image_id: str, **overrides):
    body = {
        "image_id": image_id,
        "corrected_result": {
            "medicines": [
                {
                    "name": "Augmentin",
                    "strength": "1 gm",
                    "form": "Tab",
                    "dose": "1 tablet",
                    "frequency": "1-0-2",
                    "duration": "7 days",
                }
            ],
            "unclear": [],
            "notes": "",
        },
        "consent": "synthetic",
    }
    body.update(overrides)
    return body


# --- المفتاح ---


def test_corrections_need_a_key_when_one_is_configured(client):
    with client("agree", API_KEYS="s3cret") as api:
        read = _read(api)
        assert read.status_code == 200
        image_id = read.json()["image_id"]

        missing = api.post("/api/v1/corrections", json=_correction(image_id))
        assert missing.status_code == 401
        assert missing.json()["detail"]["code"] == "unauthorized"
        assert missing.headers["www-authenticate"] == "Bearer"

        wrong = api.post(
            "/api/v1/corrections",
            json=_correction(image_id),
            headers={"X-API-Key": "nope"},
        )
        assert wrong.status_code == 403
        assert wrong.json()["detail"]["code"] == "invalid_api_key"

        for headers in (
            {"X-API-Key": "s3cret"},
            {"Authorization": "Bearer s3cret"},
        ):
            accepted = api.post("/api/v1/corrections", json=_correction(image_id), headers=headers)
            assert accepted.status_code == 201, headers
            assert accepted.json()["authenticated"] is True


def test_read_needs_a_key_only_when_explicitly_required(client):
    with client("agree", API_KEYS="s3cret", REQUIRE_API_KEY_FOR_READ="true") as api:
        missing = _read(api)
        assert missing.status_code == 401
        assert missing.json()["detail"]["code"] == "unauthorized"
        allowed = _read(api, headers={"X-API-Key": "s3cret"})
        assert allowed.status_code == 200


def test_corrections_stay_open_without_a_configured_key(client):
    with client("agree") as api:
        image_id = _read(api).json()["image_id"]
        response = api.post("/api/v1/corrections", json=_correction(image_id))
        assert response.status_code == 201
        assert response.json()["authenticated"] is False


# --- حد المعدل ---


def test_rate_limit_returns_429_with_retry_after(client):
    with client(
        "agree",
        RATE_LIMIT_ENABLED="true",
        RATE_LIMIT_PER_MINUTE="1",
        RATE_LIMIT_BURST="1",
    ) as api:
        first = _read(api)
        assert first.status_code == 200
        second = _read(api)
        assert second.status_code == 429
        detail = second.json()["detail"]
        assert detail["code"] == "rate_limited"
        assert int(second.headers["retry-after"]) >= 1
        assert detail["retry_after_s"] >= 1


def test_rate_limiter_refills_over_time():
    limiter = RateLimiter(per_minute=60, burst=1)
    assert limiter.check("ip", now=0.0)[0] is True
    allowed, wait, _remaining = limiter.check("ip", now=0.1)
    assert allowed is False
    assert 0.5 < wait <= 1.0
    assert limiter.check("ip", now=1.5)[0] is True


def test_rate_limiter_is_off_when_disabled():
    limiter = RateLimiter(per_minute=1, burst=1, enabled=False)
    for _ in range(5):
        assert limiter.check("ip", now=0.0)[0] is True


# --- حدود التصحيح ---


def test_correction_with_too_many_rows_is_rejected(client):
    with client("agree") as api:
        image_id = _read(api).json()["image_id"]
        row = _correction(image_id)["corrected_result"]["medicines"][0]
        body = _correction(image_id)
        body["corrected_result"]["medicines"] = [dict(row) for _ in range(41)]
        response = api.post("/api/v1/corrections", json=body)
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "too_many_medicines"


def test_correction_with_an_overlong_field_is_rejected(client):
    with client("agree") as api:
        image_id = _read(api).json()["image_id"]
        body = _correction(image_id)
        body["corrected_result"]["medicines"][0]["name"] = "A" * 201
        response = api.post("/api/v1/corrections", json=body)
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "field_too_long"


def test_correction_row_without_a_name_is_rejected(client):
    with client("agree") as api:
        image_id = _read(api).json()["image_id"]
        body = _correction(image_id)
        body["corrected_result"]["medicines"][0]["name"] = "   "
        response = api.post("/api/v1/corrections", json=body)
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "empty_name"


def test_correction_with_control_characters_is_rejected(client):
    with client("agree") as api:
        image_id = _read(api).json()["image_id"]
        body = _correction(image_id)
        body["corrected_result"]["medicines"][0]["dose"] = "1\u0000tablet"
        response = api.post("/api/v1/corrections", json=body)
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "invalid_characters"


def test_corrections_can_be_kept_out_of_the_prompt(client):
    with client("agree", CORRECTIONS_IN_PROMPT="false") as api:
        first = _read(api)
        assert first.json()["examples_used"] == []
        image_id = first.json()["image_id"]
        assert api.post("/api/v1/corrections", json=_correction(image_id)).status_code == 201
        second = _read(api, image=make_image(seed=99))
        assert second.status_code == 200
        assert second.json()["examples_used"] == []
        # التصحيح اتحفظ برضه: مكتبة التصحيحات مش بتتمسح، بس مش بتوجّه الـ prompt
        assert api.get("/api/v1/examples/stats").json()["count"] == 1


def test_corrections_are_used_in_the_prompt_by_default(client):
    with client("agree") as api:
        image_id = _read(api).json()["image_id"]
        assert api.post("/api/v1/corrections", json=_correction(image_id)).status_code == 201
        second = _read(api, image=make_image(seed=98))
        assert second.status_code == 200
        assert len(second.json()["examples_used"]) == 1


# --- الصحة ---


def test_health_reports_auth_and_rate_limit(client):
    with client("agree", API_KEYS="a,b") as api:
        body = api.get("/api/v1/health").json()
        assert body["auth"]["api_keys_configured"] is True
        assert body["auth"]["read_requires_key"] is False
        assert body["rate_limit"]["enabled"] is False
        assert body["corrections"]["in_prompt"] is True
