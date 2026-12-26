"""Independent v198 check from OBJ geometry records."""
import csv
import sys
from collections import Counter, defaultdict, deque

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

checked_ids = [int(r["obj_face"]) for r in read_csv("priority409-obj-face-records.csv")]
checked = set(checked_ids)
faces = {}
with open("c1-grey-3d-v200.obj") as f:
    face_index = 0
    for line in f:
        if line.startswith("f "):
            if face_index in checked:
                faces[face_index] = [int(token.split("/")[0]) for token in line.split()[1:]]
            face_index += 1
if set(faces) != checked:
    raise ValueError("checked faces not reconstructed from OBJ")

edge_faces = defaultdict(list)
for face, vertices in faces.items():
    for i in range(3):
        edge = tuple(sorted((vertices[i], vertices[(i + 1) % 3])))
        edge_faces[edge].append(face)

boundary_edges = [edge for edge, owners in edge_faces.items() if len(owners) == 1]
shared_edges = [edge for edge, owners in edge_faces.items() if len(owners) == 2]
boundary_degree = Counter()
parent = {}

def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

for a, b in boundary_edges:
    boundary_degree[a] += 1
    boundary_degree[b] += 1
    union(a, b)

groups = defaultdict(list)
for vertex in parent:
    groups[find(vertex)].append(vertex)
ordered_groups = sorted((sorted(v) for v in groups.values()), key=lambda v: v[0])
cycle_of = {}
for cycle, vertices in enumerate(ordered_groups, 1):
    for vertex in vertices:
        cycle_of[vertex] = cycle

face_adjacency = defaultdict(set)
for owners in edge_faces.values():
    if len(owners) == 2:
        a, b = owners
        face_adjacency[a].add(b)
        face_adjacency[b].add(a)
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
        for other in sorted(face_adjacency[face]):
            if other not in face_component:
                face_component[other] = component
                queue.append(other)

vertex_components = defaultdict(set)
for face, vertices in faces.items():
    for vertex in vertices:
        vertex_components[vertex].add(face_component[face])

vertex_rows = []
for vertex in sorted(vertex_components):
    components = vertex_components[vertex]
    if len(components) != 1:
        raise ValueError(f"vertex {vertex} spans face components {components}")
    vertex_rows.append({
        "vertex": str(vertex),
        "boundary_degree": str(boundary_degree[vertex]),
        "cycle_id": str(cycle_of[vertex]) if vertex in cycle_of else "",
        "face_component": str(next(iter(components))),
    })

cycle_rows = []
for cycle, vertices in enumerate(ordered_groups, 1):
    components = {next(iter(vertex_components[v])) for v in vertices}
    if len(components) != 1:
        raise ValueError(f"cycle {cycle} spans face components {components}")
    cycle_rows.append({
        "cycle_id": str(cycle),
        "face_component": str(next(iter(components))),
        "vertices": str(len(vertices)),
        "duplicate_vertices": str(len(vertices) - len(set(vertices))),
    })

cross = Counter((r["face_component"], r["cycle_id"]) for r in vertex_rows)
cross_rows = [{
    "face_component": component,
    "cycle_id": cycle,
    "vertices": str(count),
} for (component, cycle), count in sorted(
    cross.items(), key=lambda item: (int(item[0][0]), item[0][1] == "", int(item[0][1] or 0)))]

membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary_rows = [
    {"metric": "vertices", "value": str(len(vertex_rows))},
    {"metric": "boundary_cycles", "value": str(len(cycle_rows))},
    {"metric": "face_components", "value": str(component)},
    {"metric": "vertices_in_cycles", "value": str(len(cycle_of))},
    {"metric": "vertices_without_cycle", "value": str(len(vertex_rows) - len(cycle_of))},
    {"metric": "boundary_degree_zero_vertices",
     "value": str(sum(1 for r in vertex_rows if r["boundary_degree"] == "0"))},
    {"metric": "cycle_vertex_counts", "value": ";".join(r["vertices"] for r in cycle_rows)},
    {"metric": "face_component_vertex_counts", "value": ";".join(
        str(count) for _, count in sorted(
            Counter(int(r["face_component"]) for r in vertex_rows).items()))},
    {"metric": "duplicate_cycle_vertices",
     "value": str(sum(int(r["duplicate_vertices"]) for r in cycle_rows))},
    {"metric": "blocks", "value": str(len({r["block_ids"] for r in block_edges}))},
    {"metric": "articulations",
     "value": str(sum(1 for r in membership if int(r["block_count"]) >= 2))},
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
ok &= compare("priority409-vertex-cycle-component.csv", vertex_rows,
              ["vertex", "boundary_degree", "cycle_id", "face_component"])
ok &= compare("priority409-vertex-cycle-summary.csv", cycle_rows,
              ["cycle_id", "face_component", "vertices", "duplicate_vertices"])
ok &= compare("priority409-vertex-component-cross.csv", cross_rows,
              ["face_component", "cycle_id", "vertices"])
ok &= compare("priority409-vertex-cycle-component-summary.csv", summary_rows,
              ["metric", "value"])
print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
