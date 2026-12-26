#!/usr/bin/env python3
"""Independent check of exact rational endpoint records.

Route B clips face2 against face1, computes barycentric coordinates
from exact signed sub-triangle area vectors, and identifies edges by
exact collinearity/containment. It compares every submitted field.
"""

import csv
import sys
from collections import Counter
from decimal import Decimal
from fractions import Fraction

OBJ = "c1-grey-3d-v201.obj"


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


def intersection_points(triangle_a, triangle_b):
    normal = cross(sub(triangle_a[1], triangle_a[0]), sub(triangle_a[2], triangle_a[0]))
    limit = dot(normal, triangle_a[0])
    polygon = clip(list(triangle_b), normal, limit)
    polygon = clip(polygon, tuple(-v for v in normal), -limit)
    for start, end in [(triangle_a[0], triangle_a[1]), (triangle_a[1], triangle_a[2]), (triangle_a[2], triangle_a[0])]:
        outward = tuple(-v for v in cross(normal, sub(end, start)))
        polygon = clip(polygon, outward, dot(outward, start))
        if not polygon:
            break
    return sorted(dict.fromkeys(polygon))


def barycentric(point, triangle):
    a, b, c = triangle
    normal = cross(sub(b, a), sub(c, a))
    denominator = dot(normal, normal)
    return tuple(dot(cross(sub(q, point), sub(r, point)), normal) / denominator
                 for q, r in [(b, c), (c, a), (a, b)])


def detail(point, face, triangle):
    bary = barycentric(point, triangle)
    if point in triangle:
        return {"class": "vertex", "bary": bary, "edge": "", "edge_t": "",
                "vertex": str(face[triangle.index(point)])}
    for local in [(0, 1), (1, 2), (2, 0)]:
        start, end = triangle[local[0]], triangle[local[1]]
        if cross(sub(end, start), sub(point, start)) == (0, 0, 0) and \
                dot(sub(point, start), sub(point, end)) <= 0:
            return {"class": "edge", "bary": bary,
                    "edge": f"{face[local[0]]}-{face[local[1]]}",
                    "edge_t": dot(sub(point, start), sub(end, start)) / dot(sub(end, start), sub(end, start)),
                    "vertex": ""}
    return {"class": "face_interior", "bary": bary, "edge": "", "edge_t": "", "vertex": ""}


def frac(value):
    return "" if value == "" else f"{value.numerator}/{value.denominator}"


def main():
    vertices, faces = load_obj()
    triangles = [tuple(vertices[i] for i in face) for face in faces]
    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        priority = [row for row in csv.DictReader(handle)
                    if row["category"] == "no_common_coordinate" and row["region"] == "nonmain-nonmain"]
    expected, patterns = {}, Counter()
    for row in priority:
        face1, face2 = int(row["face1"]), int(row["face2"])
        points = intersection_points(triangles[face1], triangles[face2])
        details = [(detail(p, faces[face1], triangles[face1]),
                    detail(p, faces[face2], triangles[face2])) for p in points]
        pattern = ";".join(f"{a['class']}/{b['class']}" for a, b in details)
        patterns[(row["component_pair"], pattern)] += 1
        record = {"face1": str(face1), "face2": str(face2), "cluster_id": row["cluster_id"],
                  "component_pair": row["component_pair"], "pattern": pattern}
        for endpoint_index, (point, pair) in enumerate(zip(points, details), 1):
            prefix = f"endpoint{endpoint_index}"
            for axis, name in enumerate("xyz"):
                record[f"{prefix}_{name}"] = frac(point[axis])
            for face_index, item in enumerate(pair, 1):
                base = f"{prefix}_face{face_index}"
                record[f"{base}_class"] = item["class"]
                for name, value in zip(("alpha", "beta", "gamma"), item["bary"]):
                    record[f"{base}_bary_{name}"] = frac(value)
                record[f"{base}_edge_vertices"] = item["edge"]
                record[f"{base}_edge_t"] = frac(item["edge_t"])
                record[f"{base}_vertex"] = item["vertex"]
        expected[(face1, face2)] = record
    actual, duplicates = {}, 0
    with open("priority409-endpoint-exact.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (int(row["face1"]), int(row["face2"]))
            duplicates += key in actual
            actual[key] = row
    actual_patterns, summary_duplicates = {}, 0
    with open("priority409-endpoint-exact-summary.csv", newline="", encoding="utf-8") as handle:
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
