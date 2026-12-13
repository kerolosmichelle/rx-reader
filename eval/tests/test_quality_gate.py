"""تستات بوابة الوضوء على صور حقيقية من المجموعة نفسها.

التستات دي بتقفل الـP0: البوابة القديمة كانت بترفض كل صورة سليمة. أي تراجع
في الحدود هيفشل هنا.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from app.core import quality_gate  # noqa: E402
from eval.quality import degrade  # noqa: E402

IMAGES = sorted((BASE_DIR / "eval" / "images").glob("*.jpg"))
CONFIG = BASE_DIR / "app" / "data" / "quality_gate.json"


def test_config_exists_and_is_complete():
    payload = json.loads(CONFIG.read_text(encoding="utf-8"))
    for key in quality_gate.DEFAULT_THRESHOLDS["blocking"]:
        assert key in payload["blocking"], key
        assert payload["blocking"][key] > 0
    for key in quality_gate.DEFAULT_THRESHOLDS["advisory"]:
        assert key in payload["advisory"], key


def test_load_thresholds_reads_the_calibration_file():
    thresholds = quality_gate.load_thresholds()
    payload = json.loads(CONFIG.read_text(encoding="utf-8"))
    assert thresholds["blocking"] == payload["blocking"]


def test_defaults_match_the_calibrated_config():
    """الافتراضي لازم يبقى نفس المعايَرة، مش حدود أوسع منها."""
    payload = json.loads(CONFIG.read_text(encoding="utf-8"))
    assert quality_gate.DEFAULT_THRESHOLDS["blocking"] == payload["blocking"]
    assert quality_gate.DEFAULT_THRESHOLDS["advisory"] == payload["advisory"]


def test_load_thresholds_falls_back_when_file_is_missing(tmp_path):
    thresholds = quality_gate.load_thresholds(tmp_path / "nope.json")
    assert thresholds == quality_gate.DEFAULT_THRESHOLDS


@pytest.mark.skipif(not IMAGES, reason="مجموعة الصور مش موجودة")
def test_synthetic_prescriptions_pass_the_gate():
    """الصور السليمة لازم تعدي — ده بالظبط اللي كان فاشل قبل المعايرة."""
    failed = []
    for path in IMAGES:
        report = quality_gate.quality_report(path.read_bytes())
        if not report.passed:
            failed.append((path.name, report.blocking, report.metrics))
    assert failed == []


@pytest.mark.skipif(not IMAGES, reason="مجموعة الصور مش موجودة")
def test_blank_page_is_rejected_as_no_ink():
    report = quality_gate.quality_report(degrade.blank())
    assert report.passed is False
    assert "no_ink" in report.blocking


@pytest.mark.skipif(not IMAGES, reason="مجموعة الصور مش موجودة")
@pytest.mark.parametrize("kind", ["blur", "dark", "low_contrast"])
def test_unusable_captures_are_rejected(kind):
    data = IMAGES[0].read_bytes()
    damaged = {
        "blur": degrade.blur(data, 4.0),
        "dark": degrade.dark(data),
        "low_contrast": degrade.low_contrast(data),
    }[kind]
    report = quality_gate.quality_report(damaged)
    assert report.passed is False, report.metrics


REAL_IMAGES = sorted((BASE_DIR / "eval" / "quality" / "images").glob("*.jpg"))


@pytest.mark.skipif(not REAL_IMAGES, reason="الصور الحقيقية مش منزّلة (fetch_real.py)")
def test_glare_is_advisory_not_blocking():
    """الانعكاس بيظهر كتحذير من غير ما يقفل الطريق (صورة حقيقية فيها انعكاس)."""
    report = quality_gate.quality_report((REAL_IMAGES[0]).read_bytes())
    glare = [item for item in report.warnings if item["code"] == "glare"]
    assert all(item["blocking"] is False for item in glare)
    assert report.passed is True


@pytest.mark.skipif(not IMAGES, reason="مجموعة الصور مش موجودة")
def test_old_contrast_metric_would_have_rejected_the_same_image():
    """توثيق السبب: p95−p05 قديمًا كان تحت ٤٠ على نفس الصورة."""
    metrics = quality_gate.measure(IMAGES[0].read_bytes())
    assert metrics["contrast"] < 40
    assert metrics["ink_contrast"] > 45


def test_eval_gate_agrees_with_the_runtime_gate():
    """البوابة اللي التقييم بيستخدمها واللي التطبيق بيستخدمها لازم يقولوا نفس الحاجة."""
    from app.core import image as runtime_image

    if not IMAGES:
        pytest.skip("مجموعة الصور مش موجودة")
    disagreements = []
    for path in IMAGES[:30]:
        data = path.read_bytes()
        mine = quality_gate.quality_report(data)
        theirs = runtime_image.quality_report(runtime_image.prepare_image(data).data)
        if mine.passed != theirs.passed:
            disagreements.append((path.name, mine.passed, theirs.passed))
    assert disagreements == []
