#!/usr/bin/env python3
"""Stage 3A exact all-mesh AABB candidate generation (route A).

An x-axis sweep over scaled-integer AABBs generates every pair whose
closed AABBs overlap on all three axes. Inclusive interval overlap is
used, so touching AABBs are candidates.
"""

import csv
from collections import Counter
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


def main():
    vertices, faces = load_obj()
    bounds = []
    index_sets = []
    coordinate_sets = []
    for face in faces:
        points = [vertices[index] for index in face]
        bounds.append(
            (
                tuple(min(point[axis] for point in points) for axis in range(3)),
                tuple(max(point[axis] for point in points) for axis in range(3)),
            )
        )
        index_sets.append(frozenset(face))
        coordinate_sets.append(frozenset(points))

    order = sorted(range(len(faces)), key=lambda face_id: (bounds[face_id][0][0], face_id))
    active = []
    candidates = set()
    for face_id in order:
        min_x = bounds[face_id][0][0]
        active = [other for other in active if bounds[other][1][0] >= min_x]
        for other in active:
            if all(
                bounds[other][0][axis] <= bounds[face_id][1][axis]
                and bounds[face_id][0][axis] <= bounds[other][1][axis]
                for axis in (1, 2)
            ):
                candidates.add(tuple(sorted((other, face_id))))
        active.append(face_id)

    rows = []
    counts = Counter()
    for face1, face2 in sorted(candidates):
        region = (
            "main-main"
            if face2 < 22406
            else ("main-nonmain" if face1 < 22406 else "nonmain-nonmain")
        )
        common_indices = len(index_sets[face1] & index_sets[face2])
        common_coordinates = len(coordinate_sets[face1] & coordinate_sets[face2])
        if common_indices:
            prior_status = "index_shared_not_fully_classified"
        elif common_coordinates:
            prior_status = "coordinate_only_classified_point_only"
        else:
            prior_status = "no_common_coordinate_unclassified"
        row = {
            "face1": face1,
            "face2": face2,
            "region": region,
            "common_indices": common_indices,
            "common_coordinates": common_coordinates,
            "prior_status": prior_status,
        }
        rows.append(row)
        counts[("region", region)] += 1
        counts[("prior_status", prior_status)] += 1
        counts[("region_status", f"{region}:{prior_status}")] += 1

    fieldnames = [
        "face1",
        "face2",
        "region",
        "common_indices",
        "common_coordinates",
        "prior_status",
    ]
    with open("all-mesh-aabb-candidates.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    summary = [
        ("faces", len(faces)),
        ("aabb_candidates", len(rows)),
        ("main_main", counts[("region", "main-main")]),
        ("main_nonmain", counts[("region", "main-nonmain")]),
        ("nonmain_nonmain", counts[("region", "nonmain-nonmain")]),
        (
            "index_shared_not_fully_classified",
            counts[("prior_status", "index_shared_not_fully_classified")],
        ),
        (
            "coordinate_only_classified_point_only",
            counts[("prior_status", "coordinate_only_classified_point_only")],
        ),
        (
            "no_common_coordinate_unclassified",
            counts[("prior_status", "no_common_coordinate_unclassified")],
        ),
        (
            "main_main_no_common_coordinate",
            counts[("region_status", "main-main:no_common_coordinate_unclassified")],
        ),
        (
            "main_nonmain_no_common_coordinate",
            counts[("region_status", "main-nonmain:no_common_coordinate_unclassified")],
        ),
        (
            "nonmain_nonmain_no_common_coordinate",
            counts[("region_status", "nonmain-nonmain:no_common_coordinate_unclassified")],
        ),
    ]
    with open("all-mesh-candidate-summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["metric", "value"])
        writer.writerows(summary)

    for metric, value in summary:
        print(metric, value)


if __name__ == "__main__":
    main()
