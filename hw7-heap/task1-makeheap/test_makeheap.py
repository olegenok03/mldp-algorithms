import os
import random
import sys
import time
from collections import Counter

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.insert(0, parent)

import pytest
from makeheap import is_binary_min_heap, makeheap, makeheap_n_log_n

BUILDERS = [
    pytest.param(makeheap_n_log_n, id='makeheap_n_log_n'),
    pytest.param(makeheap, id='makeheap'),
]


def assert_valid_min_heap_permutation(arr: list[int], original: list[int]) -> None:
    """Проверяет, что arr — корректная min-куча и является перестановкой original."""
    assert is_binary_min_heap(arr), f'Нарушено свойство min-heap: {arr}'
    assert len(arr) == len(original)
    assert Counter(arr) == Counter(original), 'Состав элементов изменился'


# =====================================================================
# 1. Тесты валидатора is_binary_min_heap
# =====================================================================


@pytest.mark.parametrize(
    'valid_heap',
    [
        [],
        [1],
        [1, 2],
        [1, 3, 2],
        [0, 1, 2, 3, 4, 5, 6],
        [5, 5, 5, 5, 5],
        [-10, -5, -3, 0, 2, -3, 10],
    ],
)
def test_is_binary_min_heap_accepts_valid_heaps(valid_heap: list[int]) -> None:
    assert is_binary_min_heap(valid_heap) is True


@pytest.mark.parametrize(
    'invalid_heap',
    [
        [2, 1],
        [1, 2, 0],
        [1, 3, 2, 0],
        [0, 1, 2, 3, 4, 5, 1],
        [0, 5, 2, 6, 4, 3, 7],
    ],
)
def test_is_binary_min_heap_rejects_invalid_heaps(invalid_heap: list[int]) -> None:
    assert is_binary_min_heap(invalid_heap) is False


# =====================================================================
# 2. Корректность построения min-heap на базовых и краевых случаях
# =====================================================================

EDGE_AND_BASIC_CASES = [
    pytest.param([], id='empty'),
    pytest.param([42], id='single'),
    pytest.param([1, 2], id='two_sorted'),
    pytest.param([2, 1], id='two_reversed'),
    pytest.param([1, 2, 3], id='three_sorted'),
    pytest.param([3, 2, 1], id='three_reversed'),
    pytest.param([2, 3, 1], id='three_min_right'),
    pytest.param([1, 2, 3, 4, 5, 6, 7], id='already_sorted'),
    pytest.param([10, 9, 8, 7, 6, 5, 4, 3, 2, 1], id='reversed'),
    pytest.param([7, 7, 7, 7, 7, 7], id='all_equal'),
    pytest.param([-5, 0, 5, -10, 100, -2, -100], id='negatives_and_zero'),
    pytest.param([3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5], id='duplicates'),
    pytest.param([9, 6, 4, 5, 3, 0, 7, 2, 1, 8], id='sample_from_script'),
    pytest.param([1, 100, 2, 99, 3, 98, 4, 97, 5, 96], id='zigzag'),
]


@pytest.mark.parametrize('build_heap', BUILDERS)
@pytest.mark.parametrize('data', EDGE_AND_BASIC_CASES)
def test_makeheap_edge_and_basic_cases(build_heap, data: list[int]) -> None:
    arr = data.copy()
    result = build_heap(arr)
    assert result is None, 'Функция должна изменять массив in-place и возвращать None'
    assert_valid_min_heap_permutation(arr, data)


# =====================================================================
# 3. Граничные размеры кучи вокруг степеней двойки (2^k - 1, 2^k, 2^k + 1)
#    Проверяют полное дерево, узел с одним левым ребёнком и переход уровня.
# =====================================================================


@pytest.mark.parametrize('build_heap', BUILDERS)
@pytest.mark.parametrize(
    'n', [1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65]
)
def test_makeheap_power_of_two_boundaries(build_heap, n: int) -> None:
    reversed_data = list(range(n, 0, -1))
    arr_rev = reversed_data.copy()
    build_heap(arr_rev)
    assert_valid_min_heap_permutation(arr_rev, reversed_data)
    assert arr_rev[0] == 1

    rng = random.Random(n)
    random_data = [rng.randint(-50, 50) for _ in range(n)]
    arr_rnd = random_data.copy()
    build_heap(arr_rnd)
    assert_valid_min_heap_permutation(arr_rnd, random_data)
    assert arr_rnd[0] == min(random_data)


# =====================================================================
# 4. Стресс-тест на множестве случайных массивов
# =====================================================================


@pytest.mark.parametrize('build_heap', BUILDERS)
def test_makeheap_randomized_stress(build_heap) -> None:
    rng = random.Random(42)
    for trial in range(100):
        size = rng.randint(0, 300) if trial < 60 else rng.randint(301, 5_000)
        upper = 5 if trial % 3 == 0 else 10_000
        data = [rng.randint(-upper, upper) for _ in range(size)]
        arr = data.copy()
        build_heap(arr)
        assert_valid_min_heap_permutation(arr, data)
        if arr:
            assert arr[0] == min(data)


# =====================================================================
# 5. Сравнение времени выполнения O(N log N) и O(N) с выводом в консоль
# =====================================================================


def _measure_seconds(func, data: list[int], repeats: int = 3) -> float:
    best = float('inf')
    for _ in range(repeats):
        arr = data.copy()
        start = time.perf_counter()
        func(arr)
        elapsed = time.perf_counter() - start
        assert_valid_min_heap_permutation(arr, data)
        best = min(best, elapsed)
    return best


def test_benchmark_makeheap_faster_than_n_log_n(capsys) -> None:
    """
    Сравнивает время работы makeheap_n_log_n (O(N log N)) и makeheap (O(N))
    на случайных и обратно отсортированных массивах и печатает сводную таблицу.
    """
    rng = random.Random(123)
    scenarios = [
        ('Случайный', 10_000, [rng.randint(0, 1_000_000) for _ in range(10_000)]),
        ('Случайный', 50_000, [rng.randint(0, 1_000_000) for _ in range(50_000)]),
        ('Случайный', 100_000, [rng.randint(0, 1_000_000) for _ in range(100_000)]),
        ('Обратно отсорт.', 10_000, list(range(10_000, 0, -1))),
        ('Обратно отсорт.', 50_000, list(range(50_000, 0, -1))),
        ('Обратно отсорт.', 100_000, list(range(100_000, 0, -1))),
    ]

    rows: list[tuple[str, int, float, float, float, float, float]] = []
    for label, size, data in scenarios:
        t_nlogn = _measure_seconds(makeheap_n_log_n, data, repeats=3)
        t_linear = _measure_seconds(makeheap, data, repeats=3)
        us_nlogn = (t_nlogn / size) * 1_000_000
        us_linear = (t_linear / size) * 1_000_000
        speedup = t_nlogn / max(t_linear, 1e-9)
        rows.append((label, size, t_nlogn, us_nlogn, t_linear, us_linear, speedup))

    with capsys.disabled():
        print('\n')
        print('Сравнение makeheap_n_log_n (O(N log N)) vs makeheap (O(N)):')
        print(
            f'{"Сценарий":<16} | {"N":>7} | {"O(N log N), с":>13} | {"мкс/эл":>7} | '
            f'{"O(N), с":>10} | {"мкс/эл":>7} | {"Ускорение":>9}'
        )
        print('-' * 86)
        for label, size, t_nlogn, us_nlogn, t_linear, us_linear, speedup in rows:
            print(
                f'{label:<16} | {size:>7} | {t_nlogn:>13.6f} | {us_nlogn:>7.2f} | '
                f'{t_linear:>10.6f} | {us_linear:>7.2f} | {speedup:>8.2f}x'
            )

    # На обратно отсортированном массиве makeheap_n_log_n деградирует в Theta(N log N),
    # тогда как makeheap гарантированно работает за Theta(N): ускорение растёт с ростом N.
    # На случайном массиве оба метода имеют линейное матожидание числа обменов,
    # поэтому достаточно проверить корректность и положительное время замера.
    _, _, t_nlogn_rnd, _, t_linear_rnd, _, _ = rows[2]
    _, _, _, _, _, _, speedup_rev_10k = rows[3]
    _, _, t_nlogn_rev, _, t_linear_rev, _, speedup_rev_100k = rows[5]
    assert t_nlogn_rnd > 0 and t_linear_rnd > 0
    assert t_linear_rev < t_nlogn_rev
    assert t_nlogn_rev / max(t_linear_rev, 1e-9) > 2.0
    assert speedup_rev_100k > speedup_rev_10k
