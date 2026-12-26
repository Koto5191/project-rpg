#!/usr/bin/env python3
"""Stage 3B exact geometric classification of remaining AABB candidates.

Route A collects exact candidate vertices of the convex-hull
intersection: hull vertices inside the other hull, edge/edge
intersections, and edge/triangle plane intersections. Coordinates are
scaled integers; intersection points are exact Fractions.
"""

import csv
from collections import Counter
from fractions import Fraction
from pathlib import Path

OBJ = Path("c1-grey-3d-v201.obj")
SCALE = 1_000_000


def parse_scaled(text):
    sign = -1 if text.startswith("-") else 1
    body = text[1:] if text[0] in "+-" else text
    if "e" in body or "E" in body:
        raise ValueError(f"scientific notation is not expected: {text}")
    whole, _, frac = body.partition(".")
    if len(frac) > 6:
        raise ValueError(f"more than six decimal places: {text}")
    return sign * (int(whole or "0") * SCALE + int((frac + "000000")[:6] or "0"))


def load_obj():
    vertices = []
    faces = []
    with OBJ.open(encoding="utf-8") as handle:
        for line in handle:
            parts = line.split()
            if not parts:
                continue
            if parts[0] == "v":
                vertices.append(tuple(parse_scaled(value) for value in parts[1:4]))
            elif parts[0] == "f":
                faces.append(tuple(int(value.split("/")[0]) - 1 for value in parts[1:4]))
    return vertices, faces


def subtract(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def add(a, b):
    return tuple(a[i] + b[i] for i in range(3))


def multiply(a, scalar):
    return tuple(value * scalar for value in a)


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def hull_points(face, vertices):
    points = []
    for index in face:
        point = vertices[index]
        if point not in points:
            points.append(point)
    return tuple(points)


def normal(triangle):
    return cross(subtract(triangle[1], triangle[0]), subtract(triangle[2], triangle[0]))


def point_on_segment(point, start, end):
    return (
        cross(subtract(end, start), subtract(point, start)) == (0, 0, 0)
        and dot(subtract(point, start), subtract(point, end)) <= 0
    )


def point_in_hull(point, hull):
    if len(hull) == 2:
        return point_on_segment(point, hull[0], hull[1])
    if len(hull) != 3:
        raise ValueError(f"unsupported hull size: {len(hull)}")
    n = normal(hull)
    if dot(n, subtract(point, hull[0])) != 0:
        return False
    edges = [(hull[0], hull[1]), (hull[1], hull[2]), (hull[2], hull[0])]
    return all(dot(cross(subtract(b, a), subtract(point, a)), n) >= 0 for a, b in edges)


def segment_segment_intersection(p, p2, q, q2):
    r = subtract(p2, p)
    s = subtract(q2, q)
    r_cross_s = cross(r, s)
    denominator = dot(r_cross_s, r_cross_s)
    if denominator == 0:
        # Parallel/collinear overlap endpoints, if any, are hull
        # vertices lying on the other segment and are collected there.
        return []
    q_minus_p = subtract(q, p)
    t = Fraction(dot(cross(q_minus_p, s), r_cross_s), denominator)
    u = Fraction(dot(cross(q_minus_p, r), r_cross_s), denominator)
    if not (0 <= t <= 1 and 0 <= u <= 1):
        return []
    from_p = add(p, multiply(r, t))
    from_q = add(q, multiply(s, u))
    return [from_p] if from_p == from_q else []


def segment_triangle_intersection(p, p2, hull):
    if len(hull) != 3:
        return []
    n = normal(hull)
    direction = subtract(p2, p)
    denominator = dot(n, direction)
    if denominator == 0:
        return []
    t = Fraction(dot(n, subtract(hull[0], p)), denominator)
    if not (0 <= t <= 1):
        return []
    point = add(p, multiply(direction, t))
    return [point] if point_in_hull(point, hull) else []


def edges(hull):
    if len(hull) == 2:
        return [(hull[0], hull[1])]
    return [(hull[0], hull[1]), (hull[1], hull[2]), (hull[2], hull[0])]


def intersection_dimension(hull_a, hull_b):
    points = set()
    for point in hull_a:
        if point_in_hull(point, hull_b):
            points.add(point)
    for point in hull_b:
        if point_in_hull(point, hull_a):
            points.add(point)
    for p, p2 in edges(hull_a):
        for q, q2 in edges(hull_b):
            points.update(segment_segment_intersection(p, p2, q, q2))
        points.update(segment_triangle_intersection(p, p2, hull_b))
    for q, q2 in edges(hull_b):
        points.update(segment_triangle_intersection(q, q2, hull_a))

    points = list(points)
    if not points:
        return -1
    if len(points) == 1:
        return 0
    origin = points[0]
    directions = [subtract(point, origin) for point in points[1:] if point != origin]
    if all(cross(directions[0], direction) == (0, 0, 0) for direction in directions):
        return 1
    return 2


def coplanar_or_collinear(hull_a, hull_b):
    if len(hull_a) == 3 and len(hull_b) == 3:
        return (
            cross(normal(hull_a), normal(hull_b)) == (0, 0, 0)
            and dot(normal(hull_a), subtract(hull_b[0], hull_a[0])) == 0
        )
    if len(hull_a) == 2 and len(hull_b) == 2:
        direction_a = subtract(hull_a[1], hull_a[0])
        direction_b = subtract(hull_b[1], hull_b[0])
        return (
            cross(direction_a, direction_b) == (0, 0, 0)
            and cross(direction_a, subtract(hull_b[0], hull_a[0])) == (0, 0, 0)
        )
    segment, triangle = (hull_a, hull_b) if len(hull_a) == 2 else (hull_b, hull_a)
    n = normal(triangle)
    return (
        dot(n, subtract(segment[1], segment[0])) == 0
        and dot(n, subtract(segment[0], triangle[0])) == 0
    )


def face_class(face):
    return "main" if max(face) < 11205 else "nonmain"


def main():
    vertices, faces = load_obj()
    hulls = [hull_points(face, vertices) for face in faces]
    duplicate_degenerate = [len(hull) < 3 for hull in hulls]
    geometric_zero_area = []
    for face in faces:
        a, b, c = (vertices[index] for index in face)
        geometric_zero_area.append(cross(subtract(b, a), subtract(c, a)) == (0, 0, 0))

    with open("all-mesh-aabb-candidates.csv", newline="", encoding="utf-8") as handle:
        candidate_rows = [
            row
            for row in csv.DictReader(handle)
            if row["prior_status"] != "coordinate_only_classified_point_only"
        ]
    pairs = [(int(row["face1"]), int(row["face2"])) for row in candidate_rows]
    candidate_info = {
        (int(row["face1"]), int(row["face2"])): row for row in candidate_rows
    }

    labels = {-1: "no_intersection", 0: "point_only", 1: "segment_overlap", 2: "area_overlap"}
    rows = []
    counts = Counter()
    for face1, face2 in pairs:
        hull_a = hulls[face1]
        hull_b = hulls[face2]
        dimension = intersection_dimension(hull_a, hull_b)
        label = labels[dimension]
        coplanar = coplanar_or_collinear(hull_a, hull_b)
        row = {
            "face1": face1,
            "face2": face2,
            "face1_class": face_class(faces[face1]),
            "face2_class": face_class(faces[face2]),
            "face1_hull": "segment" if len(hull_a) == 2 else "triangle",
            "face2_hull": "segment" if len(hull_b) == 2 else "triangle",
            "face1_duplicate_degenerate": int(duplicate_degenerate[face1]),
            "face2_duplicate_degenerate": int(duplicate_degenerate[face2]),
            "face1_geometric_zero_area": int(geometric_zero_area[face1]),
            "face2_geometric_zero_area": int(geometric_zero_area[face2]),
            "coplanar_or_collinear": int(coplanar),
            "region": candidate_info[(face1, face2)]["region"],
            "common_indices": int(candidate_info[(face1, face2)]["common_indices"]),
            "common_coordinates": int(candidate_info[(face1, face2)]["common_coordinates"]),
            "prior_status": candidate_info[(face1, face2)]["prior_status"],
            "intersection_dimension": dimension,
            "classification": label,
        }
        rows.append(row)
        counts[("classification", label)] += 1
        counts[("hull_pair", f"{row['face1_hull']}_{row['face2_hull']}")] += 1
        counts[("class_pair", f"{row['face1_class']}_{row['face2_class']}")] += 1
        counts[("coplanar_or_collinear", str(int(coplanar)))] += 1
        counts[("prior_status_classification", f"{row['prior_status']}:{label}")] += 1
        counts[("region_classification", f"{row['region']}:{label}")] += 1
        counts[("degenerate_involved", str(int(row["face1_duplicate_degenerate"] or row["face2_duplicate_degenerate"])))] += 1

    fieldnames = list(rows[0]) if rows else []
    with open("remaining-candidates-classification.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    summary = [
        ("remaining_candidate_pairs", len(rows)),
        ("no_intersection", counts[("classification", "no_intersection")]),
        ("point_only", counts[("classification", "point_only")]),
        ("segment_overlap", counts[("classification", "segment_overlap")]),
        ("area_overlap", counts[("classification", "area_overlap")]),
        ("unresolved", 0),
        ("segment_segment", counts[("hull_pair", "segment_segment")]),
        ("segment_triangle", counts[("hull_pair", "segment_triangle")]),
        ("triangle_segment", counts[("hull_pair", "triangle_segment")]),
        ("triangle_triangle", counts[("hull_pair", "triangle_triangle")]),
        ("main_main", counts[("class_pair", "main_main")]),
        ("main_nonmain", counts[("class_pair", "main_nonmain")]),
        ("nonmain_main", counts[("class_pair", "nonmain_main")]),
        ("nonmain_nonmain", counts[("class_pair", "nonmain_nonmain")]),
        ("coplanar_or_collinear", counts[("coplanar_or_collinear", "1")]),
        ("not_coplanar_or_collinear", counts[("coplanar_or_collinear", "0")]),
        ("degenerate_involved", counts[("degenerate_involved", "1")]),
        ("degenerate_not_involved", counts[("degenerate_involved", "0")]),
    ]
    for (kind, key), value in sorted(counts.items()):
        if kind in ("prior_status_classification", "region_classification"):
            summary.append((f"{kind}:{key}", value))
    with open("remaining-candidates-classification-summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["metric", "value"])
        writer.writerows(summary)

    for metric, value in summary:
        print(metric, value)


if __name__ == "__main__":
    main()
