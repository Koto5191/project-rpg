#!/usr/bin/env python3
"""Independent v196 check.

Reconstructs the three edges of every checked face directly from the OBJ and
classifies an edge by its occurrence count among checked faces: one
occurrence is boundary, two occurrences are shared. The generator instead
uses the previously recorded boundary/shared edge sets.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_csv(name):
    with (ROOT / name).open(newline="") as handle:
        return list(csv.DictReader(handle))


def compare(name, expected_rows, fields):
    actual = read_csv(name)
    expected = Counter(tuple(str(row[field]) for field in fields) for row in expected_rows)
    observed = Counter(tuple(str(row[field]) for field in fields) for row in actual)
    missing = sum((expected - observed).values())
    extra = sum((observed - expected).values())
    key_fields = fields[:2] if "edges" in name else fields[:1]
    expected_by_key = {
        tuple(str(row[field]) for field in key_fields): tuple(str(row[field]) for field in fields)
        for row in expected_rows
    }
    mismatches = sum(
        1
        for row in actual
        if tuple(str(row[field]) for field in key_fields) in expected_by_key
        and tuple(str(row[field]) for field in fields)
        != expected_by_key[tuple(str(row[field]) for field in key_fields)]
    )
    duplicates = sum(count - 1 for count in observed.values() if count > 1)
    print(
        f"{name} missing {missing} extra {extra} "
        f"mismatches {mismatches} duplicate_rows {duplicates}"
    )
    return missing == extra == mismatches == duplicates == 0


faces = []
with (ROOT / "c1-grey-3d-v201.obj").open() as handle:
    for line in handle:
        if line.startswith("f "):
            faces.append(tuple(int(part.split("/")[0]) for part in line.split()[1:4]))

checked_faces = sorted(
    int(row["obj_face"]) for row in read_csv("priority409-obj-face-records.csv")
)
if len(checked_faces) != 412:
    raise SystemExit("expected 412 checked faces")

raw_edges = []
for face in checked_faces:
    vertices = faces[face]
    for position in range(3):
        left = vertices[position]
        right = vertices[(position + 1) % 3]
        raw_edges.append((face, position, left, right, tuple(sorted((left, right)))))

occurrence_counts = Counter(edge for _, _, _, _, edge in raw_edges)
if set(occurrence_counts.values()) - {1, 2}:
    raise SystemExit("edge occurrence count outside 1..2")

edge_rows = []
face_boundary_counts = Counter()
for face, position, left, right, edge in raw_edges:
    kind = "boundary" if occurrence_counts[edge] == 1 else "shared"
    if kind == "boundary":
        face_boundary_counts[face] += 1
    edge_rows.append(
        {
            "checked_face": face,
            "position": position,
            "from_vertex": left,
            "to_vertex": right,
            "edge": f"{edge[0]}-{edge[1]}",
            "kind": kind,
        }
    )

face_rows = [
    {
        "checked_face": face,
        "boundary_edge_count": face_boundary_counts[face],
        "shared_edge_count": 3 - face_boundary_counts[face],
    }
    for face in checked_faces
]

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary_rows = [
    {"metric": "checked_faces", "value": len(face_rows)},
    {"metric": "edge_occurrences", "value": len(edge_rows)},
    {"metric": "boundary_edge_occurrences", "value": sum(1 for row in edge_rows if row["kind"] == "boundary")},
    {"metric": "shared_edge_occurrences", "value": sum(1 for row in edge_rows if row["kind"] == "shared")},
    {"metric": "faces_with_0_boundary_edges", "value": sum(1 for row in face_rows if row["boundary_edge_count"] == 0)},
    {"metric": "faces_with_1_boundary_edge", "value": sum(1 for row in face_rows if row["boundary_edge_count"] == 1)},
    {"metric": "faces_with_2_boundary_edges", "value": sum(1 for row in face_rows if row["boundary_edge_count"] == 2)},
    {"metric": "faces_with_3_boundary_edges", "value": sum(1 for row in face_rows if row["boundary_edge_count"] == 3)},
    {"metric": "blocks", "value": len({row["block_ids"] for row in block_edges})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

ok = True
ok &= compare(
    "priority409-face-edge-composition-edges.csv",
    edge_rows,
    ["checked_face", "position", "from_vertex", "to_vertex", "edge", "kind"],
)
ok &= compare(
    "priority409-face-edge-composition-faces.csv",
    face_rows,
    ["checked_face", "boundary_edge_count", "shared_edge_count"],
)
ok &= compare(
    "priority409-face-edge-composition-summary.csv", summary_rows, ["metric", "value"]
)
print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
