#!/usr/bin/env python3
"""Exact position of adjacency points relative to shared mesh elements."""

import csv
from collections import Counter
from fractions import Fraction


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def load_obj():
    vertices, faces = [], []
    with open("c1-grey-3d-v201.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
            elif line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    return vertices, faces


def barycentric(point, triangle):
    a, b, c = triangle
    v0 = tuple(b[i] - a[i] for i in range(3))
    v1 = tuple(c[i] - a[i] for i in range(3))
    v2 = tuple(point[i] - a[i] for i in range(3))
    dot = lambda x, y: sum(x[i] * y[i] for i in range(3))
    d00, d01, d11 = dot(v0, v0), dot(v0, v1), dot(v1, v1)
    d20, d21 = dot(v2, v0), dot(v2, v1)
    denom = d00 * d11 - d01 * d01
    beta = (d11 * d20 - d01 * d21) / denom
    gamma = (d00 * d21 - d01 * d20) / denom
    return (1 - beta - gamma, beta, gamma)


def edge_parameter(point, a, b):
    direction = tuple(b[i] - a[i] for i in range(3))
    offset = tuple(point[i] - a[i] for i in range(3))
    cross = (offset[1] * direction[2] - offset[2] * direction[1],
             offset[2] * direction[0] - offset[0] * direction[2],
             offset[0] * direction[1] - offset[1] * direction[0])
    if cross != (0, 0, 0):
        return None
    axis = max(range(3), key=lambda i: abs(direction[i]))
    parameter = offset[axis] / direction[axis]
    return parameter if 0 <= parameter <= 1 else None


def main():
    vertices, faces = load_obj()
    rows = []
    with open("priority409-traversal-adjacency.csv", newline="",
              encoding="utf-8") as handle:
        adjacency = list(csv.DictReader(handle))
    counts = Counter()
    for row in adjacency:
        point = tuple(Fraction(row[f"shared_endpoint_{axis}"]) for axis in "xyz")
        shared_faces = [int(value) for value in row["shared_faces"].split(";") if value]
        shared_vertices = [int(value) for value in row["shared_vertices"].split(";") if value]
        shared_edges = [tuple(map(int, value.split("-")))
                        for value in row["shared_edges"].split(";") if value]
        face_classes, face_bary = [], []
        for face_index in shared_faces:
            bary = barycentric(point, [vertices[index] for index in faces[face_index]])
            zeros = sum(value == 0 for value in bary)
            classification = ("face_interior" if zeros == 0 else
                              "edge" if zeros == 1 else "vertex")
            if any(value < 0 for value in bary):
                classification = "outside"
            face_classes.append(f"{face_index}:{classification}")
            face_bary.append(f"{face_index}:" + ",".join(frac(value) for value in bary))
        edge_hits = []
        for a, b in shared_edges:
            parameter = edge_parameter(point, vertices[a], vertices[b])
            if parameter is not None:
                edge_hits.append(f"{a}-{b}:{frac(parameter)}")
        vertex_hits = [str(index) for index in shared_vertices
                       if vertices[index] == point]
        if vertex_hits:
            position = "shared_vertex"
        elif edge_hits:
            position = "shared_edge"
        elif face_classes and all(value.endswith(":face_interior")
                                  for value in face_classes):
            position = "shared_face_interior"
        else:
            position = "other"
        counts[(row["component_index"], position)] += 1
        rows.append({
            "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"],
            "shared_endpoint_x": row["shared_endpoint_x"],
            "shared_endpoint_y": row["shared_endpoint_y"],
            "shared_endpoint_z": row["shared_endpoint_z"],
            "shared_faces": row["shared_faces"],
            "shared_face_classes": ";".join(face_classes),
            "shared_face_barycentric": ";".join(face_bary),
            "shared_edges": row["shared_edges"],
            "shared_edge_hits": ";".join(edge_hits),
            "shared_vertices": row["shared_vertices"],
            "shared_vertex_hits": ";".join(vertex_hits),
            "position": position,
        })
    with open("priority409-shared-position.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    summary = []
    for component_index in sorted({row["component_index"] for row in rows}, key=int):
        component_rows = [row for row in rows
                          if row["component_index"] == component_index]
        positions = Counter(row["position"] for row in component_rows)
        summary.append({
            "component_index": component_index,
            "adjacencies": len(component_rows),
            "positions": ";".join(f"{key}:{positions[key]}"
                                  for key in sorted(positions)),
        })
    with open("priority409-shared-position-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("adjacency_rows", len(rows))
    for row in summary:
        print(row["component_index"], row["adjacencies"], row["positions"])


if __name__ == "__main__":
    main()
