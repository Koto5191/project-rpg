#!/usr/bin/env python3
"""Independent validation using signed sub-triangle area vectors."""

import csv
import sys
from collections import Counter
from fractions import Fraction


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def barycentric(point, triangle):
    a, b, c = triangle
    normal = cross(sub(b, a), sub(c, a))
    denominator = dot(normal, normal)
    weights = []
    for x, y in ((b, c), (c, a), (a, b)):
        weights.append(dot(cross(sub(x, point), sub(y, point)), normal)
                       / denominator)
    return tuple(weights)


def main():
    vertices, faces = [], []
    with open("c1-grey-3d-v201.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
            elif line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    expected = []
    for row in read_csv("priority409-traversal-adjacency.csv"):
        point = tuple(Fraction(row[f"shared_endpoint_{axis}"]) for axis in "xyz")
        shared_faces = [int(v) for v in row["shared_faces"].split(";") if v]
        shared_vertices = [int(v) for v in row["shared_vertices"].split(";") if v]
        shared_edges = [tuple(map(int, v.split("-")))
                        for v in row["shared_edges"].split(";") if v]
        classes, bary_text = [], []
        for face_index in shared_faces:
            bary = barycentric(point, [vertices[i] for i in faces[face_index]])
            zeros = sum(value == 0 for value in bary)
            classification = ("outside" if any(value < 0 for value in bary) else
                              "face_interior" if zeros == 0 else
                              "edge" if zeros == 1 else "vertex")
            classes.append(f"{face_index}:{classification}")
            bary_text.append(f"{face_index}:" + ",".join(frac(v) for v in bary))
        edge_hits = []
        for a, b in shared_edges:
            direction, offset = sub(vertices[b], vertices[a]), sub(point, vertices[a])
            if cross(offset, direction) != (0, 0, 0):
                continue
            parameter = dot(offset, direction) / dot(direction, direction)
            if 0 <= parameter <= 1:
                edge_hits.append(f"{a}-{b}:{frac(parameter)}")
        vertex_hits = [str(i) for i in shared_vertices if vertices[i] == point]
        position = ("shared_vertex" if vertex_hits else
                    "shared_edge" if edge_hits else
                    "shared_face_interior" if classes and
                    all(v.endswith(":face_interior") for v in classes) else "other")
        expected.append({
            "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"],
            "shared_endpoint_x": row["shared_endpoint_x"],
            "shared_endpoint_y": row["shared_endpoint_y"],
            "shared_endpoint_z": row["shared_endpoint_z"],
            "shared_faces": row["shared_faces"],
            "shared_face_classes": ";".join(classes),
            "shared_face_barycentric": ";".join(bary_text),
            "shared_edges": row["shared_edges"],
            "shared_edge_hits": ";".join(edge_hits),
            "shared_vertices": row["shared_vertices"],
            "shared_vertex_hits": ";".join(vertex_hits),
            "position": position,
        })
    expected_summary = []
    for component_index in sorted({r["component_index"] for r in expected}, key=int):
        rows = [r for r in expected if r["component_index"] == component_index]
        positions = Counter(r["position"] for r in rows)
        expected_summary.append({
            "component_index": component_index,
            "adjacencies": str(len(rows)),
            "positions": ";".join(f"{k}:{positions[k]}" for k in sorted(positions)),
        })

    def compare(name, wanted):
        actual = read_csv(name)
        wanted_keys = [tuple(sorted(r.items())) for r in wanted]
        actual_keys = [tuple(sorted(r.items())) for r in actual]
        missing = len(set(wanted_keys) - set(actual_keys))
        extra = len(set(actual_keys) - set(wanted_keys))
        mismatches = sum(a != b for a, b in zip(wanted, actual))
        duplicates = len(actual_keys) - len(set(actual_keys))
        print(name, "missing", missing, "extra", extra,
              "mismatches", mismatches, "duplicate_rows", duplicates)
        return bool(missing or extra or mismatches or duplicates
                    or len(wanted) != len(actual))

    failed = compare("priority409-shared-position.csv", expected)
    failed |= compare("priority409-shared-position-summary.csv", expected_summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
