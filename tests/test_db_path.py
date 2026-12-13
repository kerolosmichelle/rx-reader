"""مسار قاعدة الأدوية: بيتحسب من جذر المشروع، مش من المجلد اللي شغّلت منه.

البق الحقيقي: `.env.example` كان بيقول `MEDS_DB_PATH=data/medicines.db`،
والملف الحقيقي في `app/data/medicines.db`. أي حد يعمل copy لـ .env.example
كان التطبيق بيقوم من غير قاعدة، والرسالة كانت بتقول له يشغّل سكربت البذرة.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from fastapi.testclient import TestClient  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.core.validate import MedicineDB, missing_database_message  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402

PACKAGED = BASE_DIR / "app" / "data" / "medicines.db"


@pytest.fixture
def elsewhere(tmp_path, monkeypatch):
    """نشغّل من مجلد تاني خالص، من غير MEDS_DB_PATH في البيئة."""
    other = tmp_path / "somewhere-else"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.delenv("MEDS_DB_PATH", raising=False)
    return other


def test_default_path_points_at_the_committed_database_from_anywhere(elsewhere):
    settings = load_settings()
    assert settings.meds_db_path == PACKAGED
    assert settings.meds_db_path.exists()
    assert MedicineDB(settings.meds_db_path).size > 1000


def test_relative_env_override_resolves_against_the_project_not_the_cwd(elsewhere, monkeypatch):
    monkeypatch.setenv("MEDS_DB_PATH", "app/data/medicines.db")
    settings = load_settings()
    assert settings.meds_db_path == PACKAGED
    assert settings.meds_db_path.exists()


def test_app_started_from_another_directory_still_has_the_database(elsewhere):
    with TestClient(fastapi_app) as api:
        body = api.get("/api/v1/health").json()
    assert body["database"]["available"] is True
    assert body["database"]["products"] == 14770
    # المسار في /health نسبي لجذر المشروع، مش مسار مطلق على السيرفر
    assert body["database"]["path"] == "app/data/medicines.db"


def test_missing_database_message_is_accurate(tmp_path):
    missing = tmp_path / "data" / "medicines.db"
    with pytest.raises(FileNotFoundError) as excinfo:
        MedicineDB(missing)
    message = str(excinfo.value)
    assert str(missing) in message
    # بيقول فين الملف الحقيقي وإزاي يترجع، ومش بيبعت حد لسكربت البذرة
    assert "app/data/medicines.db" in message
    assert "git checkout -- app/data/medicines.db" in message
    assert "build_db" not in message


def test_missing_database_message_mentions_the_env_override(tmp_path):
    assert "MEDS_DB_PATH" in missing_database_message(tmp_path / "x.db")
