import csv
from collections import Counter

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

records = rows('priority409-obj-face-records.csv')
faces = {int(r['obj_face']): list(map(int, r['vertex_indices'].split(';'))) for r in records}
paths = rows('priority409-local-path.csv')

out = []
for r in paths:
    v = int(r['vertex_index'])
    kind = r['link_kind']
    path = list(map(int, r['path_vertices'].split(';')))
    face_ids = list(map(int, r['path_faces'].split(';')))
    n = len(face_ids)
    # transitions between consecutive faces; closed also last->first
    pairs = list(range(n - 1))
    if kind == 'closed':
        pairs.append(n - 1)
    for i in pairs:
        j = (i + 1) % n
        fa, fb = face_ids[i], face_ids[j]
        # middle path vertex between edge i and edge j
        middle = path[i + 1] if i + 1 < len(path) else path[0]
        shared_edge = tuple(sorted((v, middle)))
        shared_in_both = int(shared_edge[0] in faces[fa] and shared_edge[1] in faces[fa]
                             and shared_edge[0] in faces[fb] and shared_edge[1] in faces[fb])
        out.append({
            'vertex_index': v,
            'link_kind': kind,
            'transition_index': i,
            'is_closing_transition': 1 if (kind == 'closed' and i == n - 1) else 0,
            'face_a': fa,
            'face_b': fb,
            'middle_vertex': middle,
            'shared_edge': f'{shared_edge[0]}-{shared_edge[1]}',
            'shared_edge_in_both_faces': shared_in_both,
        })
write('priority409-face-transitions.csv',
      ['vertex_index','link_kind','transition_index','is_closing_transition','face_a','face_b','middle_vertex','shared_edge','shared_edge_in_both_faces'], out)

pair_counts = Counter(tuple(sorted((r['face_a'], r['face_b']))) for r in out)
summary = [
    {'item': 'checked_faces', 'value': len(faces)},
    {'item': 'unique_vertices', 'value': len(paths)},
    {'item': 'transitions', 'value': len(out)},
    {'item': 'closing_transitions', 'value': sum(r['is_closing_transition'] for r in out)},
    {'item': 'shared_edge_missing', 'value': sum(1 for r in out if not r['shared_edge_in_both_faces'])},
    {'item': 'repeated_face_pairs', 'value': sum(1 for c in pair_counts.values() if c > 1)},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-face-transitions-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
