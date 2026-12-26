#!/usr/bin/env python3
"""Independent v195 check.

Reconstructs checked faces and boundary edges from the OBJ and aggregates
with a cross-tabulation keyed by (cycle, checked face), different from the
generator's per-cycle grouping.
"""

import csv
import sys
from collections import Counter, defaultdict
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
with (ROOT / "c1-grey-3d-v200.obj").open() as handle:
    for line in handle:
        if line.startswith("f "):
            faces.append(tuple(int(part.split("/")[0]) for part in line.split()[1:4]))

checked_faces = sorted(
    int(row["obj_face"]) for row in read_csv("priority409-obj-face-records.csv")
)
shared_edges = {
    tuple(sorted(map(int, row["shared_edge"].split("-"))))
    for row in read_csv("priority409-shared-edge-occurrences.csv")
}
boundary_component_of_edge = {}
for row in read_csv("priority409-boundary-edge-components.csv"):
    left, right = row["boundary_edge"].split("-")
    boundary_component_of_edge[tuple(sorted((int(left), int(right))))] = int(row["component"])
face_component_of_face = {
    int(row["obj_face"]): int(row["component"])
    for row in read_csv("priority409-orientation-faces.csv")
}
boundary_index_of_edge = {}
for row in read_csv("priority409-boundary-edges.csv"):
    left, right = row["boundary_edge"].split("-")
    boundary_index_of_edge[tuple(sorted((int(left), int(right))))] = int(row["boundary_index"])
position_of_index = {
    int(row["boundary_index"]): int(row["position"])
    for row in read_csv("priority409-directed-cycle-edges.csv")
}

reconstructed = {}
for face in checked_faces:
    vertices = faces[face]
    for index in range(3):
        edge = tuple(sorted((vertices[index], vertices[(index + 1) % 3])))
        if edge in shared_edges:
            continue
        if edge in reconstructed:
            raise SystemExit("boundary edge reconstructed more than once")
        boundary_index = boundary_index_of_edge[edge]
        reconstructed[edge] = {
            "cycle_id": boundary_component_of_edge[edge],
            "position": position_of_index[boundary_index],
            "boundary_index": boundary_index,
            "boundary_edge": f"{edge[0]}-{edge[1]}",
            "checked_face": face,
            "face_component": face_component_of_face[face],
        }

if len(reconstructed) != 416:
    raise SystemExit("expected 416 reconstructed boundary edges")

edge_rows = sorted(
    reconstructed.values(), key=lambda row: (row["cycle_id"], row["position"])
)

# Cross-tabulation by (cycle, checked face).
cross = Counter((row["cycle_id"], row["checked_face"]) for row in edge_rows)
cycle_face_component = {}
face_component_of_checked = {}
for row in edge_rows:
    cycle_face_component[row["cycle_id"]] = row["face_component"]
    face_component_of_checked[row["checked_face"]] = row["face_component"]

cycle_rows = []
for cycle_id in range(1, 17):
    face_counts = Counter(
        {face: count for (cycle, face), count in cross.items() if cycle == cycle_id}
    )
    cycle_rows.append(
        {
            "cycle_id": cycle_id,
            "face_component": cycle_face_component[cycle_id],
            "boundary_edge_count": sum(face_counts.values()),
            "checked_face_count": len(face_counts),
            "checked_faces": distribution(face_counts),
            "max_edges_per_face": max(face_counts.values()),
        }
    )

face_rows = []
for checked_face in sorted(face_component_of_checked):
    cycle_counts = Counter(
        {cycle: count for (cycle, face), count in cross.items() if face == checked_face}
    )
    face_rows.append(
        {
            "checked_face": checked_face,
            "face_component": face_component_of_checked[checked_face],
            "boundary_edge_count": sum(cycle_counts.values()),
            "cycle_count": len(cycle_counts),
            "cycles": distribution(cycle_counts),
        }
    )

component_rows = []
for face_component in range(1, 11):
    items = [row for row in edge_rows if row["face_component"] == face_component]
    component_rows.append(
        {
            "face_component": face_component,
            "boundary_edge_count": len(items),
            "checked_face_count": len({row["checked_face"] for row in items}),
            "cycle_count": len({row["cycle_id"] for row in items}),
            "cycles": ";".join(str(cycle) for cycle in sorted({row["cycle_id"] for row in items})),
        }
    )

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary_rows = [
    {"metric": "boundary_edges", "value": len(edge_rows)},
    {"metric": "directed_cycles", "value": len(cycle_rows)},
    {"metric": "checked_faces_with_boundary_edges", "value": len(face_rows)},
    {"metric": "faces_in_multiple_cycles", "value": sum(1 for row in face_rows if row["cycle_count"] > 1)},
    {"metric": "face_components", "value": len(component_rows)},
    {"metric": "cycle_face_rows", "value": len(cycle_rows)},
    {"metric": "face_rows", "value": len(face_rows)},
    {"metric": "blocks", "value": len({row["block_ids"] for row in block_edges})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

ok = True
ok &= compare(
    "priority409-cycle-face-edges.csv",
    edge_rows,
    ["cycle_id", "position", "boundary_index", "boundary_edge", "checked_face", "face_component"],
)
ok &= compare(
    "priority409-cycle-face-membership.csv",
    cycle_rows,
    ["cycle_id", "face_component", "boundary_edge_count", "checked_face_count", "checked_faces", "max_edges_per_face"],
)
ok &= compare(
    "priority409-checked-face-cycle-membership.csv",
    face_rows,
    ["checked_face", "face_component", "boundary_edge_count", "cycle_count", "cycles"],
)
ok &= compare(
    "priority409-face-component-cycle-faces.csv",
    component_rows,
    ["face_component", "boundary_edge_count", "checked_face_count", "cycle_count", "cycles"],
)
ok &= compare("priority409-cycle-face-summary.csv", summary_rows, ["metric", "value"])
print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
