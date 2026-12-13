"""مسار القاعدة في /health: نسبي، مش مسار مطلق على السيرفر."""

from __future__ import annotations

from pathlib import Path

from app.config import BASE_DIR
from app.routes.health import database_path_label


def test_relative_to_the_project_root():
    assert database_path_label(BASE_DIR / "app" / "data" / "medicines.db") == "app/data/medicines.db"


def test_outside_the_project_keeps_only_the_file_name():
    assert database_path_label(Path("/var/lib/secret/medicines.db")) == "medicines.db"


def test_health_never_reports_an_absolute_path(client):
    with client("agree") as api:
        body = api.get("/api/v1/health").json()
    path = body["database"]["path"]
    assert path and not path.startswith("/")
    assert path.endswith("medicines.db")
