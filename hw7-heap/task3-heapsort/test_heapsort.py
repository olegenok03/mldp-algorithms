import os
import random
import sys
import time

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.insert(0, current)
sys.path.insert(0, parent)

import pytest
from heapsort import heapsort, mergesort

SORTERS = [
    pytest.param(heapsort, id='heapsort'),
    pytest.param(mergesort, id='mergesort'),
]


# =====================================================================
# 1. Базовые и краевые случаи
# =====================================================================

EDGE_AND_BASIC_CASES = [
    pytest.param([], id='empty'),
    pytest.param([42], id='single'),
    pytest.param([1, 2], id='two_sorted'),
    pytest.param([2, 1], id='two_reversed'),
    pytest.param([1, 2, 3, 4, 5], id='already_sorted'),
    pytest.param([5, 4, 3, 2, 1], id='reversed'),
    pytest.param([7, 7, 7, 7, 7], id='all_equal'),
    pytest.param([-5, 0, 5, -10, 100, -2, -100], id='negatives_and_zero'),
    pytest.param([3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5], id='duplicates'),
    pytest.param([9, 6, 4, 5, 3, 0, 7, 2, 1, 8], id='sample_from_script'),
    pytest.param([1, 100, 2, 99, 3, 98, 4, 97, 5, 96], id='zigzag'),
]


@pytest.mark.parametrize('sort_fn', SORTERS)
@pytest.mark.parametrize('data', EDGE_AND_BASIC_CASES)
def test_sort_edge_and_basic_cases(sort_fn, data: list[int]) -> None:
    arr = data.copy()
    result = sort_fn(arr)
    assert result is None, 'Сортировка должна работать in-place и возвращать None'
    assert arr == sorted(data)


# =====================================================================
# 2. Граничные размеры вокруг степеней двойки (2^k - 1, 2^k, 2^k + 1)
# =====================================================================


@pytest.mark.parametrize('sort_fn', SORTERS)
@pytest.mark.parametrize(
    'n', [1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65]
)
def test_sort_power_of_two_boundaries(sort_fn, n: int) -> None:
    reversed_data = list(range(n, 0, -1))
    arr_rev = reversed_data.copy()
    sort_fn(arr_rev)
    assert arr_rev == list(range(1, n + 1))

    rng = random.Random(n)
    random_data = [rng.randint(-500, 500) for _ in range(n)]
    arr_rnd = random_data.copy()
    sort_fn(arr_rnd)
    assert arr_rnd == sorted(random_data)


# =====================================================================
# 3. Стресс-тест на случайных массивах разного размера
# =====================================================================


@pytest.mark.parametrize('sort_fn', SORTERS)
def test_sort_randomized_stress(sort_fn) -> None:
    rng = random.Random(42)
    for trial in range(100):
        size = rng.randint(0, 300) if trial < 60 else rng.randint(301, 5_000)
        upper = 5 if trial % 3 == 0 else 10_000
        data = [rng.randint(-upper, upper) for _ in range(size)]
        arr = data.copy()
        sort_fn(arr)
        assert arr == sorted(data)


# =====================================================================
# 4. Экспериментальное сравнение: heapsort vs mergesort vs sorted()
# =====================================================================


def _measure_inplace(sort_fn, data: list[int], repeats: int = 3) -> float:
    expected = sorted(data)
    best = float('inf')
    for _ in range(repeats):
        arr = data.copy()
        start = time.perf_counter()
        sort_fn(arr)
        elapsed = time.perf_counter() - start
        assert arr == expected
        best = min(best, elapsed)
    return best


def _measure_sorted(data: list[int], repeats: int = 3) -> float:
    expected = sorted(data)
    best = float('inf')
    for _ in range(repeats):
        arr = data.copy()
        start = time.perf_counter()
        res = sorted(arr)
        elapsed = time.perf_counter() - start
        assert res == expected
        best = min(best, elapsed)
    return best


def test_benchmark_heapsort_vs_mergesort_vs_sorted(capsys) -> None:
    """
    Сравнивает время работы heapsort, mergesort и встроенной sorted()
    на случайных, отсортированных, обратно отсортированных данных и дубликатах.
    """
    rng = random.Random(123)
    scenarios = [
        ('Случайный', 10_000, [rng.randint(0, 1_000_000) for _ in range(10_000)]),
        ('Случайный', 50_000, [rng.randint(0, 1_000_000) for _ in range(50_000)]),
        ('Случайный', 100_000, [rng.randint(0, 1_000_000) for _ in range(100_000)]),
        ('Отсортированный', 50_000, list(range(50_000))),
        ('Обратно отсорт.', 50_000, list(range(50_000, 0, -1))),
        ('Много дублик.', 50_000, [rng.randint(0, 20) for _ in range(50_000)]),
    ]

    rows: list[tuple[str, int, float, float, float]] = []
    for label, size, data in scenarios:
        t_heap = _measure_inplace(heapsort, data, repeats=3)
        t_merge = _measure_inplace(mergesort, data, repeats=3)
        t_sorted = _measure_sorted(data, repeats=3)
        rows.append((label, size, t_heap, t_merge, t_sorted))

    with capsys.disabled():
        print('\n')
        print('Сравнение heapsort vs mergesort vs sorted():')
        print(
            f'{"Сценарий":<16} | {"N":>7} | {"heapsort, с":>11} | '
            f'{"mergesort, с":>12} | {"sorted(), с":>11} | {"heap/merge":>10} | {"heap/sorted":>11}'
        )
        print('-' * 94)
        for label, size, t_heap, t_merge, t_sorted in rows:
            ratio_m = t_heap / max(t_merge, 1e-9)
            ratio_s = t_heap / max(t_sorted, 1e-9)
            print(
                f'{label:<16} | {size:>7} | {t_heap:>11.6f} | '
                f'{t_merge:>12.6f} | {t_sorted:>11.6f} | {ratio_m:>9.2f}x | {ratio_s:>10.2f}x'
            )

    # На большом случайном массиве встроенный C-реализованный Timsort быстрее Python-циклов
    _, _, t_heap_100k, _, t_sorted_100k = rows[2]
    assert t_sorted_100k < t_heap_100k
