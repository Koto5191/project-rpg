#!/usr/bin/env python3
"""v196: classify all three edges of each of the 412 checked faces.

Accounting audit only: no judgement of boundary quality, geometric meaning,
cause, design intent, or repair direction.
"""

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_csv(name):
    with (ROOT / name).open(newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(name, fields, rows):
    with (ROOT / name).open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


records = read_csv("priority409-obj-face-records.csv")
if len(records) != 412:
    raise SystemExit("expected 412 checked face records")

shared_edges = {
    tuple(sorted(map(int, row["shared_edge"].split("-"))))
    for row in read_csv("priority409-shared-edge-occurrences.csv")
}
boundary_edges = {
    tuple(sorted(map(int, row["boundary_edge"].split("-"))))
    for row in read_csv("priority409-boundary-edges.csv")
}
if shared_edges & boundary_edges:
    raise SystemExit("shared and boundary edge sets overlap")

edge_rows = []
face_rows = []
for record in sorted(records, key=lambda row: int(row["obj_face"])):
    face = int(record["obj_face"])
    vertices = [int(value) for value in record["vertex_indices"].split(";")]
    boundary_count = 0
    shared_count = 0
    for position in range(3):
        left = vertices[position]
        right = vertices[(position + 1) % 3]
        edge = tuple(sorted((left, right)))
        if edge in boundary_edges:
            kind = "boundary"
            boundary_count += 1
        elif edge in shared_edges:
            kind = "shared"
            shared_count += 1
        else:
            raise SystemExit(f"face {face} edge {edge} is neither boundary nor shared")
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
    if boundary_count + shared_count != 3:
        raise SystemExit(f"face {face} does not have three classified edges")
    face_rows.append(
        {
            "checked_face": face,
            "boundary_edge_count": boundary_count,
            "shared_edge_count": shared_count,
        }
    )

if len(edge_rows) != 1236:
    raise SystemExit("expected 1236 edge occurrences")
kinds = Counter(row["kind"] for row in edge_rows)
if kinds != Counter({"boundary": 416, "shared": 820}):
    raise SystemExit(f"unexpected kind counts {kinds}")
boundary_distribution = Counter(row["boundary_edge_count"] for row in face_rows)
if boundary_distribution != Counter({0: 2, 1: 404, 2: 6}):
    raise SystemExit(f"unexpected boundary distribution {boundary_distribution}")

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary = [
    {"metric": "checked_faces", "value": 412},
    {"metric": "edge_occurrences", "value": 1236},
    {"metric": "boundary_edge_occurrences", "value": 416},
    {"metric": "shared_edge_occurrences", "value": 820},
    {"metric": "faces_with_0_boundary_edges", "value": 2},
    {"metric": "faces_with_1_boundary_edge", "value": 404},
    {"metric": "faces_with_2_boundary_edges", "value": 6},
    {"metric": "faces_with_3_boundary_edges", "value": 0},
    {"metric": "blocks", "value": len({row["block_ids"] for row in block_edges})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

write_csv(
    "priority409-face-edge-composition-edges.csv",
    ["checked_face", "position", "from_vertex", "to_vertex", "edge", "kind"],
    edge_rows,
)
write_csv(
    "priority409-face-edge-composition-faces.csv",
    ["checked_face", "boundary_edge_count", "shared_edge_count"],
    face_rows,
)
write_csv("priority409-face-edge-composition-summary.csv", ["metric", "value"], summary)

for row in summary:
    print(row["metric"], row["value"])
