"""حدود فحص الوضوء مصدرها واحد، والواجهة ما ترفضش حاجة السيرفر بيقبلها."""

from __future__ import annotations

import json
import pathlib
import re

import pytest

from app.core import image as image_module
from app.core.image import evaluate_quality, measure_quality, quality_gate, quality_report, prepare_image
from tests.conftest import make_blank_image, make_image

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
GATE_PATH = BASE_DIR / "app" / "data" / "quality_gate.json"
APP_JS = BASE_DIR / "web" / "app.js"


@pytest.fixture(autouse=True)
def restore_gate():
    yield
    image_module.set_quality_gate(None)


def test_the_gate_file_ships_with_the_app():
    """الملف لازم يبقى جوه app/ لأن صورة Docker بتنسخ app وweb وscripts بس."""
    assert GATE_PATH.exists()
    assert image_module.GATE_PATH == GATE_PATH
    dockerfile = (BASE_DIR / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY app ./app" in dockerfile


def test_the_json_file_is_the_only_source():
    gate = json.loads(GATE_PATH.read_text(encoding="utf-8"))
    assert gate["blocking"] and gate["advisory"]
    assert quality_gate() == gate


def test_server_follows_the_file_not_hardcoded_numbers(monkeypatch):
    gate = json.loads(GATE_PATH.read_text(encoding="utf-8"))
    good = quality_report(prepare_image(make_image()).data)
    assert good.passed

    strict = json.loads(json.dumps(gate))
    strict["blocking"]["ink_contrast_min"] = 999.0
    image_module.set_quality_gate(strict)
    rejected = quality_report(prepare_image(make_image()).data)
    assert not rejected.passed
    assert "low_contrast" in {warning["code"] for warning in rejected.warnings}


def test_health_hands_the_same_numbers_to_the_page(client):
    gate = json.loads(GATE_PATH.read_text(encoding="utf-8"))
    with client() as api:
        body = api.get("/api/v1/health").json()
    assert body["quality_gate"]["blocking"] == gate["blocking"]
    assert body["quality_gate"]["advisory"] == gate["advisory"]
    assert body["quality_gate"]["version"] == gate["version"]


def test_the_page_keeps_no_threshold_of_its_own():
    source = APP_JS.read_text(encoding="utf-8")
    # ممنوع أي رقم مكتوب في الواجهة لحدود البوابة
    assert not re.search(r"(inkContrastMin|inkRatioMin|paperLumaMin|paperLumaMax|clippedBrightMax|blurMin)\s*:\s*[0-9]", source)
    # ولازم تقرا كل مفتاح من اللي السيرفر بيبعته
    for key in ("ink_contrast_min", "ink_ratio_min", "paper_luma_min", "paper_luma_max", "clipped_bright_max", "blur_min"):
        assert key in source, f"{key} مش مقروء في الواجهة"


def test_the_page_never_blocks_on_its_own_measurement():
    """كارت «الصورة مش واضحة» بيتفتح من رد السيرفر بس، مش من قياس المتصفح."""
    source = APP_JS.read_text(encoding="utf-8")
    assert source.count('show("step-quality", true)') == 1
    assert "function showServerQuality" in source
    # وقياس المتصفح بيظهر كتحذير مش مانع
    assert "مش بيمنع" in source or "مش مانع" in source


def test_a_blank_page_is_blocked_by_the_file_gate():
    metrics = {
        "ink_contrast": 0.0,
        "ink_ratio": 0.0,
        "paper_luma": 0.0,
        "blur_variance": 0.0,
        "clipped_bright_ratio": 1.0,
        "glare_ratio": 1.0,
    }
    warnings = evaluate_quality(metrics)
    assert any(warning["blocking"] for warning in warnings)


def test_server_rejection_is_not_a_dead_end(client):
    with client() as api:
        first = api.post("/api/v1/read", files={"image": ("rx.png", make_blank_image(), "image/jpeg")})
        assert first.status_code == 422
        detail = first.json()["detail"]
        assert detail["code"] == "low_quality"
        assert detail["can_continue"] is True
        assert detail["gate_version"] == quality_gate().get("version")

        second = api.post(
            "/api/v1/read",
            files={"image": ("rx.png", make_blank_image(), "image/jpeg")},
            data={"allow_low_quality": "true"},
        )
        assert second.status_code == 200
        assert second.json()["quality"]["passed"] is False


def test_metrics_are_the_ones_the_page_computes():
    import io

    from PIL import Image

    data = prepare_image(make_image()).data
    with Image.open(io.BytesIO(data)) as opened:
        metrics = measure_quality(opened.convert("L"))
    for key in ("paper_luma", "ink_luma", "ink_contrast", "ink_ratio", "clipped_bright_ratio", "glare_ratio", "blur_variance"):
        assert key in metrics
    assert metrics["ink_contrast"] == pytest.approx(metrics["paper_luma"] - metrics["ink_luma"], abs=0.02)
