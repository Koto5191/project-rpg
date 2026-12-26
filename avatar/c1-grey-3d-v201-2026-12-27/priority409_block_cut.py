#!/usr/bin/env python3
"""Build block-cut graph and bridge-contracted components."""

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
    blocks = read_csv("priority409-graph-biconnected.csv")
    articulations = read_csv("priority409-graph-articulations.csv")
    bridges = read_csv("priority409-graph-bridges.csv")
    edges = read_csv("priority409-graph-edge-classification.csv")
    articulation_faces = [int(row["face"]) for row in articulations]
    block_faces = []
    for row in blocks:
        block_faces.append(set(map(int, row["face_list"].split(";"))))
    membership = []
    for face in articulation_faces:
        membership.append([index + 1 for index, faces in enumerate(block_faces)
                           if face in faces])
    membership_rows = [{
        "face": face, "block_count": len(items),
        "blocks": ";".join(map(str, items)),
    } for face, items in zip(articulation_faces, membership)]
    write_csv("priority409-block-cut-articulations.csv", membership_rows)
    block_rows = []
    connections = []
    for index, (row, faces) in enumerate(zip(blocks, block_faces), 1):
        connected = [face for face in articulation_faces if face in faces]
        block_rows.append({
            "biconnected_index": index,
            "component_index": row["component_index"],
            "faces": row["faces"], "simple_edges": row["simple_edges"],
            "articulation_count": len(connected),
            "articulation_faces": ";".join(map(str, connected)),
        })
        for face in connected:
            connections.append({
                "biconnected_index": index, "face": face,
                "component_index": row["component_index"],
            })
    write_csv("priority409-block-cut-blocks.csv", block_rows)
    write_csv("priority409-block-cut-connections.csv", connections)
    bridge_pairs = {(int(row["face_a"]), int(row["face_b"]))
                    for row in bridges}
    adjacency = defaultdict(list)
    all_faces = set()
    for row in edges:
        first, second = int(row["face_a"]), int(row["face_b"])
        all_faces.update((first, second))
        if (first, second) not in bridge_pairs:
            adjacency[first].append(second); adjacency[second].append(first)
    unseen = set(all_faces); contracted = []
    while unseen:
        start = min(unseen); queue = deque([start]); unseen.remove(start)
        nodes = []
        while queue:
            node = queue.popleft(); nodes.append(node)
            for neighbor in adjacency[node]:
                if neighbor in unseen:
                    unseen.remove(neighbor); queue.append(neighbor)
        contracted.append(sorted(nodes))
    contracted.sort(key=min)
    contracted_index = {}
    component_rows = []
    for index, nodes in enumerate(contracted, 1):
        for node in nodes:
            contracted_index[node] = index
        node_set = set(nodes)
        internal = [row for row in edges
                    if int(row["face_a"]) in node_set
                    and (int(row["face_a"]), int(row["face_b"]))
                    not in bridge_pairs]
        face_component = {}
        for row in edges:
            face_component[int(row["face_a"])] = int(row["component_index"])
            face_component[int(row["face_b"])] = int(row["component_index"])
        original = sorted({face_component[node] for node in nodes})
        distribution = Counter(int(row["connection_count"])
                               for row in internal)
        component_rows.append({
            "contracted_index": index, "faces": len(nodes),
            "simple_edges": len(internal),
            "original_components": ";".join(map(str, original)),
            "connection_count_distribution": ";".join(
                f"{count}:{distribution[count]}"
                for count in sorted(distribution)),
            "face_list": ";".join(map(str, nodes)),
        })
    write_csv("priority409-bridge-contracted-components.csv", component_rows)
    bridge_rows = [{
        "component_index": row["component_index"],
        "face_a": row["face_a"], "face_b": row["face_b"],
        "contracted_a": contracted_index[int(row["face_a"])],
        "contracted_b": contracted_index[int(row["face_b"])],
        "connection_count": row["connection_count"],
        "connection_records": row["connection_records"],
    } for row in bridges]
    write_csv("priority409-bridge-contracted-edges.csv", bridge_rows)
    distribution = Counter(int(row["connection_count"]) for row in edges)
    summary = [{
        "blocks": len(blocks), "articulation_points": len(articulations),
        "block_cut_connections": len(connections), "bridges": len(bridges),
        "contracted_components": len(component_rows),
        "connection_count_distribution": ";".join(
            f"{count}:{distribution[count]}" for count in sorted(distribution)),
    }]
    write_csv("priority409-block-cut-summary.csv", summary)
    print("blocks", len(blocks))
    print("articulation_points", len(articulations))
    print("block_cut_connections", len(connections))
    print("bridges", len(bridges))
    print("contracted_components", len(component_rows))


if __name__ == "__main__":
    main()
