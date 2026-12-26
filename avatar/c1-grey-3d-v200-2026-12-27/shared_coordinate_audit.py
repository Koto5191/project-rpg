#!/usr/bin/env python3
"""Stage 1 exact shared-coordinate pair enumeration (route A).

Coordinates are parsed from decimal strings into integers scaled by
1,000,000. No floating-point tolerance is used.
"""

import csv
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

OBJ = Path("c1-grey-3d-v200.obj")
SCALE = 1_000_000


def parse_scaled(text):
    sign = -1 if text.startswith("-") else 1
    body = text[1:] if text[0] in "+-" else text
    if "e" in body or "E" in body:
        raise ValueError(f"scientific notation is not expected: {text}")
    whole, dot, frac = body.partition(".")
    if len(frac) > 6:
        raise ValueError(f"more than six decimal places: {text}")
    return sign * (int(whole or "0") * SCALE + int((frac + "000000")[:6] or "0"))


def load_obj(path):
    vertices = []
    faces = []
    with path.open(encoding="utf-8") as handle:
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


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def main():
    vertices, faces = load_obj(OBJ)
    face_coordinates = [frozenset(vertices[index] for index in face) for face in faces]
    face_indices = [frozenset(face) for face in faces]

    coordinate_faces = defaultdict(set)
    for face_id, coordinates in enumerate(face_coordinates):
        for coordinate in coordinates:
            coordinate_faces[coordinate].add(face_id)

    common_coordinates = Counter()
    for incident_faces in coordinate_faces.values():
        for pair in combinations(sorted(incident_faces), 2):
            common_coordinates[pair] += 1

    index_faces = defaultdict(set)
    for face_id, indices in enumerate(face_indices):
        for index in indices:
            index_faces[index].add(face_id)

    common_indices = Counter()
    for incident_faces in index_faces.values():
        for pair in combinations(sorted(incident_faces), 2):
            common_indices[pair] += 1

    coordinate_pairs = set(common_coordinates)
    index_pairs = set(common_indices)
    coordinate_only_pairs = coordinate_pairs - index_pairs

    duplicate_degenerate = []
    geometric_zero_area = []
    for face_id, face in enumerate(faces):
        points = [vertices[index] for index in face]
        if len(set(points)) < 3:
            duplicate_degenerate.append(face_id)
        if cross(subtract(points[1], points[0]), subtract(points[2], points[0])) == (0, 0, 0):
            geometric_zero_area.append(face_id)

    rows = []
    for face1, face2 in sorted(coordinate_pairs):
        rows.append(
            {
                "face1": face1,
                "face2": face2,
                "common_coordinates": common_coordinates[(face1, face2)],
                "common_indices": common_indices.get((face1, face2), 0),
                "index_shared": int((face1, face2) in index_pairs),
                "coordinate_only": int((face1, face2) in coordinate_only_pairs),
            }
        )

    fieldnames = [
        "face1",
        "face2",
        "common_coordinates",
        "common_indices",
        "index_shared",
        "coordinate_only",
    ]
    with open("coordinate-shared-pairs.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    with open("coordinate-only-pairs.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(row for row in rows if row["coordinate_only"])

    coordinate_count_distribution = Counter(common_coordinates.values())
    index_count_distribution = Counter(common_indices.values())
    summary = [
        ("vertices", len(vertices)),
        ("faces", len(faces)),
        ("unique_exact_coordinates", len(coordinate_faces)),
        ("coordinate_shared_pairs", len(coordinate_pairs)),
        ("coordinate_shared_common_1", coordinate_count_distribution.get(1, 0)),
        ("coordinate_shared_common_2", coordinate_count_distribution.get(2, 0)),
        ("coordinate_shared_common_3", coordinate_count_distribution.get(3, 0)),
        ("index_shared_pairs", len(index_pairs)),
        ("index_shared_common_1", index_count_distribution.get(1, 0)),
        ("index_shared_common_2", index_count_distribution.get(2, 0)),
        ("index_shared_common_3", index_count_distribution.get(3, 0)),
        ("coordinate_only_pairs", len(coordinate_only_pairs)),
        (
            "coordinate_only_common_1",
            sum(common_coordinates[pair] == 1 for pair in coordinate_only_pairs),
        ),
        (
            "coordinate_only_common_2",
            sum(common_coordinates[pair] == 2 for pair in coordinate_only_pairs),
        ),
        (
            "coordinate_only_common_3",
            sum(common_coordinates[pair] == 3 for pair in coordinate_only_pairs),
        ),
        ("index_shared_not_coordinate_shared", len(index_pairs - coordinate_pairs)),
        ("duplicate_coordinate_degenerate_faces", len(duplicate_degenerate)),
        ("geometric_zero_area_faces", len(geometric_zero_area)),
        (
            "geometric_zero_area_without_duplicate_coordinate",
            len(set(geometric_zero_area) - set(duplicate_degenerate)),
        ),
    ]
    with open("shared-coordinate-summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["metric", "value"])
        writer.writerows(summary)

    for metric, value in summary:
        print(metric, value)


if __name__ == "__main__":
    main()
