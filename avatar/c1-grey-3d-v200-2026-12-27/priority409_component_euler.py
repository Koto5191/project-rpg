"""v200: Euler characteristic by face-graph component."""
import csv

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fields):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

faces = read_csv("priority409-component-faces.csv")
vertices = read_csv("priority409-component-vertices.csv")
edges = read_csv("priority409-component-edges.csv")
membership = read_csv("priority409-component-membership.csv")

face_keys = [(r["component"], r["obj_face"]) for r in faces]
vertex_keys = [(r["component"], r["vertex"]) for r in vertices]
edge_keys = [(r["component"], r["kind"], r["left_vertex"], r["right_vertex"]) for r in edges]
if len(face_keys) != len(set(face_keys)):
    raise ValueError("duplicate component face membership")
if len(vertex_keys) != len(set(vertex_keys)):
    raise ValueError("duplicate component vertex membership")
if len(edge_keys) != len(set(edge_keys)):
    raise ValueError("duplicate component edge membership")
if len({r["obj_face"] for r in faces}) != len(faces):
    raise ValueError("face in multiple components")
if len({r["vertex"] for r in vertices}) != len(vertices):
    raise ValueError("vertex in multiple components")
if len({(r["left_vertex"], r["right_vertex"]) for r in edges}) != len(edges):
    raise ValueError("edge in multiple components")

rows = []
for r in membership:
    v = int(r["vertices"])
    e = int(r["total_edges"])
    f = int(r["faces"])
    rows.append({
        "component": r["component"], "vertices": v, "edges": e, "faces": f,
        "euler_characteristic": v - e + f,
        "boundary_cycles": r["boundary_cycles"],
    })

block_membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary = [
    {"metric": "components", "value": len(rows)},
    {"metric": "vertices", "value": sum(r["vertices"] for r in rows)},
    {"metric": "edges", "value": sum(r["edges"] for r in rows)},
    {"metric": "faces", "value": sum(r["faces"] for r in rows)},
    {"metric": "euler_characteristic", "value": sum(r["euler_characteristic"] for r in rows)},
    {"metric": "boundary_cycles", "value": sum(int(r["boundary_cycles"]) for r in rows)},
    {"metric": "component_vertices", "value": ";".join(str(r["vertices"]) for r in rows)},
    {"metric": "component_edges", "value": ";".join(str(r["edges"]) for r in rows)},
    {"metric": "component_faces", "value": ";".join(str(r["faces"]) for r in rows)},
    {"metric": "component_euler_characteristic",
     "value": ";".join(str(r["euler_characteristic"]) for r in rows)},
    {"metric": "component_boundary_cycles",
     "value": ";".join(str(r["boundary_cycles"]) for r in rows)},
    {"metric": "face_membership_records", "value": len(faces)},
    {"metric": "vertex_membership_records", "value": len(vertices)},
    {"metric": "edge_membership_records", "value": len(edges)},
    {"metric": "duplicate_face_membership", "value": len(faces) - len(set(face_keys))},
    {"metric": "duplicate_vertex_membership", "value": len(vertices) - len(set(vertex_keys))},
    {"metric": "duplicate_edge_membership", "value": len(edges) - len(set(edge_keys))},
    {"metric": "blocks", "value": len({r["block_ids"] for r in block_edges})},
    {"metric": "articulations",
     "value": sum(1 for r in block_membership if int(r["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "graph_edges", "value": len(block_edges)},
]

write_csv("priority409-component-euler.csv", rows,
          ["component", "vertices", "edges", "faces",
           "euler_characteristic", "boundary_cycles"])
write_csv("priority409-component-euler-summary.csv", summary, ["metric", "value"])
print(f"components={len(rows)} euler={summary[4]['value']}")
