#!/usr/bin/env python3
"""Independent block-cut and bridge-contraction validation."""

import csv
import sys
from collections import Counter, defaultdict, deque


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def components(nodes, pairs, removed_node=None, removed_edge=None):
    adjacency = defaultdict(list)
    for index, (first, second) in enumerate(pairs):
        if index == removed_edge or removed_node in (first, second):
            continue
        adjacency[first].append(second); adjacency[second].append(first)
    unseen = {node for node in nodes if node != removed_node}; parts = []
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
    base = components(nodes, pairs)
    component_index = {}
    for index, part in enumerate(base, 1):
        for node in part:
            component_index[node] = index
    bridges = {index for index in range(len(pairs))
               if len(components(nodes, pairs, removed_edge=index)) > len(base)}
    articulations = []
    for node in nodes:
        parts = [part for part in components(nodes, pairs, removed_node=node)
                 if component_index[part[0]] == component_index[node]]
        if len(parts) > 1:
            articulations.append(node)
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
        timer += 1; discovery[root] = low[root] = timer; parent[root] = None
        stack = [(root, iter(adjacency[root]))]
        while stack:
            node, iterator = stack[-1]; advanced = False
            for neighbor, index in iterator:
                if index == parent_edge.get(node):
                    continue
                if neighbor not in discovery:
                    parent[neighbor] = node; parent_edge[neighbor] = index
                    timer += 1; discovery[neighbor] = low[neighbor] = timer
                    edge_stack.append(index)
                    stack.append((neighbor, iter(adjacency[neighbor])))
                    advanced = True; break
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
    normalized = []
    for component in biconnected:
        component_nodes = sorted({node for index in component
                                  for node in pairs[index]})
        normalized.append((min(component_nodes), component_nodes,
                           sorted(component)))
    normalized.sort()
    membership_rows = []
    for face in articulations:
        items = [index + 1 for index, (_, component_nodes, _)
                 in enumerate(normalized) if face in component_nodes]
        membership_rows.append({
            "face": str(face), "block_count": str(len(items)),
            "blocks": ";".join(map(str, items)),
        })
    block_rows = []; connections = []
    for index, (_, component_nodes, component) in enumerate(normalized, 1):
        connected = [face for face in articulations
                     if face in component_nodes]
        block_rows.append({
            "biconnected_index": str(index),
            "component_index": str(component_index[component_nodes[0]]),
            "faces": str(len(component_nodes)),
            "simple_edges": str(len(component)),
            "articulation_count": str(len(connected)),
            "articulation_faces": ";".join(map(str, connected)),
        })
        for face in connected:
            connections.append({
                "biconnected_index": str(index), "face": str(face),
                "component_index": str(component_index[component_nodes[0]]),
            })
    remaining_pairs = [pair for index, pair in enumerate(pairs)
                       if index not in bridges]
    contracted = components(nodes, remaining_pairs)
    contracted_index = {}; component_rows = []
    for index, part in enumerate(contracted, 1):
        for node in part:
            contracted_index[node] = index
        part_set = set(part)
        internal = [edge for edge_index, edge in enumerate(edge_data)
                    if edge[0] in part_set and edge_index not in bridges]
        original = sorted({component_index[node] for node in part})
        distribution = Counter(edge[2] for edge in internal)
        component_rows.append({
            "contracted_index": str(index), "faces": str(len(part)),
            "simple_edges": str(len(internal)),
            "original_components": ";".join(map(str, original)),
            "connection_count_distribution": ";".join(
                f"{count}:{distribution[count]}"
                for count in sorted(distribution)),
            "face_list": ";".join(map(str, part)),
        })
    bridge_rows = [{
        "component_index": str(component_index[pairs[index][0]]),
        "face_a": str(pairs[index][0]), "face_b": str(pairs[index][1]),
        "contracted_a": str(contracted_index[pairs[index][0]]),
        "contracted_b": str(contracted_index[pairs[index][1]]),
        "connection_count": str(edge_data[index][2]),
        "connection_records": edge_data[index][3],
    } for index in sorted(bridges, key=lambda item: pairs[item])]
    distribution = Counter(edge[2] for edge in edge_data)
    summary = [{
        "blocks": str(len(normalized)),
        "articulation_points": str(len(articulations)),
        "block_cut_connections": str(len(connections)),
        "bridges": str(len(bridges)),
        "contracted_components": str(len(component_rows)),
        "connection_count_distribution": ";".join(
            f"{count}:{distribution[count]}" for count in sorted(distribution)),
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

    failed = compare("priority409-block-cut-articulations.csv", membership_rows)
    failed |= compare("priority409-block-cut-blocks.csv", block_rows)
    failed |= compare("priority409-block-cut-connections.csv", connections)
    failed |= compare("priority409-bridge-contracted-components.csv",
                      component_rows)
    failed |= compare("priority409-bridge-contracted-edges.csv", bridge_rows)
    failed |= compare("priority409-block-cut-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
