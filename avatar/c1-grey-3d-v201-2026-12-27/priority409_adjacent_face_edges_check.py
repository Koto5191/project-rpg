#!/usr/bin/env python3
"""Independent adjacent-face validation by direct scans."""

import csv
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def directed(face, undirected):
    pairs = [(face[i], face[(i + 1) % 3]) for i in range(3)]
    return next(pair for pair in pairs if set(pair) == set(undirected))


def parameter(point, vertices, first, second):
    axis = max(range(3), key=lambda i: abs(vertices[second][i]
                                           - vertices[first][i]))
    return ((point[axis] - vertices[first][axis])
            / (vertices[second][axis] - vertices[first][axis]))


def main():
    vertices, faces = [], []
    with open("c1-grey-3d-v201.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
            elif line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    rows = []
    for row in read_csv("priority409-face-barycentric.csv"):
        point = tuple(Fraction(row[f"point_{axis}"]) for axis in "xyz")
        face_index = int(row["face"])
        undirected = tuple(sorted(map(int,
                                      row["identified_edge_or_vertex"].split("-"))))
        adjacent = [index for index, face in enumerate(faces)
                    if index != face_index
                    and undirected[0] in face and undirected[1] in face]
        own_first, own_second = directed(faces[face_index], undirected)
        own_parameter = parameter(point, vertices, own_first, own_second)
        for adjacent_index in adjacent:
            adj_first, adj_second = directed(faces[adjacent_index], undirected)
            adj_parameter = parameter(point, vertices, adj_first, adj_second)
            rows.append({
                "face": str(face_index), "adjacent_face": str(adjacent_index),
                "component_index": row["component_index"],
                "from_order": row["from_order"], "to_order": row["to_order"],
                "from_segment_id": row["from_segment_id"],
                "to_segment_id": row["to_segment_id"],
                "undirected_edge": f"{undirected[0]}-{undirected[1]}",
                "face_vertices": ";".join(map(str, faces[face_index])),
                "adjacent_face_vertices": ";".join(
                    map(str, faces[adjacent_index])),
                "face_directed_edge": f"{own_first}-{own_second}",
                "adjacent_directed_edge": f"{adj_first}-{adj_second}",
                "face_edge_parameter": frac(own_parameter),
                "adjacent_edge_parameter": frac(adj_parameter),
                "parameter_sum": frac(own_parameter + adj_parameter),
                "same_direction": str(
                    (own_first, own_second) == (adj_first, adj_second)).lower(),
            })
    by_edge = defaultdict(list)
    for row in rows:
        by_edge[row["undirected_edge"]].append(row)
    edge_rows = [{
        "undirected_edge": edge, "record_count": str(len(items)),
        "faces": ";".join(sorted({item["face"] for item in items}, key=int)),
        "adjacency_points": ";".join(
            f"{item['component_index']}:{item['from_order']}->{item['to_order']}"
            for item in items),
        "components": ";".join(sorted({item["component_index"]
                                        for item in items}, key=int)),
    } for edge, items in sorted(by_edge.items())]
    pair_rows = []
    by_face = defaultdict(list)
    for row in read_csv("priority409-face-barycentric.csv"):
        by_face[row["face"]].append(row)
    for face in sorted(by_face, key=int):
        for first, second in combinations(by_face[face], 2):
            pair_rows.append({
                "face": face,
                "first_point": f"{first['component_index']}:{first['from_order']}->{first['to_order']}",
                "second_point": f"{second['component_index']}:{second['from_order']}->{second['to_order']}",
                "first_edge": first["identified_edge_or_vertex"],
                "second_edge": second["identified_edge_or_vertex"],
                "shared_face_vertices": ";".join(map(str, sorted(
                    set(map(int, first["identified_edge_or_vertex"].split("-")))
                    & set(map(int, second["identified_edge_or_vertex"].split("-")))))),
            })
    directions = Counter(row["same_direction"] for row in rows)
    summary = [{
        "records": str(len(rows)), "unique_edges": str(len(edge_rows)),
        "face_edge_pairs": str(len(pair_rows)),
        "same_direction_counts": ";".join(
            f"{key}:{directions[key]}" for key in sorted(directions)),
        "parameter_sum_one": str(sum(row["parameter_sum"] == "1/1"
                                     for row in rows)),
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

    failed = compare("priority409-adjacent-face-edges.csv", rows)
    failed |= compare("priority409-edge-record-groups.csv", edge_rows)
    failed |= compare("priority409-face-edge-pairs.csv", pair_rows)
    failed |= compare("priority409-adjacent-face-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
