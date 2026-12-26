#!/usr/bin/env python3
"""Independent barycentric validation by signed area vectors."""

import csv
import sys
from collections import Counter
from fractions import Fraction
from itertools import combinations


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


def barycentric(point, a, b, c):
    normal = cross(sub(b, a), sub(c, a))
    denom = dot(normal, normal)
    values = []
    for first, second in ((b, c), (c, a), (a, b)):
        sub_normal = cross(sub(first, point), sub(second, point))
        values.append(dot(sub_normal, normal) / denom)
    return tuple(values)


def main():
    vertices, faces = [], []
    with open("c1-grey-3d-v201.obj", encoding="utf-8") as handle:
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
            edge_text = f"{face[(opposite + 1) % 3]}-{face[(opposite + 2) % 3]}"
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
    pair_rows = []
    by_face = {}
    for row in rows:
        by_face.setdefault(row["face"], []).append(row)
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
    classes = Counter(row["classification"] for row in rows)
    summary = [{
        "occurrences": str(len(rows)),
        "classification_counts": ";".join(
            f"{key}:{classes[key]}" for key in sorted(classes)),
        "occurrence_pairs": str(len(pair_rows)),
        "same_coordinate_pairs": str(sum(
            row["same_coordinate"] == "true" for row in pair_rows)),
    }]

    def compare(name, wanted):
        actual = read_csv(name)
        wanted_keys = [tuple(sorted(row.items())) for row in wanted]
        actual_keys = [tuple(sorted(row.items())) for row in actual]
        missing = len(set(wanted_keys) - set(actual_keys))
        extra = len(set(actual_keys) - set(wanted_keys))
        mismatches = sum(a != b for a, b in zip(wanted, actual))
        duplicates = len(actual_keys) - len(set(actual_keys))
        print(name, "missing", missing, "extra", extra,
              "mismatches", mismatches, "duplicate_rows", duplicates)
        return bool(missing or extra or mismatches or duplicates
                    or len(wanted) != len(actual))

    failed = compare("priority409-face-barycentric.csv", rows)
    failed |= compare("priority409-face-barycentric-pairs.csv", pair_rows)
    failed |= compare("priority409-face-barycentric-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
