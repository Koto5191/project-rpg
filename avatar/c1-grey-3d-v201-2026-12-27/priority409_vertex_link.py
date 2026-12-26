"""v201: consolidated vertex-link audit for 418 checked vertices."""
import csv
from collections import Counter, defaultdict, deque

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fields):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

incident = defaultdict(list)
link_edges = defaultdict(list)
for r in read_csv("priority409-obj-face-records.csv"):
    face = int(r["obj_face"])
    vertices = list(map(int, r["vertex_indices"].split(";")))
    for vertex in vertices:
        incident[vertex].append(face)
        others = sorted(v for v in vertices if v != vertex)
        link_edges[vertex].append(tuple(others))

rows = []
for vertex in sorted(incident):
    edges = link_edges[vertex]
    neighbors = sorted({v for edge in edges for v in edge})
    adjacency = defaultdict(set)
    degree = Counter()
    for a, b in edges:
        adjacency[a].add(b)
        adjacency[b].add(a)
        degree[a] += 1
        degree[b] += 1
    seen = set()
    components = 0
    for start in neighbors:
        if start in seen:
            continue
        components += 1
        queue = deque([start])
        seen.add(start)
        while queue:
            current = queue.popleft()
            for other in adjacency[current]:
                if other not in seen:
                    seen.add(other)
                    queue.append(other)
    degree_distribution = Counter(degree[v] for v in neighbors)
    cyclomatic = len(edges) - len(neighbors) + components
    rows.append({
        "vertex": vertex,
        "faces": ";".join(map(str, sorted(incident[vertex]))),
        "face_count": len(incident[vertex]),
        "link_vertices": ";".join(map(str, neighbors)),
        "link_vertex_count": len(neighbors),
        "link_edges": ";".join(f"{a}-{b}" for a, b in sorted(edges)),
        "link_edge_count": len(edges),
        "link_components": components,
        "degree_distribution": ";".join(
            f"{d}:{degree_distribution[d]}" for d in sorted(degree_distribution)),
        "isolated_vertices": degree_distribution[0],
        "endpoints": degree_distribution[1],
        "internal_vertices": degree_distribution[2],
        "branch_vertices": sum(c for d, c in degree_distribution.items() if d >= 3),
        "cyclomatic_number": cyclomatic,
        "has_cycle": int(cyclomatic > 0),
        "link_kind": "closed" if cyclomatic > 0 else "open",
    })

kind_distribution = Counter(r["link_kind"] for r in rows)
shape_distribution = Counter(
    (r["link_kind"], r["endpoints"], r["branch_vertices"],
     r["isolated_vertices"], r["link_components"]) for r in rows)
block_membership = read_csv("priority409-block-vertex-membership.csv")
block_edges = read_csv("priority409-block-edge-membership.csv")
summary = [
    {"metric": "vertices", "value": len(rows)},
    {"metric": "incident_face_records", "value": sum(r["face_count"] for r in rows)},
    {"metric": "link_vertex_records", "value": sum(r["link_vertex_count"] for r in rows)},
    {"metric": "link_edge_records", "value": sum(r["link_edge_count"] for r in rows)},
    {"metric": "link_kind_distribution",
     "value": ";".join(f"{k}:{kind_distribution[k]}" for k in sorted(kind_distribution))},
    {"metric": "shape_distribution",
     "value": ";".join(
         f"{kind}-e{endpoints}-b{branch}-i{isolated}-c{components}:{count}"
         for (kind, endpoints, branch, isolated, components), count
         in sorted(shape_distribution.items()))},
    {"metric": "vertices_with_isolated_link_vertices",
     "value": sum(1 for r in rows if r["isolated_vertices"])},
    {"metric": "vertices_with_branch_link_vertices",
     "value": sum(1 for r in rows if r["branch_vertices"])},
    {"metric": "vertices_with_link_cycle", "value": sum(r["has_cycle"] for r in rows)},
    {"metric": "total_endpoints", "value": sum(r["endpoints"] for r in rows)},
    {"metric": "total_internal_vertices", "value": sum(r["internal_vertices"] for r in rows)},
    {"metric": "total_branch_vertices", "value": sum(r["branch_vertices"] for r in rows)},
    {"metric": "total_isolated_vertices", "value": sum(r["isolated_vertices"] for r in rows)},
    {"metric": "blocks", "value": len({r["block_ids"] for r in block_edges})},
    {"metric": "articulations",
     "value": sum(1 for r in block_membership if int(r["block_count"]) >= 2)},
    {"metric": "block_pairs", "value": len(read_csv("priority409-block-pair-sharing.csv"))},
    {"metric": "edges", "value": len(block_edges)},
]

write_csv("priority409-vertex-link.csv", rows,
          ["vertex", "faces", "face_count", "link_vertices", "link_vertex_count",
           "link_edges", "link_edge_count", "link_components",
           "degree_distribution", "isolated_vertices", "endpoints",
           "internal_vertices", "branch_vertices", "cyclomatic_number",
           "has_cycle", "link_kind"])
write_csv("priority409-vertex-link-summary.csv", summary, ["metric", "value"])
print(f"vertices={len(rows)} closed={kind_distribution['closed']} "
      f"open={kind_distribution['open']}")
