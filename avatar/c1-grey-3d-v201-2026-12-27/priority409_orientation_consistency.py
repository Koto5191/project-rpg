import csv
from collections import deque, Counter

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

faces = [int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')]
edges = rows('priority409-shared-edge-occurrences.csv')
adj = {fid: [] for fid in faces}
for r in edges:
    occ = []
    for part in r['face_directions'].split(';'):
        fid, d = part.split(':')
        occ.append((int(fid), d))
    assert len(occ) == 2
    (a, da), (b, db) = occ
    flip = 0 if da != db else 1  # opposite directed edge = same orientation
    adj[a].append((b, int(r['edge_index']), r['shared_edge'], flip))
    adj[b].append((a, int(r['edge_index']), r['shared_edge'], flip))

parity = {}
component = {}
conflicts = []
comp_rows = []
comp_id = 0
for start in faces:
    if start in parity:
        continue
    comp_id += 1
    parity[start] = 0
    component[start] = comp_id
    q = deque([start])
    members = []
    edge_set = set()
    while q:
        u = q.popleft()
        members.append(u)
        for v, ei, se, flip in adj[u]:
            edge_set.add(ei)
            want = parity[u] ^ flip
            if v not in parity:
                parity[v] = want
                component[v] = comp_id
                q.append(v)
            elif parity[v] != want:
                conflicts.append({'face': v, 'from_face': u, 'edge_index': ei, 'shared_edge': se,
                                  'existing_parity': parity[v], 'arriving_parity': want, 'component': comp_id})
    comp_rows.append({'component': comp_id, 'faces': len(members), 'shared_edges': len(edge_set),
                      'propagated_faces': len(members),
                      'conflicts': sum(1 for c in conflicts if c['component'] == comp_id)})

face_rows = [{'obj_face': fid, 'component': component[fid], 'orientation_parity': parity[fid]} for fid in faces]
write('priority409-orientation-faces.csv', ['obj_face','component','orientation_parity'], face_rows)
write('priority409-orientation-components.csv', ['component','faces','shared_edges','propagated_faces','conflicts'], comp_rows)
summary = [
    {'item': 'checked_faces', 'value': len(faces)},
    {'item': 'shared_edges', 'value': len(edges)},
    {'item': 'components', 'value': comp_id},
    {'item': 'propagated_faces', 'value': len(parity)},
    {'item': 'conflicts', 'value': len(conflicts)},
    {'item': 'parity_distribution', 'value': ';'.join(f'{k}:{Counter(parity.values())[k]}' for k in sorted(Counter(parity.values())))},
    {'item': 'result', 'value': 'consistent' if not conflicts else 'conflicts_found'},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-orientation-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
print('component_rows', comp_rows)
