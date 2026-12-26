import csv, sys

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

# Independent: dict of face ordinal -> tuple of raw tokens; vertex total via set of lines count
faces = {}
vertices = 0
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        parts = line.split()
        if not parts:
            continue
        if parts[0] == 'v':
            vertices += 1
        elif parts[0] == 'f':
            faces[len(faces)] = tuple(parts[1:])
assert vertices == 19125 and len(faces) == 37574

mapping = rows('priority409-obj-vertex-mapping.csv')
face_ids = sorted(int(r['obj_face']) for r in mapping)

expected_records = []
for fid in face_ids:
    tokens = faces[fid]
    indices = []
    ok = True
    for tok in tokens:
        try:
            indices.append(int(tok.split('/')[0]))
        except ValueError:
            ok = False
    expected_records.append({
        'obj_face': str(fid),
        'token_count': str(len(tokens)),
        'vertex_indices': ';'.join(map(str, indices)),
        'syntax_ok': 'yes' if ok and len(tokens) == 3 else 'no',
        'indices_in_range': 'yes' if all(1 <= i <= vertices for i in indices) else 'no',
        'duplicate_index_in_face': 'yes' if len(indices) != len(set(indices)) else 'no',
    })

edges = rows('priority409-obj-edge-mapping.csv')
face_set = set(face_ids)
expected_summary = [
    {'item': 'obj_vertices', 'value': str(vertices)},
    {'item': 'obj_faces', 'value': str(len(faces))},
    {'item': 'checked_faces', 'value': str(len(expected_records))},
    {'item': 'syntax_errors', 'value': str(sum(1 for r in expected_records if r['syntax_ok'] == 'no'))},
    {'item': 'indices_out_of_range', 'value': str(sum(1 for r in expected_records if r['indices_in_range'] == 'no'))},
    {'item': 'faces_with_duplicate_index', 'value': str(sum(1 for r in expected_records if r['duplicate_index_in_face'] == 'yes'))},
    {'item': 'edges', 'value': str(len(edges))},
    {'item': 'edge_endpoints_not_in_checked_faces', 'value': str(sum(1 for r in edges if int(r['face_a']) not in face_set or int(r['face_b']) not in face_set))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'},
]

ok = True
for name, exp in [('priority409-obj-face-records.csv', expected_records),
                  ('priority409-obj-face-records-summary.csv', expected_summary)]:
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
