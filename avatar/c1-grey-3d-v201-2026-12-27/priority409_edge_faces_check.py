#!/usr/bin/env python3
"""Independent edge-face validation by direct face scans."""

import csv
import sys
from collections import Counter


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
    adjacency = {(row["component_index"], row["from_order"], row["to_order"]): row
                 for row in read_csv("priority409-traversal-adjacency.csv")}
    expected = []
    for row in read_csv("priority409-point-edge-correspondence.csv"):
        edges = [tuple(map(int, edge.split("-")))
                 for edge in row["edges"].split(";") if edge]
        face_lists = []
        for a, b in edges:
            face_lists.append([index for index, face in enumerate(faces)
                               if a in face and b in face])
        common = set.intersection(*(set(items) for items in face_lists))
        if len(edges) == 1:
            classification = "single_edge"
        elif common:
            classification = "same_triangle_face"
        else:
            classification = "separate_triangle_faces"
        adj = adjacency[(row["component_index"], row["from_order"],
                         row["to_order"])]
        expected.append({
            "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"],
            "edge_hit_count": row["edge_hit_count"], "edges": row["edges"],
            "faces_per_edge": ";".join(
                f"{a}-{b}:" + ",".join(map(str, items))
                for (a, b), items in zip(edges, face_lists)),
            "face_counts_per_edge": ";".join(str(len(items))
                                             for items in face_lists),
            "common_faces": ";".join(map(str, sorted(common))),
            "classification": classification,
            "shared_faces": adj["shared_faces"],
            "shared_vertices": adj["shared_vertices"],
            "shared_edges": adj["shared_edges"],
        })
    four = [row for row in expected if row["edge_hit_count"] == "2"]
    classes = Counter(row["classification"] for row in expected)
    face_counts = Counter()
    for row in expected:
        for count in row["face_counts_per_edge"].split(";"):
            face_counts[int(count)] += 1
    summary = [{
        "adjacency_points": str(len(expected)),
        "edge_hits": str(sum(int(row["edge_hit_count"]) for row in expected)),
        "two_edge_points": str(len(four)),
        "classification_counts": ";".join(
            f"{key}:{classes[key]}" for key in sorted(classes)),
        "face_count_per_edge_hit": ";".join(
            f"{key}:{face_counts[key]}" for key in sorted(face_counts)),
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

    failed = compare("priority409-edge-face-membership.csv", expected)
    failed |= compare("priority409-two-edge-points.csv", four)
    failed |= compare("priority409-edge-face-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
