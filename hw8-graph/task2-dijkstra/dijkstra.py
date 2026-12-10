import heapq
import math

type NodeId = int
type Weight = int | float
type WeightedGraph = dict[NodeId, list[tuple[NodeId, Weight]]]


def dijkstra(graph: WeightedGraph, start: NodeId) -> dict[NodeId, float]:
    if start not in graph:
        raise ValueError(f'Start node {start} is not in graph')

    for neighbors in graph.values():
        for _, weight in neighbors:
            if weight < 0 or math.isnan(weight):
                raise ValueError(
                    f'Dijkstra algorithm requires non-negative weights, got {weight}'
                )

    distances: dict[NodeId, float] = {node: math.inf for node in graph}
    distances[start] = 0
    heap: list[tuple[float, NodeId]] = [(0, start)]

    while heap:
        cur_dist, cur_node = heapq.heappop(heap)
        if cur_dist > distances[cur_node]:
            continue

        for neighbor, weight in graph[cur_node]:
            new_dist = cur_dist + weight
            if new_dist < distances[neighbor]:
                distances[neighbor] = new_dist
                heapq.heappush(heap, (new_dist, neighbor))

    return distances


if __name__ == '__main__':
    sample_graph: WeightedGraph = {
        1: [(2, 7), (3, 9), (6, 14)],
        2: [(1, 7), (3, 10), (4, 15)],
        3: [(1, 9), (2, 10), (4, 11), (6, 2)],
        4: [(2, 15), (3, 11), (5, 6)],
        5: [(4, 6), (6, 9)],
        6: [(1, 14), (3, 2), (5, 9)],
        7: [],
    }
    shortest_distances = dijkstra(sample_graph, start=1)
    print(shortest_distances)
    assert shortest_distances == {
        1: 0,
        2: 7,
        3: 9,
        4: 20,
        5: 20,
        6: 11,
        7: math.inf,
    }
