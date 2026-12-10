import copy
import random

import pytest
from components import Graph, NodeId, get_graph_components


def normalize(components: list[list[NodeId]]) -> list[list[NodeId]]:
    """Канонизирует список компонент без потери дубликатов (в отличие от set)."""
    return sorted(sorted(component) for component in components)


def assert_components_match(
    graph: Graph,
    expected: list[list[NodeId]],
) -> None:
    """
    Вызывает get_graph_components и проверяет:
    1) входной граф не был мутирован;
    2) нет пустых компонент и дубликатов вершин;
    3) объединение компонент совпадает с множеством вершин графа;
    4) разбиение совпадает с ожидаемым (с точностью до порядка).
    """
    snapshot = copy.deepcopy(graph)
    actual = get_graph_components(graph)

    assert graph == snapshot, 'Функция не должна изменять входной граф'
    for component in actual:
        assert len(component) > 0, 'В ответе не должно быть пустых компонент'
        assert len(component) == len(set(component)), (
            f'Обнаружены дубликаты вершин внутри компоненты: {component}'
        )

    all_nodes = [node for component in actual for node in component]
    assert len(all_nodes) == len(graph), (
        'Суммарное число вершин в компонентах не совпадает с числом вершин графа'
    )
    assert set(all_nodes) == set(graph.keys()), (
        'Набор вершин в ответе не совпадает с ключами графа'
    )
    assert normalize(actual) == normalize(expected)


def build_undirected_graph(
    nodes: list[NodeId],
    edges: list[tuple[NodeId, NodeId]],
) -> Graph:
    """Строит корректный список смежности неориентированного графа (включая петли и кратные рёбра)."""
    graph: Graph = {node: [] for node in nodes}
    for u, v in edges:
        graph[u].append(v)
        if u != v:
            graph[v].append(u)
        else:
            # Петля: достаточно одного вхождения u в список смежности u
            pass
    return graph


# =====================================================================
# 1. Вырожденные и базовые краевые случаи
# =====================================================================

DEGENERATE_AND_BASIC_CASES = [
    pytest.param(
        {},
        [],
        id='empty_graph',
    ),
    pytest.param(
        {1: []},
        [[1]],
        id='single_isolated_node',
    ),
    pytest.param(
        {1: [1]},
        [[1]],
        id='single_node_with_self_loop',
    ),
    pytest.param(
        {1: [1, 1, 1]},
        [[1]],
        id='single_node_with_multiple_self_loops',
    ),
    pytest.param(
        {1: [], 2: [], 3: [], 4: []},
        [[1], [2], [3], [4]],
        id='multiple_isolated_nodes',
    ),
    pytest.param(
        {1: [1], 2: [], 3: [3, 3]},
        [[1], [2], [3]],
        id='isolated_nodes_with_self_loops',
    ),
    pytest.param(
        {1: [2], 2: [1]},
        [[1, 2]],
        id='two_connected_nodes',
    ),
    pytest.param(
        {
            1: [3, 5],
            2: [4, 6],
            3: [1, 5],
            4: [2, 6],
            5: [1, 3],
            6: [2, 4],
        },
        [[1, 3, 5], [2, 4, 6]],
        id='two_disjoint_triangles',
    ),
]


@pytest.mark.parametrize(('graph', 'expected'), DEGENERATE_AND_BASIC_CASES)
def test_degenerate_and_basic_cases(
    graph: Graph,
    expected: list[list[NodeId]],
) -> None:
    assert_components_match(graph, expected)


# =====================================================================
# 2. Мультиграфы (кратные рёбра и их комбинации с петлями)
# =====================================================================

MULTIGRAPH_CASES = [
    pytest.param(
        {1: [2, 2, 2], 2: [1, 1, 1]},
        [[1, 2]],
        id='parallel_edges_between_two_nodes',
    ),
    pytest.param(
        {
            1: [1, 2, 2, 3],
            2: [1, 1, 2, 3, 3],
            3: [1, 2, 2, 3],
        },
        [[1, 2, 3]],
        id='triangle_with_parallel_edges_and_loops',
    ),
    pytest.param(
        {
            1: [1, 3, 3, 5],
            2: [2, 4, 6, 6],
            3: [1, 1, 3, 5],
            4: [2, 6],
            5: [1, 3],
            6: [2, 2, 4],
        },
        [[1, 3, 5], [2, 4, 6]],
        id='multiple_components_with_loops_and_parallel_edges',
    ),
]


@pytest.mark.parametrize(('graph', 'expected'), MULTIGRAPH_CASES)
def test_multigraphs_and_self_loops(
    graph: Graph,
    expected: list[list[NodeId]],
) -> None:
    assert_components_match(graph, expected)


# =====================================================================
# 3. Нетривиальные идентификаторы вершин (0, отрицательные, разреженные)
# =====================================================================

SPECIAL_ID_CASES = [
    pytest.param(
        {0: []},
        [[0]],
        id='zero_id_isolated',
    ),
    pytest.param(
        {0: [1], 1: [0], 2: []},
        [[0, 1], [2]],
        id='zero_id_connected',
    ),
    pytest.param(
        {-1: [-2], -2: [-1, -3], -3: [-2], -100: []},
        [[-1, -2, -3], [-100]],
        id='negative_ids',
    ),
    pytest.param(
        {
            -(10**9): [0, 10**9],
            0: [-(10**9)],
            10**9: [-(10**9)],
            10**12: [],
        },
        [[-(10**9), 0, 10**9], [10**12]],
        id='sparse_huge_ids_no_memory_blowup',
    ),
]


@pytest.mark.parametrize(('graph', 'expected'), SPECIAL_ID_CASES)
def test_special_node_ids(
    graph: Graph,
    expected: list[list[NodeId]],
) -> None:
    assert_components_match(graph, expected)


# =====================================================================
# 4. Топологии-ловушки: двудольные графы, звёзды, цепи, мосты, «зоопарк»
# =====================================================================


def test_complete_bipartite_graphs() -> None:
    """
    В полном двудольном графе K_{n, m} все вершины одной доли ведут
    в одни и те же вершины другой доли (проверка отсутствия повторного
    добавления в очередь на одном слое обхода).
    """
    left = [1, 2, 3, 4]
    right = [10, 20, 30, 40, 50]
    edges = [(u, v) for u in left for v in right]
    graph = build_undirected_graph(left + right, edges)

    assert_components_match(graph, [left + right])


def test_disconnected_bipartite_components() -> None:
    """Два отдельных двудольных подграфа («ромба» K_{2, 2})."""
    graph = build_undirected_graph(
        nodes=[1, 2, 3, 4, 5, 6, 7, 8],
        edges=[
            (1, 3),
            (1, 4),
            (2, 3),
            (2, 4),
            (5, 7),
            (5, 8),
            (6, 7),
            (6, 8),
        ],
    )
    assert_components_match(graph, [[1, 2, 3, 4], [5, 6, 7, 8]])


def test_star_graph_center_first_and_leaf_first() -> None:
    """Звезда K_{1, N}: старт обхода с центра и старт обхода с листа."""
    leaves = list(range(1, 21))
    center = 0
    edges = [(center, leaf) for leaf in leaves]

    graph_center_first = build_undirected_graph([center, *leaves], edges)
    assert_components_match(graph_center_first, [[center, *leaves]])

    graph_leaf_first = build_undirected_graph([*leaves, center], edges)
    assert_components_match(graph_leaf_first, [[center, *leaves]])


def test_path_started_from_middle_key() -> None:
    """Цепь 1-2-3-4-5, но первый ключ в словаре — вершина 3 из середины."""
    nodes_middle_first = [3, 1, 5, 2, 4]
    edges = [(1, 2), (2, 3), (3, 4), (4, 5)]
    graph = build_undirected_graph(nodes_middle_first, edges)

    assert_components_match(graph, [[1, 2, 3, 4, 5]])


def test_complete_graph_k8() -> None:
    """Полный граф K_8: максимальная плотность рёбер без дублей."""
    nodes = list(range(8))
    edges = [(u, v) for i, u in enumerate(nodes) for v in nodes[i + 1 :]]
    graph = build_undirected_graph(nodes, edges)

    assert_components_match(graph, [nodes])


def test_barbell_with_and_without_bridge() -> None:
    """«Гантель»: два треугольника, соединённые одним ребром-мостом, и без него."""
    nodes = [1, 2, 3, 4, 5, 6]
    cluster_edges = [(1, 2), (2, 3), (3, 1), (4, 5), (5, 6), (6, 4)]

    with_bridge = build_undirected_graph(nodes, [*cluster_edges, (3, 4)])
    assert_components_match(with_bridge, [[1, 2, 3, 4, 5, 6]])

    without_bridge = build_undirected_graph(nodes, cluster_edges)
    assert_components_match(without_bridge, [[1, 2, 3], [4, 5, 6]])


def test_cactus_articulation_point() -> None:
    """Два цикла, сцепленные через одну общую вершину (точку сочленения)."""
    nodes = [1, 2, 3, 4, 5]
    edges = [(1, 2), (2, 3), (3, 1), (3, 4), (4, 5), (5, 3)]
    graph = build_undirected_graph(nodes, edges)

    assert_components_match(graph, [[1, 2, 3, 4, 5]])


def test_interleaved_mixed_zoo_graph() -> None:
    """
    Смешанный граф с перемешанным порядком ключей и неотсортированными соседями:
    - изолированная вершина (10);
    - вершина с петлёй (20);
    - дерево (1, 4, 7, 9);
    - цикл с кратными рёбрами (-5, 0, 5).
    """
    graph: Graph = {
        7: [4],
        -5: [5, 0, 5],
        10: [],
        1: [4],
        20: [20],
        0: [5, -5],
        4: [9, 1, 7],
        5: [-5, 0, -5],
        9: [4],
    }
    expected = [
        [10],
        [20],
        [1, 4, 7, 9],
        [-5, 0, 5],
    ]
    assert_components_match(graph, expected)


# =====================================================================
# 5. Большие графы (проверка линейности и отсутствия RecursionError)
# =====================================================================


def test_large_chain_no_recursion_error() -> None:
    """Цепь («бамбук») длиной 2500 > стандартного sys.getrecursionlimit()."""
    n = 2_500
    nodes = list(range(n))
    edges = [(i, i + 1) for i in range(n - 1)]
    graph = build_undirected_graph(nodes, edges)

    assert_components_match(graph, [nodes])


def test_large_ring_no_recursion_error() -> None:
    """Кольцо C_2500 на 2500 вершинах."""
    n = 2_500
    nodes = list(range(n))
    edges = [(i, (i + 1) % n) for i in range(n)]
    graph = build_undirected_graph(nodes, edges)

    assert_components_match(graph, [nodes])


def test_large_star_and_many_small_components() -> None:
    """Большая звезда на 1500 листьев + 500 отдельных пар и изолированных вершин."""
    star_nodes = list(range(1_501))
    star_edges = [(0, i) for i in range(1, 1_501)]

    pair_nodes = list(range(2_000, 2_600))
    pair_edges = [(i, i + 1) for i in range(2_000, 2_600, 2)]

    isolated_nodes = list(range(3_000, 3_200))

    graph = build_undirected_graph(
        [*star_nodes, *pair_nodes, *isolated_nodes],
        [*star_edges, *pair_edges],
    )
    expected = [
        star_nodes,
        *[[i, i + 1] for i in range(2_000, 2_600, 2)],
        *[[i] for i in isolated_nodes],
    ]
    assert_components_match(graph, expected)


# =====================================================================
# 6. Рандомизированный стресс-тест против эталонного DSU (Union-Find)
# =====================================================================


def _reference_components_dsu(graph: Graph) -> list[list[NodeId]]:
    """Независимый эталонный поиск компонент связности через систему непересекающихся множеств."""
    parent: dict[NodeId, NodeId] = {u: u for u in graph}

    def find(x: NodeId) -> NodeId:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, neighbors in graph.items():
        for v in neighbors:
            ru, rv = find(u), find(v)
            if ru != rv:
                parent[ru] = rv

    groups: dict[NodeId, list[NodeId]] = {}
    for u in graph:
        groups.setdefault(find(u), []).append(u)
    return list(groups.values())


def test_randomized_stress_against_dsu() -> None:
    rng = random.Random(42)
    for _ in range(100):
        num_nodes = rng.randint(0, 120)
        nodes = rng.sample(range(-5_000, 5_000), k=num_nodes)
        graph: Graph = {node: [] for node in nodes}

        if nodes:
            num_edges = rng.randint(0, num_nodes * 2)
            for _ in range(num_edges):
                u = rng.choice(nodes)
                v = rng.choice(nodes)
                graph[u].append(v)
                if u != v:
                    graph[v].append(u)

        expected = _reference_components_dsu(graph)
        assert_components_match(graph, expected)
