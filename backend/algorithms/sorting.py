"""Merge Sort implementation for deterministic O(N log N) menu sorting."""

from typing import Any, Callable, List, TypeVar

T = TypeVar("T")


def merge_sort(
    items: List[T],
    key_fn: Callable[[T], Any],
    reverse: bool = False,
) -> List[T]:
    """Sort `items` stably in O(N log N) time using recursive Merge Sort.

    Avoids Python's built-in Timsort so the DSA sorting module runs directly
    in the application's menu sorting and price-prep pipelines.
    """
    n = len(items)
    if n <= 1:
        return list(items)

    mid = n // 2
    left = merge_sort(items[:mid], key_fn=key_fn, reverse=reverse)
    right = merge_sort(items[mid:], key_fn=key_fn, reverse=reverse)
    return _merge(left, right, key_fn=key_fn, reverse=reverse)


def _merge(
    left: List[T],
    right: List[T],
    key_fn: Callable[[T], Any],
    reverse: bool,
) -> List[T]:
    """Merge two sorted sublists while preserving stability."""
    merged: List[T] = []
    i = 0
    j = 0
    len_l = len(left)
    len_r = len(right)

    while i < len_l and j < len_r:
        left_key = key_fn(left[i])
        right_key = key_fn(right[j])
        take_left = left_key >= right_key if reverse else left_key <= right_key
        if take_left:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    while i < len_l:
        merged.append(left[i])
        i += 1

    while j < len_r:
        merged.append(right[j])
        j += 1

    return merged
