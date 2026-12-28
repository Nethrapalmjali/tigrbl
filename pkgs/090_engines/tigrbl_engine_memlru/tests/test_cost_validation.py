import pytest

from tigrbl_engine_memlru.lru import LRUCache

INVALID_COSTS = [float("nan"), float("inf"), float("-inf"), 0.0, -1.0]


@pytest.mark.parametrize(
    "value", INVALID_COSTS, ids=["nan", "inf", "-inf", "zero", "negative"]
)
@pytest.mark.parametrize("field", ["default_cost", "max_cost"])
def test_invalid_configured_cost(field, value):
    with pytest.raises(ValueError, match=field):
        LRUCache(**{field: value})


@pytest.mark.parametrize(
    "cost", INVALID_COSTS, ids=["nan", "inf", "-inf", "zero", "negative"]
)
def test_invalid_replacement_keeps_entries_and_accounting(cost):
    cache = LRUCache(max_cost=2)
    cache.set("a", "original", cost=1)
    cache.set("b", "second", cost=1)
    before = cache.snapshot()
    before_stats = cache.stats()

    with pytest.raises(ValueError, match="cost"):
        cache.set("a", "replacement", cost=cost)

    assert cache.snapshot() == before
    assert cache.stats() == before_stats

    with pytest.raises(ValueError, match="cost"):
        cache.set("new", "invalid", cost=cost)

    assert cache.snapshot() == before
    assert cache.stats() == before_stats

    cache.set("c", "third", cost=1)
    assert cache.snapshot() == [
        {"key": "b", "value": "second", "cost": 1},
        {"key": "c", "value": "third", "cost": 1},
    ]
    assert cache.stats()["total_cost"] == 2


def test_unbounded_cost_budget_and_positive_default_remain_valid():
    cache = LRUCache(max_items=1, max_cost=None, default_cost=0.5)
    cache.set("a", "original")
    assert cache.get_entry("a") == ("original", 0.5)
    cache.set("b", "replacement", cost=1.25)
    assert cache.get("a") is None
    assert cache.get_entry("b") == ("replacement", 1.25)
    assert cache.stats()["max_cost"] is None
    assert cache.stats()["total_cost"] == 1.25
