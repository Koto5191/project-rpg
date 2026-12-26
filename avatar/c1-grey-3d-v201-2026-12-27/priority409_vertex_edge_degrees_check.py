#!/usr/bin/env python3
"""Independent v197 check.

Reconstructs checked-face edges directly from the OBJ, classifies each edge
by its checked-face occurrence count, and aggregates endpoint degrees with a
flat endpoint counter. The generator instead starts from recorded edge sets.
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


def distribution(counter):
    return ";".join(f"{key}:{counter[key]}" for key in sorted(counter))


faces = []
with (ROOT / "c1-grey-3d-v201.obj").open() as handle:
    for line in handle:
        if line.startswith("f "):
            faces.append(tuple(int(part.split("/")[0]) for part in line.split()[1:4]))

checked_faces = sorted(
    int(row["obj_face"]) for row in read_csv("priority409-obj-face-records.csv")
)
occurrences = Counter()
for face in checked_faces:
    vertices = faces[face]
    for position in range(3):
        occurrences[
            tuple(sorted((vertices[position], vertices[(position + 1) % 3])))
        ] += 1

if set(occurrences.values()) - {1, 2}:
    raise SystemExit("edge occurrence count outside 1..2")

edge_rows = []
endpoint_counts = Counter()
for edge, count in sorted(occurrences.items()):
    kind = "boundary" if count == 1 else "shared"
    edge_rows.append(
        {
            "kind": kind,
            "edge": f"{edge[0]}-{edge[1]}",
            "left_vertex": edge[0],
            "right_vertex": edge[1],
        }
    )
    endpoint_counts[(edge[0], kind)] += 1
    endpoint_counts[(edge[1], kind)] += 1

# Generator order is all boundary edges then all shared edges.
edge_rows.sort(key=lambda row: (0 if row["kind"] == "boundary" else 1, row["left_vertex"], row["right_vertex"]))

vertices = sorted({vertex for vertex, _ in endpoint_counts})
vertex_rows = []
for vertex in vertices:
    boundary_degree = endpoint_counts[(vertex, "boundary")]
    shared_degree = endpoint_counts[(vertex, "shared")]
    vertex_rows.append(
        {
            "vertex": vertex,
            "boundary_degree": boundary_degree,
            "shared_degree": shared_degree,
            "total_degree": boundary_degree + shared_degree,
        }
    )

boundary_distribution = Counter(row["boundary_degree"] for row in vertex_rows)
shared_distribution = Counter(row["shared_degree"] for row in vertex_rows)
total_distribution = Counter(row["total_degree"] for row in vertex_rows)

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary_rows = [
    {"metric": "boundary_edges", "value": sum(1 for row in edge_rows if row["kind"] == "boundary")},
    {"metric": "shared_edges", "value": sum(1 for row in edge_rows if row["kind"] == "shared")},
    {"metric": "vertices", "value": len(vertex_rows)},
    {"metric": "boundary_degree_sum", "value": sum(row["boundary_degree"] for row in vertex_rows)},
    {"metric": "shared_degree_sum", "value": sum(row["shared_degree"] for row in vertex_rows)},
    {"metric": "total_degree_sum", "value": sum(row["total_degree"] for row in vertex_rows)},
    {"metric": "boundary_degree_distribution", "value": distribution(boundary_distribution)},
    {"metric": "shared_degree_distribution", "value": distribution(shared_distribution)},
    {"metric": "total_degree_distribution", "value": distribution(total_distribution)},
    {"metric": "blocks", "value": len({row["block_ids"] for row in block_edges})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

ok = True
ok &= compare(
    "priority409-vertex-edge-degree-edges.csv",
    edge_rows,
    ["kind", "edge", "left_vertex", "right_vertex"],
)
ok &= compare(
    "priority409-vertex-edge-degrees.csv",
    vertex_rows,
    ["vertex", "boundary_degree", "shared_degree", "total_degree"],
)
ok &= compare(
    "priority409-vertex-edge-degree-summary.csv", summary_rows, ["metric", "value"]
)
print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
