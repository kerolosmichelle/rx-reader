"""OCR_LOCAL=on من غير tesseract: لازم يفشل صريح، مش يرجّع قراءة وهمية."""

from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from app.config import load_settings  # noqa: E402
from app.providers import build_providers  # noqa: E402


def _no_binary(monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: None)


def test_local_ocr_without_tesseract_does_not_fall_back_to_mock(monkeypatch):
    _no_binary(monkeypatch)
    monkeypatch.setenv("OCR_LOCAL", "on")
    monkeypatch.setenv("MOCK_MODE", "auto")
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY",
                "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"):
        monkeypatch.delenv(key, raising=False)
    providers = build_providers(load_settings())
    assert not any(provider.name.startswith("mock") for provider in providers), (
        f"رجّع mock بدل فشل صريح: {[p.name for p in providers]}"
    )


def test_local_ocr_available_still_builds(monkeypatch):
    monkeypatch.setenv("OCR_LOCAL", "on")
    monkeypatch.setenv("MOCK_MODE", "off")
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/tesseract")
    providers = build_providers(load_settings())
    assert [p.name for p in providers] == ["tesseract-local"]


def test_read_returns_503_with_the_tesseract_instruction(monkeypatch, tmp_path):
    _no_binary(monkeypatch)
    monkeypatch.setenv("OCR_LOCAL", "on")
    monkeypatch.setenv("MOCK_MODE", "off")
    monkeypatch.setenv("CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("SESSIONS_DIR", str(tmp_path / "sessions"))
    monkeypatch.setenv("EXAMPLES_DIR", str(tmp_path / "examples"))

    from fastapi.testclient import TestClient

    from app.main import app

    image = Image.new("RGB", (900, 1200), (250, 249, 245))
    draw = ImageDraw.Draw(image)
    for row in range(10):
        y = 100 + row * 80
        draw.line((90, y, 700, y + 3), fill=(30, 30, 35), width=6)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)

    with TestClient(app) as client:
        client.app.state.providers = []
        response = client.post(
            "/api/v1/read",
            files={"image": ("rx.jpg", buffer.getvalue(), "image/jpeg")},
            data={"allow_low_quality": "true"},
        )
    assert response.status_code == 503
    message = response.json()["detail"]["message"]
    assert "tesseract" in message
