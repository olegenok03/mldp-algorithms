from collections.abc import Iterator
from enum import IntEnum

type NodeId = int
type OrientedGraph = dict[NodeId, list[NodeId]]


class NodeColor(IntEnum):
    WHITE = 0
    GRAY = 1
    BLACK = 2


def find_cycle_or_toposort(graph: OrientedGraph) -> tuple[bool, list[NodeId]]:
    if not graph:
        return False, []

    state: dict[NodeId, NodeColor] = {}
    result: list[NodeId] = []

    for start in graph:
        if start in state:
            continue

        stack: list[tuple[NodeId, Iterator[NodeId]]] = [(start, iter(graph[start]))]
        state[start] = NodeColor.GRAY

        while stack:
            cur_node, neighbors = stack[-1]
            next_node = next(neighbors, None)
            if next_node is None:
                stack.pop()
                state[cur_node] = NodeColor.BLACK
                result.append(cur_node)
                continue

            node_color = state.get(next_node, NodeColor.WHITE)
            if node_color == NodeColor.GRAY:
                cycle_start_idx = next(
                    i for i, (u, _) in enumerate(stack) if u == next_node
                )
                cycle = [u for u, _ in stack[cycle_start_idx:]]
                return True, cycle
            if node_color == NodeColor.WHITE:
                state[next_node] = NodeColor.GRAY
                stack.append((next_node, iter(graph[next_node])))

    result.reverse()
    return False, result


if __name__ == '__main__':
    graph = {
        1: [3, 5],
        2: [4, 6],
        3: [5],
        4: [6],
        5: [],
        6: [1],
    }
    _, sorted_graph = find_cycle_or_toposort(graph)
    print(sorted_graph)
