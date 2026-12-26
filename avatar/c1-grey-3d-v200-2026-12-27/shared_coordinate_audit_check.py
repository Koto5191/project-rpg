#!/usr/bin/env python3
"""Independent stage 1 check (route B).

This script intentionally does not import route A or reuse its pair
enumeration. It parses coordinates with Decimal, generates candidates
through vertex-index groups, and derives common counts by direct set
intersection for each candidate pair.
"""

import csv
import sys
from collections import defaultdict
from decimal import Decimal
from itertools import combinations

OBJ = "c1-grey-3d-v200.obj"


def load_obj_independently():
    vertices = []
    faces = []
    with open(OBJ, encoding="utf-8") as handle:
        for raw_line in handle:
            fields = raw_line.strip().split()
            if not fields:
                continue
            if fields[0] == "v":
                scaled = []
                for field in fields[1:4]:
                    value = Decimal(field) * Decimal(1000000)
                    if value != value.to_integral_value():
                        raise ValueError(f"coordinate is not exact at scale 1000000: {field}")
                    scaled.append(int(value))
                vertices.append(tuple(scaled))
            elif fields[0] == "f":
                faces.append(tuple(int(field.split("/")[0]) - 1 for field in fields[1:4]))
    return vertices, faces


def read_pair_csv(path):
    result = {}
    duplicates = 0
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            pair = (int(row["face1"]), int(row["face2"]))
            if pair in result:
                duplicates += 1
            result[pair] = (
                int(row["common_coordinates"]),
                int(row["common_indices"]),
                int(row["index_shared"]),
                int(row["coordinate_only"]),
            )
    return result, duplicates


def main():
    vertices, faces = load_obj_independently()
    coordinate_sets = [set(vertices[index] for index in face) for face in faces]
    index_sets = [set(face) for face in faces]

    vertices_by_coordinate = defaultdict(list)
    for vertex_id, coordinate in enumerate(vertices):
        vertices_by_coordinate[coordinate].append(vertex_id)

    faces_by_vertex = defaultdict(set)
    for face_id, face in enumerate(faces):
        for vertex_id in set(face):
            faces_by_vertex[vertex_id].add(face_id)

    candidates = set()
    for vertex_ids in vertices_by_coordinate.values():
        incident_faces = set()
        for vertex_id in vertex_ids:
            incident_faces.update(faces_by_vertex[vertex_id])
        candidates.update(combinations(sorted(incident_faces), 2))

    # Index-shared pairs are also candidates for direct verification.
    for incident_faces in faces_by_vertex.values():
        candidates.update(combinations(sorted(incident_faces), 2))

    expected = {}
    for face1, face2 in candidates:
        common_coordinates = len(coordinate_sets[face1] & coordinate_sets[face2])
        common_indices = len(index_sets[face1] & index_sets[face2])
        if common_coordinates:
            expected[(face1, face2)] = (
                common_coordinates,
                common_indices,
                int(common_indices > 0),
                int(common_indices == 0),
            )

    actual, duplicate_rows = read_pair_csv("coordinate-shared-pairs.csv")
    actual_only, duplicate_only_rows = read_pair_csv("coordinate-only-pairs.csv")
    expected_only = {pair: values for pair, values in expected.items() if values[3]}

    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    value_mismatches = {
        pair for pair in set(expected) & set(actual) if expected[pair] != actual[pair]
    }
    only_missing = set(expected_only) - set(actual_only)
    only_extra = set(actual_only) - set(expected_only)
    only_value_mismatches = {
        pair
        for pair in set(expected_only) & set(actual_only)
        if expected_only[pair] != actual_only[pair]
    }

    duplicate_degenerate = sum(len(coordinates) < 3 for coordinates in coordinate_sets)
    geometric_zero_area = 0
    for face in faces:
        a, b, c = (vertices[index] for index in face)
        ab = tuple(b[i] - a[i] for i in range(3))
        ac = tuple(c[i] - a[i] for i in range(3))
        cross = (
            ab[1] * ac[2] - ab[2] * ac[1],
            ab[2] * ac[0] - ab[0] * ac[2],
            ab[0] * ac[1] - ab[1] * ac[0],
        )
        geometric_zero_area += cross == (0, 0, 0)

    print("independent_coordinate_shared_pairs", len(expected))
    print("independent_index_shared_pairs", sum(values[2] for values in expected.values()))
    print("independent_coordinate_only_pairs", len(expected_only))
    print("duplicate_coordinate_degenerate_faces", duplicate_degenerate)
    print("geometric_zero_area_faces", geometric_zero_area)
    print("missing", len(missing), "extra", len(extra), "value_mismatches", len(value_mismatches))
    print(
        "coordinate_only_missing",
        len(only_missing),
        "coordinate_only_extra",
        len(only_extra),
        "coordinate_only_value_mismatches",
        len(only_value_mismatches),
    )
    print("duplicate_rows", duplicate_rows, "duplicate_coordinate_only_rows", duplicate_only_rows)

    failed = any(
        [
            missing,
            extra,
            value_mismatches,
            only_missing,
            only_extra,
            only_value_mismatches,
            duplicate_rows,
            duplicate_only_rows,
        ]
    )
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
