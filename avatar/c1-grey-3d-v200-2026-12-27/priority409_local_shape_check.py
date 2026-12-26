import csv, sys
from collections import Counter

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

all_faces = []
with open('c1-grey-3d-v200.obj') as f:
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
    link = []
    for fid in sorted(fid for fid, vs in faces.items() if v in vs):
        others = [x for x in faces[fid] if x != v]
        link.append(tuple(sorted(others)))
    deg = {}
    for a, b in link:
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    parent = {n: n for n in deg}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b in link:
        parent[find(a)] = find(b)
    comps = len({find(n) for n in deg})
    endpoints = sum(1 for d in deg.values() if d == 1)
    internal = sum(1 for d in deg.values() if d == 2)
    branch = sum(1 for d in deg.values() if d >= 3)
    kind = 'separated' if comps > 1 else ('closed' if all(d == 2 for d in deg.values()) else 'open')
    edge_counts = Counter(link)
    expected.append({
        'vertex_index': str(v),
        'link_vertex_count': str(len(deg)),
        'link_edge_records': str(len(link)),
        'link_simple_edges': str(len(edge_counts)),
        'multi_edge_pairs': str(sum(1 for c in edge_counts.values() if c > 1)),
        'degree_distribution': ';'.join(f'{d}:{Counter(deg.values())[d]}' for d in sorted(Counter(deg.values()))),
        'max_degree': str(max(deg.values()) if deg else 0),
        'endpoints': str(endpoints),
        'internal_vertices': str(internal),
        'branch_vertices': str(branch),
        'link_components': str(comps),
        'link_kind': kind,
    })

kind_dist = Counter(r['link_kind'] for r in expected)
shape_dist = Counter((r['link_kind'], int(r['endpoints']), int(r['branch_vertices'])) for r in expected)
expected_summary = [
    {'item': 'checked_faces', 'value': str(len(faces))},
    {'item': 'unique_vertices', 'value': str(len(vertices))},
    {'item': 'link_kind_distribution', 'value': ';'.join(f'{k}:{kind_dist[k]}' for k in sorted(kind_dist))},
    {'item': 'shape_distribution', 'value': ';'.join(f'{k[0]}-e{k[1]}-b{k[2]}:{shape_dist[k]}' for k in sorted(shape_dist))},
    {'item': 'vertices_with_multi_edges', 'value': str(sum(1 for r in expected if int(r['multi_edge_pairs']) > 0))},
    {'item': 'max_degree_overall', 'value': str(max(int(r['max_degree']) for r in expected))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'},
    {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-local-shape.csv', expected),
                  ('priority409-local-shape-summary.csv', expected_summary)]:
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
