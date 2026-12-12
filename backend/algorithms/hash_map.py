"""Separate-Chaining Hash Map for O(1) average-case ID and code lookups."""

from typing import Generic, List, Optional, Tuple, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class HashMap(Generic[K, V]):
    """Custom Hash Map using separate chaining and dynamic resizing.

    Used by SmartBite for O(1) average lookup of food items by ID and orders
    by order_code (e.g., SB-1001).
    """

    def __init__(self, initial_capacity: int = 31) -> None:
        self._capacity: int = max(7, initial_capacity)
        self._buckets: List[List[Tuple[K, V]]] = [[] for _ in range(self._capacity)]
        self._size: int = 0

    def _bucket_index(self, key: K) -> int:
        """Compute a non-negative bucket index for `key`."""
        return (hash(key) & 0x7FFFFFFF) % self._capacity

    def _rehash(self, new_capacity: int) -> None:
        """Double bucket table capacity when load factor exceeds 0.75."""
        old_buckets = self._buckets
        self._capacity = new_capacity
        self._buckets = [[] for _ in range(self._capacity)]
        self._size = 0
        for bucket in old_buckets:
            for k, v in bucket:
                self.put(k, v)

    def put(self, key: K, value: V) -> None:
        """Insert or update `key -> value` in average O(1) time."""
        if (self._size + 1) / self._capacity > 0.75:
            self._rehash(self._capacity * 2 + 1)

        idx = self._bucket_index(key)
        bucket = self._buckets[idx]
        for pos, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                bucket[pos] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1

    def get(self, key: K, default: Optional[V] = None) -> Optional[V]:
        """Retrieve value for `key` in average O(1) time, or `default` if absent."""
        idx = self._bucket_index(key)
        for existing_key, existing_value in self._buckets[idx]:
            if existing_key == key:
                return existing_value
        return default

    def delete(self, key: K) -> bool:
        """Remove `key` from the hash map. Returns True if found and deleted."""
        idx = self._bucket_index(key)
        bucket = self._buckets[idx]
        for pos, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                bucket.pop(pos)
                self._size -= 1
                return True
        return False

    def contains(self, key: K) -> bool:
        """Return True if `key` exists in the map."""
        idx = self._bucket_index(key)
        return any(existing_key == key for existing_key, _ in self._buckets[idx])

    def clear(self) -> None:
        """Remove all entries from the map."""
        self._buckets = [[] for _ in range(self._capacity)]
        self._size = 0

    def values(self) -> List[V]:
        """Return all stored values."""
        return [v for bucket in self._buckets for _, v in bucket]

    def keys(self) -> List[K]:
        """Return all stored keys."""
        return [k for bucket in self._buckets for k, _ in bucket]

    def __len__(self) -> int:
        return self._size
