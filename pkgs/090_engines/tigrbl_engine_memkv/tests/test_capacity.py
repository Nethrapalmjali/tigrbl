import pytest

from tigrbl_engine_memkv import kv


@pytest.fixture
def store(monkeypatch):
    monkeypatch.setattr(kv, "monotonic", lambda: 0.0)
    return kv.KVStore(max_items=2)


def assert_keys(store, *keys):
    assert store.stats()["size"] == len(keys)
    assert store.keys() == sorted(keys)


def test_updates_at_capacity_preserve_insertion_order(store):
    store.set("z", "first")
    store.set("a", "second")
    assert store.set("z", "updated") == 2
    assert_keys(store, "z", "a")

    assert store.cas("z", 1, "stale") is None
    assert store.get("z") == "updated"
    assert store.cas("z", 2, "current") == 3
    assert store.get_version("z") == 3
    assert store.get("z") == "current"
    assert_keys(store, "z", "a")

    store.set("m", "third")
    assert_keys(store, "a", "m")
    assert store.get("a") == "second"
    assert store.get_version("a") == 1


@pytest.mark.parametrize("oldest_ttl", [None, 60], ids=["mixed", "all-expiring"])
def test_earliest_deadline_takes_priority_over_insertion_order(store, oldest_ttl):
    store.set("oldest", 1, ttl_s=oldest_ttl)
    store.set("next", 2, ttl_s=20)
    store.set("soonest", 3, ttl_s=10)
    assert_keys(store, "oldest", "next")

    store.set("later", 4, ttl_s=30)
    assert_keys(store, "oldest", "later")


def test_removing_last_deadline_restores_insertion_order_eviction(store):
    store.set("first", 1)
    store.set("second", 2, ttl_s=10)
    assert store.cas("second", 1, "permanent") == 2
    store.set("third", 3)

    assert_keys(store, "second", "third")
    assert store.get("second") == "permanent"
    assert store.get_version("second") == 2
