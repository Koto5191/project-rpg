#!/usr/bin/env python3
"""Independent face-graph validation by breadth-first search."""

import csv
import sys
from collections import Counter, defaultdict, deque


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    faces = []
    with open("c1-grey-3d-v201.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    pairs = read_csv("priority409-pair-adjacent-relation.csv")
    connections = []
    for index, pair in enumerate(pairs):
        for side in ("first", "second"):
            edge = set(map(int, pair[f"{side}_edge"].split("-")))
            adjacent = int(pair[f"{side}_adjacent_face"])
            assert edge <= set(faces[int(pair["face"])])
            assert edge <= set(faces[adjacent])
            connections.append({
                "pair_index": str(index), "side": side,
                "face": pair["face"], "adjacent_face": str(adjacent),
                "point": pair[f"{side}_point"], "edge": pair[f"{side}_edge"],
                "same_adjacent_case": pair["same_adjacent_face"],
            })
    adjacency = defaultdict(list)
    degrees = Counter()
    neighbors = defaultdict(set)
    for row in connections:
        first, second = int(row["face"]), int(row["adjacent_face"])
        adjacency[first].append(second); adjacency[second].append(first)
        degrees[first] += 1; degrees[second] += 1
        neighbors[first].add(second); neighbors[second].add(first)
    unseen = set(degrees)
    components = []
    while unseen:
        start = min(unseen)
        queue = deque([start]); unseen.remove(start); nodes = []
        while queue:
            node = queue.popleft(); nodes.append(node)
            for neighbor in adjacency[node]:
                if neighbor in unseen:
                    unseen.remove(neighbor); queue.append(neighbor)
        components.append(nodes)
    component_rows = []
    for component_index, nodes in enumerate(
            sorted(components, key=lambda items: min(items)), 1):
        node_set = set(nodes)
        component_connections = [row for row in connections
                                 if int(row["face"]) in node_set]
        distribution = Counter(degrees[node] for node in nodes)
        component_rows.append({
            "component_index": str(component_index),
            "faces": str(len(nodes)),
            "connections": str(len(component_connections)),
            "degree_distribution": ";".join(
                f"{degree}:{distribution[degree]}"
                for degree in sorted(distribution)),
            "same_adjacent_connections": str(sum(
                row["same_adjacent_case"] == "true"
                for row in component_connections)),
            "face_list": ";".join(map(str, sorted(nodes))),
        })
    degree_rows = [{
        "face": str(face), "degree": str(degrees[face]),
        "unique_neighbors": str(len(neighbors[face])),
        "neighbors": ";".join(map(str, sorted(neighbors[face]))),
    } for face in sorted(degrees)]
    distribution = Counter(degrees.values())
    summary = [{
        "pairs": str(len(pairs)), "connections": str(len(connections)),
        "faces": str(len(degrees)), "components": str(len(component_rows)),
        "degree_distribution": ";".join(
            f"{degree}:{distribution[degree]}"
            for degree in sorted(distribution)),
        "same_adjacent_pairs": str(sum(
            pair["same_adjacent_face"] == "true" for pair in pairs)),
        "different_adjacent_pairs": str(sum(
            pair["same_adjacent_face"] == "false" for pair in pairs)),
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

    failed = compare("priority409-face-graph-connections.csv", connections)
    failed |= compare("priority409-face-graph-components.csv", component_rows)
    failed |= compare("priority409-face-graph-degrees.csv", degree_rows)
    failed |= compare("priority409-face-graph-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
