#!/usr/bin/env python3
"""Edge-to-face membership for all 408 adjacency points."""

import csv
from collections import Counter, defaultdict
from itertools import combinations


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_faces():
    faces = []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    return faces


def main():
    faces = load_faces()
    edge_faces = defaultdict(list)
    for index, face in enumerate(faces):
        for edge in combinations(sorted(face), 2):
            edge_faces[edge].append(index)
    correspondence = read_csv("priority409-point-edge-correspondence.csv")
    adjacency = {(row["component_index"], row["from_order"], row["to_order"]): row
                 for row in read_csv("priority409-traversal-adjacency.csv")}
    rows = []
    for row in correspondence:
        edges = [tuple(map(int, edge.split("-")))
                 for edge in row["edges"].split(";") if edge]
        face_sets = [set(edge_faces[edge]) for edge in edges]
        common = set.intersection(*face_sets) if face_sets else set()
        key = (row["component_index"], row["from_order"], row["to_order"])
        adj = adjacency[key]
        if len(edges) == 1:
            classification = "single_edge"
        elif common:
            classification = "same_triangle_face"
        else:
            classification = "separate_triangle_faces"
        rows.append({
            "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"],
            "edge_hit_count": row["edge_hit_count"],
            "edges": row["edges"],
            "faces_per_edge": ";".join(
                f"{a}-{b}:" + ",".join(map(str, edge_faces[(a, b)]))
                for a, b in edges),
            "face_counts_per_edge": ";".join(str(len(edge_faces[edge]))
                                             for edge in edges),
            "common_faces": ";".join(map(str, sorted(common))),
            "classification": classification,
            "shared_faces": adj["shared_faces"],
            "shared_vertices": adj["shared_vertices"],
            "shared_edges": adj["shared_edges"],
        })
    with open("priority409-edge-face-membership.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    four = [row for row in rows if int(row["edge_hit_count"]) == 2]
    with open("priority409-two-edge-points.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(four)
    classes = Counter(row["classification"] for row in rows)
    face_counts = Counter()
    for row in rows:
        for count in row["face_counts_per_edge"].split(";"):
            face_counts[int(count)] += 1
    summary = [{
        "adjacency_points": len(rows), "edge_hits": sum(
            int(row["edge_hit_count"]) for row in rows),
        "two_edge_points": len(four),
        "classification_counts": ";".join(
            f"{key}:{classes[key]}" for key in sorted(classes)),
        "face_count_per_edge_hit": ";".join(
            f"{key}:{face_counts[key]}" for key in sorted(face_counts)),
    }]
    with open("priority409-edge-face-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("adjacency_points", len(rows))
    print("two_edge_points", len(four))
    print("classification_counts", summary[0]["classification_counts"])
    print("face_count_per_edge_hit", summary[0]["face_count_per_edge_hit"])


if __name__ == "__main__":
    main()
