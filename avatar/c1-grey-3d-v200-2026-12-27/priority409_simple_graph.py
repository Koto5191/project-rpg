#!/usr/bin/env python3
"""Map multigraph connections to simple face-pair edges."""

import csv
from collections import Counter, defaultdict, deque


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(name, rows):
    with open(name, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main():
    connections = read_csv("priority409-face-graph-connections.csv")
    groups = defaultdict(list)
    for row in connections:
        pair = tuple(sorted((int(row["face"]), int(row["adjacent_face"]))))
        groups[pair].append(row)
    edge_rows = []
    for pair in sorted(groups):
        items = groups[pair]
        edge_rows.append({
            "face_a": pair[0], "face_b": pair[1],
            "connection_count": len(items),
            "connection_records": ";".join(
                f"{item['pair_index']}:{item['side']}:{item['point']}:{item['edge']}"
                for item in items),
        })
    write_csv("priority409-simple-graph-edges.csv", edge_rows)
    multi_degree = Counter()
    neighbors = defaultdict(set)
    for row in connections:
        first, second = int(row["face"]), int(row["adjacent_face"])
        multi_degree[first] += 1; multi_degree[second] += 1
        neighbors[first].add(second); neighbors[second].add(first)
    degree_rows = [{
        "face": face, "multigraph_degree": multi_degree[face],
        "simple_graph_degree": len(neighbors[face]),
        "adjacent_faces": len(neighbors[face]),
        "neighbors": ";".join(map(str, sorted(neighbors[face]))),
    } for face in sorted(multi_degree)]
    write_csv("priority409-simple-graph-degrees.csv", degree_rows)
    unseen = set(multi_degree); components = []
    while unseen:
        start = min(unseen); queue = deque([start]); unseen.remove(start)
        nodes = []
        while queue:
            node = queue.popleft(); nodes.append(node)
            for neighbor in neighbors[node]:
                if neighbor in unseen:
                    unseen.remove(neighbor); queue.append(neighbor)
        components.append(nodes)
    component_rows = []
    for index, nodes in enumerate(sorted(components, key=min), 1):
        node_set = set(nodes)
        edges = [row for row in edge_rows if row["face_a"] in node_set]
        distribution = Counter(len(neighbors[node]) for node in nodes)
        component_rows.append({
            "component_index": index, "faces": len(nodes),
            "simple_edges": len(edges),
            "degree_distribution": ";".join(
                f"{degree}:{distribution[degree]}"
                for degree in sorted(distribution)),
            "face_list": ";".join(map(str, sorted(nodes))),
        })
    write_csv("priority409-simple-graph-components.csv", component_rows)
    trace_rows = []
    for row in edge_rows:
        if row["connection_count"] in (4, 8):
            for item in groups[(row["face_a"], row["face_b"])]:
                trace_rows.append({
                    "face_a": row["face_a"], "face_b": row["face_b"],
                    "connection_count": row["connection_count"],
                    "pair_index": item["pair_index"], "side": item["side"],
                    "face": item["face"], "adjacent_face": item["adjacent_face"],
                    "point": item["point"], "edge": item["edge"],
                    "same_adjacent_case": item["same_adjacent_case"],
                })
    write_csv("priority409-simple-graph-trace.csv", trace_rows)
    counts = Counter(row["connection_count"] for row in edge_rows)
    summary = [{
        "connections": len(connections), "simple_edges": len(edge_rows),
        "connection_count_distribution": ";".join(
            f"{count}:{counts[count]}" for count in sorted(counts)),
        "components": len(component_rows), "trace_records": len(trace_rows),
    }]
    write_csv("priority409-simple-graph-summary.csv", summary)
    print("connections", len(connections))
    print("simple_edges", len(edge_rows))
    print("connection_count_distribution",
          summary[0]["connection_count_distribution"])
    print("components", len(component_rows))


if __name__ == "__main__":
    main()
