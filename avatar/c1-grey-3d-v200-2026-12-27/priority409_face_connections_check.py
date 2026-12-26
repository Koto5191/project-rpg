#!/usr/bin/env python3
"""Independent face-connection validation by direct scans."""

import csv
import sys
from collections import Counter
from itertools import combinations


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    faces = []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    rows, pair_rows = [], []
    occurrences = Counter()
    for row in read_csv("priority409-edge-face-membership.csv"):
        edges = [tuple(map(int, edge.split("-")))
                 for edge in row["edges"].split(";") if edge]
        all_faces = []
        for a, b in edges:
            all_faces.extend(index for index, face in enumerate(faces)
                             if a in face and b in face)
        occurrences.update(all_faces)
        relations = []
        for first, second in combinations(sorted(set(all_faces)), 2):
            shared = set(faces[first]) & set(faces[second])
            rel = ("same_face" if len(shared) >= 3 else
                   "shared_edge" if len(shared) == 2 else
                   "shared_vertex" if len(shared) == 1 else "disjoint")
            relations.append(rel)
            pair_rows.append({
                "component_index": row["component_index"],
                "from_order": row["from_order"], "to_order": row["to_order"],
                "face_a": str(first), "face_b": str(second), "relation": rel,
                "shared_vertices": ";".join(map(str, sorted(shared))),
            })
        rows.append({
            "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"], "edges": row["edges"],
            "faces": ";".join(map(str, all_faces)),
            "unique_face_count": str(len(set(all_faces))),
            "face_pair_relations": ";".join(
                f"{key}:{count}" for key, count in sorted(Counter(relations).items())),
            "shared_faces": row["shared_faces"],
            "shared_vertices": row["shared_vertices"],
            "shared_edges": row["shared_edges"],
        })
    four_keys = {(row["component_index"], row["from_order"], row["to_order"])
                 for row in read_csv("priority409-two-edge-points.csv")}
    four_pairs = [row for row in pair_rows
                  if (row["component_index"], row["from_order"],
                      row["to_order"]) in four_keys]
    repeated = [{"face": str(face), "occurrence_count": str(count)}
                for face, count in sorted(occurrences.items()) if count > 1]
    relations = Counter(row["relation"] for row in pair_rows)
    summary = [{
        "adjacency_points": str(len(rows)), "edge_hits": "412",
        "face_pair_rows": str(len(pair_rows)),
        "four_point_face_pair_rows": str(len(four_pairs)),
        "repeated_faces": str(len(repeated)),
        "relation_counts": ";".join(
            f"{key}:{relations[key]}" for key in sorted(relations)),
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

    failed = compare("priority409-face-connections.csv", rows)
    failed |= compare("priority409-four-point-face-pairs.csv", four_pairs)
    failed |= compare("priority409-repeated-faces.csv", repeated)
    failed |= compare("priority409-face-connection-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
