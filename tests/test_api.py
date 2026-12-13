"""المسار الكامل بـ mock provider: من صورة لحد جدول، من غير مفتاح ومن غير شبكة."""

import json
from pathlib import Path

from tests.conftest import make_blank_image, make_image


def test_read_returns_table_with_agreement(post_image):
    response = post_image(make_image(), variant="agree")
    assert response.status_code == 200
    body = response.json()
    # الاسم المعروض ممكن يبقى الاسم القياسي من القاعدة، فبنتحقق من اللي القراءات اتفقت عليه
    assert [row["read_name"] for row in body["medicines"]] == ["Augmentin", "Panadol", "Ventolin"]
    assert body["stats"]["providers_ok"] == 3
    assert body["stats"]["providers_failed"] == 0
    assert body["unclear"] == []
    assert body["prompt_version"] == "reader_v2"
    augmentin = body["medicines"][0]
    assert augmentin["validation"]["status"] == "in_db"
    assert augmentin["confidence"] in {"high", "medium"}


def test_disagreement_ends_in_unclear_not_a_silent_pick(post_image):
    response = post_image(make_image(), variant="split")
    assert response.status_code == 200
    body = response.json()
    panadol = next(row for row in body["medicines"] if row["read_name"] == "Panadol")
    assert panadol["frequency"] == ""  # مش بنختار قراءة لوحدنا
    assert panadol["confidence"] == "medium"
    unclear = {item["text"]: item for item in body["unclear"]}
    assert "Panadol: عدد المرات" in unclear
    assert unclear["Panadol: عدد المرات"]["readings"]["mock-c"] == "3 times daily"


def test_unreadable_image_goes_to_unclear_box_without_empty_table(post_image):
    response = post_image(make_image(), variant="unreadable")
    assert response.status_code == 200
    body = response.json()
    assert body["medicines"] == []
    assert body["unclear"]
    assert any("S?rdal" in item["text"] or "Dr." in item["text"] for item in body["unclear"])


def test_low_quality_image_is_rejected_before_any_api_call(post_image):
    response = post_image(make_blank_image(), variant="agree")
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["code"] == "low_quality"
    assert detail["can_continue"] is True
    assert {warning["code"] for warning in detail["warnings"]} >= {"too_bright"}


def test_user_can_continue_with_a_low_quality_image(post_image):
    response = post_image(make_blank_image(), variant="agree", allow_low_quality="true")
    assert response.status_code == 200
    assert response.json()["quality"]["passed"] is False


def test_non_image_is_rejected(post_image):
    response = post_image(b"this is not an image", variant="agree")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "not_an_image"


def test_second_identical_upload_comes_from_cache(post_image):
    image = make_image()
    first = post_image(image, variant="agree")
    assert first.status_code == 200
    assert first.json()["cached"] is False
    second = post_image(image, variant="agree")
    assert second.status_code == 200
    assert second.json()["cached"] is True
    assert second.json()["medicines"] == first.json()["medicines"]


def test_cache_can_be_disabled_for_unconsented_prescriptions(client, tmp_path):
    with client("agree", cache_enabled="false") as api:
        image = make_image()
        first = api.post("/api/v1/read", files={"image": ("rx.png", image, "image/png")})
        second = api.post("/api/v1/read", files={"image": ("rx.png", image, "image/png")})

        assert first.status_code == second.status_code == 200
        assert first.json()["cached"] is second.json()["cached"] is False
        assert list((tmp_path / "cache").glob("*.json")) == []


def test_correction_is_stored_with_a_diff(client):
    with client("agree") as api:
        read = api.post("/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")})
        assert read.status_code == 200
        body = read.json()
        corrected = {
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
            "notes": "after food",
        }
        response = api.post(
            "/api/v1/corrections",
            json={
                "image_id": body["image_id"],
                "corrected_result": corrected,
                "consent": "synthetic",
            },
        )
        assert response.status_code == 201
        record = response.json()
        assert record["id"].startswith("ex-")
        assert record["consent"] == "synthetic"
        assert any(
            item["field"] == "frequency" and item["to"] == "1-0-2" for item in record["diff"]
        )
        assert record["features"]["lines"] == 1

        stats = api.get("/api/v1/examples/stats")
        assert stats.status_code == 200
        assert stats.json()["count"] == 1
        assert stats.json()["last_corrected_at"]


def test_consent_alone_does_not_retain_image_by_default(client):
    with client("agree") as api:
        response = api.post(
            "/api/v1/read",
            files={"image": ("rx.png", make_image(), "image/png")},
            data={"consent": "synthetic"},
        )
        session_path = api.app.state.settings.sessions_dir / f"{response.json()['image_id']}.json"

    assert response.status_code == 200
    assert json.loads(session_path.read_text(encoding="utf-8"))["image_path"] is None


def test_explicit_example_save_overrides_default_image_deletion(client):
    with client("agree") as api:
        response = api.post(
            "/api/v1/read",
            files={"image": ("rx.png", make_image(), "image/png")},
            data={"save_example": "true", "consent": "synthetic"},
        )
        session_path = api.app.state.settings.sessions_dir / f"{response.json()['image_id']}.json"

    assert response.status_code == 200
    saved_path = json.loads(session_path.read_text(encoding="utf-8"))["image_path"]
    assert saved_path is not None and Path(saved_path).exists()


def test_delete_image_setting_allows_consented_retention(client):
    with client("agree") as api:
        api.app.state.settings.delete_image_after = False
        response = api.post(
            "/api/v1/read",
            files={"image": ("rx.png", make_image(), "image/png")},
            data={"consent": "synthetic"},
        )
        session_path = api.app.state.settings.sessions_dir / f"{response.json()['image_id']}.json"

    assert response.status_code == 200
    saved_path = json.loads(session_path.read_text(encoding="utf-8"))["image_path"]
    assert saved_path is not None and Path(saved_path).exists()


def test_correction_for_unknown_image_is_404(client):
    with client("agree") as api:
        response = api.post(
            "/api/v1/corrections",
            json={
                "image_id": "0" * 32,
                "corrected_result": {"medicines": [], "unclear": [], "notes": ""},
                "consent": "none",
            },
        )
        assert response.status_code == 404


def test_correction_rejects_path_traversal_image_id(client):
    with client("agree") as api:
        response = api.post(
            "/api/v1/corrections",
            json={
                "image_id": "../../.env",
                "corrected_result": {"medicines": [], "unclear": [], "notes": ""},
                "consent": "none",
            },
        )

    assert response.status_code == 422


def test_bad_consent_is_rejected(client):
    with client("agree") as api:
        response = api.post(
            "/api/v1/corrections",
            json={
                "image_id": "whatever",
                "corrected_result": {"medicines": [], "unclear": [], "notes": ""},
                "consent": "public-domain",
            },
        )
        assert response.status_code == 422


def test_health_reports_mock_mode_and_database(client):
    with client("agree") as api:
        response = api.get("/api/v1/health")
        assert response.status_code == 200
        body = response.json()
        assert body["mode"] == "mock"
        assert body["ok"] is True
        assert body["database"]["available"] is True
        assert body["database"]["products"] > 10
        assert len(body["providers"]) == 3
        assert body["privacy"]["cache_enabled"] is True


def test_no_provider_configured_returns_clear_503(client):
    with client("agree", mock_mode="off") as api:
        health = api.get("/api/v1/health")
        assert health.json()["mode"] == "unconfigured"
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}
        )
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "no_providers"


# --- رد JSON من غير علامات RX: كان بيرجع 502، بقى بيتقري (بق حقيقي من Gemini) ---

BARE_REPLY = (
    '{"medicines":[{"name":"Augmentin","strength":"1 gm","form":"Tab","dose":"1 tablet",'
    '"frequency":"1-0-1","duration":"7 days"}],"unclear":[],"notes":"bare json, no markers"}'
)


def test_bare_json_from_a_provider_is_read_not_a_502(client):
    from app.providers.mock import MockProvider

    with client("agree") as api:
        api.app.state.providers = [
            MockProvider("mock-a", raw=BARE_REPLY),
            MockProvider("mock-b", raw=BARE_REPLY),
        ]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )

    assert response.status_code == 200
    body = response.json()
    assert [row["read_name"] for row in body["medicines"]] == ["Augmentin"]
    assert body["stats"]["providers_ok"] == 2
    assert body["raw_replies"] == {}


def test_reply_with_no_json_still_fails_and_returns_the_raw_reply_for_diagnosis(client):
    from app.providers.mock import MockProvider

    with client("agree") as api:
        api.app.state.providers = [
            MockProvider("mock-a", raw="I cannot read this image."),
            MockProvider("mock-b", raw="I cannot read this image."),
        ]
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )

    assert response.status_code == 502
    body = response.json()
    assert body["detail"]["code"] == "all_providers_failed"
    assert body["detail"]["providers"][0]["error_kind"] == "parse"
