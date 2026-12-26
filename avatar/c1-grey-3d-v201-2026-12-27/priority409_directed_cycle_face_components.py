#!/usr/bin/env python3
"""v194: reconstruct the 16 directed boundary cycles cycle-by-cycle.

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


order = read_csv("priority409-boundary-direction-order.csv")
edge_face = {
    int(row["boundary_index"]): row
    for row in read_csv("priority409-boundary-face-component-edges.csv")
}
v193_components = read_csv(
    "priority409-face-component-boundary-direction-components.csv"
)

if len(order) != 416 or len(edge_face) != 416:
    raise SystemExit("expected 416 directed edges and 416 edge-face rows")

by_component = defaultdict(list)
for row in order:
    by_component[int(row["component"])].append(row)

if sorted(by_component) != list(range(1, 17)):
    raise SystemExit("expected boundary components 1..16")

edge_rows = []
vertex_rows = []
cycle_rows = []
seen_edges = []
seen_vertices = []

for cycle_id in range(1, 17):
    rows = sorted(by_component[cycle_id], key=lambda row: int(row["position"]))
    if [int(row["position"]) for row in rows] != list(range(len(rows))):
        raise SystemExit(f"cycle {cycle_id} positions are not contiguous")
    face_components = set()
    boundary_components = set()
    vertices = []
    for position, row in enumerate(rows):
        boundary_index = int(row["boundary_index"])
        face_row = edge_face[boundary_index]
        boundary_component = int(face_row["boundary_component"])
        face_component = int(face_row["face_component"])
        boundary_components.add(boundary_component)
        face_components.add(face_component)
        start = int(row["start_vertex"])
        end = int(row["end_vertex"])
        if position and start != int(rows[position - 1]["end_vertex"]):
            raise SystemExit(f"cycle {cycle_id} is not continuous at position {position}")
        vertices.append(start)
        seen_edges.append(boundary_index)
        edge_rows.append(
            {
                "cycle_id": cycle_id,
                "position": position,
                "boundary_index": boundary_index,
                "boundary_edge": face_row["boundary_edge"],
                "boundary_component": boundary_component,
                "checked_face": int(face_row["checked_face"]),
                "face_component": face_component,
                "propagated_directed_edge": row["propagated_directed_edge"],
                "start_vertex": start,
                "end_vertex": end,
            }
        )
    if len(boundary_components) != 1 or boundary_components != {cycle_id}:
        raise SystemExit(f"cycle {cycle_id} boundary component mismatch")
    if len(face_components) != 1:
        raise SystemExit(f"cycle {cycle_id} spans multiple face components")
    start_vertex = int(rows[0]["start_vertex"])
    end_vertex = int(rows[-1]["end_vertex"])
    if start_vertex != end_vertex:
        raise SystemExit(f"cycle {cycle_id} is not closed")
    if len(set(vertices)) != len(vertices):
        raise SystemExit(f"cycle {cycle_id} repeats a vertex")
    seen_vertices.extend(vertices)
    for position, vertex in enumerate(vertices):
        vertex_rows.append(
            {
                "cycle_id": cycle_id,
                "position": position,
                "vertex": vertex,
                "face_component": next(iter(face_components)),
            }
        )
    cycle_rows.append(
        {
            "cycle_id": cycle_id,
            "boundary_component": cycle_id,
            "face_component": next(iter(face_components)),
            "boundary_edge_count": len(rows),
            "boundary_vertex_count": len(vertices),
            "start_vertex": start_vertex,
            "end_vertex": end_vertex,
            "sequence_closed": 1,
        }
    )

if sorted(seen_edges) != list(range(416)):
    raise SystemExit("416 boundary edges are not covered exactly once")
if len(seen_vertices) != 416 or len(set(seen_vertices)) != 416:
    raise SystemExit("416 boundary vertices are not covered exactly once")

# Reconcile against v193 face-component cycle counts.
cycles_by_face = Counter(row["face_component"] for row in cycle_rows)
edges_by_face = Counter()
for row in cycle_rows:
    edges_by_face[row["face_component"]] += row["boundary_edge_count"]
for row in v193_components:
    face_component = int(row["face_component"])
    if cycles_by_face[face_component] != int(row["directed_cycle_count"]):
        raise SystemExit("v193 directed cycle count mismatch")
    if edges_by_face[face_component] != int(row["boundary_edge_count"]):
        raise SystemExit("v193 boundary edge count mismatch")

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary = [
    {"metric": "boundary_edges", "value": 416},
    {"metric": "boundary_vertices", "value": 416},
    {"metric": "directed_cycles", "value": 16},
    {"metric": "boundary_components", "value": 16},
    {"metric": "face_components", "value": 10},
    {"metric": "cycle_edge_rows", "value": len(edge_rows)},
    {"metric": "cycle_vertex_rows", "value": len(vertex_rows)},
    {"metric": "blocks", "value": len({row["block_ids"] for row in block_edges})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

write_csv(
    "priority409-directed-cycle-edges.csv",
    [
        "cycle_id",
        "position",
        "boundary_index",
        "boundary_edge",
        "boundary_component",
        "checked_face",
        "face_component",
        "propagated_directed_edge",
        "start_vertex",
        "end_vertex",
    ],
    edge_rows,
)
write_csv(
    "priority409-directed-cycle-vertices.csv",
    ["cycle_id", "position", "vertex", "face_component"],
    vertex_rows,
)
write_csv(
    "priority409-directed-cycles.csv",
    [
        "cycle_id",
        "boundary_component",
        "face_component",
        "boundary_edge_count",
        "boundary_vertex_count",
        "start_vertex",
        "end_vertex",
        "sequence_closed",
    ],
    cycle_rows,
)
write_csv("priority409-directed-cycle-summary.csv", ["metric", "value"], summary)

for row in summary:
    print(row["metric"], row["value"])
