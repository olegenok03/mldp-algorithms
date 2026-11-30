import os
import sys

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.insert(0, parent)

from heapq import heapify, heapreplace

from makeheap import makeheap, sift_down


def kth_maximum(arr: list[int], k: int) -> int:
    if not 1 <= k <= len(arr):
        raise ValueError(f'k должно быть в диапазоне [1, {len(arr)}], получено {k}')
    min_heap = arr[:k]
    makeheap(min_heap)
    for i in range(k, len(arr)):
        val = arr[i]
        if min_heap[0] < val:
            min_heap[0] = val
            sift_down(min_heap, 0)
    return min_heap[0]


def kth_maximum_heapq(arr: list[int], k: int) -> int:
    if not 1 <= k <= len(arr):
        raise ValueError(f'k должно быть в диапазоне [1, {len(arr)}], получено {k}')
    min_heap = arr[:k]
    heapify(min_heap)
    for i in range(k, len(arr)):
        val = arr[i]
        if min_heap[0] < val:
            heapreplace(min_heap, val)
    return min_heap[0]


if __name__ == '__main__':
    assert kth_maximum([3, 2, 1, 5, 6, 4], 2) == 5
    assert kth_maximum([3, 2, 3, 1, 2, 4, 5, 5, 6], 4) == 4

    assert kth_maximum_heapq([3, 2, 1, 5, 6, 4], 2) == 5
    assert kth_maximum_heapq([3, 2, 3, 1, 2, 4, 5, 5, 6], 4) == 4
