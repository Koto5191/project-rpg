#!/usr/bin/env python3
"""v195: aggregate checked-face membership for the 16 directed cycles.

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


cycle_edges = read_csv("priority409-directed-cycle-edges.csv")
if len(cycle_edges) != 416:
    raise SystemExit("expected 416 cycle edge rows")
if sorted(int(row["boundary_index"]) for row in cycle_edges) != list(range(416)):
    raise SystemExit("boundary indices are not covered exactly once")

edge_rows = []
by_cycle = defaultdict(list)
by_face = defaultdict(list)
by_face_component = defaultdict(list)
for row in sorted(
    cycle_edges, key=lambda item: (int(item["cycle_id"]), int(item["position"]))
):
    item = {
        "cycle_id": int(row["cycle_id"]),
        "position": int(row["position"]),
        "boundary_index": int(row["boundary_index"]),
        "boundary_edge": row["boundary_edge"],
        "checked_face": int(row["checked_face"]),
        "face_component": int(row["face_component"]),
    }
    edge_rows.append(item)
    by_cycle[item["cycle_id"]].append(item)
    by_face[item["checked_face"]].append(item)
    by_face_component[item["face_component"]].append(item)

if sorted(by_cycle) != list(range(1, 17)):
    raise SystemExit("expected cycles 1..16")
if sorted(by_face_component) != list(range(1, 11)):
    raise SystemExit("expected face components 1..10")

cycle_rows = []
for cycle_id in range(1, 17):
    items = by_cycle[cycle_id]
    face_counts = Counter(item["checked_face"] for item in items)
    face_components = {item["face_component"] for item in items}
    if len(face_components) != 1:
        raise SystemExit(f"cycle {cycle_id} spans multiple face components")
    cycle_rows.append(
        {
            "cycle_id": cycle_id,
            "face_component": next(iter(face_components)),
            "boundary_edge_count": len(items),
            "checked_face_count": len(face_counts),
            "checked_faces": distribution(face_counts),
            "max_edges_per_face": max(face_counts.values()),
        }
    )

face_rows = []
for checked_face in sorted(by_face):
    items = by_face[checked_face]
    cycle_counts = Counter(item["cycle_id"] for item in items)
    face_components = {item["face_component"] for item in items}
    if len(face_components) != 1:
        raise SystemExit(f"checked face {checked_face} spans multiple face components")
    face_rows.append(
        {
            "checked_face": checked_face,
            "face_component": next(iter(face_components)),
            "boundary_edge_count": len(items),
            "cycle_count": len(cycle_counts),
            "cycles": distribution(cycle_counts),
        }
    )

component_rows = []
for face_component in range(1, 11):
    items = by_face_component[face_component]
    faces = {item["checked_face"] for item in items}
    cycles = {item["cycle_id"] for item in items}
    component_rows.append(
        {
            "face_component": face_component,
            "boundary_edge_count": len(items),
            "checked_face_count": len(faces),
            "cycle_count": len(cycles),
            "cycles": ";".join(str(cycle) for cycle in sorted(cycles)),
        }
    )

if sum(row["boundary_edge_count"] for row in cycle_rows) != 416:
    raise SystemExit("cycle edge total does not reconcile")
if sum(row["boundary_edge_count"] for row in face_rows) != 416:
    raise SystemExit("face edge total does not reconcile")
if sum(row["boundary_edge_count"] for row in component_rows) != 416:
    raise SystemExit("face-component edge total does not reconcile")

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary = [
    {"metric": "boundary_edges", "value": 416},
    {"metric": "directed_cycles", "value": 16},
    {"metric": "checked_faces_with_boundary_edges", "value": len(face_rows)},
    {"metric": "faces_in_multiple_cycles", "value": sum(1 for row in face_rows if row["cycle_count"] > 1)},
    {"metric": "face_components", "value": 10},
    {"metric": "cycle_face_rows", "value": len(cycle_rows)},
    {"metric": "face_rows", "value": len(face_rows)},
    {"metric": "blocks", "value": len({row["block_ids"] for row in block_edges})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

write_csv(
    "priority409-cycle-face-edges.csv",
    ["cycle_id", "position", "boundary_index", "boundary_edge", "checked_face", "face_component"],
    edge_rows,
)
write_csv(
    "priority409-cycle-face-membership.csv",
    ["cycle_id", "face_component", "boundary_edge_count", "checked_face_count", "checked_faces", "max_edges_per_face"],
    cycle_rows,
)
write_csv(
    "priority409-checked-face-cycle-membership.csv",
    ["checked_face", "face_component", "boundary_edge_count", "cycle_count", "cycles"],
    face_rows,
)
write_csv(
    "priority409-face-component-cycle-faces.csv",
    ["face_component", "boundary_edge_count", "checked_face_count", "cycle_count", "cycles"],
    component_rows,
)
write_csv("priority409-cycle-face-summary.csv", ["metric", "value"], summary)

for row in summary:
    print(row["metric"], row["value"])
