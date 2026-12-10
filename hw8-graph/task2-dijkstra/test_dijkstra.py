import copy
import math
import random

import pytest
from dijkstra import NodeId, WeightedGraph, dijkstra


def run_and_check_invariants(
    graph: WeightedGraph,
    start: NodeId,
) -> dict[NodeId, float]:
    """
    Вызывает dijkstra(graph, start) и проверяет базовые инварианты ответа:
    1) входной граф не мутирован;
    2) набор ключей ответа в точности совпадает с вершинами графа;
    3) расстояние до start равно 0, все расстояния неотрицательны и не NaN;
    4) выполняется неравенство треугольника d[v] <= d[u] + w(u, v) для всех рёбер.
    """
    snapshot = copy.deepcopy(graph)
    distances = dijkstra(graph, start)

    assert graph == snapshot, 'Функция не должна изменять входной граф'
    assert set(distances.keys()) == set(graph.keys()), (
        'Ключи словаря расстояний должны совпадать с вершинами графа'
    )
    assert distances[start] == 0, 'Расстояние до стартовой вершины должно быть равно 0'

    for node, dist in distances.items():
        assert not math.isnan(dist), f'Расстояние до вершины {node} равно NaN'
        assert dist >= 0, f'Расстояние до вершины {node} отрицательно: {dist}'

    for u, neighbors in graph.items():
        if math.isinf(distances[u]):
            continue
        for v, w in neighbors:
            assert distances[v] <= distances[u] + w + 1e-9, (
                f'Нарушено условие кратчайшего пути на ребре {u} -> {v} (вес {w}): '
                f'd[{v}]={distances[v]} > d[{u}]+w={distances[u] + w}'
            )
    return distances


# =====================================================================
# 1. Валидация входных данных и обработка ошибок (ValueError)
# =====================================================================


def test_empty_graph_raises_value_error() -> None:
    graph: WeightedGraph = {}
    with pytest.raises(ValueError, match='Start node'):
        dijkstra(graph, start=1)
    assert graph == {}


def test_missing_start_node_raises_value_error() -> None:
    graph: WeightedGraph = {1: [(2, 5)], 2: []}
    snapshot = copy.deepcopy(graph)
    with pytest.raises(ValueError, match='Start node'):
        dijkstra(graph, start=99)
    assert graph == snapshot


@pytest.mark.parametrize(
    'bad_graph',
    [
        pytest.param(
            {1: [(2, -1)], 2: []},
            id='negative_edge_from_start',
        ),
        pytest.param(
            {1: [(2, -1e-9)], 2: []},
            id='tiny_negative_float_edge',
        ),
        pytest.param(
            {1: [(1, -5)]},
            id='negative_self_loop',
        ),
        pytest.param(
            {1: [], 10: [(20, -3)], 20: []},
            id='negative_edge_in_unreachable_component',
        ),
        pytest.param(
            {1: [(2, math.nan)], 2: []},
            id='nan_weight',
        ),
    ],
)
def test_invalid_weights_raise_value_error(bad_graph: WeightedGraph) -> None:
    snapshot = copy.deepcopy(bad_graph)
    with pytest.raises(ValueError, match='non-negative'):
        dijkstra(bad_graph, start=1)
    assert bad_graph == snapshot


# =====================================================================
# 2. Вырожденные и базовые случаи (ориентированные и неориентированные)
# =====================================================================

BASIC_CASES = [
    pytest.param(
        {1: []},
        1,
        {1: 0},
        id='single_isolated_node',
    ),
    pytest.param(
        {1: [(1, 7)]},
        1,
        {1: 0},
        id='single_node_positive_self_loop',
    ),
    pytest.param(
        {1: [(1, 0), (1, 0)]},
        1,
        {1: 0},
        id='single_node_zero_self_loops',
    ),
    pytest.param(
        {1: [], 2: [(1, 4)], 3: []},
        1,
        {1: 0, 2: math.inf, 3: math.inf},
        id='incoming_edge_to_start_does_not_make_source_reachable',
    ),
    pytest.param(
        {
            1: [(2, 7), (3, 9), (6, 14)],
            2: [(1, 7), (3, 10), (4, 15)],
            3: [(1, 9), (2, 10), (4, 11), (6, 2)],
            4: [(2, 15), (3, 11), (5, 6)],
            5: [(4, 6), (6, 9)],
            6: [(1, 14), (3, 2), (5, 9)],
            7: [(8, 1)],
            8: [(7, 1)],
        },
        1,
        {1: 0, 2: 7, 3: 9, 4: 20, 5: 20, 6: 11, 7: math.inf, 8: math.inf},
        id='classic_undirected_graph_with_unreachable_component',
    ),
]


@pytest.mark.parametrize(('graph', 'start', 'expected'), BASIC_CASES)
def test_basic_and_degenerate_cases(
    graph: WeightedGraph,
    start: NodeId,
    expected: dict[NodeId, float],
) -> None:
    actual = run_and_check_invariants(graph, start)
    assert actual == expected


# =====================================================================
# 3. Специфические алгоритмические ловушки для Дейкстры
# =====================================================================


def test_many_cheap_hops_beat_single_expensive_direct_edge() -> None:
    """
    Ловит ошибочную фиксацию расстояния в момент первого обнаружения вершины
    (как в BFS): прямой путь 1 -> 5 стоит 100, а путь из 4 рёбер — всего 4.
    """
    graph: WeightedGraph = {
        1: [(5, 100), (2, 1)],
        2: [(3, 1)],
        3: [(4, 1)],
        4: [(5, 1)],
        5: [],
    }
    actual = run_and_check_invariants(graph, start=1)
    assert actual == {1: 0, 2: 1, 3: 2, 4: 3, 5: 4}


def test_cascading_relaxations_and_stale_heap_entries() -> None:
    """
    Вершина 10 релаксируется 4 раза подряд с убывающими оценками 101 -> 52 -> 13 -> 5,
    оставляя 3 устаревшие записи в куче. Проверяет корректное отсечение старых пар.
    """
    graph: WeightedGraph = {
        0: [(1, 1), (2, 2), (3, 3), (4, 4)],
        1: [(10, 100)],
        2: [(10, 50)],
        3: [(10, 10)],
        4: [(10, 1)],
        10: [(20, 2)],
        20: [],
    }
    actual = run_and_check_invariants(graph, start=0)
    assert actual == {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 10: 5, 20: 7}


def test_diamond_chain_no_exponential_blowup_without_lazy_skip() -> None:
    """
    Цепочка из 30 треугольников: в каждом блоке прямое ребро u_i -> u_{i+1} весит 10,
    а обход u_i -> m_i -> u_{i+1} весит 1 + 1 = 2.
    Без проверки `if cur_dist > distances[cur_node]: continue` устаревшие записи
    вызывают экспоненциальное размножение релаксаций Omega(2^K).
    """
    blocks = 30
    graph: WeightedGraph = {}
    for i in range(blocks):
        u = 2 * i
        mid = 2 * i + 1
        nxt = 2 * i + 2
        graph[u] = [(nxt, 10), (mid, 1)]
        graph[mid] = [(nxt, 1)]
    graph[2 * blocks] = []

    actual = run_and_check_invariants(graph, start=0)
    for i in range(blocks + 1):
        assert actual[2 * i] == 2 * i
    for i in range(blocks):
        assert actual[2 * i + 1] == 2 * i + 1


def test_zero_weight_cycles_and_paths_do_not_loop_infinitely() -> None:
    """
    Двусторонние циклы и петли нулевого веса.
    Ловит нестрогое неравенство `new_dist <= distances[neighbor]`, ведущее к зависанию.
    """
    graph: WeightedGraph = {
        1: [(2, 0), (1, 0)],
        2: [(1, 0), (3, 0), (2, 0)],
        3: [(2, 0), (1, 0), (4, 5)],
        4: [(3, 0)],
    }
    actual = run_and_check_invariants(graph, start=1)
    assert actual == {1: 0, 2: 0, 3: 0, 4: 5}


def test_multigraph_parallel_edges_and_self_loops() -> None:
    """Из кратных рёбер между одними и теми же вершинами выбирается минимальный вес."""
    graph: WeightedGraph = {
        1: [(1, 3), (2, 15), (2, 4), (2, 9)],
        2: [(2, 0), (3, 20), (3, 6), (3, 6)],
        3: [],
    }
    actual = run_and_check_invariants(graph, start=1)
    assert actual == {1: 0, 2: 4, 3: 10}


def test_equal_distance_ties_and_multiple_shortest_paths() -> None:
    """Несколько разных вершин в куче с одинаковым расстоянием и равные пути."""
    graph: WeightedGraph = {
        0: [(-5, 3), (5, 3), (1, 3)],
        -5: [(10, 4)],
        5: [(10, 4)],
        1: [(10, 4)],
        10: [],
    }
    actual = run_and_check_invariants(graph, start=0)
    assert actual == {0: 0, -5: 3, 5: 3, 1: 3, 10: 7}


# =====================================================================
# 4. Типы весов (float, math.inf, огромные int) и особые NodeId
# =====================================================================


def test_float_weights_and_infinite_weight_edges() -> None:
    graph: WeightedGraph = {
        0: [(1, 0.1), (2, 0.5), (3, math.inf)],
        1: [(2, 0.2)],
        2: [(4, math.inf)],
        3: [],
        4: [],
    }
    actual = run_and_check_invariants(graph, start=0)
    assert actual[0] == 0
    assert actual[1] == pytest.approx(0.1)
    assert actual[2] == pytest.approx(0.3)
    assert math.isinf(actual[3])
    assert math.isinf(actual[4])


def test_huge_integer_weights_exceeding_common_magic_inf_constants() -> None:
    """
    Веса порядка 10**15 ловят реализации, использующие магическую константу
    вроде INF = 10**9 или 10**12 вместо math.inf, а также проверяют точность int.
    """
    w = 10**15 + 7
    graph: WeightedGraph = {
        -(10**9): [(0, w)],
        0: [(10**12, w)],
        10**12: [],
        42: [],
    }
    actual = run_and_check_invariants(graph, start=-(10**9))
    assert actual[-(10**9)] == 0
    assert actual[0] == w
    assert actual[10**12] == 2 * w
    assert isinstance(actual[10**12], int)
    assert math.isinf(actual[42])


# =====================================================================
# 5. Большие графы (проверка масштабируемости O((V + E) log V))
# =====================================================================


def test_large_weighted_chain_and_shortcuts() -> None:
    n = 5_000
    graph: WeightedGraph = {i: [] for i in range(n)}
    for i in range(n - 1):
        graph[i].append((i + 1, 2))
        if i + 10 < n:
            # Шорткат через 10 вершин ценой 15 (выгоднее, чем 10 * 2 = 20)
            graph[i].append((i + 10, 15))

    actual = run_and_check_invariants(graph, start=0)
    assert actual[0] == 0
    # 4999 = 499 * 10 + 9 -> 499 * 15 + 9 * 2 = 7485 + 18 = 7503
    assert actual[n - 1] == 499 * 15 + 9 * 2


# =====================================================================
# 6. Рандомизированный стресс-тест против эталонного Беллмана–Форда
# =====================================================================


def _reference_bellman_ford(
    graph: WeightedGraph,
    start: NodeId,
) -> dict[NodeId, float]:
    """Независимый эталонный расчёт кратчайших путей алгоритмом Беллмана–Форда за O(V * E)."""
    dist: dict[NodeId, float] = {u: math.inf for u in graph}
    dist[start] = 0

    for _ in range(len(graph) - 1):
        updated = False
        for u, neighbors in graph.items():
            if math.isinf(dist[u]):
                continue
            for v, w in neighbors:
                if dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    updated = True
        if not updated:
            break
    return dist


def test_randomized_stress_against_bellman_ford() -> None:
    rng = random.Random(2026)

    for _ in range(100):
        num_nodes = rng.randint(1, 60)
        nodes = rng.sample(range(-1_000, 1_000), k=num_nodes)
        graph: WeightedGraph = {u: [] for u in nodes}

        num_edges = rng.randint(0, num_nodes * 3)
        for _ in range(num_edges):
            u = rng.choice(nodes)
            v = rng.choice(nodes)
            # Включаем нулевые веса, обычные веса и петли/кратные рёбра
            w = 0 if rng.random() < 0.15 else rng.randint(1, 100)
            graph[u].append((v, w))

        start = rng.choice(nodes)
        expected = _reference_bellman_ford(graph, start)
        actual = run_and_check_invariants(graph, start)
        assert actual == expected
