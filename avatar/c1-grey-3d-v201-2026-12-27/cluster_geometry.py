#!/usr/bin/env python3
"""Spatial summary of the 41 non-ordinary segment-overlap clusters."""

import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

OBJ = Path("c1-grey-3d-v201.obj")


def load_obj():
    vertices = []
    faces = []
    with OBJ.open(encoding="utf-8") as handle:
        for line in handle:
            parts = line.split()
            if not parts:
                continue
            if parts[0] == "v":
                vertices.append(tuple(Fraction(value) for value in parts[1:4]))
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


def hull(face, vertices):
    points = []
    for index in face:
        if vertices[index] not in points:
            points.append(vertices[index])
    return tuple(points)


def point_in_triangle(point, triangle):
    n = cross(subtract(triangle[1], triangle[0]), subtract(triangle[2], triangle[0]))
    if dot(n, subtract(point, triangle[0])) != 0:
        return False
    edges = [
        (triangle[0], triangle[1]),
        (triangle[1], triangle[2]),
        (triangle[2], triangle[0]),
    ]
    return all(dot(cross(subtract(b, a), subtract(point, a)), n) >= 0 for a, b in edges)


def segment_triangle(p, p2, triangle):
    n = cross(subtract(triangle[1], triangle[0]), subtract(triangle[2], triangle[0]))
    direction = subtract(p2, p)
    denominator = dot(n, direction)
    if denominator == 0:
        return []
    t = Fraction(dot(n, subtract(triangle[0], p)), denominator)
    if not (0 <= t <= 1):
        return []
    point = add(p, multiply(direction, t))
    return [point] if point_in_triangle(point, triangle) else []


def segment_segment(p, p2, q, q2):
    r = subtract(p2, p)
    s = subtract(q2, q)
    r_cross_s = cross(r, s)
    denominator = dot(r_cross_s, r_cross_s)
    if denominator == 0:
        return []
    q_minus_p = subtract(q, p)
    t = Fraction(dot(cross(q_minus_p, s), r_cross_s), denominator)
    u = Fraction(dot(cross(q_minus_p, r), r_cross_s), denominator)
    if 0 <= t <= 1 and 0 <= u <= 1:
        from_p = add(p, multiply(r, t))
        from_q = add(q, multiply(s, u))
        return [from_p] if from_p == from_q else []
    return []


def edges(triangle):
    return [
        (triangle[0], triangle[1]),
        (triangle[1], triangle[2]),
        (triangle[2], triangle[0]),
    ]


def intersection_points(hull_a, hull_b):
    points = set()
    for point in hull_a:
        if point_in_triangle(point, hull_b):
            points.add(point)
    for point in hull_b:
        if point_in_triangle(point, hull_a):
            points.add(point)
    for p, p2 in edges(hull_a):
        for q, q2 in edges(hull_b):
            points.update(segment_segment(p, p2, q, q2))
        points.update(segment_triangle(p, p2, hull_b))
    for q, q2 in edges(hull_b):
        points.update(segment_triangle(q, q2, hull_a))
    return list(points)


def format_number(value):
    return f"{float(value):.6f}"


def main():
    vertices, faces = load_obj()
    hulls = [hull(face, vertices) for face in faces]
    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        cause_rows = [
            row for row in csv.DictReader(handle) if row["category"] != "ordinary_shared_edge"
        ]

    clusters = defaultdict(list)
    for row in cause_rows:
        points = intersection_points(hulls[int(row["face1"])], hulls[int(row["face2"])])
        clusters[int(row["cluster_id"])].append((row, points))

    output_rows = []
    for cluster_id in sorted(clusters):
        items = clusters[cluster_id]
        all_points = [point for _, points in items for point in points]
        face_ids = {int(row["face1"]) for row, _ in items} | {
            int(row["face2"]) for row, _ in items
        }
        categories = Counter(row["category"] for row, _ in items)
        component_pairs = Counter(row["component_pair"] for row, _ in items)
        minimum = [min(point[axis] for point in all_points) for axis in range(3)]
        maximum = [max(point[axis] for point in all_points) for axis in range(3)]
        center = [
            sum(point[axis] for point in all_points) / len(all_points) for axis in range(3)
        ]
        output_rows.append(
            {
                "cluster_id": cluster_id,
                "pairs": len(items),
                "faces": len(face_ids),
                "categories": ";".join(
                    f"{name}:{count}" for name, count in sorted(categories.items())
                ),
                "component_pairs": ";".join(
                    f"{name}:{count}" for name, count in sorted(component_pairs.items())
                ),
                "bbox_min_x": format_number(minimum[0]),
                "bbox_min_y": format_number(minimum[1]),
                "bbox_min_z": format_number(minimum[2]),
                "bbox_max_x": format_number(maximum[0]),
                "bbox_max_y": format_number(maximum[1]),
                "bbox_max_z": format_number(maximum[2]),
                "center_x": format_number(center[0]),
                "center_y": format_number(center[1]),
                "center_z": format_number(center[2]),
            }
        )

    fieldnames = list(output_rows[0])
    with open("cluster-geometry.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    priority_409 = [
        row
        for row in cause_rows
        if row["category"] == "no_common_coordinate" and row["region"] == "nonmain-nonmain"
    ]
    summary = [
        ("nonordinary_pairs", len(cause_rows)),
        ("clusters", len(output_rows)),
        ("priority_409_pairs", len(priority_409)),
        (
            "priority_409_foot_leg",
            sum(row["component_pair"] in ("foot_a_leg_a", "foot_b_leg_b") for row in priority_409),
        ),
        (
            "priority_409_face_face",
            sum(row["component_pair"] == "face_face" for row in priority_409),
        ),
    ]
    with open("cluster-geometry-summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["metric", "value"])
        writer.writerows(summary)

    for metric, value in summary:
        print(metric, value)


if __name__ == "__main__":
    main()
