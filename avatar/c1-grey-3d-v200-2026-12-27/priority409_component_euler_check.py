"""Independent v200 check from OBJ face records."""
import csv
import sys
from collections import Counter, defaultdict, deque

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

checked = {int(r["obj_face"]) for r in read_csv("priority409-obj-face-records.csv")}
faces = {}
with open("c1-grey-3d-v200.obj") as f:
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

component_faces = Counter(face_component.values())
component_vertices = defaultdict(set)
for face, vertices in faces.items():
    component_vertices[face_component[face]].update(vertices)
component_edges = Counter()
boundary_parent = {}
def find(x):
    boundary_parent.setdefault(x, x)
    while boundary_parent[x] != x:
        boundary_parent[x] = boundary_parent[boundary_parent[x]]
        x = boundary_parent[x]
    return x
for (left, right), owners in edge_faces.items():
    components = {face_component[face] for face in owners}
    if len(components) != 1:
        raise ValueError("edge spans components")
    component_edges[next(iter(components))] += 1
    if len(owners) == 1:
        ra, rb = find(left), find(right)
        if ra != rb:
            boundary_parent[rb] = ra
vertex_component = {}
for c, vertices in component_vertices.items():
    for vertex in vertices:
        if vertex in vertex_component:
            raise ValueError("vertex in multiple components")
        vertex_component[vertex] = c
boundary_cycles = defaultdict(set)
for vertex in boundary_parent:
    boundary_cycles[vertex_component[vertex]].add(find(vertex))

rows = []
for c in range(1, component + 1):
    v = len(component_vertices[c])
    e = component_edges[c]
    f = component_faces[c]
    rows.append({
        "component": str(c), "vertices": str(v), "edges": str(e),
        "faces": str(f), "euler_characteristic": str(v - e + f),
        "boundary_cycles": str(len(boundary_cycles[c])),
    })

face_records = read_csv("priority409-component-faces.csv")
vertex_records = read_csv("priority409-component-vertices.csv")
edge_records = read_csv("priority409-component-edges.csv")
face_keys = [(r["component"], r["obj_face"]) for r in face_records]
vertex_keys = [(r["component"], r["vertex"]) for r in vertex_records]
edge_keys = [(r["component"], r["kind"], r["left_vertex"], r["right_vertex"])
             for r in edge_records]
block_membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary = [
    {"metric": "components", "value": str(component)},
    {"metric": "vertices", "value": str(sum(int(r["vertices"]) for r in rows))},
    {"metric": "edges", "value": str(sum(int(r["edges"]) for r in rows))},
    {"metric": "faces", "value": str(sum(int(r["faces"]) for r in rows))},
    {"metric": "euler_characteristic",
     "value": str(sum(int(r["euler_characteristic"]) for r in rows))},
    {"metric": "boundary_cycles",
     "value": str(sum(int(r["boundary_cycles"]) for r in rows))},
    {"metric": "component_vertices", "value": ";".join(r["vertices"] for r in rows)},
    {"metric": "component_edges", "value": ";".join(r["edges"] for r in rows)},
    {"metric": "component_faces", "value": ";".join(r["faces"] for r in rows)},
    {"metric": "component_euler_characteristic",
     "value": ";".join(r["euler_characteristic"] for r in rows)},
    {"metric": "component_boundary_cycles",
     "value": ";".join(r["boundary_cycles"] for r in rows)},
    {"metric": "face_membership_records", "value": str(len(face_records))},
    {"metric": "vertex_membership_records", "value": str(len(vertex_records))},
    {"metric": "edge_membership_records", "value": str(len(edge_records))},
    {"metric": "duplicate_face_membership",
     "value": str(len(face_records) - len(set(face_keys)))},
    {"metric": "duplicate_vertex_membership",
     "value": str(len(vertex_records) - len(set(vertex_keys)))},
    {"metric": "duplicate_edge_membership",
     "value": str(len(edge_records) - len(set(edge_keys)))},
    {"metric": "blocks", "value": str(len({r["block_ids"] for r in block_edges}))},
    {"metric": "articulations",
     "value": str(sum(1 for r in block_membership if int(r["block_count"]) >= 2))},
    {"metric": "block_pairs",
     "value": str(len(read_csv("priority409-block-pair-sharing.csv")))},
    {"metric": "graph_edges", "value": str(len(block_edges))},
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
ok &= compare("priority409-component-euler.csv", rows,
              ["component", "vertices", "edges", "faces",
               "euler_characteristic", "boundary_cycles"])
ok &= compare("priority409-component-euler-summary.csv", summary, ["metric", "value"])
print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
