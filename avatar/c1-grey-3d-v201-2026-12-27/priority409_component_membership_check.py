"""Independent v199 check from OBJ face records."""
import csv
import sys
from collections import Counter, defaultdict, deque

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

checked = {int(r["obj_face"]) for r in read_csv("priority409-obj-face-records.csv")}
faces = {}
with open("c1-grey-3d-v201.obj") as f:
    index = 0
    for line in f:
        if line.startswith("f "):
            if index in checked:
                faces[index] = [int(token.split("/")[0]) for token in line.split()[1:]]
            index += 1
if set(faces) != checked:
    raise ValueError("checked faces not reconstructed from OBJ")

edge_faces = defaultdict(list)
for face, vertices in faces.items():
    for i in range(3):
        edge = tuple(sorted((vertices[i], vertices[(i + 1) % 3])))
        edge_faces[edge].append(face)

adjacency = defaultdict(set)
for owners in edge_faces.values():
    if len(owners) == 2:
        a, b = owners
        adjacency[a].add(b)
        adjacency[b].add(a)
face_component = {}
component = 0
for start in sorted(faces):
    if start in face_component:
        continue
    component += 1
    queue = deque([start])
    face_component[start] = component
    while queue:
        face = queue.popleft()
        for other in sorted(adjacency[face]):
            if other not in face_component:
                face_component[other] = component
                queue.append(other)

face_rows = [{"component": str(c), "obj_face": str(f)}
             for f, c in sorted(face_component.items(), key=lambda item: (item[1], item[0]))]
vertex_components = defaultdict(set)
for face, vertices in faces.items():
    for vertex in vertices:
        vertex_components[vertex].add(face_component[face])
vertex_rows = []
for vertex, components in vertex_components.items():
    if len(components) != 1:
        raise ValueError(f"vertex {vertex} spans components {components}")
    vertex_rows.append({"component": str(next(iter(components))), "vertex": str(vertex)})
vertex_rows.sort(key=lambda r: (int(r["component"]), int(r["vertex"])))

edge_rows = []
for (left, right), owners in edge_faces.items():
    components = {face_component[face] for face in owners}
    if len(components) != 1 or len(owners) not in (1, 2):
        raise ValueError(f"edge {(left, right)} owners {owners}")
    edge_rows.append({
        "component": str(next(iter(components))),
        "kind": "boundary" if len(owners) == 1 else "shared",
        "left_vertex": str(left), "right_vertex": str(right),
    })
edge_rows.sort(key=lambda r: (int(r["component"]), r["kind"],
                              int(r["left_vertex"]), int(r["right_vertex"])))

# Boundary cycles are connected components of the boundary-edge graph.
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
for r in edge_rows:
    if r["kind"] == "boundary":
        a, b = int(r["left_vertex"]), int(r["right_vertex"])
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
cycle_components = defaultdict(set)
for vertex in parent:
    cycle_components[int(next(iter(vertex_components[vertex])))].add(find(vertex))

component_rows = []
for c in range(1, component + 1):
    boundary = sum(1 for r in edge_rows if int(r["component"]) == c and r["kind"] == "boundary")
    shared = sum(1 for r in edge_rows if int(r["component"]) == c and r["kind"] == "shared")
    component_rows.append({
        "component": str(c),
        "faces": str(sum(1 for r in face_rows if int(r["component"]) == c)),
        "vertices": str(sum(1 for r in vertex_rows if int(r["component"]) == c)),
        "boundary_edges": str(boundary), "shared_edges": str(shared),
        "total_edges": str(boundary + shared),
        "boundary_cycles": str(len(cycle_components[c])),
    })

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary_rows = [
    {"metric": "components", "value": str(component)},
    {"metric": "faces", "value": str(len(face_rows))},
    {"metric": "vertices", "value": str(len(vertex_rows))},
    {"metric": "boundary_edges", "value": str(sum(int(r["boundary_edges"]) for r in component_rows))},
    {"metric": "shared_edges", "value": str(sum(int(r["shared_edges"]) for r in component_rows))},
    {"metric": "total_edges", "value": str(len(edge_rows))},
    {"metric": "boundary_cycles", "value": str(sum(int(r["boundary_cycles"]) for r in component_rows))},
    {"metric": "component_faces", "value": ";".join(r["faces"] for r in component_rows)},
    {"metric": "component_vertices", "value": ";".join(r["vertices"] for r in component_rows)},
    {"metric": "component_boundary_edges", "value": ";".join(r["boundary_edges"] for r in component_rows)},
    {"metric": "component_shared_edges", "value": ";".join(r["shared_edges"] for r in component_rows)},
    {"metric": "component_total_edges", "value": ";".join(r["total_edges"] for r in component_rows)},
    {"metric": "component_boundary_cycles", "value": ";".join(r["boundary_cycles"] for r in component_rows)},
    {"metric": "blocks", "value": str(len({r["block_ids"] for r in block_edges}))},
    {"metric": "articulations", "value": str(sum(1 for r in membership if int(r["block_count"]) >= 2))},
    {"metric": "block_pairs", "value": str(len(read_csv("priority409-block-pair-sharing.csv")))},
    {"metric": "edges", "value": str(len(block_edges))},
]

def compare(path, expected, fields):
    actual = read_csv(path)
    expected_keys = [tuple(r[field] for field in fields) for r in expected]
    actual_keys = [tuple(r[field] for field in fields) for r in actual]
    missing = sum((Counter(expected_keys) - Counter(actual_keys)).values())
    extra = sum((Counter(actual_keys) - Counter(expected_keys)).values())
    mismatches = sum(1 for a, b in zip(actual_keys, expected_keys) if a != b)
    mismatches += abs(len(actual_keys) - len(expected_keys))
    duplicates = len(actual_keys) - len(set(actual_keys))
    print(f"{path}: missing={missing} extra={extra} "
          f"mismatches={mismatches} duplicates={duplicates}")
    return missing == extra == mismatches == duplicates == 0

ok = True
ok &= compare("priority409-component-faces.csv", face_rows, ["component", "obj_face"])
ok &= compare("priority409-component-vertices.csv", vertex_rows, ["component", "vertex"])
ok &= compare("priority409-component-edges.csv", edge_rows,
              ["component", "kind", "left_vertex", "right_vertex"])
ok &= compare("priority409-component-membership.csv", component_rows,
              ["component", "faces", "vertices", "boundary_edges", "shared_edges",
               "total_edges", "boundary_cycles"])
ok &= compare("priority409-component-membership-summary.csv", summary_rows,
              ["metric", "value"])
print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
