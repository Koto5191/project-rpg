#!/usr/bin/env python3
"""Exact barycentric position for every face occurrence."""

import csv
from collections import Counter
from fractions import Fraction


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def barycentric(point, a, b, c):
    v0, v1, v2 = sub(b, a), sub(c, a), sub(point, a)
    d00, d01, d11 = dot(v0, v0), dot(v0, v1), dot(v1, v1)
    d20, d21 = dot(v2, v0), dot(v2, v1)
    denom = d00 * d11 - d01 * d01
    v = (d11 * d20 - d01 * d21) / denom
    w = (d00 * d21 - d01 * d20) / denom
    return (1 - v - w, v, w)


def main():
    vertices, faces = [], []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
            elif line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    points = {(row["component_index"], row["from_order"], row["to_order"]): tuple(
        Fraction(row[f"shared_endpoint_{axis}"]) for axis in "xyz")
        for row in read_csv("priority409-shared-position.csv")}
    rows = []
    for row in read_csv("priority409-face-occurrences.csv"):
        point = points[(row["component_index"], row["from_order"],
                        row["to_order"])]
        face = faces[int(row["face"])]
        bary = barycentric(point, *(vertices[index] for index in face))
        zeros = [index for index, value in enumerate(bary) if value == 0]
        classification = ("vertex" if len(zeros) == 2 else
                          "edge" if len(zeros) == 1 else "face_interior")
        edge_text = parameter = ""
        if classification == "edge":
            opposite = zeros[0]
            first, second = face[(opposite + 1) % 3], face[(opposite + 2) % 3]
            edge_text = f"{first}-{second}"
            parameter = frac(bary[(opposite + 2) % 3])
        elif classification == "vertex":
            vertex = [index for index, value in enumerate(bary) if value == 1]
            edge_text = str(face[vertex[0]]) if vertex else ""
        rows.append({
            "face": row["face"], "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"], "edge": row["edge"],
            "point_x": frac(point[0]), "point_y": frac(point[1]),
            "point_z": frac(point[2]),
            "face_vertices": ";".join(map(str, face)),
            "barycentric_0": frac(bary[0]), "barycentric_1": frac(bary[1]),
            "barycentric_2": frac(bary[2]), "classification": classification,
            "identified_edge_or_vertex": edge_text,
            "edge_parameter": parameter,
        })
    with open("priority409-face-barycentric.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    pair_rows = []
    by_face = {}
    for row in rows:
        by_face.setdefault(row["face"], []).append(row)
    from itertools import combinations
    for face in sorted(by_face, key=int):
        for first, second in combinations(by_face[face], 2):
            pair_rows.append({
                "face": face,
                "first_point": f"{first['component_index']}:{first['from_order']}->{first['to_order']}",
                "second_point": f"{second['component_index']}:{second['from_order']}->{second['to_order']}",
                "same_coordinate": str(
                    (first["point_x"], first["point_y"], first["point_z"])
                    == (second["point_x"], second["point_y"],
                        second["point_z"])).lower(),
            })
    with open("priority409-face-barycentric-pairs.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(pair_rows[0]))
        writer.writeheader(); writer.writerows(pair_rows)
    classes = Counter(row["classification"] for row in rows)
    summary = [{
        "occurrences": len(rows),
        "classification_counts": ";".join(
            f"{key}:{classes[key]}" for key in sorted(classes)),
        "occurrence_pairs": len(pair_rows),
        "same_coordinate_pairs": sum(
            row["same_coordinate"] == "true" for row in pair_rows),
    }]
    with open("priority409-face-barycentric-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("occurrences", len(rows))
    print("classification_counts", summary[0]["classification_counts"])
    print("same_coordinate_pairs", summary[0]["same_coordinate_pairs"])


if __name__ == "__main__":
    main()
