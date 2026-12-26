#!/usr/bin/env python3
"""Face connections around hit edges for all 408 adjacency points."""

import csv
from collections import Counter, defaultdict
from itertools import combinations


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def relation(face_a, face_b):
    shared = set(face_a) & set(face_b)
    if len(shared) >= 3:
        return "same_face"
    if len(shared) == 2:
        return "shared_edge"
    if len(shared) == 1:
        return "shared_vertex"
    return "disjoint"


def main():
    faces = []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    edge_faces = defaultdict(list)
    for index, face in enumerate(faces):
        for edge in combinations(sorted(face), 2):
            edge_faces[edge].append(index)
    rows, pair_rows = [], []
    face_occurrences = Counter()
    for row in read_csv("priority409-edge-face-membership.csv"):
        edges = [tuple(map(int, edge.split("-")))
                 for edge in row["edges"].split(";") if edge]
        all_faces = [face for edge in edges for face in edge_faces[edge]]
        face_occurrences.update(all_faces)
        relations = []
        for first, second in combinations(sorted(set(all_faces)), 2):
            rel = relation(faces[first], faces[second])
            relations.append(rel)
            pair_rows.append({
                "component_index": row["component_index"],
                "from_order": row["from_order"], "to_order": row["to_order"],
                "face_a": first, "face_b": second, "relation": rel,
                "shared_vertices": ";".join(
                    map(str, sorted(set(faces[first]) & set(faces[second])))),
            })
        rows.append({
            "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"],
            "edges": row["edges"],
            "faces": ";".join(map(str, all_faces)),
            "unique_face_count": len(set(all_faces)),
            "face_pair_relations": ";".join(
                f"{key}:{count}" for key, count in sorted(Counter(relations).items())),
            "shared_faces": row["shared_faces"],
            "shared_vertices": row["shared_vertices"],
            "shared_edges": row["shared_edges"],
        })
    with open("priority409-face-connections.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    four_keys = {(row["component_index"], row["from_order"], row["to_order"])
                 for row in read_csv("priority409-two-edge-points.csv")}
    four_pairs = [row for row in pair_rows
                  if (row["component_index"], row["from_order"],
                      row["to_order"]) in four_keys]
    with open("priority409-four-point-face-pairs.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(four_pairs[0]))
        writer.writeheader(); writer.writerows(four_pairs)
    repeated = [{"face": face, "occurrence_count": count}
                for face, count in sorted(face_occurrences.items()) if count > 1]
    with open("priority409-repeated-faces.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["face", "occurrence_count"])
        writer.writeheader(); writer.writerows(repeated)
    relations = Counter(row["relation"] for row in pair_rows)
    summary = [{
        "adjacency_points": len(rows), "edge_hits": 412,
        "face_pair_rows": len(pair_rows),
        "four_point_face_pair_rows": len(four_pairs),
        "repeated_faces": len(repeated),
        "relation_counts": ";".join(
            f"{key}:{relations[key]}" for key in sorted(relations)),
    }]
    with open("priority409-face-connection-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("adjacency_points", len(rows))
    print("face_pair_rows", len(pair_rows))
    print("four_point_face_pair_rows", len(four_pairs))
    print("repeated_faces", len(repeated))
    print("relation_counts", summary[0]["relation_counts"])


if __name__ == "__main__":
    main()
