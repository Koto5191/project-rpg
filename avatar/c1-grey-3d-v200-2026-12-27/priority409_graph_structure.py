#!/usr/bin/env python3
"""Record simple-graph bridges, articulations, cycles, and biconnected components."""

import csv
import sys
from collections import defaultdict, deque

sys.setrecursionlimit(10000)


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(name, rows):
    with open(name, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main():
    edge_rows = read_csv("priority409-simple-graph-edges.csv")
    edges = [(int(row["face_a"]), int(row["face_b"]),
              int(row["connection_count"]), row["connection_records"])
             for row in edge_rows]
    adjacency = defaultdict(list)
    for index, (first, second, _, _) in enumerate(edges):
        adjacency[first].append((second, index))
        adjacency[second].append((first, index))
    for values in adjacency.values():
        values.sort()
    discovery = {}; low = {}; parent_edge = {}; parent = {}
    bridges = set(); articulations = set(); biconnected = []
    edge_stack = []; timer = 0

    def visit(node):
        nonlocal timer
        timer += 1; discovery[node] = low[node] = timer
        children = 0
        for neighbor, index in adjacency[node]:
            if index == parent_edge.get(node):
                continue
            if neighbor not in discovery:
                parent[neighbor] = node; parent_edge[neighbor] = index
                children += 1; edge_stack.append(index)
                visit(neighbor)
                low[node] = min(low[node], low[neighbor])
                if low[neighbor] > discovery[node]:
                    bridges.add(index)
                if parent.get(node) is None and children > 1:
                    articulations.add(node)
                if parent.get(node) is not None and low[neighbor] >= discovery[node]:
                    articulations.add(node)
                if low[neighbor] >= discovery[node]:
                    component = []
                    while True:
                        item = edge_stack.pop(); component.append(item)
                        if item == index:
                            break
                    biconnected.append(component)
            elif discovery[neighbor] < discovery[node]:
                edge_stack.append(index)
                low[node] = min(low[node], discovery[neighbor])

    for node in sorted(adjacency):
        if node not in discovery:
            parent[node] = None; visit(node)

    unseen = set(adjacency); components = []
    while unseen:
        start = min(unseen); queue = deque([start]); unseen.remove(start)
        nodes = []
        while queue:
            node = queue.popleft(); nodes.append(node)
            for neighbor, _ in adjacency[node]:
                if neighbor in unseen:
                    unseen.remove(neighbor); queue.append(neighbor)
        components.append(sorted(nodes))
    components.sort(key=min)
    component_index = {}
    component_rows = []
    for index, nodes in enumerate(components, 1):
        for node in nodes:
            component_index[node] = index
        component_edges = [edge for edge in edges if edge[0] in set(nodes)]
        cycle_rank = len(component_edges) - len(nodes) + 1
        component_rows.append({
            "component_index": index, "faces": len(nodes),
            "simple_edges": len(component_edges),
            "has_cycle": int(cycle_rank > 0), "cycle_rank": cycle_rank,
            "bridges": sum(1 for item in bridges
                           if edges[item][0] in set(nodes)),
            "articulation_points": sum(node in articulations for node in nodes),
        })
    write_csv("priority409-graph-structure-components.csv", component_rows)
    bridge_rows = [{
        "component_index": component_index[edges[index][0]],
        "face_a": edges[index][0], "face_b": edges[index][1],
        "connection_count": edges[index][2],
        "connection_records": edges[index][3],
    } for index in sorted(bridges, key=lambda item: edges[item][:2])]
    if not bridge_rows:
        bridge_rows = [{"component_index": "", "face_a": "", "face_b": "",
                        "connection_count": "", "connection_records": ""}]
    write_csv("priority409-graph-bridges.csv", bridge_rows)

    def separated(node):
        remaining = [item for item in adjacency if item != node]
        unseen_local = set(remaining); parts = []
        while unseen_local:
            start = min(unseen_local); queue = deque([start])
            unseen_local.remove(start); part = []
            while queue:
                current = queue.popleft(); part.append(current)
                for neighbor, _ in adjacency[current]:
                    if neighbor != node and neighbor in unseen_local:
                        unseen_local.remove(neighbor); queue.append(neighbor)
            parts.append(sorted(part))
        return sorted(parts, key=min)

    articulation_rows = []
    for node in sorted(articulations):
        parts = [part for part in separated(node)
                 if component_index[part[0]] == component_index[node]]
        articulation_rows.append({
            "component_index": component_index[node], "face": node,
            "separated_components": len(parts),
            "separated_sizes": ";".join(str(len(part)) for part in parts),
            "separated_faces": "|".join(
                ";".join(map(str, part)) for part in parts),
        })
    if not articulation_rows:
        articulation_rows = [{"component_index": "", "face": "",
                              "separated_components": "",
                              "separated_sizes": "", "separated_faces": ""}]
    write_csv("priority409-graph-articulations.csv", articulation_rows)
    biconnected_rows = []
    normalized = []
    for component in biconnected:
        nodes = sorted({node for index in component
                        for node in edges[index][:2]})
        normalized.append((min(nodes), nodes, sorted(component)))
    for index, (_, nodes, component) in enumerate(sorted(normalized), 1):
        biconnected_rows.append({
            "biconnected_index": index,
            "component_index": component_index[nodes[0]],
            "faces": len(nodes), "simple_edges": len(component),
            "face_list": ";".join(map(str, nodes)),
            "edge_list": ";".join(
                f"{edges[item][0]}-{edges[item][1]}:{edges[item][2]}"
                for item in component),
        })
    write_csv("priority409-graph-biconnected.csv", biconnected_rows)
    classified = []
    for index, edge in enumerate(edges):
        classified.append({
            "component_index": component_index[edge[0]],
            "face_a": edge[0], "face_b": edge[1],
            "connection_count": edge[2], "bridge": int(index in bridges),
            "connection_records": edge[3],
        })
    write_csv("priority409-graph-edge-classification.csv", classified)
    summary = [{
        "components": len(component_rows),
        "cycle_rank_total": sum(row["cycle_rank"] for row in component_rows),
        "bridges": len(bridges), "articulation_points": len(articulations),
        "biconnected_components": len(biconnected_rows),
        "simple_edges": len(edges),
    }]
    write_csv("priority409-graph-structure-summary.csv", summary)
    print("components", len(component_rows))
    print("cycle_rank_total", summary[0]["cycle_rank_total"])
    print("bridges", len(bridges))
    print("articulation_points", len(articulations))
    print("biconnected_components", len(biconnected_rows))


if __name__ == "__main__":
    main()
