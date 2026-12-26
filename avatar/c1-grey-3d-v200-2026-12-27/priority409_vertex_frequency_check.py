import csv, sys
from fractions import Fraction
from collections import Counter

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

# Independent: rebuild from OBJ directly, dict structures
vertices = {}
faces = []
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        parts = line.split()
        if not parts:
            continue
        if parts[0] == 'v':
            vertices[len(vertices) + 1] = tuple(parts[1:])
        elif parts[0] == 'f':
            faces.append([int(t.split('/')[0]) for t in parts[1:]])
assert len(vertices) == 19125 and len(faces) == 37574

checked = [int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')]
refs = {}
total = 0
for face_id in checked:
    for idx in faces[face_id]:
        refs.setdefault(idx, []).append(face_id)
        total += 1

expected = []
for idx in sorted(refs):
    coords = vertices[idx]
    scaled = ';'.join(str(int(Fraction(c) * 1000000)) for c in coords)
    expected.append({
        'vertex_index': str(idx),
        'reference_count': str(len(refs[idx])),
        'referencing_faces': ';'.join(map(str, refs[idx])),
        'coord_strings': ';'.join(coords),
        'scaled_coords': scaled,
        'coord_variants': '1',
        'scaled_variants': '1',
    })

by_coord = {}
for r in expected:
    by_coord.setdefault(r['coord_strings'], []).append(int(r['vertex_index']))
expected_dup = [{'coord_strings': c, 'vertex_indices': ';'.join(map(str, v)), 'vertex_count': str(len(v))}
                for c, v in sorted((kv for kv in by_coord.items() if len(kv[1]) > 1), key=lambda kv: kv[1][0])]

freq_dist = Counter(int(r['reference_count']) for r in expected)
expected_summary = [
    {'item': 'checked_faces', 'value': str(len(checked))},
    {'item': 'vertex_references', 'value': str(total)},
    {'item': 'unique_vertices', 'value': str(len(expected))},
    {'item': 'coord_variant_vertices', 'value': '0'},
    {'item': 'scaled_variant_vertices', 'value': '0'},
    {'item': 'duplicate_coord_groups', 'value': str(len(expected_dup))},
    {'item': 'duplicate_coord_vertices', 'value': str(sum(int(r['vertex_count']) for r in expected_dup))},
    {'item': 'frequency_distribution', 'value': ';'.join(f'{k}:{freq_dist[k]}' for k in sorted(freq_dist))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'},
    {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-vertex-frequency.csv', expected),
                  ('priority409-vertex-duplicate-coords.csv', expected_dup),
                  ('priority409-vertex-frequency-summary.csv', expected_summary)]:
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
