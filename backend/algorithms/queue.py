"""FIFO Linked-List Queue for SmartBite incoming order processing."""

from typing import Callable, Generic, List, Optional, TypeVar

T = TypeVar("T")


class QueueNode(Generic[T]):
    """Singly linked-list node storing a queued payload."""

    def __init__(self, data: T) -> None:
        self.data: T = data
        self.next: Optional["QueueNode[T]"] = None


class LinkedListQueue(Generic[T]):
    """First-In-First-Out (FIFO) Queue backed by a singly linked list.

    Provides O(1) enqueue at the tail and O(1) dequeue at the head.
    """

    def __init__(self) -> None:
        self._head: Optional[QueueNode[T]] = None
        self._tail: Optional[QueueNode[T]] = None
        self._size: int = 0

    def is_empty(self) -> bool:
        """Return True when the queue contains no elements."""
        return self._head is None

    def enqueue(self, item: T) -> None:
        """Append an item to the back (tail) of the queue in O(1) time."""
        node = QueueNode(item)
        if self._tail is None:
            self._head = node
            self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1

    def dequeue(self) -> Optional[T]:
        """Remove and return the front (head) item in O(1) time, or None if empty."""
        if self._head is None:
            return None
        removed = self._head
        self._head = self._head.next
        if self._head is None:
            self._tail = None
        removed.next = None
        self._size -= 1
        return removed.data

    def peek(self) -> Optional[T]:
        """Inspect the front item without removing it in O(1) time."""
        return self._head.data if self._head is not None else None

    def to_list(self) -> List[T]:
        """Return all queued items from front to back in O(N) time."""
        result: List[T] = []
        current = self._head
        while current is not None:
            result.append(current.data)
            current = current.next
        return result

    def remove_where(self, predicate: Callable[[T], bool]) -> bool:
        """Remove the first node matching `predicate`. Returns True if removed."""
        prev: Optional[QueueNode[T]] = None
        current = self._head
        while current is not None:
            if predicate(current.data):
                if prev is None:
                    self._head = current.next
                else:
                    prev.next = current.next
                if current is self._tail:
                    self._tail = prev
                self._size -= 1
                return True
            prev = current
            current = current.next
        return False

    def clear(self) -> None:
        """Reset the queue to empty."""
        self._head = None
        self._tail = None
        self._size = 0

    def __len__(self) -> int:
        return self._size
