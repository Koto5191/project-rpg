import csv, sys
from fractions import Fraction

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

# Independent: dict keyed by 1-based vertex number, Fraction scaling
vertices = {}
with open('c1-grey-3d-v201.obj') as f:
    for line in f:
        parts = line.split()
        if parts and parts[0] == 'v':
            vertices[len(vertices) + 1] = tuple(parts[1:])
assert len(vertices) == 19125

records = rows('priority409-obj-face-records.csv')
expected = []
bad = 0
for r in records:
    for pos, idx in enumerate(map(int, r['vertex_indices'].split(';')), 1):
        coords = vertices.get(idx, ())
        ok = len(coords) == 3
        scaled = []
        if ok:
            try:
                scaled = [int(Fraction(c) * 1000000) for c in coords]
            except Exception:
                ok = False
        if not ok:
            bad += 1
        expected.append({
            'obj_face': r['obj_face'], 'position': str(pos), 'vertex_index': str(idx),
            'coord_strings': ';'.join(coords),
            'scaled_coords': ';'.join(map(str, scaled)),
            'record_ok': 'yes' if ok else 'no',
        })

expected_summary = [
    {'item': 'obj_vertices', 'value': str(len(vertices))},
    {'item': 'checked_faces', 'value': str(len(records))},
    {'item': 'vertex_references', 'value': str(len(expected))},
    {'item': 'bad_records', 'value': str(bad)},
    {'item': 'unique_referenced_vertices', 'value': str(len({r['vertex_index'] for r in expected}))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'},
    {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-vertex-record-mapping.csv', expected),
                  ('priority409-vertex-record-summary.csv', expected_summary)]:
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
