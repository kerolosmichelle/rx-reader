import json
import time

from app.core.cache import Cache


def test_cache_round_trip(tmp_path):
    cache = Cache(tmp_path)

    cache.set("key", {"raw": "result"})

    assert cache.get("key") == {"raw": "result"}


def test_corrupt_cache_entry_is_ignored_and_removed(tmp_path):
    cache = Cache(tmp_path)
    path = tmp_path / "bad.json"
    path.write_text('{"stored_at": "not-a-time", "value": {}}', encoding="utf-8")

    assert cache.get("bad") is None
    assert not path.exists()


def test_expired_cache_entry_is_ignored_and_removed(tmp_path):
    cache = Cache(tmp_path, ttl_days=1)
    path = tmp_path / "expired.json"
    path.write_text(
        json.dumps({"stored_at": time.time() - 2 * 86400, "value": {"raw": "old"}}),
        encoding="utf-8",
    )

    assert cache.get("expired") is None
    assert not path.exists()


def test_purge_removes_malformed_records(tmp_path):
    cache = Cache(tmp_path)
    malformed = tmp_path / "malformed.json"
    malformed.write_text("[]", encoding="utf-8")

    assert cache.purge_expired() == 1
    assert not malformed.exists()
