import copy
import random
from collections import deque

import pytest
from dag import NodeId, OrientedGraph, find_cycle_or_toposort


def canonical_cycle(cycle: list[NodeId]) -> list[NodeId]:
    """Циклически сдвигает простой цикл так, чтобы минимальная вершина стояла первой."""
    assert len(cycle) > 0
    min_idx = min(range(len(cycle)), key=cycle.__getitem__)
    return cycle[min_idx:] + cycle[:min_idx]


def assert_valid_toposort(graph: OrientedGraph) -> list[NodeId]:
    """
    Вызывает find_cycle_or_toposort на ациклическом графе и проверяет:
    1) входной граф не был мутирован;
    2) флаг наличия цикла равен False;
    3) результат является точной перестановкой всех вершин графа без дублей;
    4) для каждого ориентированного ребра u -> v позиция u строго меньше позиции v.
    """
    snapshot = copy.deepcopy(graph)
    has_cycle, order = find_cycle_or_toposort(graph)

    assert graph == snapshot, 'Функция не должна изменять входной граф'
    assert has_cycle is False, f'Ожидался DAG без циклов, но найден цикл: {order}'
    assert len(order) == len(graph), (
        'Длина топологической сортировки должна совпадать с числом вершин графа'
    )
    assert len(set(order)) == len(graph), (
        f'В топологической сортировке есть дубликаты: {order}'
    )
    assert set(order) == set(graph.keys()), (
        'Набор вершин в топологической сортировке не совпадает с ключами графа'
    )

    position = {node: idx for idx, node in enumerate(order)}
    for u, neighbors in graph.items():
        for v in neighbors:
            assert position[u] < position[v], (
                f'Нарушен топологический порядок для ребра {u} -> {v}: '
                f'pos[{u}]={position[u]} >= pos[{v}]={position[v]}'
            )
    return order


def assert_valid_cycle(graph: OrientedGraph) -> list[NodeId]:
    """
    Вызывает find_cycle_or_toposort на графе с циклом и проверяет:
    1) входной граф не был мутирован;
    2) флаг наличия цикла равен True;
    3) возвращён непустой простой цикл (без повторяющихся вершин и «хвостов»);
    4) все переходы cycle[i] -> cycle[(i + 1) % k] реально существуют в графе.
    """
    snapshot = copy.deepcopy(graph)
    has_cycle, cycle = find_cycle_or_toposort(graph)

    assert graph == snapshot, 'Функция не должна изменять входной граф'
    assert has_cycle is True, (
        f'Ожидалось обнаружение цикла, но вернулся топсорт: {cycle}'
    )
    assert len(cycle) >= 1, 'Цикл не может быть пустым'
    assert len(cycle) == len(set(cycle)), (
        f'Возвращённый цикл не является простым (содержит повторы): {cycle}'
    )

    for i, u in enumerate(cycle):
        assert u in graph, f'Вершина {u} из цикла отсутствует в графе'
        nxt = cycle[(i + 1) % len(cycle)]
        assert nxt in graph[u], (
            f'В графе отсутствует ориентированное ребро {u} -> {nxt} из цикла {cycle}'
        )
    return cycle


# =====================================================================
# 1. Вырожденные и базовые ациклические графы (DAG)
# =====================================================================


def test_empty_graph() -> None:
    order = assert_valid_toposort({})
    assert order == []


def test_single_isolated_node() -> None:
    order = assert_valid_toposort({1: []})
    assert order == [1]


def test_multiple_isolated_nodes() -> None:
    assert_valid_toposort({1: [], 2: [], 3: [], 4: []})


@pytest.mark.parametrize(
    ('graph', 'expected_unique_order'),
    [
        pytest.param(
            {1: [2], 2: []},
            [1, 2],
            id='single_edge_source_first',
        ),
        pytest.param(
            {2: [], 1: [2]},
            [1, 2],
            id='single_edge_sink_first_in_dict',
        ),
        pytest.param(
            {3: [4], 1: [2], 5: [], 2: [3], 4: [5]},
            [1, 2, 3, 4, 5],
            id='shuffled_keys_hamiltonian_path',
        ),
    ],
)
def test_unique_toposort_paths(
    graph: OrientedGraph,
    expected_unique_order: list[NodeId],
) -> None:
    order = assert_valid_toposort(graph)
    assert order == expected_unique_order


# =====================================================================
# 2. DAG-ловушки (ромбы, перекрёстные/прямые рёбра, кратные рёбра в одну сторону)
# =====================================================================

DAG_TRAP_CASES = [
    pytest.param(
        {1: [2, 3], 2: [3], 3: []},
        id='transitive_triangle_forward_edge',
    ),
    pytest.param(
        {1: [3, 2], 2: [3], 3: []},
        id='transitive_triangle_cross_edge',
    ),
    pytest.param(
        {1: [2, 3], 2: [4], 3: [4], 4: []},
        id='classic_diamond_dag',
    ),
    pytest.param(
        {1: [2, 2, 2], 2: [3, 3], 3: []},
        id='parallel_edges_same_direction_are_not_a_cycle',
    ),
    pytest.param(
        {0: [1, 2, 3, 4], 1: [], 2: [], 3: [], 4: []},
        id='fan_out_single_source',
    ),
    pytest.param(
        {1: [0], 2: [0], 3: [0], 4: [0], 0: []},
        id='fan_in_shared_sink_cross_tree_edges',
    ),
    pytest.param(
        {
            10: [],
            4: [6],
            1: [3, 5],
            2: [4, 6],
            3: [5],
            5: [],
            6: [],
        },
        id='disconnected_dag_multiple_components',
    ),
]


@pytest.mark.parametrize('graph', DAG_TRAP_CASES)
def test_dag_traps_no_false_cycles(graph: OrientedGraph) -> None:
    assert_valid_toposort(graph)


def test_complete_transitive_tournament_dag() -> None:
    """Полный транзитивный турнир (i -> j при i < j): максимум прямых/перекрёстных рёбер и единственный топсорт."""
    n = 15
    nodes = list(range(n))
    rng = random.Random(7)
    shuffled_keys = nodes.copy()
    rng.shuffle(shuffled_keys)

    graph: OrientedGraph = {u: [v for v in range(u + 1, n)] for u in shuffled_keys}
    order = assert_valid_toposort(graph)
    assert order == nodes


# =====================================================================
# 3. Циклические графы: петли, хвосты, ро-графы, циклы в дальних компонентах
# =====================================================================

UNIQUE_CYCLE_CASES = [
    pytest.param(
        {1: [1]},
        [1],
        id='single_node_self_loop',
    ),
    pytest.param(
        {1: [1, 1, 1]},
        [1],
        id='single_node_multiple_self_loops',
    ),
    pytest.param(
        {1: [2], 2: [3], 3: [3]},
        [3],
        id='tail_leading_into_self_loop',
    ),
    pytest.param(
        {1: [2], 2: [1]},
        [1, 2],
        id='two_node_antiparallel_cycle',
    ),
    pytest.param(
        {1: [2], 2: [3], 3: [1]},
        [1, 2, 3],
        id='three_node_simple_cycle',
    ),
    pytest.param(
        {1: [2], 2: [3], 3: [4], 4: [5], 5: [3]},
        [3, 4, 5],
        id='rho_graph_must_exclude_entry_tail',
    ),
    pytest.param(
        {
            1: [4, 2],
            2: [5, 3],
            3: [1],
            4: [5],
            5: [],
        },
        [1, 2, 3],
        id='cycle_with_outgoing_dag_branches',
    ),
    pytest.param(
        {1: [2, 2], 2: [3, 3], 3: [1, 1]},
        [1, 2, 3],
        id='cycle_with_parallel_directed_edges',
    ),
    pytest.param(
        {
            4: [5],
            5: [],
            1: [4, 2],
            2: [5, 1],
        },
        [1, 2],
        id='cycle_pointing_into_already_black_dfs_tree',
    ),
    pytest.param(
        {
            10: [20, 30],
            20: [30],
            30: [],
            100: [],
            1: [2],
            2: [3],
            3: [4],
            4: [2],
        },
        [2, 3, 4],
        id='cycle_in_later_disconnected_component',
    ),
]


@pytest.mark.parametrize(('graph', 'expected_cycle'), UNIQUE_CYCLE_CASES)
def test_unique_cycle_detection_and_exact_extraction(
    graph: OrientedGraph,
    expected_cycle: list[NodeId],
) -> None:
    cycle = assert_valid_cycle(graph)
    assert canonical_cycle(cycle) == canonical_cycle(expected_cycle)


MULTI_CYCLE_CASES = [
    pytest.param(
        {1: [2], 2: [1, 3], 3: [2]},
        id='figure_eight_overlapping_cycles',
    ),
    pytest.param(
        {1: [2, 3], 2: [3, 1], 3: [1, 2]},
        id='complete_bidirectional_k3',
    ),
    pytest.param(
        {1: [2], 2: [3, 1], 3: [4, 1], 4: [1]},
        id='cycle_with_chords',
    ),
    pytest.param(
        {1: [2], 2: [1], 10: [20], 20: [30], 30: [10]},
        id='two_disjoint_cycles',
    ),
]


@pytest.mark.parametrize('graph', MULTI_CYCLE_CASES)
def test_graphs_with_multiple_cycles_return_one_simple_cycle(
    graph: OrientedGraph,
) -> None:
    assert_valid_cycle(graph)


# =====================================================================
# 4. Нетривиальные идентификаторы вершин (0, отрицательные, разреженные)
# =====================================================================


def test_zero_node_id_in_dag_and_cycle() -> None:
    """Проверка, что NodeId = 0 не путается с None при окончании итератора."""
    order = assert_valid_toposort({2: [0], 0: [1], 1: []})
    assert order == [2, 0, 1]

    cycle_loop = assert_valid_cycle({0: [0]})
    assert cycle_loop == [0]

    cycle_pair = assert_valid_cycle({1: [0], 0: [1]})
    assert canonical_cycle(cycle_pair) == [0, 1]


def test_negative_and_sparse_huge_node_ids() -> None:
    dag_graph: OrientedGraph = {
        -(10**9): [0, 10**9],
        0: [10**9],
        10**9: [10**12],
        10**12: [],
    }
    order = assert_valid_toposort(dag_graph)
    assert order == [-(10**9), 0, 10**9, 10**12]

    cyclic_graph: OrientedGraph = {
        -(10**9): [-5],
        -5: [10**12],
        10**12: [-5],
    }
    cycle = assert_valid_cycle(cyclic_graph)
    assert canonical_cycle(cycle) == [-5, 10**12]


# =====================================================================
# 5. Большие графы (проверка линейности и отсутствия RecursionError)
# =====================================================================


def test_large_chain_dag_forward_and_reversed_keys() -> None:
    n = 2_500
    expected = list(range(n))

    forward_graph: OrientedGraph = {i: ([i + 1] if i + 1 < n else []) for i in range(n)}
    assert assert_valid_toposort(forward_graph) == expected

    reversed_keys_graph: OrientedGraph = {
        i: ([i + 1] if i + 1 < n else []) for i in range(n - 1, -1, -1)
    }
    assert assert_valid_toposort(reversed_keys_graph) == expected


def test_large_directed_ring_cycle() -> None:
    n = 2_500
    graph: OrientedGraph = {i: [(i + 1) % n] for i in range(n)}
    cycle = assert_valid_cycle(graph)
    assert len(cycle) == n
    assert canonical_cycle(cycle) == list(range(n))


def test_long_tail_into_small_cycle_no_recursion_error() -> None:
    """Путь из 2500 вершин, упирающийся в треугольный цикл на конце."""
    n = 2_500
    graph: OrientedGraph = {i: [i + 1] for i in range(n - 1)}
    graph[n - 1] = [n - 3]

    cycle = assert_valid_cycle(graph)
    assert canonical_cycle(cycle) == [n - 3, n - 2, n - 1]


# =====================================================================
# 6. Рандомизированный стресс-тест против эталонного алгоритма Кана
# =====================================================================


def _has_cycle_kahn(graph: OrientedGraph) -> bool:
    """Независимая проверка наличия цикла в ориентированном графе через алгоритм Кана."""
    in_degree: dict[NodeId, int] = {u: 0 for u in graph}
    for u, neighbors in graph.items():
        for v in neighbors:
            in_degree[v] += 1

    queue = deque(u for u, deg in in_degree.items() if deg == 0)
    visited_count = 0
    while queue:
        u = queue.popleft()
        visited_count += 1
        for v in graph[u]:
            in_degree[v] -= 1
            if in_degree[v] == 0:
                queue.append(v)

    return visited_count < len(graph)


def test_randomized_stress_against_kahn() -> None:
    rng = random.Random(12345)

    for trial in range(150):
        num_nodes = rng.randint(0, 80)
        nodes = rng.sample(range(-2_000, 2_000), k=num_nodes)

        # Половина итераций гарантированно генерирует DAG (включая плотные и мульти-DAG),
        # вторая половина — произвольные ориентированные мультиграфы (с циклами или без).
        force_dag = trial % 2 == 0
        rank_order = nodes.copy()
        rng.shuffle(rank_order)

        dict_keys = nodes.copy()
        rng.shuffle(dict_keys)
        graph: OrientedGraph = {u: [] for u in dict_keys}

        if num_nodes > 0:
            max_edges = num_nodes * 3
            num_edges = rng.randint(0, max_edges)
            for _ in range(num_edges):
                if force_dag:
                    if num_nodes < 2:
                        break
                    i, j = sorted(rng.sample(range(num_nodes), k=2))
                    u, v = rank_order[i], rank_order[j]
                else:
                    u = rng.choice(nodes)
                    v = rng.choice(nodes)
                graph[u].append(v)

        expected_has_cycle = _has_cycle_kahn(graph)
        if expected_has_cycle:
            assert_valid_cycle(graph)
        else:
            assert_valid_toposort(graph)
