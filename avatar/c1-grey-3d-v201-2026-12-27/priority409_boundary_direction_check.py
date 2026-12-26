import csv, sys
from collections import Counter, defaultdict

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

all_faces = []
with open('c1-grey-3d-v201.obj') as f:
    for line in f:
        parts = line.split()
        if parts and parts[0] == 'f':
            all_faces.append([int(t.split('/')[0]) for t in parts[1:]])
checked = {int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')}
shared = {tuple(map(int, r['shared_edge'].split('-'))) for r in rows('priority409-shared-edge-occurrences.csv')}
parity = {int(r['obj_face']): int(r['orientation_parity']) for r in rows('priority409-orientation-faces.csv')}
edge_component = {int(r['boundary_index']): int(r['component']) for r in rows('priority409-boundary-edge-components.csv')}

# reconstruct directed boundary edges from OBJ, different assembly order
found = {}
for fid in sorted(checked):
    vs = all_faces[fid]
    for i in range(3):
        a, b = vs[i], vs[(i + 1) % 3]
        key = (min(a, b), max(a, b))
        if key in shared:
            continue
        found[key] = ((a, b), (a, b) if parity[fid] == 0 else (b, a))
ordered_keys = sorted(found)
original = {i: found[k][0] for i, k in enumerate(ordered_keys)}
directed = {i: found[k][1] for i, k in enumerate(ordered_keys)}

in_map = defaultdict(list); out_map = defaultdict(list)
for idx, (a, b) in directed.items():
    out_map[a].append(idx); in_map[b].append(idx)
vertices = sorted(set(in_map) | set(out_map))
expected_vertices = []
for v in vertices:
    i, o = len(in_map[v]), len(out_map[v])
    expected_vertices.append({
        'vertex': str(v), 'in_degree': str(i), 'out_degree': str(o),
        'direction_state': 'balanced_1_1' if (i, o) == (1, 1) else f'in{i}_out{o}',
        'in_boundary_indices': ';'.join(map(str, sorted(in_map[v]))),
        'out_boundary_indices': ';'.join(map(str, sorted(out_map[v]))),
    })

# successor mapping method, different from generation's walk
successor = {}
for idx, (a, b) in directed.items():
    nxt = out_map[b]
    successor[idx] = nxt[0] if len(nxt) == 1 else None
by_component = defaultdict(list)
for idx in directed:
    by_component[edge_component[idx]].append(idx)
expected_order = []
expected_components = []
for cid in sorted(by_component):
    start = min(by_component[cid])
    sequence = [start]
    seen = {start}
    cur = successor[start]
    while cur is not None and cur not in seen:
        sequence.append(cur); seen.add(cur); cur = successor[cur]
    for pos, idx in enumerate(sequence):
        expected_order.append({
            'component': str(cid), 'position': str(pos), 'boundary_index': str(idx),
            'original_directed_edge': f'{original[idx][0]}-{original[idx][1]}',
            'propagated_directed_edge': f'{directed[idx][0]}-{directed[idx][1]}',
            'start_vertex': str(directed[idx][0]), 'end_vertex': str(directed[idx][1]),
        })
    comp_vertices = sorted({v for idx in by_component[cid] for v in directed[idx]})
    states = Counter(next(r['direction_state'] for r in expected_vertices if int(r['vertex']) == v) for v in comp_vertices)
    expected_components.append({
        'component': str(cid), 'edge_count': str(len(by_component[cid])),
        'vertex_count': str(len(comp_vertices)), 'ordered_edges': str(len(sequence)),
        'unordered_edges': str(len(by_component[cid]) - len(sequence)),
        'start_vertex': str(directed[sequence[0]][0]), 'end_vertex': str(directed[sequence[-1]][1]),
        'sequence_closed': str(int(directed[sequence[-1]][1] == directed[sequence[0]][0])),
        'direction_state_distribution': ';'.join(f'{k}:{states[k]}' for k in sorted(states)),
    })
states = Counter(r['direction_state'] for r in expected_vertices)
expected_summary = [
    {'item': 'boundary_edges', 'value': str(len(directed))},
    {'item': 'boundary_vertices', 'value': str(len(vertices))},
    {'item': 'components', 'value': str(len(expected_components))},
    {'item': 'direction_state_distribution', 'value': ';'.join(f'{k}:{states[k]}' for k in sorted(states))},
    {'item': 'closed_components', 'value': str(sum(int(r['sequence_closed']) for r in expected_components))},
    {'item': 'unordered_edges', 'value': str(sum(int(r['unordered_edges']) for r in expected_components))},
    {'item': 'blocks', 'value': '18'}, {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'}, {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-boundary-direction-vertices.csv', expected_vertices),
                  ('priority409-boundary-direction-order.csv', expected_order),
                  ('priority409-boundary-direction-components.csv', expected_components),
                  ('priority409-boundary-direction-summary.csv', expected_summary)]:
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
