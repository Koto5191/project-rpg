import csv, sys
from collections import Counter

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
faces = {fid: set(all_faces[fid]) for fid in checked}
paths = rows('priority409-local-path.csv')

expected = []
for r in paths:
    v = int(r['vertex_index'])
    kind = r['link_kind']
    path = list(map(int, r['path_vertices'].split(';')))
    face_ids = list(map(int, r['path_faces'].split(';')))
    n = len(face_ids)
    indices = list(range(n)) if kind == 'closed' else list(range(n - 1))
    for i in indices:
        j = (i + 1) % n
        fa, fb = face_ids[i], face_ids[j]
        middle = path[(i + 1) % len(path)] if kind == 'closed' else path[i + 1]
        shared = set(sorted((v, middle)))
        in_both = int(shared <= faces[fa] and shared <= faces[fb])
        expected.append({
            'vertex_index': str(v),
            'link_kind': kind,
            'transition_index': str(i),
            'is_closing_transition': '1' if (kind == 'closed' and i == n - 1) else '0',
            'face_a': str(fa),
            'face_b': str(fb),
            'middle_vertex': str(middle),
            'shared_edge': f'{min(v, middle)}-{max(v, middle)}',
            'shared_edge_in_both_faces': str(in_both),
        })

pair_counts = Counter(tuple(sorted((int(r['face_a']), int(r['face_b'])))) for r in expected)
expected_summary = [
    {'item': 'checked_faces', 'value': str(len(faces))},
    {'item': 'unique_vertices', 'value': str(len(paths))},
    {'item': 'transitions', 'value': str(len(expected))},
    {'item': 'closing_transitions', 'value': str(sum(int(r['is_closing_transition']) for r in expected))},
    {'item': 'shared_edge_missing', 'value': str(sum(1 for r in expected if r['shared_edge_in_both_faces'] == '0'))},
    {'item': 'repeated_face_pairs', 'value': str(sum(1 for c in pair_counts.values() if c > 1))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'},
    {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-face-transitions.csv', expected),
                  ('priority409-face-transitions-summary.csv', expected_summary)]:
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
