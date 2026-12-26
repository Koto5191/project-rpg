#!/usr/bin/env python3
"""Independent validation of priority-409 correspondence and adjacency."""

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
    exact = {f"{row['face1']}-{row['face2']}": row
             for row in read_csv("priority409-endpoint-exact.csv")}
    traversal = read_csv("priority409-traversal.csv")
    expected_correspondence = []
    for row in traversal:
        source = exact[row["segment_id"]]
        record = {key: row[key] for key in
                  ("component_index", "order", "segment_id", "face1", "face2",
                   "cluster_id", "component_pair")}
        for label in ("from", "to"):
            point = tuple(row[f"{label}_{axis}"] for axis in "xyz")
            index = 1 if point == tuple(source[f"endpoint1_{axis}"]
                                         for axis in "xyz") else 2
            for side in (1, 2):
                record[f"{label}_face{side}_class"] = \
                    source[f"endpoint{index}_face{side}_class"]
                record[f"{label}_face{side}_edge_vertices"] = \
                    source[f"endpoint{index}_face{side}_edge_vertices"]
                record[f"{label}_face{side}_edge_t"] = \
                    source[f"endpoint{index}_face{side}_edge_t"]
        expected_correspondence.append(record)

    def edges(face):
        return {tuple(sorted(pair)) for pair in combinations(face, 2)}

    by_component = defaultdict(list)
    for row in traversal:
        by_component[int(row["component_index"])].append(row)
    expected_adjacency, expected_summary = [], []
    for component_index, rows in sorted(by_component.items()):
        rows.sort(key=lambda row: int(row["order"]))
        is_cycle = tuple(rows[0][f"from_{axis}"] for axis in "xyz") == \
            tuple(rows[-1][f"to_{axis}"] for axis in "xyz")
        pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if is_cycle else [])
        counts = Counter()
        for current, following in pairs:
            a = {int(current["face1"]), int(current["face2"])}
            b = {int(following["face1"]), int(following["face2"])}
            shared_faces = sorted(a & b)
            shared_vertices = sorted(
                {vertex for face in a for vertex in faces[face]} &
                {vertex for face in b for vertex in faces[face]})
            shared_edges = sorted(
                set().union(*(edges(faces[face]) for face in a)) &
                set().union(*(edges(faces[face]) for face in b)))
            relation = (f"shared_faces_{len(shared_faces)}"
                        f"_shared_vertices_{len(shared_vertices)}"
                        f"_shared_edges_{len(shared_edges)}")
            counts[relation] += 1
            expected_adjacency.append({
                "component_index": str(component_index),
                "from_order": current["order"], "to_order": following["order"],
                "from_segment_id": current["segment_id"],
                "to_segment_id": following["segment_id"],
                "shared_endpoint_x": current["to_x"],
                "shared_endpoint_y": current["to_y"],
                "shared_endpoint_z": current["to_z"],
                "shared_faces": ";".join(map(str, shared_faces)),
                "shared_vertices": ";".join(map(str, shared_vertices)),
                "shared_edges": ";".join(f"{x}-{y}" for x, y in shared_edges),
                "relation": relation,
            })
        expected_summary.append({
            "component_index": str(component_index),
            "component_pair": rows[0]["component_pair"],
            "segments": str(len(rows)), "adjacencies": str(len(pairs)),
            "is_cycle": str(is_cycle).lower(),
            "relations": ";".join(f"{key}:{counts[key]}" for key in sorted(counts)),
        })

    def compare(name, expected):
        actual = read_csv(name)
        expected_keys = [tuple(sorted(row.items())) for row in expected]
        actual_keys = [tuple(sorted(row.items())) for row in actual]
        missing = len(set(expected_keys) - set(actual_keys))
        extra = len(set(actual_keys) - set(expected_keys))
        mismatches = sum(a != b for a, b in zip(expected, actual))
        duplicates = len(actual_keys) - len(set(actual_keys))
        print(name, "missing", missing, "extra", extra,
              "mismatches", mismatches, "duplicate_rows", duplicates)
        return bool(missing or extra or mismatches or duplicates
                    or len(expected) != len(actual))

    failed = compare("priority409-segment-face-correspondence.csv",
                     expected_correspondence)
    failed |= compare("priority409-traversal-adjacency.csv", expected_adjacency)
    failed |= compare("priority409-traversal-adjacency-summary.csv",
                      expected_summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
