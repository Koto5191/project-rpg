#!/usr/bin/env python3
"""Independent simple-graph validation."""

import csv
import sys
from collections import Counter, defaultdict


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
    connections = []
    for index, pair in enumerate(read_csv("priority409-pair-adjacent-relation.csv")):
        for side in ("first", "second"):
            edge = set(map(int, pair[f"{side}_edge"].split("-")))
            adjacent = int(pair[f"{side}_adjacent_face"])
            assert edge <= set(faces[int(pair["face"])])
            assert edge <= set(faces[adjacent])
            connections.append({
                "pair_index": str(index), "side": side, "face": pair["face"],
                "adjacent_face": str(adjacent), "point": pair[f"{side}_point"],
                "edge": pair[f"{side}_edge"],
                "same_adjacent_case": pair["same_adjacent_face"],
            })
    groups = defaultdict(list)
    for row in connections:
        groups[tuple(sorted((int(row["face"]),
                             int(row["adjacent_face"]))))].append(row)
    edge_rows = [{
        "face_a": str(pair[0]), "face_b": str(pair[1]),
        "connection_count": str(len(groups[pair])),
        "connection_records": ";".join(
            f"{item['pair_index']}:{item['side']}:{item['point']}:{item['edge']}"
            for item in groups[pair]),
    } for pair in sorted(groups)]
    multi_degree = Counter(); neighbors = defaultdict(set)
    for row in connections:
        first, second = int(row["face"]), int(row["adjacent_face"])
        multi_degree[first] += 1; multi_degree[second] += 1
        neighbors[first].add(second); neighbors[second].add(first)
    degree_rows = [{
        "face": str(face), "multigraph_degree": str(multi_degree[face]),
        "simple_graph_degree": str(len(neighbors[face])),
        "adjacent_faces": str(len(neighbors[face])),
        "neighbors": ";".join(map(str, sorted(neighbors[face]))),
    } for face in sorted(multi_degree)]
    parent = {node: node for node in multi_degree}

    def find(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]; node = parent[node]
        return node

    for first, second in groups:
        first_root, second_root = find(first), find(second)
        if first_root != second_root:
            parent[second_root] = first_root
    components = defaultdict(list)
    for node in multi_degree:
        components[find(node)].append(node)
    component_rows = []
    for index, nodes in enumerate(
            sorted(components.values(), key=min), 1):
        node_set = set(nodes)
        edges = [row for row in edge_rows if int(row["face_a"]) in node_set]
        distribution = Counter(len(neighbors[node]) for node in nodes)
        component_rows.append({
            "component_index": str(index), "faces": str(len(nodes)),
            "simple_edges": str(len(edges)),
            "degree_distribution": ";".join(
                f"{degree}:{distribution[degree]}"
                for degree in sorted(distribution)),
            "face_list": ";".join(map(str, sorted(nodes))),
        })
    trace_rows = []
    for row in edge_rows:
        if row["connection_count"] in ("4", "8"):
            pair = (int(row["face_a"]), int(row["face_b"]))
            for item in groups[pair]:
                trace_rows.append({
                    "face_a": row["face_a"], "face_b": row["face_b"],
                    "connection_count": row["connection_count"],
                    "pair_index": item["pair_index"], "side": item["side"],
                    "face": item["face"], "adjacent_face": item["adjacent_face"],
                    "point": item["point"], "edge": item["edge"],
                    "same_adjacent_case": item["same_adjacent_case"],
                })
    counts = Counter(int(row["connection_count"]) for row in edge_rows)
    summary = [{
        "connections": str(len(connections)),
        "simple_edges": str(len(edge_rows)),
        "connection_count_distribution": ";".join(
            f"{count}:{counts[count]}" for count in sorted(counts)),
        "components": str(len(component_rows)),
        "trace_records": str(len(trace_rows)),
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

    failed = compare("priority409-simple-graph-edges.csv", edge_rows)
    failed |= compare("priority409-simple-graph-degrees.csv", degree_rows)
    failed |= compare("priority409-simple-graph-components.csv", component_rows)
    failed |= compare("priority409-simple-graph-trace.csv", trace_rows)
    failed |= compare("priority409-simple-graph-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
