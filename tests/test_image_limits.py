"""حد أبعاد الصورة: رفض قبل فك الضغط (decompression bomb).

PNG صغير الحجم بأبعاد ضخمة بيتفك في الذاكرة كامل قبل أي تصغير، فطلب واحد
كان يقدر يستهلك كل ذاكرة السيرفر. الفحص هنا على الهيدر قبل `convert`.
"""

from __future__ import annotations

from tests.conftest import make_image


def test_absurd_image_dimensions_are_rejected_before_decoding(client, monkeypatch):
    monkeypatch.setattr("app.core.image.MAX_INPUT_PIXELS", 1_000)
    with client("agree") as api:
        response = api.post(
            "/api/v1/read",
            files={"image": ("rx.png", make_image(), "image/png")},
        )
        assert response.status_code == 422
        detail = response.json()["detail"]
        assert detail["code"] == "image_dimensions_too_large"
        assert detail["details"]["max_pixels"] == 1_000


def test_normal_photo_size_is_not_rejected(client):
    with client("agree") as api:
        response = api.post(
            "/api/v1/read",
            files={"image": ("rx.png", make_image(size=(2400, 1800)), "image/png")},
        )
        assert response.status_code == 200
