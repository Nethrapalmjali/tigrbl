import pytest

from tigrbl_engine_memkv import kv


@pytest.mark.parametrize(
    "delete_first, expected_version",
    [pytest.param(False, 2, id="refresh"), pytest.param(True, 1, id="reinsert")],
)
def test_eviction_skips_stale_deadline(monkeypatch, delete_first, expected_version):
    monkeypatch.setattr(kv, "monotonic", lambda: 0.0)
    store = kv.KVStore(max_items=2)
    store.set("a", "old", ttl_s=1)
    if delete_first:
        store.delete("a")
    store.set("a", "new", ttl_s=100)
    store.set("b", "second", ttl_s=2)
    store.set("c", "third", ttl_s=3)

    assert store.keys() == ["a", "c"]
    assert store.get("a") == "new"
    assert store.get_version("a") == expected_version


def test_eviction_continues_past_deleted_key(monkeypatch):
    monkeypatch.setattr(kv, "monotonic", lambda: 0.0)
    store = kv.KVStore(max_items=1)
    store.set("a", "deleted", ttl_s=1)
    store.delete("a")
    store.set("b", "second", ttl_s=2)
    store.set("c", "third", ttl_s=3)

    assert store.keys() == ["c"]


@pytest.mark.parametrize("initial_ttl", [None, 30], ids=["no-ttl", "removed-ttl"])
def test_capacity_without_live_deadlines(monkeypatch, initial_ttl):
    monkeypatch.setattr(kv, "monotonic", lambda: 0.0)
    store = kv.KVStore(max_items=1)
    store.set("a", 1, ttl_s=initial_ttl)
    store.set("a", 2)
    store.set("b", 3)

    assert store.keys() == ["b"]
    assert store.get("b") == 3
