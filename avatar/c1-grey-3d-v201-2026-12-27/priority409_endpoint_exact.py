#!/usr/bin/env python3
"""Exact rational endpoint records for the priority 409 pairs.

Route A clips face1 against face2 with exact Fractions. For every
endpoint it stores exact rational coordinates, exact barycentric
coordinates on both triangles, the identified edge (global 0-based
vertex indices) and exact edge parameter when on an edge, and the
global vertex index when on a vertex. No tolerance is used.
"""

import csv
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
    normal = cross(sub(triangle_b[1], triangle_b[0]), sub(triangle_b[2], triangle_b[0]))
    limit = dot(normal, triangle_b[0])
    polygon = clip(list(triangle_a), normal, limit)
    polygon = clip(polygon, tuple(-v for v in normal), -limit)
    for start, end in [(triangle_b[0], triangle_b[1]), (triangle_b[1], triangle_b[2]), (triangle_b[2], triangle_b[0])]:
        outward = tuple(-v for v in cross(normal, sub(end, start)))
        polygon = clip(polygon, outward, dot(outward, start))
        if not polygon:
            break
    return sorted(dict.fromkeys(polygon))


def barycentric(point, triangle):
    a, b, c = triangle
    v0, v1, v2 = sub(b, a), sub(c, a), sub(point, a)
    d00, d01, d11 = dot(v0, v0), dot(v0, v1), dot(v1, v1)
    d20, d21 = dot(v2, v0), dot(v2, v1)
    denominator = d00 * d11 - d01 * d01
    beta = (d11 * d20 - d01 * d21) / denominator
    gamma = (d00 * d21 - d01 * d20) / denominator
    return (1 - beta - gamma, beta, gamma)


def detail(point, face, triangle):
    bary = barycentric(point, triangle)
    zeros = [i for i, value in enumerate(bary) if value == 0]
    result = {"class": {0: "face_interior", 1: "edge", 2: "vertex"}[len(zeros)],
              "bary": bary, "edge": "", "edge_t": "", "vertex": ""}
    if len(zeros) == 1:
        local = next(edge for edge in [(0, 1), (1, 2), (2, 0)] if zeros[0] not in edge)
        start, end = triangle[local[0]], triangle[local[1]]
        result["edge"] = f"{face[local[0]]}-{face[local[1]]}"
        result["edge_t"] = dot(sub(point, start), sub(end, start)) / dot(sub(end, start), sub(end, start))
    elif len(zeros) == 2:
        local = [i for i in range(3) if i not in zeros][0]
        result["vertex"] = str(face[local])
    return result


def frac(value):
    return "" if value == "" else f"{value.numerator}/{value.denominator}"


def main():
    vertices, faces = load_obj()
    triangles = [tuple(vertices[i] for i in face) for face in faces]
    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        priority = [row for row in csv.DictReader(handle)
                    if row["category"] == "no_common_coordinate" and row["region"] == "nonmain-nonmain"]
    rows, patterns = [], Counter()
    for row in priority:
        face1, face2 = int(row["face1"]), int(row["face2"])
        points = intersection_points(triangles[face1], triangles[face2])
        assert len(points) == 2
        details = [(detail(p, faces[face1], triangles[face1]),
                    detail(p, faces[face2], triangles[face2])) for p in points]
        pattern = ";".join(f"{a['class']}/{b['class']}" for a, b in details)
        patterns[(row["component_pair"], pattern)] += 1
        record = {"face1": face1, "face2": face2, "cluster_id": row["cluster_id"],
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
        rows.append(record)
    with open("priority409-endpoint-exact.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    with open("priority409-endpoint-exact-summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle); writer.writerow(["component_pair", "pattern", "pairs"])
        for (component, pattern), count in sorted(patterns.items()):
            writer.writerow([component, pattern, count])
    print("priority_409_pairs", len(rows))
    print("endpoint_records", len(rows) * 2)
    for (component, pattern), count in sorted(patterns.items()):
        print(component, pattern, count)


if __name__ == "__main__":
    main()
