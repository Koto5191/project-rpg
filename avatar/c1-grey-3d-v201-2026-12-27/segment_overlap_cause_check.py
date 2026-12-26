#!/usr/bin/env python3
"""Independent check of segment-overlap cause classification."""

import csv
import sys
from collections import defaultdict, deque

OBJ = "c1-grey-3d-v201.obj"
PARTS = [
    "remaining-candidates-classification.csv.part-00",
    "remaining-candidates-classification.csv.part-01",
]
RANGES = [
    (11205, "main"),
    (12789, "hand_a"),
    (14373, "hand_b"),
    (14565, "leg_a"),
    (14757, "leg_b"),
    (16341, "foot_a"),
    (17925, "foot_b"),
    (10**9, "face"),
]


def component(face):
    highest = max(face)
    for limit, name in RANGES:
        if highest < limit:
            return name
    raise AssertionError


def category(common_indices, common_coordinates):
    if common_indices == 2:
        return "ordinary_shared_edge"
    if (common_indices, common_coordinates) == (1, 2):
        return "shared1_two_coordinates"
    if (common_indices, common_coordinates) == (1, 1):
        return "shared1_one_coordinate"
    if (common_indices, common_coordinates) == (0, 0):
        return "no_common_coordinate"
    return "other"


def main():
    faces = []
    with open(OBJ, encoding="utf-8") as handle:
        for line in handle:
            fields = line.split()
            if fields and fields[0] == "f":
                faces.append(tuple(int(field.split("/")[0]) - 1 for field in fields[1:4]))

    try:
        text = open("remaining-candidates-classification.csv", encoding="utf-8").read()
    except FileNotFoundError:
        text = "".join(open(part, encoding="utf-8").read() for part in PARTS)
    source = [
        row
        for row in csv.DictReader(text.splitlines())
        if row["classification"] == "segment_overlap"
    ]

    adjacency = defaultdict(set)
    pair_by_faces = defaultdict(list)
    for row in source:
        if category(int(row["common_indices"]), int(row["common_coordinates"])) == "ordinary_shared_edge":
            continue
        face1, face2 = int(row["face1"]), int(row["face2"])
        adjacency[face1].add(face2)
        adjacency[face2].add(face1)
        pair_by_faces[face1].append((face1, face2))
        pair_by_faces[face2].append((face1, face2))

    seen_faces = set()
    clusters = []
    for start in sorted(adjacency):
        if start in seen_faces:
            continue
        queue = deque([start])
        seen_faces.add(start)
        pairs = set()
        while queue:
            face_id = queue.popleft()
            pairs.update(pair_by_faces[face_id])
            for neighbor in adjacency[face_id]:
                if neighbor not in seen_faces:
                    seen_faces.add(neighbor)
                    queue.append(neighbor)
        clusters.append(sorted(pairs))
    clusters.sort(key=lambda pairs: (-len(pairs), min(pair[0] for pair in pairs)))
    cluster_id = {}
    for index, pairs in enumerate(clusters, start=1):
        for pair in pairs:
            cluster_id[pair] = index

    expected = {}
    for row in source:
        face1, face2 = int(row["face1"]), int(row["face2"])
        component1 = component(faces[face1])
        component2 = component(faces[face2])
        expected[(face1, face2)] = (
            row["region"],
            int(row["common_indices"]),
            int(row["common_coordinates"]),
            category(int(row["common_indices"]), int(row["common_coordinates"])),
            component1,
            component2,
            "_".join(sorted((component1, component2))),
            cluster_id.get((face1, face2), 0),
        )

    actual = {}
    duplicates = 0
    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            pair = (int(row["face1"]), int(row["face2"]))
            if pair in actual:
                duplicates += 1
            actual[pair] = (
                row["region"],
                int(row["common_indices"]),
                int(row["common_coordinates"]),
                row["category"],
                row["component1"],
                row["component2"],
                row["component_pair"],
                int(row["cluster_id"]),
            )

    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    mismatches = {
        pair for pair in set(expected) & set(actual) if expected[pair] != actual[pair]
    }
    print("independent_segment_overlap_pairs", len(expected))
    print("independent_nonordinary_clusters", len(clusters))
    print("missing", len(missing), "extra", len(extra), "mismatches", len(mismatches))
    print("duplicate_rows", duplicates)
    failed = bool(missing or extra or mismatches or duplicates)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
