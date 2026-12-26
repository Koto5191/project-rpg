import csv
from collections import Counter, defaultdict

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

boundary = rows('priority409-boundary-edges.csv')
edge_component = {int(r['boundary_index']): int(r['component']) for r in rows('priority409-boundary-edge-components.csv')}
face_component = {int(r['obj_face']): int(r['component']) for r in rows('priority409-orientation-faces.csv')}

edge_rows = []
for r in boundary:
    idx = int(r['boundary_index'])
    face = int(r['checked_faces'])
    edge_rows.append({
        'boundary_index': idx, 'boundary_edge': r['boundary_edge'],
        'boundary_component': edge_component[idx],
        'checked_face': face, 'face_component': face_component[face],
    })
write('priority409-boundary-face-component-edges.csv',
      ['boundary_index','boundary_edge','boundary_component','checked_face','face_component'], edge_rows)

by_boundary = defaultdict(Counter)
by_face = defaultdict(Counter)
for r in edge_rows:
    by_boundary[r['boundary_component']][r['face_component']] += 1
    by_face[r['face_component']][r['boundary_component']] += 1

boundary_rows = [{
    'boundary_component': cid, 'edge_count': sum(counter.values()),
    'face_components': ';'.join(f'{k}:{counter[k]}' for k in sorted(counter)),
    'face_component_count': len(counter),
} for cid, counter in sorted(by_boundary.items())]
write('priority409-boundary-component-face-breakdown.csv',
      ['boundary_component','edge_count','face_components','face_component_count'], boundary_rows)

face_rows = [{
    'face_component': cid, 'edge_count': sum(counter.values()),
    'boundary_components': ';'.join(f'{k}:{counter[k]}' for k in sorted(counter)),
    'boundary_component_count': len(counter),
} for cid, counter in sorted(by_face.items())]
write('priority409-face-component-boundary-breakdown.csv',
      ['face_component','edge_count','boundary_components','boundary_component_count'], face_rows)

vertices = {v for r in boundary for v in map(int, r['boundary_edge'].split('-'))}
summary = [
    {'item': 'boundary_edges', 'value': len(boundary)},
    {'item': 'boundary_vertices', 'value': len(vertices)},
    {'item': 'boundary_components', 'value': len(boundary_rows)},
    {'item': 'face_components', 'value': len(face_rows)},
    {'item': 'boundary_components_spanning_multiple_face_components',
     'value': sum(1 for r in boundary_rows if r['face_component_count'] > 1)},
    {'item': 'face_components_with_multiple_boundary_components',
     'value': sum(1 for r in face_rows if r['boundary_component_count'] > 1)},
    {'item': 'blocks', 'value': 18}, {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153}, {'item': 'edges', 'value': 410},
]
write('priority409-boundary-face-components-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
