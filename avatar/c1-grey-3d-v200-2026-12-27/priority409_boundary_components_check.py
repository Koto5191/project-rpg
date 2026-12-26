import csv, sys
from collections import Counter, defaultdict

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

all_faces = []
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        parts = line.split()
        if parts and parts[0] == 'f':
            all_faces.append([int(t.split('/')[0]) for t in parts[1:]])
checked = {int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')}
shared = {tuple(map(int, r['shared_edge'].split('-'))) for r in rows('priority409-shared-edge-occurrences.csv')}

# independent reconstruction from OBJ
boundary_set = set()
for fid in checked:
    vs = all_faces[fid]
    for i in range(3):
        a, b = vs[i], vs[(i + 1) % 3]
        edge = (min(a, b), max(a, b))
        if edge not in shared:
            boundary_set.add(edge)
boundary_sorted = sorted(boundary_set)
index_of = {e: i for i, e in enumerate(boundary_sorted)}

adj = defaultdict(list)
for edge in boundary_sorted:
    adj[edge[0]].append(edge[1])
    adj[edge[1]].append(edge[0])

# union-find, different from BFS generation
parent = {v: v for v in adj}
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
for a, b in boundary_sorted:
    parent[find(a)] = find(b)
groups = defaultdict(list)
for v in adj:
    groups[find(v)].append(v)
# order components by smallest vertex to match generation
ordered = sorted(groups.values(), key=lambda vs: min(vs))
comp_id_of_vertex = {}
for cid, vs in enumerate(ordered, 1):
    for v in vs:
        comp_id_of_vertex[v] = cid

expected_components = []
for cid, vs in enumerate(ordered, 1):
    edges = sorted(index_of[e] for e in boundary_sorted if comp_id_of_vertex[e[0]] == cid)
    degrees = Counter(len(adj[v]) for v in vs)
    expected_components.append({
        'component': str(cid), 'edge_count': str(len(edges)), 'vertex_count': str(len(vs)),
        'boundary_indices': ';'.join(map(str, edges)),
        'vertices': ';'.join(map(str, sorted(vs))),
        'degree_distribution': ';'.join(f'{k}:{degrees[k]}' for k in sorted(degrees)),
    })
expected_edges = [{'boundary_index': str(i), 'boundary_edge': f'{e[0]}-{e[1]}',
                   'component': str(comp_id_of_vertex[e[0]])} for i, e in enumerate(boundary_sorted)]
expected_summary = [
    {'item': 'boundary_edges', 'value': str(len(boundary_sorted))},
    {'item': 'boundary_vertices', 'value': str(len(adj))},
    {'item': 'components', 'value': str(len(ordered))},
    {'item': 'component_edge_counts', 'value': ';'.join(r['edge_count'] for r in expected_components)},
    {'item': 'component_vertex_counts', 'value': ';'.join(r['vertex_count'] for r in expected_components)},
    {'item': 'degree_distribution', 'value': ';'.join(f'{k}:{Counter(len(v) for v in adj.values())[k]}' for k in sorted(Counter(len(v) for v in adj.values())))},
    {'item': 'blocks', 'value': '18'}, {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'}, {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-boundary-components.csv', expected_components),
                  ('priority409-boundary-edge-components.csv', expected_edges),
                  ('priority409-boundary-components-summary.csv', expected_summary)]:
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
