#!/usr/bin/env python3
"""Independent v193 check.

Reconstructs checked faces, boundary edges, belonging faces and propagated
directions from the OBJ and orientation records, then aggregates by a
successor-map / incidence-matrix method different from the generator.
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_csv(name):
    with (ROOT / name).open(newline="") as handle:
        return list(csv.DictReader(handle))


def rows_as_tuples(rows, fields):
    return [tuple(str(row[field]) for field in fields) for row in rows]


def compare(name, expected_rows, fields):
    actual = read_csv(name)
    expected = Counter(rows_as_tuples(expected_rows, fields))
    observed = Counter(rows_as_tuples(actual, fields))
    missing = sum((expected - observed).values())
    extra = sum((observed - expected).values())
    mismatches = 0
    # Same-key value differences are counted separately from missing/extra rows.
    key_fields = fields[:2] if "vertices" in name else fields[:1]
    expected_by_key = {}
    for row in expected_rows:
        expected_by_key[tuple(str(row[field]) for field in key_fields)] = tuple(
            str(row[field]) for field in fields
        )
    for row in actual:
        key = tuple(str(row[field]) for field in key_fields)
        if key in expected_by_key and tuple(str(row[field]) for field in fields) != expected_by_key[key]:
            mismatches += 1
    duplicates = sum(count - 1 for count in observed.values() if count > 1)
    print(
        f"{name} missing {missing} extra {extra} "
        f"mismatches {mismatches} duplicate_rows {duplicates}"
    )
    return missing == extra == mismatches == duplicates == 0


def distribution(counter):
    return ";".join(f"{key}:{counter[key]}" for key in sorted(counter))


# Parse OBJ faces directly (0-based face numbers in the audit records).
faces = []
with (ROOT / "c1-grey-3d-v201.obj").open() as handle:
    for line in handle:
        if line.startswith("f "):
            faces.append(tuple(int(part.split("/")[0]) for part in line.split()[1:4]))

face_records = read_csv("priority409-obj-face-records.csv")
checked_faces = sorted(int(row["obj_face"]) for row in face_records)
shared_rows = read_csv("priority409-shared-edge-occurrences.csv")
shared_edges = {
    tuple(sorted(map(int,row["shared_edge"].split("-"))))
    for row in shared_rows
}
boundary_component_of_edge = {}
for row in read_csv("priority409-boundary-edge-components.csv"):
    left, right = row["boundary_edge"].split("-")
    boundary_component_of_edge[tuple(sorted((int(left), int(right))))] = int(
        row["component"]
    )
face_component_of_face = {
    int(row["obj_face"]): int(row["component"])
    for row in read_csv("priority409-orientation-faces.csv")
}
parity_of_face = {
    int(row["obj_face"]): int(row["orientation_parity"])
    for row in read_csv("priority409-orientation-faces.csv")
}

# Reconstruct each boundary edge and its belonging checked face from OBJ.
reconstructed = {}
for face in checked_faces:
    vertices = faces[face]
    for index in range(3):
        start = vertices[index]
        end = vertices[(index + 1) % 3]
        edge = tuple(sorted((start, end)))
        if edge in shared_edges:
            continue
        if parity_of_face[face] == 1:
            start, end = end, start
        if edge in reconstructed:
            raise SystemExit("boundary edge reconstructed more than once")
        reconstructed[edge] = {
            "boundary_edge": f"{edge[0]}-{edge[1]}",
            "boundary_component": boundary_component_of_edge[edge],
            "checked_face": face,
            "face_component": face_component_of_face[face],
            "propagated_directed_edge": f"{start}-{end}",
            "start_vertex": start,
            "end_vertex": end,
        }

if len(reconstructed) != 416:
    raise SystemExit(f"reconstructed {len(reconstructed)} boundary edges, expected 416")

# Boundary index order is the established boundary-edge record order.
boundary_order = read_csv("priority409-boundary-edges.csv")
edge_rows = []
for row in sorted(boundary_order, key=lambda item: int(item["boundary_index"])):
    left, right = row["boundary_edge"].split("-")
    item = dict(reconstructed[tuple(sorted((int(left), int(right))))])
    item["boundary_index"] = int(row["boundary_index"])
    edge_rows.append(item)

# Independent aggregation: incidence counts keyed by (face component, vertex),
# and cycles found by following successor edges rather than trusting v191 rows.
incidence = defaultdict(Counter)
edges_by_face_component = defaultdict(list)
for item in edge_rows:
    edges_by_face_component[item["face_component"]].append(item)
    incidence[(item["face_component"], item["start_vertex"])]["out"] += 1
    incidence[(item["face_component"], item["end_vertex"])]["in"] += 1

vertex_rows = []
for (face_component, vertex), counts in sorted(incidence.items()):
    vertex_rows.append(
        {
            "face_component": face_component,
            "vertex": vertex,
            "in_degree": counts["in"],
            "out_degree": counts["out"],
            "direction_state": f"in_{counts['in']}_out_{counts['out']}",
        }
    )

successor = {}
for item in edge_rows:
    if item["start_vertex"] in successor:
        raise SystemExit("vertex has multiple successors")
    successor[item["start_vertex"]] = item
visited = set()
cycles_by_face_component = defaultdict(list)
for item in edge_rows:
    if item["boundary_index"] in visited:
        continue
    cycle = []
    current = item
    while current["boundary_index"] not in visited:
        visited.add(current["boundary_index"])
        cycle.append(current)
        current = successor[current["end_vertex"]]
    if current["boundary_index"] != item["boundary_index"]:
        raise SystemExit("successor walk did not close on its starting edge")
    face_components = {entry["face_component"] for entry in cycle}
    boundary_components = {entry["boundary_component"] for entry in cycle}
    if len(face_components) != 1 or len(boundary_components) != 1:
        raise SystemExit("directed cycle spans multiple components")
    cycles_by_face_component[next(iter(face_components))].append(
        next(iter(boundary_components))
    )

component_rows = []
for face_component in range(1, 11):
    items = edges_by_face_component[face_component]
    vertices = [row for row in vertex_rows if row["face_component"] == face_component]
    boundary_counts = Counter(item["boundary_component"] for item in items)
    states = Counter(row["direction_state"] for row in vertices)
    closed = sorted(cycles_by_face_component[face_component])
    component_rows.append(
        {
            "face_component": face_component,
            "boundary_edge_count": len(items),
            "boundary_vertex_count": len(vertices),
            "directed_cycle_count": len(closed),
            "boundary_components": distribution(boundary_counts),
            "boundary_component_count": len(boundary_counts),
            "closed_boundary_components": ";".join(str(value) for value in closed),
            "direction_state_distribution": distribution(states),
        }
    )

membership = read_csv("priority409-block-vertex-membership.csv")
summary_rows = [
    {"metric": "boundary_edges", "value": len(edge_rows)},
    {"metric": "boundary_vertices", "value": len({row["vertex"] for row in vertex_rows})},
    {"metric": "boundary_components", "value": len({row["boundary_component"] for row in edge_rows})},
    {"metric": "face_components", "value": len(component_rows)},
    {"metric": "directed_cycles", "value": sum(row["directed_cycle_count"] for row in component_rows)},
    {"metric": "face_component_vertex_rows", "value": len(vertex_rows)},
    {"metric": "blocks", "value": len({row["block_ids"] for row in read_csv("priority409-block-edge-membership.csv")})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(read_csv("priority409-block-edge-membership.csv"))},
]

ok = True
ok &= compare(
    "priority409-face-component-boundary-direction-edges.csv",
    edge_rows,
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
)
ok &= compare(
    "priority409-face-component-boundary-direction-vertices.csv",
    vertex_rows,
    ["face_component", "vertex", "in_degree", "out_degree", "direction_state"],
)
ok &= compare(
    "priority409-face-component-boundary-direction-components.csv",
    component_rows,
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
)
ok &= compare(
    "priority409-face-component-boundary-direction-summary.csv",
    summary_rows,
    ["metric", "value"],
)

print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
