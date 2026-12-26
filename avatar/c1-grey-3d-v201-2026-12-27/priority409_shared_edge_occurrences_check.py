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
assert len(all_faces) == 37574
checked = {int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')}
transitions = rows('priority409-face-transitions.csv')
edges = sorted({tuple(map(int, r['shared_edge'].split('-'))) for r in transitions})

# independent: build directed edge -> faces map once
edge_faces = defaultdict(list)
for fid, vs in enumerate(all_faces):
    for i in range(3):
        a, b = vs[i], vs[(i + 1) % 3]
        edge_faces[(min(a, b), max(a, b))].append((fid, 'forward' if (a, b) == (min(a, b), max(a, b)) else 'reverse'))

expected = []
for idx, edge in enumerate(edges):
    occ = sorted(edge_faces[edge])
    in_checked = [fid for fid, _ in occ if fid in checked]
    outside = [fid for fid, _ in occ if fid not in checked]
    dirs = [d for _, d in occ]
    relation = 'same_direction' if len(set(dirs)) == 1 else ('opposite' if set(dirs) == {'forward', 'reverse'} else 'undetermined')
    expected.append({
        'edge_index': str(idx),
        'shared_edge': f'{edge[0]}-{edge[1]}',
        'checked_face_count': str(len(in_checked)),
        'all_face_count': str(len(occ)),
        'outside_faces': ';'.join(map(str, outside)),
        'face_directions': ';'.join(f'{fid}:{d}' for fid, d in occ),
        'direction_relation': relation,
    })

expected_summary = [
    {'item': 'checked_faces', 'value': str(len(checked))},
    {'item': 'unique_shared_edges', 'value': str(len(edges))},
    {'item': 'transitions', 'value': str(len(transitions))},
    {'item': 'checked_count_distribution', 'value': ';'.join(f'{k}:{Counter(int(r["checked_face_count"]) for r in expected)[k]}' for k in sorted(Counter(int(r["checked_face_count"]) for r in expected)))},
    {'item': 'all_count_distribution', 'value': ';'.join(f'{k}:{Counter(int(r["all_face_count"]) for r in expected)[k]}' for k in sorted(Counter(int(r["all_face_count"]) for r in expected)))},
    {'item': 'direction_relation_distribution', 'value': ';'.join(f'{k}:{Counter(r["direction_relation"] for r in expected)[k]}' for k in sorted(Counter(r["direction_relation"] for r in expected)))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'},
    {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-shared-edge-occurrences.csv', expected),
                  ('priority409-shared-edge-occurrences-summary.csv', expected_summary)]:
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
