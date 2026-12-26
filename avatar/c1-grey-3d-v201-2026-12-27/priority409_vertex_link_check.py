"""Independent v201 vertex-link check from OBJ."""
import csv
import sys
from collections import Counter, defaultdict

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

incident = defaultdict(list)
edges_by_vertex = defaultdict(list)
for face, vertices in faces.items():
    for i, vertex in enumerate(vertices):
        incident[vertex].append(face)
        others = tuple(sorted((vertices[(i + 1) % 3], vertices[(i + 2) % 3])))
        edges_by_vertex[vertex].append(others)

rows = []
for vertex in sorted(incident):
    edges = edges_by_vertex[vertex]
    neighbors = sorted({v for edge in edges for v in edge})
    parent = {v: v for v in neighbors}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    degree = Counter()
    for a, b in edges:
        degree[a] += 1
        degree[b] += 1
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    components = len({find(v) for v in neighbors})
    distribution = Counter(degree[v] for v in neighbors)
    cyclomatic = len(edges) - len(neighbors) + components
    rows.append({
        "vertex": str(vertex),
        "faces": ";".join(map(str, sorted(incident[vertex]))),
        "face_count": str(len(incident[vertex])),
        "link_vertices": ";".join(map(str, neighbors)),
        "link_vertex_count": str(len(neighbors)),
        "link_edges": ";".join(f"{a}-{b}" for a, b in sorted(edges)),
        "link_edge_count": str(len(edges)),
        "link_components": str(components),
        "degree_distribution": ";".join(
            f"{d}:{distribution[d]}" for d in sorted(distribution)),
        "isolated_vertices": str(distribution[0]),
        "endpoints": str(distribution[1]),
        "internal_vertices": str(distribution[2]),
        "branch_vertices": str(sum(c for d, c in distribution.items() if d >= 3)),
        "cyclomatic_number": str(cyclomatic),
        "has_cycle": str(int(cyclomatic > 0)),
        "link_kind": "closed" if cyclomatic > 0 else "open",
    })

kind_distribution = Counter(r["link_kind"] for r in rows)
shape_distribution = Counter(
    (r["link_kind"], int(r["endpoints"]), int(r["branch_vertices"]),
     int(r["isolated_vertices"]), int(r["link_components"])) for r in rows)
block_membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary = [
    {"metric": "vertices", "value": str(len(rows))},
    {"metric": "incident_face_records",
     "value": str(sum(int(r["face_count"]) for r in rows))},
    {"metric": "link_vertex_records",
     "value": str(sum(int(r["link_vertex_count"]) for r in rows))},
    {"metric": "link_edge_records",
     "value": str(sum(int(r["link_edge_count"]) for r in rows))},
    {"metric": "link_kind_distribution",
     "value": ";".join(f"{k}:{kind_distribution[k]}" for k in sorted(kind_distribution))},
    {"metric": "shape_distribution",
     "value": ";".join(
         f"{kind}-e{endpoints}-b{branch}-i{isolated}-c{components}:{count}"
         for (kind, endpoints, branch, isolated, components), count
         in sorted(shape_distribution.items()))},
    {"metric": "vertices_with_isolated_link_vertices",
     "value": str(sum(1 for r in rows if int(r["isolated_vertices"])))},
    {"metric": "vertices_with_branch_link_vertices",
     "value": str(sum(1 for r in rows if int(r["branch_vertices"])))},
    {"metric": "vertices_with_link_cycle",
     "value": str(sum(int(r["has_cycle"]) for r in rows))},
    {"metric": "total_endpoints", "value": str(sum(int(r["endpoints"]) for r in rows))},
    {"metric": "total_internal_vertices",
     "value": str(sum(int(r["internal_vertices"]) for r in rows))},
    {"metric": "total_branch_vertices",
     "value": str(sum(int(r["branch_vertices"]) for r in rows))},
    {"metric": "total_isolated_vertices",
     "value": str(sum(int(r["isolated_vertices"]) for r in rows))},
    {"metric": "blocks", "value": str(len({r["block_ids"] for r in block_edges}))},
    {"metric": "articulations",
     "value": str(sum(1 for r in block_membership if int(r["block_count"]) >= 2))},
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
ok &= compare("priority409-vertex-link.csv", rows,
              ["vertex", "faces", "face_count", "link_vertices", "link_vertex_count",
               "link_edges", "link_edge_count", "link_components",
               "degree_distribution", "isolated_vertices", "endpoints",
               "internal_vertices", "branch_vertices", "cyclomatic_number",
               "has_cycle", "link_kind"])
ok &= compare("priority409-vertex-link-summary.csv", summary, ["metric", "value"])
print("MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
