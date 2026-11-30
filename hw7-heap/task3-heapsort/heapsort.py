import os
import sys

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.insert(0, parent)

from makeheap import makeheap, sift_down


def mergesort(arr: list[int]) -> None:
    if len(arr) <= 1:
        return

    aux = [0] * len(arr)

    def _merge(lo: int, mid: int, hi: int) -> None:
        aux[lo : mid + 1] = arr[lo : mid + 1]

        i, j, k = lo, mid + 1, lo

        while i <= mid and j <= hi:
            if arr[j] < aux[i]:
                arr[k] = arr[j]
                j += 1
            else:
                arr[k] = aux[i]
                i += 1
            k += 1

        if i <= mid:
            arr[k : hi + 1] = aux[i : mid + 1]

    width = 1
    n = len(arr)
    while width < n:
        for lo in range(0, n - width, width * 2):
            mid = lo + width - 1
            hi = min(lo + 2 * width - 1, n - 1)
            if arr[mid] > arr[mid + 1]:
                _merge(lo, mid, hi)
        width *= 2


def heapsort(arr: list[int]) -> None:
    is_min_heap = False
    makeheap(arr, is_min_heap)
    for i in range(len(arr) - 1, 0, -1):
        arr[0], arr[i] = arr[i], arr[0]
        sift_down(arr, 0, is_min_heap, i)


if __name__ == '__main__':
    arr = [9, 6, 4, 5, 3, 0, 7, 2, 1, 8]
    sorted_arr = sorted(arr)
    heapsort(arr)
    assert arr == sorted_arr
