"""v198: map each checked vertex to its boundary cycle and face component."""
import csv
from collections import Counter, defaultdict

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fields):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

degrees = {int(r["vertex"]): int(r["boundary_degree"])
           for r in read_csv("priority409-vertex-edge-degrees.csv")}
cycle_of = {}
cycle_component = {}
for r in read_csv("priority409-directed-cycle-vertices.csv"):
    vertex = int(r["vertex"])
    cycle = int(r["cycle_id"])
    if vertex in cycle_of:
        raise ValueError(f"duplicate cycle vertex {vertex}")
    cycle_of[vertex] = cycle
    component = int(r["face_component"])
    if cycle in cycle_component and cycle_component[cycle] != component:
        raise ValueError(f"cycle {cycle} spans face components")
    cycle_component[cycle] = component

face_component = {int(r["obj_face"]): int(r["component"])
                  for r in read_csv("priority409-orientation-faces.csv")}
vertex_components = defaultdict(set)
for r in read_csv("priority409-obj-face-records.csv"):
    component = face_component[int(r["obj_face"])]
    for vertex in map(int, r["vertex_indices"].split(";")):
        vertex_components[vertex].add(component)

vertex_rows = []
for vertex in sorted(degrees):
    components = vertex_components[vertex]
    if len(components) != 1:
        raise ValueError(f"vertex {vertex} has face components {components}")
    component = next(iter(components))
    cycle = cycle_of.get(vertex, "")
    if cycle != "" and cycle_component[cycle] != component:
        raise ValueError(f"vertex {vertex} cycle/component mismatch")
    if (degrees[vertex] == 0) != (cycle == ""):
        raise ValueError(f"vertex {vertex} boundary degree/cycle mismatch")
    vertex_rows.append({
        "vertex": vertex,
        "boundary_degree": degrees[vertex],
        "cycle_id": cycle,
        "face_component": component,
    })

cycle_vertices = defaultdict(list)
for vertex, cycle in cycle_of.items():
    cycle_vertices[cycle].append(vertex)
cycle_rows = [{
    "cycle_id": cycle,
    "face_component": cycle_component[cycle],
    "vertices": len(cycle_vertices[cycle]),
    "duplicate_vertices": len(cycle_vertices[cycle]) - len(set(cycle_vertices[cycle])),
} for cycle in sorted(cycle_vertices)]

cross = Counter((r["face_component"], r["cycle_id"]) for r in vertex_rows)
cross_rows = [{
    "face_component": component,
    "cycle_id": cycle,
    "vertices": count,
} for (component, cycle), count in sorted(
    cross.items(), key=lambda item: (item[0][0], item[0][1] == "", item[0][1] or 0))]

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary_rows = [
    {"metric": "vertices", "value": len(vertex_rows)},
    {"metric": "boundary_cycles", "value": len(cycle_rows)},
    {"metric": "face_components", "value": len({r["face_component"] for r in vertex_rows})},
    {"metric": "vertices_in_cycles", "value": sum(1 for r in vertex_rows if r["cycle_id"] != "")},
    {"metric": "vertices_without_cycle", "value": sum(1 for r in vertex_rows if r["cycle_id"] == "")},
    {"metric": "boundary_degree_zero_vertices", "value": sum(1 for r in vertex_rows if r["boundary_degree"] == 0)},
    {"metric": "cycle_vertex_counts", "value": ";".join(str(r["vertices"]) for r in cycle_rows)},
    {"metric": "face_component_vertex_counts", "value": ";".join(
        str(count) for _, count in sorted(Counter(r["face_component"] for r in vertex_rows).items()))},
    {"metric": "duplicate_cycle_vertices", "value": sum(r["duplicate_vertices"] for r in cycle_rows)},
    {"metric": "blocks", "value": len({r["block_ids"] for r in block_edges})},
    {"metric": "articulations", "value": sum(1 for r in membership if int(r["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

write_csv("priority409-vertex-cycle-component.csv", vertex_rows,
          ["vertex", "boundary_degree", "cycle_id", "face_component"])
write_csv("priority409-vertex-cycle-summary.csv", cycle_rows,
          ["cycle_id", "face_component", "vertices", "duplicate_vertices"])
write_csv("priority409-vertex-component-cross.csv", cross_rows,
          ["face_component", "cycle_id", "vertices"])
write_csv("priority409-vertex-cycle-component-summary.csv", summary_rows,
          ["metric", "value"])
print(f"vertices={len(vertex_rows)} cycles={len(cycle_rows)} "
      f"components={len({r['face_component'] for r in vertex_rows})}")
