#!/usr/bin/env python3
"""Independent cluster-geometry check using exact convex clipping.

Route B clips one triangle against the other triangle's plane and edge
half-spaces with exact Fractions. It recomputes every non-ordinary
pair's intersection endpoints, then each cluster's bounding box and
arithmetic-mean center, and compares them with cluster-geometry.csv.
Center means arithmetic mean of the two intersection endpoints from
every pair in the cluster, not the bounding-box center.
"""

import csv
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction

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
                vertices.append(tuple(Fraction(Decimal(field)) for field in fields[1:4]))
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


def clipped_intersection_points(hull_a, hull_b):
    n = cross(subtract(hull_b[1], hull_b[0]), subtract(hull_b[2], hull_b[0]))
    plane_limit = dot(n, hull_b[0])
    polygon = clip_halfspace(list(hull_a), n, plane_limit)
    polygon = clip_halfspace(polygon, tuple(-value for value in n), -plane_limit)
    for start, end in [
        (hull_b[0], hull_b[1]),
        (hull_b[1], hull_b[2]),
        (hull_b[2], hull_b[0]),
    ]:
        inward = cross(n, subtract(end, start))
        outward = tuple(-value for value in inward)
        polygon = clip_halfspace(polygon, outward, dot(outward, start))
        if not polygon:
            break
    return list(dict.fromkeys(polygon))


def format_number(value):
    return f"{float(value):.6f}"


def main():
    vertices, faces = load_obj_independently()
    hulls = [hull(face, vertices) for face in faces]

    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        cause_rows = [
            row for row in csv.DictReader(handle) if row["category"] != "ordinary_shared_edge"
        ]

    clusters = defaultdict(list)
    point_count_distribution = Counter()
    boundary_pairs = 0
    for row in cause_rows:
        points = clipped_intersection_points(
            hulls[int(row["face1"])], hulls[int(row["face2"])]
        )
        point_count_distribution[len(points)] += 1
        vertex_points = set(hulls[int(row["face1"])]) | set(hulls[int(row["face2"])])
        if any(point in vertex_points for point in points):
            boundary_pairs += 1
        clusters[int(row["cluster_id"])].append((row, points))

    expected = {}
    for cluster_id, items in clusters.items():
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
        expected[cluster_id] = (
            len(items),
            len(face_ids),
            ";".join(f"{name}:{count}" for name, count in sorted(categories.items())),
            ";".join(f"{name}:{count}" for name, count in sorted(component_pairs.items())),
            format_number(minimum[0]),
            format_number(minimum[1]),
            format_number(minimum[2]),
            format_number(maximum[0]),
            format_number(maximum[1]),
            format_number(maximum[2]),
            format_number(center[0]),
            format_number(center[1]),
            format_number(center[2]),
        )

    actual = {}
    duplicates = 0
    with open("cluster-geometry.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            cluster_id = int(row["cluster_id"])
            if cluster_id in actual:
                duplicates += 1
            actual[cluster_id] = (
                int(row["pairs"]),
                int(row["faces"]),
                row["categories"],
                row["component_pairs"],
                row["bbox_min_x"],
                row["bbox_min_y"],
                row["bbox_min_z"],
                row["bbox_max_x"],
                row["bbox_max_y"],
                row["bbox_max_z"],
                row["center_x"],
                row["center_y"],
                row["center_z"],
            )

    priority_409 = [
        row
        for row in cause_rows
        if row["category"] == "no_common_coordinate" and row["region"] == "nonmain-nonmain"
    ]
    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    mismatches = {
        cluster_id
        for cluster_id in set(expected) & set(actual)
        if expected[cluster_id] != actual[cluster_id]
    }
    print("independent_clusters", len(expected))
    print("independent_nonordinary_pairs", len(cause_rows))
    print(
        "intersection_point_count_distribution",
        dict(sorted(point_count_distribution.items())),
    )
    print("pairs_with_vertex_endpoint", boundary_pairs)
    print("priority_409_pairs", len(priority_409))
    print(
        "priority_409_foot_leg",
        sum(
            row["component_pair"] in ("foot_a_leg_a", "foot_b_leg_b")
            for row in priority_409
        ),
    )
    print(
        "priority_409_face_face",
        sum(row["component_pair"] == "face_face" for row in priority_409),
    )
    print("missing", len(missing), "extra", len(extra), "mismatches", len(mismatches))
    print("duplicate_rows", duplicates)
    failed = bool(missing or extra or mismatches or duplicates)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
