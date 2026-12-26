"""v199: face, vertex, and edge membership by face-graph component."""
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

face_component = {int(r["obj_face"]): int(r["component"])
                  for r in read_csv("priority409-orientation-faces.csv")}
face_rows = [{"component": component, "obj_face": face}
             for face, component in sorted(face_component.items(),
                                           key=lambda item: (item[1], item[0]))]

vertex_components = defaultdict(set)
for r in read_csv("priority409-obj-face-records.csv"):
    component = face_component[int(r["obj_face"])]
    for vertex in map(int, r["vertex_indices"].split(";")):
        vertex_components[vertex].add(component)
vertex_rows = []
for vertex, components in sorted(vertex_components.items()):
    if len(components) != 1:
        raise ValueError(f"vertex {vertex} spans components {components}")
    vertex_rows.append({"component": next(iter(components)), "vertex": vertex})
vertex_rows.sort(key=lambda r: (r["component"], r["vertex"]))

edge_rows = []
for r in read_csv("priority409-boundary-edges.csv"):
    left, right = map(int, r["boundary_edge"].split("-"))
    edge_rows.append({"component": int(r["component"]), "kind": "boundary",
                      "left_vertex": left, "right_vertex": right})
for r in read_csv("priority409-shared-edge-occurrences.csv"):
    left, right = map(int, r["shared_edge"].split("-"))
    owners = [int(part.split(":")[0]) for part in r["face_directions"].split(";")]
    components = {face_component[face] for face in owners}
    if len(components) != 1:
        raise ValueError(f"shared edge {r['shared_edge']} spans components")
    edge_rows.append({"component": next(iter(components)), "kind": "shared",
                      "left_vertex": left, "right_vertex": right})
edge_rows.sort(key=lambda r: (r["component"], r["kind"], r["left_vertex"], r["right_vertex"]))

cycles = defaultdict(set)
for r in read_csv("priority409-vertex-cycle-component.csv"):
    if r["cycle_id"]:
        cycles[int(r["face_component"])].add(int(r["cycle_id"]))

component_rows = []
for component in sorted(set(face_component.values())):
    faces = sum(1 for r in face_rows if r["component"] == component)
    vertices = sum(1 for r in vertex_rows if r["component"] == component)
    boundary = sum(1 for r in edge_rows
                   if r["component"] == component and r["kind"] == "boundary")
    shared = sum(1 for r in edge_rows
                 if r["component"] == component and r["kind"] == "shared")
    component_rows.append({
        "component": component, "faces": faces, "vertices": vertices,
        "boundary_edges": boundary, "shared_edges": shared,
        "total_edges": boundary + shared,
        "boundary_cycles": len(cycles[component]),
    })

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary_rows = [
    {"metric": "components", "value": len(component_rows)},
    {"metric": "faces", "value": len(face_rows)},
    {"metric": "vertices", "value": len(vertex_rows)},
    {"metric": "boundary_edges", "value": sum(r["boundary_edges"] for r in component_rows)},
    {"metric": "shared_edges", "value": sum(r["shared_edges"] for r in component_rows)},
    {"metric": "total_edges", "value": len(edge_rows)},
    {"metric": "boundary_cycles", "value": sum(r["boundary_cycles"] for r in component_rows)},
    {"metric": "component_faces", "value": ";".join(str(r["faces"]) for r in component_rows)},
    {"metric": "component_vertices", "value": ";".join(str(r["vertices"]) for r in component_rows)},
    {"metric": "component_boundary_edges", "value": ";".join(str(r["boundary_edges"]) for r in component_rows)},
    {"metric": "component_shared_edges", "value": ";".join(str(r["shared_edges"]) for r in component_rows)},
    {"metric": "component_total_edges", "value": ";".join(str(r["total_edges"]) for r in component_rows)},
    {"metric": "component_boundary_cycles", "value": ";".join(str(r["boundary_cycles"]) for r in component_rows)},
    {"metric": "blocks", "value": len({r["block_ids"] for r in block_edges})},
    {"metric": "articulations", "value": sum(1 for r in membership if int(r["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

write_csv("priority409-component-faces.csv", face_rows, ["component", "obj_face"])
write_csv("priority409-component-vertices.csv", vertex_rows, ["component", "vertex"])
write_csv("priority409-component-edges.csv", edge_rows,
          ["component", "kind", "left_vertex", "right_vertex"])
write_csv("priority409-component-membership.csv", component_rows,
          ["component", "faces", "vertices", "boundary_edges", "shared_edges",
           "total_edges", "boundary_cycles"])
write_csv("priority409-component-membership-summary.csv", summary_rows, ["metric", "value"])
print(f"components={len(component_rows)} faces={len(face_rows)} "
      f"vertices={len(vertex_rows)} edges={len(edge_rows)}")
