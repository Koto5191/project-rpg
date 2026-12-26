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
edge_component = {int(r['boundary_index']): int(r['component']) for r in rows('priority409-boundary-edge-components.csv')}
face_component = {int(r['obj_face']): int(r['component']) for r in rows('priority409-orientation-faces.csv')}

# reconstruct boundary edge -> checked face from OBJ
edge_face = {}
for fid in checked:
    vs = all_faces[fid]
    for i in range(3):
        a, b = vs[i], vs[(i + 1) % 3]
        key = (min(a, b), max(a, b))
        if key not in shared:
            edge_face[key] = fid
ordered = sorted(edge_face)
expected_edges = [{
    'boundary_index': str(i), 'boundary_edge': f'{e[0]}-{e[1]}',
    'boundary_component': str(edge_component[i]),
    'checked_face': str(edge_face[e]), 'face_component': str(face_component[edge_face[e]]),
} for i, e in enumerate(ordered)]

# crosstab method, different aggregation from generation
pairs = Counter((int(r['boundary_component']), int(r['face_component'])) for r in expected_edges)
expected_boundary = []
for cid in sorted({p[0] for p in pairs}):
    items = sorted((fc, n) for (bc, fc), n in pairs.items() if bc == cid)
    expected_boundary.append({
        'boundary_component': str(cid), 'edge_count': str(sum(n for _, n in items)),
        'face_components': ';'.join(f'{fc}:{n}' for fc, n in items),
        'face_component_count': str(len(items)),
    })
expected_face = []
for cid in sorted({p[1] for p in pairs}):
    items = sorted((bc, n) for (bc, fc), n in pairs.items() if fc == cid)
    expected_face.append({
        'face_component': str(cid), 'edge_count': str(sum(n for _, n in items)),
        'boundary_components': ';'.join(f'{bc}:{n}' for bc, n in items),
        'boundary_component_count': str(len(items)),
    })
vertices = {v for e in ordered for v in e}
expected_summary = [
    {'item': 'boundary_edges', 'value': str(len(ordered))},
    {'item': 'boundary_vertices', 'value': str(len(vertices))},
    {'item': 'boundary_components', 'value': str(len(expected_boundary))},
    {'item': 'face_components', 'value': str(len(expected_face))},
    {'item': 'boundary_components_spanning_multiple_face_components',
     'value': str(sum(1 for r in expected_boundary if int(r['face_component_count']) > 1))},
    {'item': 'face_components_with_multiple_boundary_components',
     'value': str(sum(1 for r in expected_face if int(r['boundary_component_count']) > 1))},
    {'item': 'blocks', 'value': '18'}, {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'}, {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-boundary-face-component-edges.csv', expected_edges),
                  ('priority409-boundary-component-face-breakdown.csv', expected_boundary),
                  ('priority409-face-component-boundary-breakdown.csv', expected_face),
                  ('priority409-boundary-face-components-summary.csv', expected_summary)]:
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
