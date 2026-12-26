import csv, sys
from collections import Counter, deque

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

all_faces = []
with open('c1-grey-3d-v201.obj') as f:
    for line in f:
        parts = line.split()
        if parts and parts[0] == 'f':
            all_faces.append([int(t.split('/')[0]) for t in parts[1:]])
assert len(all_faces) == 37574
checked = [int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')]
faces = {fid: all_faces[fid] for fid in checked}
vertices = sorted({v for vs in faces.values() for v in vs})

expected = []
for v in vertices:
    edge_faces = {}
    adj = {}
    for fid in sorted(fid for fid, vs in faces.items() if v in vs):
        others = sorted(x for x in faces[fid] if x != v)
        edge_faces[tuple(others)] = fid
        adj.setdefault(others[0], []).append(others[1])
        adj.setdefault(others[1], []).append(others[0])
    endpoints = sorted(n for n, ns in adj.items() if len(ns) == 1)
    kind = 'open' if endpoints else 'closed'
    start = endpoints[0] if endpoints else min(adj)
    # BFS-based order reconstruction: walk using unvisited-neighbor search (different method)
    path = [start]
    visited_edges = set()
    cur = start
    while True:
        candidates = [n for n in sorted(adj[cur])
                      if tuple(sorted((cur, n))) not in visited_edges]
        if not candidates:
            break
        nxt = candidates[0]
        visited_edges.add(tuple(sorted((cur, nxt))))
        path.append(nxt)
        cur = nxt
        if kind == 'closed' and cur == start:
            break
    core = path[:-1] if kind == 'closed' else path
    edges = [tuple(sorted((path[i], path[i+1]))) for i in range(len(path)-1)]
    expected.append({
        'vertex_index': str(v),
        'link_kind': kind,
        'path_vertices': ';'.join(map(str, path)),
        'path_vertex_count': str(len(core)),
        'path_edge_count': str(len(edges)),
        'path_faces': ';'.join(str(edge_faces[e]) for e in edges),
        'duplicate_vertices': str(len(core) - len(set(core))),
        'duplicate_edges': str(len(edges) - len(set(edges))),
        'covers_all_link_vertices': '1' if set(core) == set(adj) else '0',
        'start_equals_end': '1' if path[0] == path[-1] else '0',
    })

kind_dist = Counter(r['link_kind'] for r in expected)
expected_summary = [
    {'item': 'checked_faces', 'value': str(len(faces))},
    {'item': 'unique_vertices', 'value': str(len(vertices))},
    {'item': 'link_kind_distribution', 'value': ';'.join(f'{k}:{kind_dist[k]}' for k in sorted(kind_dist))},
    {'item': 'duplicate_vertices_total', 'value': str(sum(int(r['duplicate_vertices']) for r in expected))},
    {'item': 'duplicate_edges_total', 'value': str(sum(int(r['duplicate_edges']) for r in expected))},
    {'item': 'not_covering', 'value': str(sum(1 for r in expected if r['covers_all_link_vertices'] == '0'))},
    {'item': 'closed_start_equals_end', 'value': str(sum(int(r['start_equals_end']) for r in expected if r['link_kind'] == 'closed'))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'},
    {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-local-path.csv', expected),
                  ('priority409-local-path-summary.csv', expected_summary)]:
    actual = rows(name)
    exp_n = [tuple(sorted(r.items())) for r in exp]
    act_n = [tuple(sorted(r.items())) for r in actual]
    missing = len([x for x in exp_n if x not in act_n])
    extra = len([x for x in act_n if x not in exp_n])
    mismatches = sum(sum(1 for k in e if e[k] != a.get(k, '')) for e, a in zip(exp, actual)) if len(exp) == len(actual) else -1
    duplicates = len(act_n) - len(set(act_n))
    print(name, 'missing', missing, 'extra', extra, 'mismatches', mismatches, 'duplicate_rows', duplicates)
    if missing or extra or mismatches or duplicates:
        ok = False
print('MATCH' if ok else 'MISMATCH')
sys.exit(0 if ok else 1)
