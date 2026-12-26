#!/usr/bin/env python3
"""v193: reaggregate propagated boundary direction by face-graph component.

This is an accounting audit. It does not judge boundary quality, geometric
meaning, cause, design intent, or any repair direction.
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


def parse_edge(text):
    left, right = text.split("-")
    return int(left), int(right)


def distribution(counter):
    return ";".join(f"{key}:{counter[key]}" for key in sorted(counter))


edges = read_csv("priority409-boundary-face-component-edges.csv")
order = read_csv("priority409-boundary-direction-order.csv")
direction_vertices = read_csv("priority409-boundary-direction-vertices.csv")
direction_components = read_csv("priority409-boundary-direction-components.csv")

if len(edges) != 416 or len(order) != 416:
    raise SystemExit("expected 416 boundary edges and 416 directed order rows")

order_by_index = {int(row["boundary_index"]): row for row in order}
if len(order_by_index) != 416:
    raise SystemExit("duplicate boundary_index in direction order")

edge_rows = []
by_face_component = defaultdict(list)
by_boundary_component = {}
for row in sorted(edges, key=lambda item: int(item["boundary_index"])):
    boundary_index = int(row["boundary_index"])
    directed = order_by_index[boundary_index]
    boundary_component = int(row["boundary_component"])
    face_component = int(row["face_component"])
    if int(directed["component"]) != boundary_component:
        raise SystemExit("boundary component mismatch between v192 and v191 order")
    start = int(directed["start_vertex"])
    end = int(directed["end_vertex"])
    if tuple(sorted((start, end))) != tuple(sorted(parse_edge(row["boundary_edge"]))):
        raise SystemExit("directed edge endpoints do not match boundary edge")
    item = {
        "boundary_index": boundary_index,
        "boundary_edge": row["boundary_edge"],
        "boundary_component": boundary_component,
        "checked_face": int(row["checked_face"]),
        "face_component": face_component,
        "propagated_directed_edge": directed["propagated_directed_edge"],
        "start_vertex": start,
        "end_vertex": end,
    }
    edge_rows.append(item)
    by_face_component[face_component].append(item)
    previous = by_boundary_component.setdefault(boundary_component, face_component)
    if previous != face_component:
        raise SystemExit("boundary component spans multiple face components")

if sorted(by_face_component) != list(range(1, 11)):
    raise SystemExit("expected face components 1..10")
if sorted(by_boundary_component) != list(range(1, 17)):
    raise SystemExit("expected boundary components 1..16")

closed_boundary_components = {
    int(row["component"])
    for row in direction_components
    if row["sequence_closed"] == "1" and int(row["unordered_edges"]) == 0
}
if closed_boundary_components != set(range(1, 17)):
    raise SystemExit("expected all 16 boundary components to be closed")

vertex_rows = []
component_rows = []
total_vertices = set()
for face_component in range(1, 11):
    items = by_face_component[face_component]
    vertices = sorted({item["start_vertex"] for item in items} | {item["end_vertex"] for item in items})
    total_vertices.update(vertices)
    in_degree = Counter(item["end_vertex"] for item in items)
    out_degree = Counter(item["start_vertex"] for item in items)
    states = Counter()
    for vertex in vertices:
        state = f"in_{in_degree[vertex]}_out_{out_degree[vertex]}"
        states[state] += 1
        vertex_rows.append(
            {
                "face_component": face_component,
                "vertex": vertex,
                "in_degree": in_degree[vertex],
                "out_degree": out_degree[vertex],
                "direction_state": state,
            }
        )
    boundary_counts = Counter(item["boundary_component"] for item in items)
    closed = [component for component in sorted(boundary_counts) if component in closed_boundary_components]
    component_rows.append(
        {
            "face_component": face_component,
            "boundary_edge_count": len(items),
            "boundary_vertex_count": len(vertices),
            "directed_cycle_count": len(closed),
            "boundary_components": distribution(boundary_counts),
            "boundary_component_count": len(boundary_counts),
            "closed_boundary_components": ";".join(str(component) for component in closed),
            "direction_state_distribution": distribution(states),
        }
    )

vertex_rows.sort(key=lambda row: (row["face_component"], row["vertex"]))

if len(total_vertices) != 416:
    raise SystemExit("expected 416 distinct boundary vertices")
if sum(row["boundary_edge_count"] for row in component_rows) != 416:
    raise SystemExit("face-component edge total does not reconcile")
if sum(row["boundary_vertex_count"] for row in component_rows) != 416:
    raise SystemExit("face-component vertex total does not reconcile")
if sum(row["directed_cycle_count"] for row in component_rows) != 16:
    raise SystemExit("directed cycle total does not reconcile")

# Preserve the established correspondence counts.
membership = read_csv("priority409-block-vertex-membership.csv")
pairs = read_csv("priority409-block-pair-sharing.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
blocks = len({int(row["block_ids"]) for row in block_edges})
articulations = sum(1 for row in membership if int(row["block_count"]) >= 2)
summary = [
    {"metric": "boundary_edges", "value": 416},
    {"metric": "boundary_vertices", "value": 416},
    {"metric": "boundary_components", "value": 16},
    {"metric": "face_components", "value": 10},
    {"metric": "directed_cycles", "value": 16},
    {"metric": "face_component_vertex_rows", "value": len(vertex_rows)},
    {"metric": "blocks", "value": blocks},
    {"metric": "articulations", "value": articulations},
    {"metric": "block_pairs", "value": len(pairs)},
    {"metric": "edges", "value": len(block_edges)},
]

write_csv(
    "priority409-face-component-boundary-direction-edges.csv",
    [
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
    "priority409-face-component-boundary-direction-vertices.csv",
    ["face_component", "vertex", "in_degree", "out_degree", "direction_state"],
    vertex_rows,
)
write_csv(
    "priority409-face-component-boundary-direction-components.csv",
    [
        "face_component",
        "boundary_edge_count",
        "boundary_vertex_count",
        "directed_cycle_count",
        "boundary_components",
        "boundary_component_count",
        "closed_boundary_components",
        "direction_state_distribution",
    ],
    component_rows,
)
write_csv(
    "priority409-face-component-boundary-direction-summary.csv",
    ["metric", "value"],
    summary,
)

for row in summary:
    print(row["metric"], row["value"])
