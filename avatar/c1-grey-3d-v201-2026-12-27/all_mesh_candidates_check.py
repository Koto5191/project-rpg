#!/usr/bin/env python3
"""Independent stage 3A candidate check using a y-axis sweep.

Route B does not import route A. It parses coordinates with Decimal,
sweeps on y rather than x, derives pair fields directly, and compares
both the new exact candidate CSV and the pre-existing AABB CSV.
"""

import csv
import sys
from decimal import Decimal

OBJ = "c1-grey-3d-v201.obj"


def load_obj_independently():
    vertices = []
    faces = []
    with open(OBJ, encoding="utf-8") as handle:
        for raw_line in handle:
            fields = raw_line.strip().split()
            if not fields:
                continue
            if fields[0] == "v":
                point = []
                for field in fields[1:4]:
                    scaled = Decimal(field) * Decimal(1000000)
                    if scaled != scaled.to_integral_value():
                        raise ValueError(f"coordinate is not exact at scale 1000000: {field}")
                    point.append(int(scaled))
                vertices.append(tuple(point))
            elif fields[0] == "f":
                faces.append(tuple(int(field.split("/")[0]) - 1 for field in fields[1:4]))
    return vertices, faces


def expected_candidates(vertices, faces):
    bounds = []
    for face in faces:
        points = [vertices[index] for index in face]
        bounds.append(
            (
                tuple(min(point[axis] for point in points) for axis in range(3)),
                tuple(max(point[axis] for point in points) for axis in range(3)),
            )
        )

    order = sorted(range(len(faces)), key=lambda face_id: (bounds[face_id][0][1], face_id))
    active = []
    candidates = set()
    for face_id in order:
        min_y = bounds[face_id][0][1]
        active = [other for other in active if bounds[other][1][1] >= min_y]
        for other in active:
            if all(
                bounds[other][0][axis] <= bounds[face_id][1][axis]
                and bounds[face_id][0][axis] <= bounds[other][1][axis]
                for axis in (0, 2)
            ):
                candidates.add(tuple(sorted((other, face_id))))
        active.append(face_id)

    expected = {}
    for face1, face2 in candidates:
        region = (
            "main-main"
            if face2 < 22406
            else ("main-nonmain" if face1 < 22406 else "nonmain-nonmain")
        )
        common_indices = len(set(faces[face1]) & set(faces[face2]))
        coordinates1 = {vertices[index] for index in faces[face1]}
        coordinates2 = {vertices[index] for index in faces[face2]}
        common_coordinates = len(coordinates1 & coordinates2)
        if common_indices:
            prior_status = "index_shared_not_fully_classified"
        elif common_coordinates:
            prior_status = "coordinate_only_classified_point_only"
        else:
            prior_status = "no_common_coordinate_unclassified"
        expected[(face1, face2)] = (
            region,
            common_indices,
            common_coordinates,
            prior_status,
        )
    return expected


def read_new_csv():
    actual = {}
    duplicates = 0
    with open("all-mesh-aabb-candidates.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            pair = (int(row["face1"]), int(row["face2"]))
            if pair in actual:
                duplicates += 1
            actual[pair] = (
                row["region"],
                int(row["common_indices"]),
                int(row["common_coordinates"]),
                row["prior_status"],
            )
    return actual, duplicates


def read_existing_csv():
    actual = {}
    duplicates = 0
    with open("aabb_candidates.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            pair = (int(row["face1"]), int(row["face2"]))
            if pair in actual:
                duplicates += 1
            actual[pair] = (row["region"], int(row["shared"]))
    return actual, duplicates


def main():
    vertices, faces = load_obj_independently()
    expected = expected_candidates(vertices, faces)
    actual, duplicate_rows = read_new_csv()
    existing, existing_duplicate_rows = read_existing_csv()
    expected_existing = {
        pair: (values[0], values[1]) for pair, values in expected.items()
    }

    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    mismatches = {
        pair for pair in set(expected) & set(actual) if expected[pair] != actual[pair]
    }
    existing_missing = set(expected_existing) - set(existing)
    existing_extra = set(existing) - set(expected_existing)
    existing_mismatches = {
        pair
        for pair in set(expected_existing) & set(existing)
        if expected_existing[pair] != existing[pair]
    }

    print("independent_aabb_candidates", len(expected))
    print(
        "independent_no_common_coordinate_unclassified",
        sum(values[3] == "no_common_coordinate_unclassified" for values in expected.values()),
    )
    print("missing", len(missing), "extra", len(extra), "mismatches", len(mismatches))
    print(
        "existing_missing",
        len(existing_missing),
        "existing_extra",
        len(existing_extra),
        "existing_mismatches",
        len(existing_mismatches),
    )
    print(
        "duplicate_rows",
        duplicate_rows,
        "existing_duplicate_rows",
        existing_duplicate_rows,
    )
    failed = any(
        [
            missing,
            extra,
            mismatches,
            existing_missing,
            existing_extra,
            existing_mismatches,
            duplicate_rows,
            existing_duplicate_rows,
        ]
    )
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
