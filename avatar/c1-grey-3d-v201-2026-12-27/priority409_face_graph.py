#!/usr/bin/env python3
"""Face connection graph for 418 occurrence pairs."""

import csv
from collections import Counter, defaultdict


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    pairs = read_csv("priority409-pair-adjacent-relation.csv")
    connections = []
    for index, pair in enumerate(pairs):
        for side in ("first", "second"):
            connections.append({
                "pair_index": index, "side": side,
                "face": pair["face"],
                "adjacent_face": pair[f"{side}_adjacent_face"],
                "point": pair[f"{side}_point"],
                "edge": pair[f"{side}_edge"],
                "same_adjacent_case": pair["same_adjacent_face"],
            })
    with open("priority409-face-graph-connections.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(connections[0]))
        writer.writeheader(); writer.writerows(connections)
    parent = {}

    def find(node):
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(first, second):
        first_root, second_root = find(first), find(second)
        if first_root != second_root:
            parent[second_root] = first_root

    degrees = Counter()
    neighbors = defaultdict(set)
    for row in connections:
        first, second = int(row["face"]), int(row["adjacent_face"])
        union(first, second)
        degrees[first] += 1; degrees[second] += 1
        neighbors[first].add(second); neighbors[second].add(first)
    components = defaultdict(list)
    for node in degrees:
        components[find(node)].append(node)
    component_rows = []
    for component_index, nodes in enumerate(
            sorted(components.values(), key=lambda items: min(items)), 1):
        node_set = set(nodes)
        component_connections = [row for row in connections
                                 if int(row["face"]) in node_set]
        distribution = Counter(degrees[node] for node in nodes)
        component_rows.append({
            "component_index": component_index,
            "faces": len(nodes), "connections": len(component_connections),
            "degree_distribution": ";".join(
                f"{degree}:{distribution[degree]}"
                for degree in sorted(distribution)),
            "same_adjacent_connections": sum(
                row["same_adjacent_case"] == "true"
                for row in component_connections),
            "face_list": ";".join(map(str, sorted(nodes))),
        })
    with open("priority409-face-graph-components.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(component_rows[0]))
        writer.writeheader(); writer.writerows(component_rows)
    degree_rows = [{
        "face": face, "degree": degrees[face],
        "unique_neighbors": len(neighbors[face]),
        "neighbors": ";".join(map(str, sorted(neighbors[face]))),
    } for face in sorted(degrees)]
    with open("priority409-face-graph-degrees.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(degree_rows[0]))
        writer.writeheader(); writer.writerows(degree_rows)
    distribution = Counter(degrees.values())
    summary = [{
        "pairs": len(pairs), "connections": len(connections),
        "faces": len(degrees), "components": len(component_rows),
        "degree_distribution": ";".join(
            f"{degree}:{distribution[degree]}"
            for degree in sorted(distribution)),
        "same_adjacent_pairs": sum(pair["same_adjacent_face"] == "true"
                                   for pair in pairs),
        "different_adjacent_pairs": sum(pair["same_adjacent_face"] == "false"
                                        for pair in pairs),
    }]
    with open("priority409-face-graph-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("pairs", len(pairs))
    print("connections", len(connections))
    print("faces", len(degrees))
    print("components", len(component_rows))
    print("degree_distribution", summary[0]["degree_distribution"])


if __name__ == "__main__":
    main()
