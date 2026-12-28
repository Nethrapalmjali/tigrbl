import pytest

from tigrbl_engine_memqueue import queuehub


def test_priority_ties_preserve_insertion_order(monkeypatch):
    monkeypatch.setattr(queuehub, "monotonic", lambda: 10.0)
    q = queuehub.QueueHub(mode="priority")
    q.put("jobs", {"id": 1}, priority=5)
    q.put("jobs", {"id": 2}, priority=5)
    q.put("jobs", {"id": 3}, priority=1)

    assert q.drain("jobs") == [{"id": 3}, {"id": 1}, {"id": 2}]


@pytest.mark.parametrize("mode, expected", [("fifo", [1, 2, 3]), ("lifo", [3, 2, 1])])
def test_deque_modes_ignore_priority(mode, expected):
    q = queuehub.QueueHub(mode=mode)
    q.put("jobs", 1, priority=5)
    q.put("jobs", 2, priority=1)
    q.put("jobs", 3, priority=5)

    assert q.drain("jobs") == expected
