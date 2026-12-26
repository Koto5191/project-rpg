#!/usr/bin/env python3
"""Independent face-occurrence validation by direct scans."""

import csv
import sys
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
    occurrences = []
    for row in read_csv("priority409-edge-face-membership.csv"):
        for edge_text in row["edges"].split(";"):
            a, b = map(int, edge_text.split("-"))
            for face in [index for index, item in enumerate(faces)
                         if a in item and b in item]:
                occurrences.append({
                    "face": str(face),
                    "component_index": row["component_index"],
                    "from_order": row["from_order"], "to_order": row["to_order"],
                    "from_segment_id": row["from_segment_id"],
                    "to_segment_id": row["to_segment_id"], "edge": edge_text,
                    "face_vertices": ";".join(map(str, faces[face])),
                })
    occurrences.sort(key=lambda row: (int(row["face"]),
                                      int(row["component_index"]),
                                      int(row["from_order"]), row["edge"]))
    by_face = defaultdict(list)
    for row in occurrences:
        by_face[row["face"]].append(row)
    face_rows, pair_rows = [], []
    for face in sorted(by_face, key=int):
        items = by_face[face]
        face_rows.append({
            "face": face, "occurrence_count": str(len(items)),
            "components": ";".join(sorted({row["component_index"]
                                           for row in items}, key=int)),
            "adjacency_points": ";".join(
                f"{row['component_index']}:{row['from_order']}->{row['to_order']}"
                for row in items),
            "edges": ";".join(row["edge"] for row in items),
            "face_vertices": ";".join(map(str, faces[int(face)])),
        })
        for first, second in combinations(items, 2):
            pair_rows.append({
                "face": face,
                "first_point": f"{first['component_index']}:{first['from_order']}->{first['to_order']}",
                "second_point": f"{second['component_index']}:{second['from_order']}->{second['to_order']}",
                "first_edge": first["edge"], "second_edge": second["edge"],
                "same_edge": str(first["edge"] == second["edge"]).lower(),
                "shared_edge_vertices": ";".join(map(str, sorted(
                    set(map(int, first["edge"].split("-")))
                    & set(map(int, second["edge"].split("-")))))),
                "same_component": str(
                    first["component_index"] == second["component_index"]).lower(),
            })
    counts = Counter(int(row["occurrence_count"]) for row in face_rows)
    summary = [{
        "faces": str(len(face_rows)), "occurrences": str(len(occurrences)),
        "occurrence_count_distribution": ";".join(
            f"{key}:{counts[key]}" for key in sorted(counts)),
        "occurrence_pairs": str(len(pair_rows)),
        "same_edge_pairs": str(sum(row["same_edge"] == "true"
                                   for row in pair_rows)),
        "same_component_pairs": str(sum(
            row["same_component"] == "true" for row in pair_rows)),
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

    failed = compare("priority409-face-occurrences.csv", occurrences)
    failed |= compare("priority409-face-occurrence-summary.csv", face_rows)
    failed |= compare("priority409-face-occurrence-pairs.csv", pair_rows)
    failed |= compare("priority409-face-occurrence-total.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
