#!/usr/bin/env python3
"""Independent v194 check.

Reconstructs boundary edges and propagated directions from the OBJ, then
finds cycles by successor following (different from the generator's use of
the v191 order rows). Cycle IDs are canonicalised by boundary component.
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
    key_fields = fields[:2] if ("edges" in name or "vertices" in name) else fields[:1]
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
shared_edges = {
    tuple(sorted(map(int, row["shared_edge"].split("-"))))
    for row in read_csv("priority409-shared-edge-occurrences.csv")
}
boundary_component_of_edge = {}
for row in read_csv("priority409-boundary-edge-components.csv"):
    left, right = row["boundary_edge"].split("-")
    boundary_component_of_edge[tuple(sorted((int(left), int(right))))] = int(row["component"])
orientation = read_csv("priority409-orientation-faces.csv")
face_component_of_face = {int(row["obj_face"]): int(row["component"]) for row in orientation}
parity_of_face = {int(row["obj_face"]): int(row["orientation_parity"]) for row in orientation}
boundary_index_of_edge = {}
for row in read_csv("priority409-boundary-edges.csv"):
    left, right = row["boundary_edge"].split("-")
    boundary_index_of_edge[tuple(sorted((int(left), int(right))))] = int(row["boundary_index"])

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
            "boundary_index": boundary_index_of_edge[edge],
            "boundary_edge": f"{edge[0]}-{edge[1]}",
            "boundary_component": boundary_component_of_edge[edge],
            "checked_face": face,
            "face_component": face_component_of_face[face],
            "propagated_directed_edge": f"{start}-{end}",
            "start_vertex": start,
            "end_vertex": end,
        }

if len(reconstructed) != 416:
    raise SystemExit("expected 416 reconstructed boundary edges")

successor = {}
for item in reconstructed.values():
    if item["start_vertex"] in successor:
        raise SystemExit("vertex has multiple successors")
    successor[item["start_vertex"]] = item

# The generator starts each cycle at the v191 order position 0. To compare
# row-for-row, canonicalise each successor cycle to that same start vertex,
# while the cycle discovery itself remains successor-based.
order = read_csv("priority409-boundary-direction-order.csv")
start_by_component = {
    int(row["component"]): int(row["start_vertex"])
    for row in order
    if int(row["position"]) == 0
}

visited = set()
cycles = []
for item in sorted(reconstructed.values(), key=lambda row: row["boundary_index"]):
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
    boundary_components = {entry["boundary_component"] for entry in cycle}
    face_components = {entry["face_component"] for entry in cycle}
    if len(boundary_components) != 1 or len(face_components) != 1:
        raise SystemExit("cycle spans multiple components")
    component = next(iter(boundary_components))
    start_vertex = start_by_component[component]
    offset = next(
        index for index, entry in enumerate(cycle) if entry["start_vertex"] == start_vertex
    )
    cycle = cycle[offset:] + cycle[:offset]
    cycles.append((component, next(iter(face_components)), cycle))

cycles.sort(key=lambda item: item[0])
if len(cycles) != 16:
    raise SystemExit("expected 16 directed cycles")

edge_rows = []
vertex_rows = []
cycle_rows = []
for component, face_component, cycle in cycles:
    for position, item in enumerate(cycle):
        edge_rows.append(
            {
                "cycle_id": component,
                "position": position,
                "boundary_index": item["boundary_index"],
                "boundary_edge": item["boundary_edge"],
                "boundary_component": item["boundary_component"],
                "checked_face": item["checked_face"],
                "face_component": item["face_component"],
                "propagated_directed_edge": item["propagated_directed_edge"],
                "start_vertex": item["start_vertex"],
                "end_vertex": item["end_vertex"],
            }
        )
        vertex_rows.append(
            {
                "cycle_id": component,
                "position": position,
                "vertex": item["start_vertex"],
                "face_component": face_component,
            }
        )
    cycle_rows.append(
        {
            "cycle_id": component,
            "boundary_component": component,
            "face_component": face_component,
            "boundary_edge_count": len(cycle),
            "boundary_vertex_count": len({item["start_vertex"] for item in cycle}),
            "start_vertex": cycle[0]["start_vertex"],
            "end_vertex": cycle[-1]["end_vertex"],
            "sequence_closed": 1 if cycle[0]["start_vertex"] == cycle[-1]["end_vertex"] else 0,
        }
    )

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary_rows = [
    {"metric": "boundary_edges", "value": len(edge_rows)},
    {"metric": "boundary_vertices", "value": len({row["vertex"] for row in vertex_rows})},
    {"metric": "directed_cycles", "value": len(cycle_rows)},
    {"metric": "boundary_components", "value": len({row["boundary_component"] for row in cycle_rows})},
    {"metric": "face_components", "value": len({row["face_component"] for row in cycle_rows})},
    {"metric": "cycle_edge_rows", "value": len(edge_rows)},
    {"metric": "cycle_vertex_rows", "value": len(vertex_rows)},
    {"metric": "blocks", "value": len({row["block_ids"] for row in block_edges})},
    {"metric": "articulations", "value": sum(1 for row in membership if int(row["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

ok = True
ok &= compare(
    "priority409-directed-cycle-edges.csv",
    edge_rows,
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
)
ok &= compare(
    "priority409-directed-cycle-vertices.csv",
    vertex_rows,
    ["cycle_id", "position", "vertex", "face_component"],
)
ok &= compare(
    "priority409-directed-cycles.csv",
    cycle_rows,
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
)
ok &= compare("priority409-directed-cycle-summary.csv", summary_rows, ["metric", "value"])
print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
