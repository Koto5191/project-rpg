#!/usr/bin/env python3
"""Independent check of the priority-409 endpoint audit.

Route B clips face2 against face1 (the opposite direction from
priority409_endpoint.py), sorts endpoints lexicographically, and
classifies each endpoint by exact vertex equality and exact edge
collinearity/containment tests instead of barycentric coordinates.
It compares every submitted row and summary row.
"""

import csv
import sys
from collections import Counter
from decimal import Decimal
from fractions import Fraction

OBJ = "c1-grey-3d-v200.obj"


def load_obj():
    vertices, faces = [], []
    with open(OBJ, encoding="utf-8") as handle:
        for raw in handle:
            fields = raw.strip().split()
            if not fields:
                continue
            if fields[0] == "v":
                vertices.append(tuple(Fraction(Decimal(f)) for f in fields[1:4]))
            elif fields[0] == "f":
                faces.append(tuple(int(f.split("/")[0]) - 1 for f in fields[1:4]))
    return vertices, faces


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def hull(face, vertices):
    points = []
    for index in face:
        if vertices[index] not in points:
            points.append(vertices[index])
    return tuple(points)


def clip(polygon, normal, limit):
    if not polygon:
        return []
    output, previous = [], polygon[-1]
    previous_value = dot(normal, previous) - limit
    previous_inside = previous_value <= 0
    for current in polygon:
        current_value = dot(normal, current) - limit
        current_inside = current_value <= 0
        if current_inside != previous_inside:
            fraction = Fraction(previous_value, previous_value - current_value)
            output.append(tuple(previous[i] + fraction * (current[i] - previous[i]) for i in range(3)))
        if current_inside:
            output.append(current)
        previous, previous_value, previous_inside = current, current_value, current_inside
    return output


def intersection_points(hull_a, hull_b):
    # Opposite clipping direction from route A.
    normal = cross(sub(hull_a[1], hull_a[0]), sub(hull_a[2], hull_a[0]))
    limit = dot(normal, hull_a[0])
    polygon = clip(list(hull_b), normal, limit)
    polygon = clip(polygon, tuple(-v for v in normal), -limit)
    for start, end in [(hull_a[0], hull_a[1]), (hull_a[1], hull_a[2]), (hull_a[2], hull_a[0])]:
        outward = tuple(-v for v in cross(normal, sub(end, start)))
        polygon = clip(polygon, outward, dot(outward, start))
        if not polygon:
            break
    return sorted(dict.fromkeys(polygon))


def classify(point, triangle):
    if point in triangle:
        return "vertex"
    for start, end in [(triangle[0], triangle[1]), (triangle[1], triangle[2]), (triangle[2], triangle[0])]:
        if cross(sub(end, start), sub(point, start)) == (0, 0, 0):
            if dot(sub(point, start), sub(point, end)) <= 0:
                return "edge"
    return "face_interior"


def main():
    vertices, faces = load_obj()
    hulls = [hull(face, vertices) for face in faces]
    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        priority = [row for row in csv.DictReader(handle)
                    if row["category"] == "no_common_coordinate" and row["region"] == "nonmain-nonmain"]
    expected, patterns = {}, Counter()
    for row in priority:
        face1, face2 = int(row["face1"]), int(row["face2"])
        points = intersection_points(hulls[face1], hulls[face2])
        classes = [(classify(p, hulls[face1]), classify(p, hulls[face2])) for p in points]
        pattern = ";".join(f"{a}/{b}" for a, b in classes)
        patterns[(row["component_pair"], pattern)] += 1
        expected[(face1, face2)] = (
            row["cluster_id"], row["component_pair"],
            f"{float(points[0][0]):.9f}", f"{float(points[0][1]):.9f}", f"{float(points[0][2]):.9f}",
            classes[0][0], classes[0][1],
            f"{float(points[1][0]):.9f}", f"{float(points[1][1]):.9f}", f"{float(points[1][2]):.9f}",
            classes[1][0], classes[1][1], pattern,
        )
    actual, duplicates = {}, 0
    with open("priority409-endpoint.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (int(row["face1"]), int(row["face2"]))
            duplicates += key in actual
            actual[key] = (
                row["cluster_id"], row["component_pair"],
                row["endpoint1_x"], row["endpoint1_y"], row["endpoint1_z"],
                row["endpoint1_on_face1"], row["endpoint1_on_face2"],
                row["endpoint2_x"], row["endpoint2_y"], row["endpoint2_z"],
                row["endpoint2_on_face1"], row["endpoint2_on_face2"], row["pattern"],
            )
    actual_patterns, summary_duplicates = {}, 0
    with open("priority409-endpoint-summary.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["component_pair"], row["pattern"])
            summary_duplicates += key in actual_patterns
            actual_patterns[key] = int(row["pairs"])
    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    mismatches = {k for k in set(expected) & set(actual) if expected[k] != actual[k]}
    summary_missing = set(patterns) - set(actual_patterns)
    summary_extra = set(actual_patterns) - set(patterns)
    summary_mismatches = {k for k in set(patterns) & set(actual_patterns) if patterns[k] != actual_patterns[k]}
    print("independent_priority_409_pairs", len(expected))
    print("missing", len(missing), "extra", len(extra), "mismatches", len(mismatches))
    print("duplicate_rows", duplicates)
    print("summary_missing", len(summary_missing), "summary_extra", len(summary_extra),
          "summary_mismatches", len(summary_mismatches))
    print("summary_duplicate_rows", summary_duplicates)
    failed = bool(missing or extra or mismatches or duplicates or summary_missing
                  or summary_extra or summary_mismatches or summary_duplicates)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
