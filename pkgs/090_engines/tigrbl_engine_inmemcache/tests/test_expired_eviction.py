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


def test_superseded_deadlines_do_not_evict_live_keys(monkeypatch):
    cache = InMemCache(max_items=4)
    now = 0.0
    monkeypatch.setattr(cache, "_now", lambda: now)
    cache.set("live", 0)
    cache.set("updated", 1, ttl_s=1)
    cache.set("updated", 2, ttl_s=10)
    cache.set("reused", 3, ttl_s=1)
    cache.delete("reused")
    cache.set("reused", 4)
    cache.set("expired", 5, ttl_s=2)

    now = 2.0
    cache.set("new", 6)
    assert cache.get("live") == 0
    assert cache.get("updated") == 2
    assert cache.get("reused") == 4
    assert cache.get("expired") is None
    assert cache.get("new") == 6


def test_staggered_expirations_avoid_repeated_scans(monkeypatch):
    cache = InMemCache(max_items=1000)
    now = 0.0
    monkeypatch.setattr(cache, "_now", lambda: now)
    cache.set("live", 0)
    for i in range(1, 1000):
        cache.set(str(i), i, ttl_s=i)

    checks = 0
    is_expired = cache._is_expired

    def count_checks(entry, timestamp):
        nonlocal checks
        checks += 1
        return is_expired(entry, timestamp)

    monkeypatch.setattr(cache, "_is_expired", count_checks)
    for i in range(1, 6):
        now = float(i)
        cache.set(f"new-{i}", i)
    assert checks < 100
    assert cache.get("live") == 0
    assert len(cache._ordered) == 1000
    assert all(str(i) not in cache._ordered for i in range(1, 6))


def test_overwrite_churn_bounds_deadlines_and_clear_resets_index(monkeypatch):
    cache = InMemCache(max_items=2)
    monkeypatch.setattr(cache, "_now", lambda: 0.0)
    for i in range(1000):
        cache.set("key", i, ttl_s=i + 1)
    assert cache.get("key") == 999
    assert len(cache._deadlines) <= 66
    cache.clear()
    assert not cache._deadlines
    assert cache.get("key") is None
