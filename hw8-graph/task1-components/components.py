from collections import deque

type NodeId = int
type Graph = dict[NodeId, list[NodeId]]


def get_graph_components(graph: Graph) -> list[list[NodeId]]:
    if not graph:
        return []

    visited = set()
    components = []
    for start in graph:
        if start in visited:
            continue

        component = []
        queue = deque([start])
        visited.add(start)
        while queue:
            cur_node = queue.popleft()
            component.append(cur_node)
            for node in graph[cur_node]:
                if node not in visited:
                    visited.add(node)
                    queue.append(node)
        components.append(component)
    return components


if __name__ == '__main__':
    graph = {
        1: [1, 3, 5],
        2: [2, 4, 6],
        3: [1, 3, 5],
        4: [2, 6],
        5: [1, 3],
        6: [2, 4],
    }
    components = get_graph_components(graph)

    print(components)
    assert len(components) == 2
