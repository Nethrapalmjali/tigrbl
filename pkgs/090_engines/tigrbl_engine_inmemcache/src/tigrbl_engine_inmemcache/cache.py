from __future__ import annotations

import heapq
from collections import OrderedDict
from dataclasses import dataclass
from threading import RLock
from time import monotonic
from typing import Any


@dataclass(frozen=True)
class _Entry:
    value: Any
    expires_at: float | None


class InMemCache:
    def __init__(
        self,
        *,
        namespace: str = "default",
        max_items: int = 100_000,
        default_ttl_s: float | None = None,
    ) -> None:
        if max_items <= 0:
            raise ValueError("max_items must be > 0")
        self.namespace = namespace
        self.max_items = max_items
        self.default_ttl_s = default_ttl_s
        self._lock = RLock()
        self._ordered: OrderedDict[str, _Entry] = OrderedDict()
        self._deadlines: list[tuple[float, str]] = []

    def _now(self) -> float:
        return monotonic()

    @staticmethod
    def _is_expired(entry: _Entry, now: float) -> bool:
        return entry.expires_at is not None and entry.expires_at <= now

    def _evict_expired_front(self, now: float) -> None:
        for _ in range(16):
            if not self._ordered:
                return
            key = next(iter(self._ordered))
            entry = self._ordered[key]
            if not self._is_expired(entry, now):
                return
            self._ordered.popitem(last=False)

    def _make_room(self, now: float) -> None:
        # Recency and expiry are independent. Stop as soon as capacity is met.
        while len(self._ordered) > self.max_items:
            if not self._deadlines or self._deadlines[0][0] > now:
                self._ordered.popitem(last=False)
                continue
            deadline, key = heapq.heappop(self._deadlines)
            entry = self._ordered.get(key)
            # A refresh or reinsertion may have superseded this deadline.
            if entry is not None and entry.expires_at == deadline:
                del self._ordered[key]

        # Bound stale records from overwrites, deletes, and ordinary LRU eviction.
        # Rebuild only after enough churn to amortize the cost.
        if len(self._deadlines) > 2 * len(self._ordered) + 64:
            self._deadlines = [
                (entry.expires_at, key)
                for key, entry in self._ordered.items()
                if entry.expires_at is not None
            ]
            heapq.heapify(self._deadlines)

    def get(self, key: str, default: Any = None) -> Any:
        now = self._now()
        with self._lock:
            self._evict_expired_front(now)
            entry = self._ordered.get(key)
            if entry is None:
                return default
            if self._is_expired(entry, now):
                self._ordered.pop(key, None)
                return default
            self._ordered.move_to_end(key, last=True)
            return entry.value

    def set(self, key: str, value: Any, *, ttl_s: float | None = None) -> None:
        now = self._now()
        with self._lock:
            self._evict_expired_front(now)
            ttl = self.default_ttl_s if ttl_s is None else ttl_s
            expires_at = now + ttl if ttl is not None and ttl > 0 else None
            self._ordered[key] = _Entry(value=value, expires_at=expires_at)
            self._ordered.move_to_end(key, last=True)
            if expires_at is not None:
                heapq.heappush(self._deadlines, (expires_at, key))
            self._make_room(now)

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._ordered.pop(key, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._ordered.clear()
            self._deadlines.clear()
