import csv
from collections import Counter, defaultdict

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

all_faces = []
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        parts = line.split()
        if parts and parts[0] == 'f':
            all_faces.append([int(t.split('/')[0]) for t in parts[1:]])
records = rows('priority409-obj-face-records.csv')
checked = {int(r['obj_face']) for r in records}
transitions = rows('priority409-face-transitions.csv')
edges = sorted({tuple(map(int, r['shared_edge'].split('-'))) for r in transitions})

def directed(face, edge):
    vs = all_faces[face]
    for i in range(3):
        a, b = vs[i], vs[(i + 1) % 3]
        if (a, b) == edge:
            return 'forward'
        if (b, a) == edge:
            return 'reverse'
    return None

out = []
for idx, edge in enumerate(edges):
    in_checked = [fid for fid in sorted(checked) if directed(fid, edge)]
    in_all = [fid for fid in range(len(all_faces)) if directed(fid, edge)]
    outside = [fid for fid in in_all if fid not in checked]
    dirs = [directed(fid, edge) for fid in in_all]
    if len(set(dirs)) == 1:
        relation = 'same_direction'
    elif set(dirs) == {'forward', 'reverse'}:
        relation = 'opposite'
    else:
        relation = 'undetermined'
    out.append({
        'edge_index': idx,
        'shared_edge': f'{edge[0]}-{edge[1]}',
        'checked_face_count': len(in_checked),
        'all_face_count': len(in_all),
        'outside_faces': ';'.join(map(str, outside)),
        'face_directions': ';'.join(f'{fid}:{directed(fid, edge)}' for fid in in_all),
        'direction_relation': relation,
    })
write('priority409-shared-edge-occurrences.csv',
      ['edge_index','shared_edge','checked_face_count','all_face_count','outside_faces','face_directions','direction_relation'], out)

summary = [
    {'item': 'checked_faces', 'value': len(checked)},
    {'item': 'unique_shared_edges', 'value': len(edges)},
    {'item': 'transitions', 'value': len(transitions)},
    {'item': 'checked_count_distribution', 'value': ';'.join(f'{k}:{Counter(r["checked_face_count"] for r in out)[k]}' for k in sorted(Counter(r["checked_face_count"] for r in out)))},
    {'item': 'all_count_distribution', 'value': ';'.join(f'{k}:{Counter(r["all_face_count"] for r in out)[k]}' for k in sorted(Counter(r["all_face_count"] for r in out)))},
    {'item': 'direction_relation_distribution', 'value': ';'.join(f'{k}:{Counter(r["direction_relation"] for r in out)[k]}' for k in sorted(Counter(r["direction_relation"] for r in out)))},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-shared-edge-occurrences-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
