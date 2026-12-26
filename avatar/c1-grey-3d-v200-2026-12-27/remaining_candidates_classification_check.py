#!/usr/bin/env python3
"""Independent stage 3B check using exact convex clipping.

Route B does not import route A. It clips one hull polygon against the
other hull's plane and edge half-spaces with exact Fractions, then
derives the intersection dimension from the clipped point set.
"""

import csv
import sys
from decimal import Decimal
from fractions import Fraction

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


def subtract(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def hull(face, vertices):
    points = []
    for index in face:
        if vertices[index] not in points:
            points.append(vertices[index])
    return tuple(points)


def clip_halfspace(polygon, normal, limit):
    """Keep points satisfying dot(normal, point) <= limit."""
    if not polygon:
        return []
    output = []
    previous = polygon[-1]
    previous_value = dot(normal, previous) - limit
    previous_inside = previous_value <= 0
    for current in polygon:
        current_value = dot(normal, current) - limit
        current_inside = current_value <= 0
        if current_inside != previous_inside:
            fraction = Fraction(previous_value, previous_value - current_value)
            output.append(
                tuple(
                    previous[i] + fraction * (current[i] - previous[i])
                    for i in range(3)
                )
            )
        if current_inside:
            output.append(current)
        previous = current
        previous_value = current_value
        previous_inside = current_inside
    return output


def clip_against_triangle(polygon, triangle):
    n = cross(subtract(triangle[1], triangle[0]), subtract(triangle[2], triangle[0]))
    plane_limit = dot(n, triangle[0])
    clipped = clip_halfspace(polygon, n, plane_limit)
    clipped = clip_halfspace(clipped, tuple(-value for value in n), -plane_limit)
    for start, end in [
        (triangle[0], triangle[1]),
        (triangle[1], triangle[2]),
        (triangle[2], triangle[0]),
    ]:
        edge = subtract(end, start)
        # Interior satisfies dot(cross(n, edge), point - start) >= 0.
        inward = cross(n, edge)
        outward = tuple(-value for value in inward)
        clipped = clip_halfspace(clipped, outward, dot(outward, start))
        if not clipped:
            break
    return clipped


def segment_segment_dimension(a, b):
    direction_a = subtract(a[1], a[0])
    direction_b = subtract(b[1], b[0])
    if cross(direction_a, direction_b) == (0, 0, 0):
        if cross(direction_a, subtract(b[0], a[0])) != (0, 0, 0):
            return 0 if set(a) & set(b) else -1
        # Project onto the dominant exact coordinate axis and compare
        # closed intervals. Overlap with positive length is dimension 1.
        axis = max(range(3), key=lambda i: abs(direction_a[i]))
        interval_a = sorted((a[0][axis], a[1][axis]))
        interval_b = sorted((b[0][axis], b[1][axis]))
        overlap_start = max(interval_a[0], interval_b[0])
        overlap_end = min(interval_a[1], interval_b[1])
        if overlap_start < overlap_end:
            return 1
        return 0 if overlap_start == overlap_end else -1

    # Non-parallel segments intersect in at most one point. Solve
    # exactly and require the two parameter values to agree in 3D.
    r = direction_a
    s_dir = direction_b
    r_cross_s = cross(r, s_dir)
    denominator = dot(r_cross_s, r_cross_s)
    q_minus_p = subtract(b[0], a[0])
    if dot(q_minus_p, r_cross_s) != 0:
        return -1
    t = Fraction(dot(cross(q_minus_p, s_dir), r_cross_s), denominator)
    u = Fraction(dot(cross(q_minus_p, r), r_cross_s), denominator)
    if 0 <= t <= 1 and 0 <= u <= 1:
        point_a = tuple(a[0][i] + t * r[i] for i in range(3))
        point_b = tuple(b[0][i] + u * s_dir[i] for i in range(3))
        return 0 if point_a == point_b else -1
    return -1


def dimension_from_points(points):
    unique = list(dict.fromkeys(points))
    if len(unique) <= 1:
        return 0 if unique else -1
    origin = unique[0]
    directions = [subtract(point, origin) for point in unique[1:] if point != origin]
    if all(cross(directions[0], direction) == (0, 0, 0) for direction in directions):
        return 1
    return 2


def clipped_dimension(hull_a, hull_b):
    if len(hull_a) == 2 and len(hull_b) == 2:
        return segment_segment_dimension(hull_a, hull_b)
    if len(hull_b) == 3:
        return dimension_from_points(clip_against_triangle(list(hull_a), hull_b))
    return dimension_from_points(clip_against_triangle(list(hull_b), hull_a))


def main():
    vertices, faces = load_obj_independently()
    hulls = [hull(face, vertices) for face in faces]

    with open("all-mesh-aabb-candidates.csv", newline="", encoding="utf-8") as handle:
        expected_pairs = [
            (int(row["face1"]), int(row["face2"]))
            for row in csv.DictReader(handle)
            if row["prior_status"] != "coordinate_only_classified_point_only"
        ]

    actual = {}
    duplicate_rows = 0
    with open("remaining-candidates-classification.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            pair = (int(row["face1"]), int(row["face2"]))
            if pair in actual:
                duplicate_rows += 1
            actual[pair] = (int(row["intersection_dimension"]), row["classification"])

    labels = {-1: "no_intersection", 0: "point_only", 1: "segment_overlap", 2: "area_overlap"}
    expected = {}
    for face1, face2 in expected_pairs:
        dimension = clipped_dimension(hulls[face1], hulls[face2])
        expected[(face1, face2)] = (dimension, labels.get(dimension, "unresolved"))

    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    mismatches = {
        pair for pair in set(expected) & set(actual) if expected[pair] != actual[pair]
    }
    print("independent_pairs", len(expected))
    print("independent_no_intersection", sum(value[0] == -1 for value in expected.values()))
    print("independent_point_only", sum(value[0] == 0 for value in expected.values()))
    print("independent_segment_overlap", sum(value[0] == 1 for value in expected.values()))
    print("independent_area_overlap", sum(value[0] == 2 for value in expected.values()))
    print("independent_unresolved", sum(value[0] not in labels for value in expected.values()))
    print("missing", len(missing), "extra", len(extra), "mismatches", len(mismatches))
    print("duplicate_rows", duplicate_rows)
    failed = bool(missing or extra or mismatches or duplicate_rows)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
