#!/usr/bin/env python3
"""Classify segment-overlap pairs by adjacency/cause category.

Ordinary shared-edge adjacency (two common vertex indices) is separated
from all other segment overlaps. Non-ordinary pairs receive component
attribution and connected-cluster IDs over the face-pair graph.
"""

import csv
from collections import Counter, defaultdict
from pathlib import Path

OBJ = Path("c1-grey-3d-v200.obj")
PARTS = [
    Path("remaining-candidates-classification.csv.part-00"),
    Path("remaining-candidates-classification.csv.part-01"),
]


def load_faces():
    faces = []
    with OBJ.open(encoding="utf-8") as handle:
        for line in handle:
            parts = line.split()
            if parts and parts[0] == "f":
                faces.append(tuple(int(value.split("/")[0]) - 1 for value in parts[1:4]))
    return faces


def component(face):
    highest = max(face)
    if highest < 11205:
        return "main"
    if highest < 12789:
        return "hand_a"
    if highest < 14373:
        return "hand_b"
    if highest < 14565:
        return "leg_a"
    if highest < 14757:
        return "leg_b"
    if highest < 16341:
        return "foot_a"
    if highest < 17925:
        return "foot_b"
    return "face"


def category(row):
    common_indices = int(row["common_indices"])
    common_coordinates = int(row["common_coordinates"])
    if common_indices == 2:
        return "ordinary_shared_edge"
    if common_indices == 1 and common_coordinates == 2:
        return "shared1_two_coordinates"
    if common_indices == 1 and common_coordinates == 1:
        return "shared1_one_coordinate"
    if common_indices == 0 and common_coordinates == 0:
        return "no_common_coordinate"
    return "other"


def main():
    faces = load_faces()
    single = Path("remaining-candidates-classification.csv")
    if single.exists():
        text = single.read_text(encoding="utf-8")
    else:
        text = "".join(part.read_text(encoding="utf-8") for part in PARTS)
    rows = [
        row
        for row in csv.DictReader(text.splitlines())
        if row["classification"] == "segment_overlap"
    ]

    parent = {}

    def find(face_id):
        parent.setdefault(face_id, face_id)
        while parent[face_id] != face_id:
            parent[face_id] = parent[parent[face_id]]
            face_id = parent[face_id]
        return face_id

    non_ordinary = [row for row in rows if category(row) != "ordinary_shared_edge"]
    for row in non_ordinary:
        root_a = find(int(row["face1"]))
        root_b = find(int(row["face2"]))
        if root_a != root_b:
            parent[root_b] = root_a

    clusters = defaultdict(list)
    for row in non_ordinary:
        clusters[find(int(row["face1"]))].append(row)
    ordered_clusters = sorted(
        clusters.values(),
        key=lambda cluster: (-len(cluster), min(int(row["face1"]) for row in cluster)),
    )
    cluster_id = {}
    for index, cluster in enumerate(ordered_clusters, start=1):
        for row in cluster:
            cluster_id[(int(row["face1"]), int(row["face2"]))] = index

    output_rows = []
    counts = Counter()
    for row in rows:
        face1 = int(row["face1"])
        face2 = int(row["face2"])
        pair_category = category(row)
        component1 = component(faces[face1])
        component2 = component(faces[face2])
        component_pair = "_".join(sorted((component1, component2)))
        output = {
            "face1": face1,
            "face2": face2,
            "region": row["region"],
            "common_indices": int(row["common_indices"]),
            "common_coordinates": int(row["common_coordinates"]),
            "category": pair_category,
            "component1": component1,
            "component2": component2,
            "component_pair": component_pair,
            "cluster_id": cluster_id.get((face1, face2), 0),
        }
        output_rows.append(output)
        counts[("category", pair_category)] += 1
        counts[("region_category", f"{row['region']}:{pair_category}")] += 1
        if pair_category != "ordinary_shared_edge":
            counts[("nonordinary_component_pair", component_pair)] += 1

    fieldnames = list(output_rows[0])
    with open("segment-overlap-cause.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    summary = [
        ("segment_overlap_pairs", len(output_rows)),
        ("ordinary_shared_edge", counts[("category", "ordinary_shared_edge")]),
        ("nonordinary_segment_overlap", len(non_ordinary)),
        ("shared1_two_coordinates", counts[("category", "shared1_two_coordinates")]),
        ("shared1_one_coordinate", counts[("category", "shared1_one_coordinate")]),
        ("no_common_coordinate", counts[("category", "no_common_coordinate")]),
        ("other", counts[("category", "other")]),
        ("nonordinary_clusters", len(ordered_clusters)),
    ]
    for index, cluster in enumerate(ordered_clusters, start=1):
        summary.append((f"cluster_{index}_pairs", len(cluster)))
    for (kind, key), value in sorted(counts.items()):
        if kind in ("region_category", "nonordinary_component_pair"):
            summary.append((f"{kind}:{key}", value))

    with open("segment-overlap-cause-summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["metric", "value"])
        writer.writerows(summary)

    for metric, value in summary[:8]:
        print(metric, value)


if __name__ == "__main__":
    main()
