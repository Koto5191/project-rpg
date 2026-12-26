#!/usr/bin/env python3
"""Exact endpoint-position audit for the priority 409 pairs.

Route A clips face1 against face2's plane and edge half-spaces with
exact Fractions. Each of the two intersection endpoints is classified
on each triangle by exact barycentric coordinates: no zero coordinate
means face_interior, one zero means edge, two zeros means vertex.
Endpoints are sorted lexicographically by exact coordinates.
No cause, design-intent, or repair conclusion is drawn.
"""

import csv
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
    normal = cross(sub(hull_b[1], hull_b[0]), sub(hull_b[2], hull_b[0]))
    limit = dot(normal, hull_b[0])
    polygon = clip(list(hull_a), normal, limit)
    polygon = clip(polygon, tuple(-v for v in normal), -limit)
    for start, end in [(hull_b[0], hull_b[1]), (hull_b[1], hull_b[2]), (hull_b[2], hull_b[0])]:
        outward = tuple(-v for v in cross(normal, sub(end, start)))
        polygon = clip(polygon, outward, dot(outward, start))
        if not polygon:
            break
    return sorted(dict.fromkeys(polygon))


def classify(point, triangle):
    a, b, c = triangle
    v0, v1, v2 = sub(b, a), sub(c, a), sub(point, a)
    d00, d01, d11 = dot(v0, v0), dot(v0, v1), dot(v1, v1)
    d20, d21 = dot(v2, v0), dot(v2, v1)
    denominator = d00 * d11 - d01 * d01
    beta = (d11 * d20 - d01 * d21) / denominator
    gamma = (d00 * d21 - d01 * d20) / denominator
    alpha = 1 - beta - gamma
    zeros = sum(value == 0 for value in (alpha, beta, gamma))
    return {0: "face_interior", 1: "edge", 2: "vertex"}[zeros]


def main():
    vertices, faces = load_obj()
    hulls = [hull(face, vertices) for face in faces]
    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        priority = [row for row in csv.DictReader(handle)
                    if row["category"] == "no_common_coordinate" and row["region"] == "nonmain-nonmain"]
    rows, patterns = [], Counter()
    for row in priority:
        face1, face2 = int(row["face1"]), int(row["face2"])
        points = intersection_points(hulls[face1], hulls[face2])
        assert len(points) == 2, (face1, face2, len(points))
        classes = [(classify(p, hulls[face1]), classify(p, hulls[face2])) for p in points]
        pattern = ";".join(f"{a}/{b}" for a, b in classes)
        patterns[(row["component_pair"], pattern)] += 1
        rows.append({
            "face1": face1, "face2": face2, "cluster_id": row["cluster_id"],
            "component_pair": row["component_pair"],
            "endpoint1_x": f"{float(points[0][0]):.9f}", "endpoint1_y": f"{float(points[0][1]):.9f}", "endpoint1_z": f"{float(points[0][2]):.9f}",
            "endpoint1_on_face1": classes[0][0], "endpoint1_on_face2": classes[0][1],
            "endpoint2_x": f"{float(points[1][0]):.9f}", "endpoint2_y": f"{float(points[1][1]):.9f}", "endpoint2_z": f"{float(points[1][2]):.9f}",
            "endpoint2_on_face1": classes[1][0], "endpoint2_on_face2": classes[1][1],
            "pattern": pattern,
        })
    with open("priority409-endpoint.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    with open("priority409-endpoint-summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle); writer.writerow(["component_pair", "pattern", "pairs"])
        for (component, pattern), count in sorted(patterns.items()):
            writer.writerow([component, pattern, count])
    print("priority_409_pairs", len(rows))
    print("priority_409_foot_leg", sum(r["component_pair"] in ("foot_a_leg_a", "foot_b_leg_b") for r in rows))
    print("priority_409_face_face", sum(r["component_pair"] == "face_face" for r in rows))
    for (component, pattern), count in sorted(patterns.items()):
        print(component, pattern, count)


if __name__ == "__main__":
    main()
