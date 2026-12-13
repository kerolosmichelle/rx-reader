"""المدخلات من برّه: معرّفات، مسارات، وأحجام ملفات.

التلاتة دول كانوا ثقوب حقيقية في الـ API قبل التغيير ده:

1. `image_id` كان بيتحط في مسار ملف على طول، فـ `../../x` كان بيقرا أي
   ملف `.json` على الجهاز ويرجّعه في رد الـ API.
2. مسار الصورة اللي في الجلسة كان بيتنقل لمكتبة الأمثلة من غير ما يتأكد إنه
   جوّه مجلد pending، فجلسة فيها مسار لبرّه كانت بتنقل أي ملف.
3. `await image.read()` كان بيحمّل أي حجم في الذاكرة قبل أي فحص.
"""

from __future__ import annotations

import asyncio
import io
import json
import os

import pytest
from PIL import Image

from app.core.image import ImageRejected
from app.routes.corrections import _pending_image_path, _session_path
from app.routes.read import _read_upload
from tests.conftest import make_image

VALID_ID = "0123456789abcdef0123456789abcdef"


# --- 1. image_id -----------------------------------------------------------


@pytest.mark.parametrize(
    "image_id",
    [
        "../../etc/passwd",
        "../sessions/0123456789abcdef0123456789abcdef",
        "/etc/passwd",
        "0123456789ABCDEF0123456789ABCDEF",  # حروف كبيرة: مش uuid4().hex
        "0123456789abcdef0123456789abcde",  # ٣١ حرف
        "0123456789abcdef0123456789abcdef/x",
        "",
    ],
)
def test_session_path_rejects_anything_but_a_uuid4_hex(tmp_path, image_id):
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as error:
        _session_path(tmp_path, image_id)
    assert error.value.status_code == 404
    assert error.value.detail["code"] == "unknown_image"


def test_session_path_stays_inside_the_sessions_directory(tmp_path):
    assert _session_path(tmp_path, VALID_ID) == (tmp_path / f"{VALID_ID}.json").resolve()


def test_correction_endpoint_rejects_traversal_image_id(client, tmp_path):
    # ملف جلسة برّه مجلد الجلسات: لازم ما يتقريش ولا يبان
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps({"image": {"sha256": "x"}, "model_result": {}}), encoding="utf-8")

    with client("agree") as api:
        response = api.post(
            "/api/v1/corrections",
            json={
                "image_id": f"../{outside.stem}",
                "corrected_result": {"medicines": [], "unclear": [], "notes": ""},
                "consent": "none",
            },
        )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "unknown_image"


# --- 2. مسار الصورة في الجلسة ----------------------------------------------


def test_pending_image_path_ignores_a_path_outside_pending(tmp_path):
    store_dir = tmp_path / "examples"
    (store_dir / "pending").mkdir(parents=True)
    outside = tmp_path / "secret.jpg"
    outside.write_bytes(b"not an image, just a file that must not move")

    assert _pending_image_path({"image_path": str(outside)}, type("S", (), {"directory": store_dir})) is None
    assert outside.exists()


def test_pending_image_path_accepts_a_file_inside_pending(tmp_path):
    store_dir = tmp_path / "examples"
    pending = store_dir / "pending"
    pending.mkdir(parents=True)
    inside = pending / "abc.jpg"
    inside.write_bytes(b"x")

    resolved = _pending_image_path({"image_path": str(inside)}, type("S", (), {"directory": store_dir}))
    assert resolved == inside.resolve()


def test_correction_does_not_move_a_file_from_outside_pending(client, tmp_path):
    outside = tmp_path / "must_not_move.jpg"
    outside.write_bytes(b"real bytes")

    with client("agree") as api:
        sessions = tmp_path / "sessions"
        sessions.mkdir(parents=True, exist_ok=True)
        (sessions / f"{VALID_ID}.json").write_text(
            json.dumps(
                {
                    "image_id": VALID_ID,
                    "created_at": "2026-12-13T00:00:00+00:00",
                    "prompt_version": "reader_v3",
                    "image": {"sha256": "deadbeef"},
                    "image_path": str(outside),
                    "consent": "synthetic",
                    "providers": [],
                    "model_result": {"medicines": [], "unclear": [], "notes": ""},
                }
            ),
            encoding="utf-8",
        )
        response = api.post(
            "/api/v1/corrections",
            json={
                "image_id": VALID_ID,
                "corrected_result": {"medicines": [], "unclear": [], "notes": ""},
                "consent": "synthetic",
            },
        )

    assert response.status_code == 201
    assert response.json()["image_path"] is None
    assert outside.exists()


# --- 3. حجم الملف ----------------------------------------------------------


class _FakeUpload:
    """بديل UploadFile: بيرجّع القطع اللي طلبناها بس."""

    def __init__(self, data: bytes, chunk: int = 64):
        self._data = data
        self._chunk = chunk
        self._offset = 0

    async def read(self, size: int = -1) -> bytes:
        step = self._chunk if size in (-1, None) else min(size, self._chunk)
        chunk = self._data[self._offset : self._offset + step]
        self._offset += len(chunk)
        return chunk


def test_read_upload_stops_at_the_limit():
    with pytest.raises(ImageRejected) as error:
        asyncio.run(_read_upload(_FakeUpload(b"x" * 5000), max_bytes=1000))
    assert error.value.code == "too_large"


def test_read_upload_returns_the_bytes_under_the_limit():
    data = b"y" * 900
    assert asyncio.run(_read_upload(_FakeUpload(data), max_bytes=1000)) == data


def test_declared_size_over_the_limit_is_rejected_before_parsing(client):
    big = b"z" * (3 * 1024 * 1024)
    with client("agree") as api:
        api.app.state.settings.image_max_mb = 1
        response = api.post(
            "/api/v1/read",
            files={"image": ("rx.png", big, "image/png")},
        )
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "too_large"


def test_image_over_the_limit_without_declared_size_is_rejected_while_reading(client):
    """الملف اللي مش بيعلن طوله بيتوقف أثناء القراءة، مش بعد ما يتحمّل كله."""

    # ضجيج مش صورة مسطحة: المسطحة بتتضغط لـ 16 كيلو، والضجيج بيطلع ميجا+
    noise = Image.frombytes("RGB", (1400, 1000), os.urandom(1400 * 1000 * 3))
    buffer = io.BytesIO()
    noise.save(buffer, format="JPEG", quality=100)
    data = buffer.getvalue()
    assert 1024 * 1024 < len(data) < 3 * 1024 * 1024

    with client("agree") as api:
        api.app.state.settings.image_max_mb = 1
        response = api.post("/api/v1/read", files={"image": ("rx.png", data, "image/png")})

    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "too_large"


def test_normal_image_still_goes_through(client):
    with client("agree") as api:
        api.app.state.settings.image_max_mb = 10
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}
        )
    assert response.status_code == 200
