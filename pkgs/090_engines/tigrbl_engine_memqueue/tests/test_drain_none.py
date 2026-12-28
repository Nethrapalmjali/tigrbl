import pytest

from tigrbl_engine_memqueue.queuehub import QueueHub


@pytest.mark.parametrize(
    ("mode", "expected"),
    [("fifo", [1, None, 3]), ("lifo", [3, None, 1]), ("priority", [None, 3, 1])],
)
def test_drain_preserves_none(mode, expected):
    queue = QueueHub(mode=mode)
    for priority, item in [(3, 1), (1, None), (2, 3)]:
        assert queue.put("jobs", item, priority=priority)

    assert queue.drain("jobs") == expected
    assert queue.size("jobs") == 0
    assert queue.drain("jobs") == []


def test_drain_counts_none_toward_limit():
    queue = QueueHub()
    for item in (1, None, 3):
        assert queue.put("jobs", item)

    assert queue.drain("jobs", max_items=0) == []
    assert queue.drain("jobs", max_items=2) == [1, None]
    assert queue.drain("jobs") == [3]
