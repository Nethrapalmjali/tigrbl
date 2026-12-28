from tigrbl_engine_inmemcache.cache import InMemCache


def test_expired_entry_behind_live_entry(monkeypatch):
    cache = InMemCache(max_items=2)
    monkeypatch.setattr(cache, "_now", lambda: 0.0)
    cache.set("a", 1)
    cache.set("b", 2, ttl_s=1)

    monkeypatch.setattr(cache, "_now", lambda: 2.0)
    cache.set("c", 3)

    assert cache.get("a") == 1
    assert cache.get("b") is None
    assert cache.get("c") == 3


def test_successive_expirations_behind_live_entry(monkeypatch):
    cache = InMemCache(max_items=3)
    now = 0.0
    monkeypatch.setattr(cache, "_now", lambda: now)
    cache.set("a", 1)
    cache.set("b", 2, ttl_s=1)
    cache.set("c", 3, ttl_s=2)

    now = 1.0
    cache.set("d", 4)
    now = 2.0
    cache.set("e", 5)

    assert cache.get("a") == 1
    assert cache.get("b") is None
    assert cache.get("c") is None
    assert cache.get("d") == 4
    assert cache.get("e") == 5


def test_all_live_entries_evict_least_recently_used(monkeypatch):
    cache = InMemCache(max_items=2, default_ttl_s=10)
    monkeypatch.setattr(cache, "_now", lambda: 0.0)
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.get("a") == 1

    monkeypatch.setattr(cache, "_now", lambda: 2.0)
    cache.set("c", 3)

    assert cache.get("a") == 1
    assert cache.get("b") is None
    assert cache.get("c") == 3
