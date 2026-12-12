"""Linear Search and Binary Search implementations for SmartBite."""

from typing import Any, Callable, Iterable, List, Optional, TypeVar

T = TypeVar("T")


def linear_search_items(
    items: List[T],
    query: str,
    fields_extractor: Callable[[T], Iterable[str]],
) -> List[T]:
    """Perform a case-insensitive linear search O(N) over a list of items.

    Scans each element sequentially and includes it if all whitespace-separated
    query tokens appear in at least one extracted text field (or the full query
    is a substring across the combined fields).
    """
    cleaned = (query or "").strip().lower()
    if not cleaned:
        return list(items)

    tokens = [tok for tok in cleaned.split() if tok]
    matches: List[T] = []
    for item in items:
        combined = " ".join(str(part or "").lower() for part in fields_extractor(item))
        if all(token in combined for token in tokens):
            matches.append(item)
    return matches


def binary_search_by_id(
    sorted_items: List[T],
    target_id: int,
    id_getter: Callable[[T], int],
) -> Optional[T]:
    """Perform O(log N) binary search for an exact ID on an ID-sorted list."""
    low = 0
    high = len(sorted_items) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_id = id_getter(sorted_items[mid])
        if mid_id == target_id:
            return sorted_items[mid]
        if mid_id < target_id:
            low = mid + 1
        else:
            high = mid - 1
    return None


def binary_search_max_price(
    price_sorted_items: List[T],
    max_price: float,
    price_getter: Callable[[T], float],
) -> List[T]:
    """Return all items with price <= max_price using O(log N) upper-bound binary search.

    Requires `price_sorted_items` to be sorted in ascending order of price
    (for example, via Merge Sort).
    """
    if not price_sorted_items:
        return []

    low = 0
    high = len(price_sorted_items)

    while low < high:
        mid = (low + high) // 2
        if price_getter(price_sorted_items[mid]) <= max_price:
            low = mid + 1
        else:
            high = mid

    return price_sorted_items[:low]
