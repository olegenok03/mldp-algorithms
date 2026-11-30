def sift_up(heap: list[int], index: int, is_min_heap: bool = True) -> None:
    order_func = (lambda a, b: a <= b) if is_min_heap else (lambda a, b: a >= b)
    while index > 0:
        parent_index = (index - 1) // 2
        if order_func(heap[parent_index], heap[index]):
            break
        heap[parent_index], heap[index] = heap[index], heap[parent_index]
        index = parent_index


def sift_down(
    heap: list[int], index: int, is_min_heap: bool = True, max_index: int | None = None
) -> None:
    order_func = (lambda a, b: a <= b) if is_min_heap else (lambda a, b: a >= b)
    max_index = len(heap) if max_index is None else max_index
    while index * 2 + 2 < max_index:
        left_index, right_index = index * 2 + 1, index * 2 + 2
        min_child_index = (
            left_index
            if order_func(heap[left_index], heap[right_index])
            else right_index
        )

        if order_func(heap[index], heap[min_child_index]):
            break
        heap[min_child_index], heap[index] = heap[index], heap[min_child_index]
        index = min_child_index

    left_index = index * 2 + 1
    if left_index == max_index - 1 and not order_func(heap[index], heap[left_index]):
        heap[left_index], heap[index] = heap[index], heap[left_index]


def makeheap_n_log_n(arr: list[int], is_min_heap: bool = True) -> None:
    for i in range(1, len(arr)):
        sift_up(arr, i, is_min_heap)


def makeheap(arr: list[int], is_min_heap: bool = True) -> None:
    for i in range(len(arr) // 2 - 1, -1, -1):
        sift_down(arr, i, is_min_heap)


def is_binary_min_heap(arr: list[int]) -> bool:
    return all(arr[i] >= arr[(i - 1) // 2] for i in range(1, len(arr)))


if __name__ == '__main__':
    arr = [9, 6, 4, 5, 3, 0, 7, 2, 1, 8]
    makeheap_n_log_n(arr)
    print(arr)
    assert is_binary_min_heap(arr)

    arr = [9, 6, 4, 5, 3, 0, 7, 2, 1, 8]
    makeheap(arr)
    print(arr)
    assert is_binary_min_heap(arr)
