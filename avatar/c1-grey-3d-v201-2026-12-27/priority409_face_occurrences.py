#!/usr/bin/env python3
"""Occurrence records for faces around hit edges."""

import csv
from collections import Counter, defaultdict
from itertools import combinations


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
    edge_faces = defaultdict(list)
    for index, face in enumerate(faces):
        for edge in combinations(sorted(face), 2):
            edge_faces[edge].append(index)
    occurrences = []
    for row in read_csv("priority409-edge-face-membership.csv"):
        for edge_text in row["edges"].split(";"):
            edge = tuple(map(int, edge_text.split("-")))
            for face in edge_faces[edge]:
                occurrences.append({
                    "face": face,
                    "component_index": row["component_index"],
                    "from_order": row["from_order"], "to_order": row["to_order"],
                    "from_segment_id": row["from_segment_id"],
                    "to_segment_id": row["to_segment_id"],
                    "edge": edge_text,
                    "face_vertices": ";".join(map(str, faces[face])),
                })
    occurrences.sort(key=lambda row: (row["face"], int(row["component_index"]),
                                      int(row["from_order"]), row["edge"]))
    with open("priority409-face-occurrences.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(occurrences[0]))
        writer.writeheader(); writer.writerows(occurrences)
    by_face = defaultdict(list)
    for row in occurrences:
        by_face[row["face"]].append(row)
    face_rows, pair_rows = [], []
    for face in sorted(by_face):
        items = by_face[face]
        face_rows.append({
            "face": face, "occurrence_count": len(items),
            "components": ";".join(sorted({row["component_index"]
                                           for row in items}, key=int)),
            "adjacency_points": ";".join(
                f"{row['component_index']}:{row['from_order']}->{row['to_order']}"
                for row in items),
            "edges": ";".join(row["edge"] for row in items),
            "face_vertices": ";".join(map(str, faces[face])),
        })
        for first, second in combinations(items, 2):
            first_edge = set(map(int, first["edge"].split("-")))
            second_edge = set(map(int, second["edge"].split("-")))
            pair_rows.append({
                "face": face,
                "first_point": f"{first['component_index']}:{first['from_order']}->{first['to_order']}",
                "second_point": f"{second['component_index']}:{second['from_order']}->{second['to_order']}",
                "first_edge": first["edge"], "second_edge": second["edge"],
                "same_edge": str(first["edge"] == second["edge"]).lower(),
                "shared_edge_vertices": ";".join(
                    map(str, sorted(first_edge & second_edge))),
                "same_component": str(
                    first["component_index"] == second["component_index"]).lower(),
            })
    with open("priority409-face-occurrence-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(face_rows[0]))
        writer.writeheader(); writer.writerows(face_rows)
    with open("priority409-face-occurrence-pairs.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(pair_rows[0]))
        writer.writeheader(); writer.writerows(pair_rows)
    counts = Counter(row["occurrence_count"] for row in face_rows)
    summary = [{
        "faces": len(face_rows), "occurrences": len(occurrences),
        "occurrence_count_distribution": ";".join(
            f"{key}:{counts[key]}" for key in sorted(counts)),
        "occurrence_pairs": len(pair_rows),
        "same_edge_pairs": sum(row["same_edge"] == "true" for row in pair_rows),
        "same_component_pairs": sum(
            row["same_component"] == "true" for row in pair_rows),
    }]
    with open("priority409-face-occurrence-total.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("faces", len(face_rows))
    print("occurrences", len(occurrences))
    print("distribution", summary[0]["occurrence_count_distribution"])
    print("occurrence_pairs", len(pair_rows))


if __name__ == "__main__":
    main()
