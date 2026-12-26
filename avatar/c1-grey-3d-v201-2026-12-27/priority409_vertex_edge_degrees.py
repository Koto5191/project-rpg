#!/usr/bin/env python3
"""v197: aggregate boundary/shared edge degrees by vertex.

Accounting audit only: no judgement of boundary quality, geometric meaning,
cause, design intent, or repair direction.
"""

import csv
from collections import Counter, defaultdict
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


def distribution(counter):
    return ";".join(f"{key}:{counter[key]}" for key in sorted(counter))


boundary_edges = sorted(
    tuple(sorted(map(int, row["boundary_edge"].split("-"))))
    for row in read_csv("priority409-boundary-edges.csv")
)
shared_edges = sorted(
    tuple(sorted(map(int, row["shared_edge"].split("-"))))
    for row in read_csv("priority409-shared-edge-occurrences.csv")
)
if len(boundary_edges) != 416 or len(set(boundary_edges)) != 416:
    raise SystemExit("expected 416 unique boundary edges")
if len(shared_edges) != 410 or len(set(shared_edges)) != 410:
    raise SystemExit("expected 410 unique shared edges")
if set(boundary_edges) & set(shared_edges):
    raise SystemExit("boundary and shared edge sets overlap")

edge_rows = []
degrees = defaultdict(Counter)
for kind, edges in (("boundary", boundary_edges), ("shared", shared_edges)):
    for left, right in edges:
        if left == right:
            raise SystemExit("edge endpoints are identical")
        edge_rows.append(
            {
                "kind": kind,
                "edge": f"{left}-{right}",
                "left_vertex": left,
                "right_vertex": right,
            }
        )
        degrees[left][kind] += 1
        degrees[right][kind] += 1

# Reconcile against the v196 face edge occurrence records.
face_edge_records = read_csv("priority409-face-edge-composition-edges.csv")
recorded = Counter((row["edge"], row["kind"]) for row in face_edge_records)
expected_records = Counter()
for row in edge_rows:
    expected_records[(row["edge"], row["kind"])] += 2 if row["kind"] == "shared" else 1
if recorded != expected_records:
    raise SystemExit("face edge records do not reconcile with edge sets")

vertex_rows = []
for vertex in sorted(degrees):
    boundary_degree = degrees[vertex]["boundary"]
    shared_degree = degrees[vertex]["shared"]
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
if sum(row["boundary_degree"] for row in vertex_rows) != 832:
    raise SystemExit("boundary degree sum is not 832")
if sum(row["shared_degree"] for row in vertex_rows) != 820:
    raise SystemExit("shared degree sum is not 820")
if sum(row["total_degree"] for row in vertex_rows) != 1652:
    raise SystemExit("total degree sum is not 1652")

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary = [
    {"metric": "boundary_edges", "value": 416},
    {"metric": "shared_edges", "value": 410},
    {"metric": "vertices", "value": len(vertex_rows)},
    {"metric": "boundary_degree_sum", "value": 832},
    {"metric": "shared_degree_sum", "value": 820},
    {"metric": "total_degree_sum", "value": 1652},
    {"metric": "boundary_degree_distribution", "value": distribution(boundary_distribution)},
    {"metric": "shared_degree_distribution", "value": distribution(shared_distribution)},
    {"metric": "total_degree_distribution", "value": distribution(total_distribution)},
    {"metric": "blocks", "value": len({row["block_ids"] for row in block_edges})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

write_csv(
    "priority409-vertex-edge-degree-edges.csv",
    ["kind", "edge", "left_vertex", "right_vertex"],
    edge_rows,
)
write_csv(
    "priority409-vertex-edge-degrees.csv",
    ["vertex", "boundary_degree", "shared_degree", "total_degree"],
    vertex_rows,
)
write_csv("priority409-vertex-edge-degree-summary.csv", ["metric", "value"], summary)

for row in summary:
    print(row["metric"], row["value"])
