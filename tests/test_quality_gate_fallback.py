"""بوابة الوضوء مش بتوقّع الخدمة: الملف ناقص → حدود افتراضية + flag واضح.

`data/quality_gate.json` بقى `app/data/quality_gate.json` (جوه الصورة)، بس
لو غاب أو اتلف لأي سبب `quality_gate()` كان بيرمي RuntimeError، فـ
`/api/v1/health` بيرجع 500 والـHEALTHCHECK بيفشل — الخدمة كلها بتموت عشان
ملف إعدادات.

المطلوب: خدمة شغالة بحدود افتراضية أحسن من 500، بس المستهلك لازم يعرف إن
الحدود مش من الملف. فـ`/health` بيرجّع 200 مع `quality_gate.source` و
`quality_gate.error`، والسيرفر بيسجل تحذير.
"""

from __future__ import annotations

import json
import logging
import pathlib

import pytest

from app.core import image as image_module
from app.core.image import DEFAULT_QUALITY_GATE, quality_gate, quality_gate_status

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
GATE_PATH = BASE_DIR / "app" / "data" / "quality_gate.json"


@pytest.fixture(autouse=True)
def restore_gate():
    image_module.set_quality_gate(None)
    yield
    image_module.set_quality_gate(None)


def test_the_defaults_are_the_shipped_file():
    """الحدود الافتراضية لازم تساوي الملف، وإلا السلوك بيتغير من غير ما حد يعرف."""
    assert DEFAULT_QUALITY_GATE == json.loads(GATE_PATH.read_text(encoding="utf-8"))


def test_a_missing_file_falls_back_to_the_defaults(monkeypatch, caplog):
    monkeypatch.setattr(image_module, "GATE_PATH", pathlib.Path("/nonexistent/quality_gate.json"))
    image_module.set_quality_gate(None)
    with caplog.at_level(logging.WARNING, logger="roshtaty.image"):
        gate = quality_gate()
    assert gate == DEFAULT_QUALITY_GATE
    assert gate["blocking"] and gate["advisory"]
    status = quality_gate_status()
    assert status["source"] == "defaults"
    assert "quality_gate.json" in status["error"]
    assert any("quality_gate" in record.message or "حدود" in record.message for record in caplog.records)


def test_a_broken_file_falls_back_to_the_defaults(monkeypatch, tmp_path):
    broken = tmp_path / "quality_gate.json"
    broken.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(image_module, "GATE_PATH", broken)
    image_module.set_quality_gate(None)
    assert quality_gate() == DEFAULT_QUALITY_GATE
    assert quality_gate_status()["source"] == "defaults"


def test_a_present_file_reports_itself_as_the_source():
    gate = quality_gate()
    assert gate == json.loads(GATE_PATH.read_text(encoding="utf-8"))
    status = quality_gate_status()
    assert status["source"] == "file"
    assert status["error"] is None


def test_health_stays_200_when_the_gate_file_is_missing(client, monkeypatch):
    monkeypatch.setattr(image_module, "GATE_PATH", pathlib.Path("/nonexistent/quality_gate.json"))
    image_module.set_quality_gate(None)
    with client() as api:
        response = api.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["quality_gate"]["source"] == "defaults"
    assert body["quality_gate"]["error"]
    assert body["quality_gate"]["blocking"] == DEFAULT_QUALITY_GATE["blocking"]
    assert body["quality_gate"]["advisory"] == DEFAULT_QUALITY_GATE["advisory"]


def test_health_reports_the_file_as_source_normally(client):
    with client() as api:
        body = api.get("/api/v1/health").json()
    assert body["quality_gate"]["source"] == "file"
    assert body["quality_gate"]["error"] is None
