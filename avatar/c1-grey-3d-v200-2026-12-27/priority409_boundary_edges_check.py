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
checked = [int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')]
checked_set = set(checked)
shared = {tuple(map(int, r['shared_edge'].split('-'))) for r in rows('priority409-shared-edge-occurrences.csv')}
orient = {int(r['obj_face']): r for r in rows('priority409-orientation-faces.csv')}

# independent: edge -> all occurrences map first
edge_occ = defaultdict(list)
for fid, vs in enumerate(all_faces):
    for i in range(3):
        a, b = vs[i], vs[(i + 1) % 3]
        edge_occ[(min(a, b), max(a, b))].append((fid, a, b))

boundary = []
for edge, occ in edge_occ.items():
    if edge in shared:
        continue
    in_checked = [(fid, a, b) for fid, a, b in occ if fid in checked_set]
    if in_checked:
        boundary.append((edge, occ, in_checked))
boundary.sort(key=lambda x: x[0])
occ_count = sum(len(x[2]) for x in boundary)

expected = []
for idx, (edge, occ, in_checked) in enumerate(boundary):
    in_checked = sorted(in_checked)
    outside = sorted(fid for fid, a, b in occ if fid not in checked_set)
    expected.append({
        'boundary_index': str(idx),
        'boundary_edge': f'{edge[0]}-{edge[1]}',
        'checked_faces': ';'.join(str(fid) for fid, a, b in in_checked),
        'checked_face_count': str(len(in_checked)),
        'all_face_count': str(len(occ)),
        'outside_faces': ';'.join(map(str, outside)),
        'directed_in_face': ';'.join(f'{a}-{b}' for fid, a, b in in_checked),
        'parity': ';'.join(orient[fid]['orientation_parity'] for fid, a, b in in_checked),
        'component': ';'.join(orient[fid]['component'] for fid, a, b in in_checked),
    })

vertex_degree = Counter()
for edge, occ, in_checked in boundary:
    vertex_degree[edge[0]] += 1
    vertex_degree[edge[1]] += 1
expected_summary = [
    {'item': 'checked_faces', 'value': str(len(checked))},
    {'item': 'shared_edges', 'value': str(len(shared))},
    {'item': 'boundary_occurrences', 'value': str(occ_count)},
    {'item': 'unique_boundary_edges', 'value': str(len(boundary))},
    {'item': 'checked_count_distribution', 'value': ';'.join(f'{k}:{Counter(int(r["checked_face_count"]) for r in expected)[k]}' for k in sorted(Counter(int(r["checked_face_count"]) for r in expected)))},
    {'item': 'all_count_distribution', 'value': ';'.join(f'{k}:{Counter(int(r["all_face_count"]) for r in expected)[k]}' for k in sorted(Counter(int(r["all_face_count"]) for r in expected)))},
    {'item': 'boundary_vertices', 'value': str(len(vertex_degree))},
    {'item': 'vertex_degree_distribution', 'value': ';'.join(f'{k}:{Counter(vertex_degree.values())[k]}' for k in sorted(Counter(vertex_degree.values())))},
    {'item': 'blocks', 'value': '18'}, {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'}, {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-boundary-edges.csv', expected),
                  ('priority409-boundary-edges-summary.csv', expected_summary)]:
    actual = rows(name)
    # generation order of checked_faces follows checked order; normalize by sorting rows only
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
