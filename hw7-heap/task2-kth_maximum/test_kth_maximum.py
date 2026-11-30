import os
import random
import sys

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.insert(0, current)
sys.path.insert(0, parent)

import pytest
from kth_maximum import kth_maximum, kth_maximum_heapq

SOLVERS = [
    pytest.param(kth_maximum, id='custom_minheap'),
    pytest.param(kth_maximum_heapq, id='heapq'),
]


# =====================================================================
# 1. Примеры из условия учебного задания
# =====================================================================


@pytest.mark.parametrize('solve', SOLVERS)
def test_kth_maximum_assignment_examples(solve) -> None:
    assert solve([3, 2, 1, 5, 6, 4], 2) == 5
    assert solve([3, 2, 3, 1, 2, 4, 5, 5, 6], 4) == 4


# =====================================================================
# 2. Некорректные входные данные (проверка ValueError)
# =====================================================================


@pytest.mark.parametrize('solve', SOLVERS)
@pytest.mark.parametrize(
    'arr,k',
    [
        ([], 1),
        ([], 0),
        ([1, 2, 3], 0),
        ([1, 2, 3], -2),
        ([1, 2, 3], 4),
        ([42], 2),
    ],
)
def test_invalid_k_raises_value_error(solve, arr: list[int], k: int) -> None:
    with pytest.raises(ValueError, match=r'k должно быть в диапазоне'):
        solve(arr, k)


# =====================================================================
# 3. Тривиальные и краевые случаи
# =====================================================================


@pytest.mark.parametrize('solve', SOLVERS)
def test_single_element(solve) -> None:
    assert solve([42], 1) == 42
    assert solve([-100], 1) == -100


@pytest.mark.parametrize('solve', SOLVERS)
@pytest.mark.parametrize(
    'arr,k,expected',
    [
        ([1, 2], 1, 2),
        ([1, 2], 2, 1),
        ([2, 1], 1, 2),
        ([2, 1], 2, 1),
    ],
)
def test_two_elements(solve, arr: list[int], k: int, expected: int) -> None:
    assert solve(arr, k) == expected


@pytest.mark.parametrize('solve', SOLVERS)
@pytest.mark.parametrize(
    'arr',
    [
        [10, 5, 20, 3, 8],
        [-1, -10, -5, -2],
        [100],
        [5, 4, 3, 2, 1],
        [1, 2, 3, 4, 5],
    ],
)
def test_extreme_k_boundaries(solve, arr: list[int]) -> None:
    assert solve(arr, 1) == max(arr)
    assert solve(arr, len(arr)) == min(arr)


@pytest.mark.parametrize('solve', SOLVERS)
def test_negative_numbers_and_zeros(solve) -> None:
    data = [-5, 0, -10, 15, -2, 0, 7]
    sorted_desc = sorted(data, reverse=True)
    for k in range(1, len(data) + 1):
        assert solve(data, k) == sorted_desc[k - 1]


@pytest.mark.parametrize('solve', SOLVERS)
def test_all_elements_identical(solve) -> None:
    data = [7] * 10
    for k in range(1, len(data) + 1):
        assert solve(data, k) == 7


@pytest.mark.parametrize('solve', SOLVERS)
def test_heavy_duplicates(solve) -> None:
    data = [1, 2, 2, 3, 3, 3, 4]
    sorted_desc = sorted(data, reverse=True)
    for k in range(1, len(data) + 1):
        assert solve(data, k) == sorted_desc[k - 1]


@pytest.mark.parametrize('solve', SOLVERS)
def test_original_array_is_not_mutated(solve) -> None:
    original = [5, 2, 8, 1, 9, 3]
    clone = original.copy()
    _ = solve(original, 3)
    assert original == clone, 'Функция не должна мутировать исходный массив'


# =====================================================================
# 4. Худшие случаи для алгоритма на min-heap размера k
# =====================================================================


@pytest.mark.parametrize('solve', SOLVERS)
def test_worst_case_strictly_ascending_mid_k(solve) -> None:
    """
    Худший случай для min-heap размера k:
    Строго возрастающий массив [1..N] и k = N // 2.
    Каждый из N - k оставшихся элементов строго больше корня min_heap[0],
    поэтому на каждой итерации выполняются замена корня и полный sift_down
    на глубину log2(k) -> суммарно Theta(N log N) операций.
    """
    n = 4000
    k = n // 2
    data = list(range(1, n + 1))
    assert solve(data, k) == n - k + 1
    assert solve(data, 1) == n
    assert solve(data, n) == 1


@pytest.mark.parametrize('solve', SOLVERS)
def test_best_case_strictly_descending(solve) -> None:
    """
    Контрастный (лучший) случай: строго убывающий массив.
    Ни один из оставшихся N - k элементов не превышает min_heap[0],
    поэтому sift_down не вызывается ни разу после построения кучи -> O(N).
    """
    n = 4000
    data = list(range(n, 0, -1))
    assert solve(data, 1) == n
    assert solve(data, n // 2) == n - (n // 2) + 1
    assert solve(data, n) == 1


@pytest.mark.parametrize('solve', SOLVERS)
def test_worst_case_all_identical_large(solve) -> None:
    data = [42] * 3000
    assert solve(data, 1) == 42
    assert solve(data, 1500) == 42
    assert solve(data, 3000) == 42


# =====================================================================
# 5. Стресс-тестирование на случайных данных
# =====================================================================


@pytest.mark.parametrize('solve', SOLVERS)
def test_all_k_on_random_array(solve) -> None:
    rng = random.Random(12345)
    data = [rng.randint(-1000, 1000) for _ in range(100)]
    expected_desc = sorted(data, reverse=True)
    for k in range(1, len(data) + 1):
        assert solve(data, k) == expected_desc[k - 1]


@pytest.mark.parametrize('solve', SOLVERS)
def test_large_random_array_stress(solve) -> None:
    rng = random.Random(54321)
    data = [rng.randint(-100_000, 100_000) for _ in range(5000)]
    expected_desc = sorted(data, reverse=True)
    for k in [1, 2, 10, 50, 500, 2500, 4990, 5000]:
        assert solve(data, k) == expected_desc[k - 1]
