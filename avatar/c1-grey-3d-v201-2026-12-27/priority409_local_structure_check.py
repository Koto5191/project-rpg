import csv, sys
from collections import Counter

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

# Independent: rebuild from OBJ directly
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
vset = set(vertices)

edge_faces = {}
for fid, vs in faces.items():
    for i in range(3):
        e = tuple(sorted((vs[i], vs[(i + 1) % 3])))
        edge_faces.setdefault(e, []).append(fid)

expected_edges = [{
    'vertex_a': str(a), 'vertex_b': str(b),
    'face_count': str(len(edge_faces[(a, b)])),
    'faces': ';'.join(map(str, sorted(edge_faces[(a, b)]))),
    'both_in_target': 'yes' if a in vset and b in vset else 'no',
} for (a, b) in sorted(edge_faces)]

expected_local = []
for v in vertices:
    fids = sorted(fid for fid, vs in faces.items() if v in vs)
    link = []
    neighbors = set()
    for fid in fids:
        others = [x for x in faces[fid] if x != v]
        link.append(tuple(sorted(others)))
        neighbors.update(others)
    # components via union-find (different method)
    parent = {n: n for n in neighbors}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b in link:
        parent[find(a)] = find(b)
    comps = len({find(n) for n in neighbors})
    deg = Counter()
    for a, b in link:
        deg[a] += 1; deg[b] += 1
    kind = 'separated' if comps > 1 else ('closed' if all(d == 2 for d in deg.values()) else 'open')
    expected_local.append({
        'vertex_index': str(v), 'face_count': str(len(fids)),
        'faces': ';'.join(map(str, fids)),
        'neighbor_count': str(len(neighbors)),
        'neighbors': ';'.join(map(str, sorted(neighbors))),
        'link_edge_count': str(len(link)),
        'link_components': str(comps), 'link_kind': kind,
    })

edge_fc = Counter(int(r['face_count']) for r in expected_edges)
kind_dist = Counter(r['link_kind'] for r in expected_local)
expected_summary = [
    {'item': 'checked_faces', 'value': str(len(faces))},
    {'item': 'unique_vertices', 'value': str(len(vertices))},
    {'item': 'local_edges', 'value': str(len(expected_edges))},
    {'item': 'edge_face_count_distribution', 'value': ';'.join(f'{k}:{edge_fc[k]}' for k in sorted(edge_fc))},
    {'item': 'edges_outside_target', 'value': str(sum(1 for r in expected_edges if r['both_in_target'] != 'yes'))},
    {'item': 'link_kind_distribution', 'value': ';'.join(f'{k}:{kind_dist[k]}' for k in sorted(kind_dist))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'},
    {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-local-edges.csv', expected_edges),
                  ('priority409-local-structure.csv', expected_local),
                  ('priority409-local-structure-summary.csv', expected_summary)]:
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
