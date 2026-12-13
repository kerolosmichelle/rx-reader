from app.config import load_settings


def test_sensitive_response_cache_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("CACHE_ENABLED", raising=False)

    assert load_settings().cache_enabled is False
