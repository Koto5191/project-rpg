#!/usr/bin/env python3
"""Independent graph-structure validation by removal tests and iterative DFS."""

import csv
import sys
from collections import defaultdict, deque


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def components(nodes, edges, removed_node=None, removed_edge=None):
    adjacency = defaultdict(list)
    for index, (first, second) in enumerate(edges):
        if index == removed_edge or removed_node in (first, second):
            continue
        adjacency[first].append(second); adjacency[second].append(first)
    unseen = {node for node in nodes if node != removed_node}
    parts = []
    while unseen:
        start = min(unseen); queue = deque([start]); unseen.remove(start)
        part = []
        while queue:
            node = queue.popleft(); part.append(node)
            for neighbor in adjacency[node]:
                if neighbor in unseen:
                    unseen.remove(neighbor); queue.append(neighbor)
        parts.append(sorted(part))
    return sorted(parts, key=min)


def main():
    faces = []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    groups = defaultdict(list)
    for index, pair in enumerate(read_csv("priority409-pair-adjacent-relation.csv")):
        for side in ("first", "second"):
            edge = set(map(int, pair[f"{side}_edge"].split("-")))
            adjacent = int(pair[f"{side}_adjacent_face"])
            assert edge <= set(faces[int(pair["face"])])
            assert edge <= set(faces[adjacent])
            groups[tuple(sorted((int(pair["face"]), adjacent)))].append(
                f"{index}:{side}:{pair[f'{side}_point']}:{pair[f'{side}_edge']}")
    edge_data = [(pair[0], pair[1], len(groups[pair]),
                  ";".join(groups[pair])) for pair in sorted(groups)]
    pairs = [(first, second) for first, second, _, _ in edge_data]
    nodes = sorted({node for pair in pairs for node in pair})
    base_components = components(nodes, pairs)
    component_index = {}
    for index, part in enumerate(base_components, 1):
        for node in part:
            component_index[node] = index
    bridges = {index for index, pair in enumerate(pairs)
               if len(components(nodes, pairs, removed_edge=index))
               > len(base_components)}
    articulations = set()
    separated_map = {}
    for node in nodes:
        parts = [part for part in components(nodes, pairs, removed_node=node)
                 if component_index[part[0]] == component_index[node]]
        if len(parts) > 1:
            articulations.add(node); separated_map[node] = parts
    # Iterative DFS for edge-stack biconnected components.
    adjacency = defaultdict(list)
    for index, (first, second) in enumerate(pairs):
        adjacency[first].append((second, index))
        adjacency[second].append((first, index))
    for values in adjacency.values():
        values.sort()
    discovery = {}; low = {}; parent = {}; parent_edge = {}
    edge_stack = []; biconnected = []; timer = 0
    for root in nodes:
        if root in discovery:
            continue
        timer += 1; discovery[root] = low[root] = timer
        parent[root] = None
        stack = [(root, iter(adjacency[root]))]
        while stack:
            node, iterator = stack[-1]
            advanced = False
            for neighbor, index in iterator:
                if index == parent_edge.get(node):
                    continue
                if neighbor not in discovery:
                    parent[neighbor] = node; parent_edge[neighbor] = index
                    timer += 1
                    discovery[neighbor] = low[neighbor] = timer
                    edge_stack.append(index)
                    stack.append((neighbor, iter(adjacency[neighbor])))
                    advanced = True
                    break
                if discovery[neighbor] < discovery[node]:
                    edge_stack.append(index)
                    low[node] = min(low[node], discovery[neighbor])
            if advanced:
                continue
            stack.pop()
            if parent[node] is not None:
                ancestor = parent[node]
                if low[node] >= discovery[ancestor]:
                    component = []
                    while True:
                        item = edge_stack.pop(); component.append(item)
                        if item == parent_edge[node]:
                            break
                    biconnected.append(component)
                low[ancestor] = min(low[ancestor], low[node])
    component_rows = []
    for index, part in enumerate(base_components, 1):
        part_set = set(part)
        component_edges = [edge for edge in edge_data if edge[0] in part_set]
        cycle_rank = len(component_edges) - len(part) + 1
        component_rows.append({
            "component_index": str(index), "faces": str(len(part)),
            "simple_edges": str(len(component_edges)),
            "has_cycle": str(int(cycle_rank > 0)),
            "cycle_rank": str(cycle_rank),
            "bridges": str(sum(1 for item in bridges
                               if pairs[item][0] in part_set)),
            "articulation_points": str(sum(node in articulations
                                           for node in part)),
        })
    bridge_rows = [{
        "component_index": str(component_index[pairs[index][0]]),
        "face_a": str(pairs[index][0]), "face_b": str(pairs[index][1]),
        "connection_count": str(edge_data[index][2]),
        "connection_records": edge_data[index][3],
    } for index in sorted(bridges, key=lambda item: pairs[item])]
    if not bridge_rows:
        bridge_rows = [{"component_index": "", "face_a": "", "face_b": "",
                        "connection_count": "", "connection_records": ""}]
    articulation_rows = [{
        "component_index": str(component_index[node]), "face": str(node),
        "separated_components": str(len(separated_map[node])),
        "separated_sizes": ";".join(str(len(part))
                                    for part in separated_map[node]),
        "separated_faces": "|".join(";".join(map(str, part))
                                    for part in separated_map[node]),
    } for node in sorted(articulations)]
    if not articulation_rows:
        articulation_rows = [{"component_index": "", "face": "",
                              "separated_components": "",
                              "separated_sizes": "", "separated_faces": ""}]
    normalized = []
    for component in biconnected:
        component_nodes = sorted({node for index in component
                                  for node in pairs[index]})
        normalized.append((min(component_nodes), component_nodes,
                           sorted(component)))
    biconnected_rows = [{
        "biconnected_index": str(index),
        "component_index": str(component_index[component_nodes[0]]),
        "faces": str(len(component_nodes)),
        "simple_edges": str(len(component)),
        "face_list": ";".join(map(str, component_nodes)),
        "edge_list": ";".join(
            f"{pairs[item][0]}-{pairs[item][1]}:{edge_data[item][2]}"
            for item in component),
    } for index, (_, component_nodes, component)
        in enumerate(sorted(normalized), 1)]
    classified = [{
        "component_index": str(component_index[edge[0]]),
        "face_a": str(edge[0]), "face_b": str(edge[1]),
        "connection_count": str(edge[2]),
        "bridge": str(int(index in bridges)),
        "connection_records": edge[3],
    } for index, edge in enumerate(edge_data)]
    summary = [{
        "components": str(len(component_rows)),
        "cycle_rank_total": str(sum(int(row["cycle_rank"])
                                    for row in component_rows)),
        "bridges": str(len(bridges)),
        "articulation_points": str(len(articulations)),
        "biconnected_components": str(len(biconnected_rows)),
        "simple_edges": str(len(pairs)),
    }]

    def compare(name, wanted):
        actual = read_csv(name)
        wanted_keys = [tuple(sorted(row.items())) for row in wanted]
        actual_keys = [tuple(sorted(row.items())) for row in actual]
        missing = len(set(wanted_keys) - set(actual_keys))
        extra = len(set(actual_keys) - set(wanted_keys))
        mismatches = sum(a != b for a, b in zip(wanted, actual))
        duplicates = len(actual_keys) - len(set(actual_keys))
        print(name, "missing", missing, "extra", extra,
              "mismatches", mismatches, "duplicate_rows", duplicates)
        return bool(missing or extra or mismatches or duplicates
                    or len(wanted) != len(actual))

    failed = compare("priority409-graph-structure-components.csv", component_rows)
    failed |= compare("priority409-graph-bridges.csv", bridge_rows)
    failed |= compare("priority409-graph-articulations.csv", articulation_rows)
    failed |= compare("priority409-graph-biconnected.csv", biconnected_rows)
    failed |= compare("priority409-graph-edge-classification.csv", classified)
    failed |= compare("priority409-graph-structure-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
