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
checked = [int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')]
checked_set = set(checked)
shared = {tuple(map(int, r['shared_edge'].split('-'))) for r in rows('priority409-shared-edge-occurrences.csv')}
parity = {int(r['obj_face']): int(r['orientation_parity']) for r in rows('priority409-orientation-faces.csv')}
component = {int(r['obj_face']): int(r['component']) for r in rows('priority409-orientation-faces.csv')}

occurrences = []  # per checked face edge occurrence that is boundary
for fid in checked:
    vs = all_faces[fid]
    for i in range(3):
        a, b = vs[i], vs[(i + 1) % 3]
        edge = (min(a, b), max(a, b))
        if edge in shared:
            continue
        occurrences.append({'obj_face': fid, 'edge': edge, 'directed': f'{a}-{b}',
                            'direction': 'forward' if (a, b) == edge else 'reverse',
                            'parity': parity[fid], 'component': component[fid]})

unique = sorted({o['edge'] for o in occurrences})
out = []
for idx, edge in enumerate(unique):
    in_checked = [o for o in occurrences if o['edge'] == edge]
    in_all = []
    for fid, vs in enumerate(all_faces):
        for i in range(3):
            a, b = vs[i], vs[(i + 1) % 3]
            if (min(a, b), max(a, b)) == edge:
                in_all.append(fid)
    outside = [fid for fid in in_all if fid not in checked_set]
    out.append({
        'boundary_index': idx,
        'boundary_edge': f'{edge[0]}-{edge[1]}',
        'checked_faces': ';'.join(str(o['obj_face']) for o in in_checked),
        'checked_face_count': len(in_checked),
        'all_face_count': len(in_all),
        'outside_faces': ';'.join(map(str, outside)),
        'directed_in_face': ';'.join(o['directed'] for o in in_checked),
        'parity': ';'.join(str(o['parity']) for o in in_checked),
        'component': ';'.join(str(o['component']) for o in in_checked),
    })
write('priority409-boundary-edges.csv',
      ['boundary_index','boundary_edge','checked_faces','checked_face_count','all_face_count','outside_faces','directed_in_face','parity','component'], out)

vertex_degree = Counter()
for edge in unique:
    vertex_degree[edge[0]] += 1
    vertex_degree[edge[1]] += 1
summary = [
    {'item': 'checked_faces', 'value': len(checked)},
    {'item': 'shared_edges', 'value': len(shared)},
    {'item': 'boundary_occurrences', 'value': len(occurrences)},
    {'item': 'unique_boundary_edges', 'value': len(unique)},
    {'item': 'checked_count_distribution', 'value': ';'.join(f'{k}:{Counter(r["checked_face_count"] for r in out)[k]}' for k in sorted(Counter(r["checked_face_count"] for r in out)))},
    {'item': 'all_count_distribution', 'value': ';'.join(f'{k}:{Counter(r["all_face_count"] for r in out)[k]}' for k in sorted(Counter(r["all_face_count"] for r in out)))},
    {'item': 'boundary_vertices', 'value': len(vertex_degree)},
    {'item': 'vertex_degree_distribution', 'value': ';'.join(f'{k}:{Counter(vertex_degree.values())[k]}' for k in sorted(Counter(vertex_degree.values())))},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-boundary-edges-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
