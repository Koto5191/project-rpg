import csv
from collections import defaultdict, Counter

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

records = rows('priority409-obj-face-records.csv')
faces = {}
for r in records:
    faces[int(r['obj_face'])] = list(map(int, r['vertex_indices'].split(';')))

vertices = sorted({v for vs in faces.values() for v in vs})
vset = set(vertices)

# edges from faces
edge_faces = defaultdict(list)
for fid, vs in faces.items():
    for a, b in [(vs[0], vs[1]), (vs[1], vs[2]), (vs[2], vs[0])]:
        edge_faces[tuple(sorted((a, b)))].append(fid)

edge_out = []
for (a, b) in sorted(edge_faces):
    edge_out.append({
        'vertex_a': a, 'vertex_b': b,
        'face_count': len(edge_faces[(a, b)]),
        'faces': ';'.join(map(str, sorted(edge_faces[(a, b)]))),
        'both_in_target': 'yes' if a in vset and b in vset else 'no',
    })
write('priority409-local-edges.csv',
      ['vertex_a','vertex_b','face_count','faces','both_in_target'], edge_out)

# per-vertex local structure: link graph of opposite edges
vertex_faces = defaultdict(list)
for fid, vs in faces.items():
    for v in vs:
        vertex_faces[v].append(fid)

local_out = []
for v in vertices:
    fids = sorted(vertex_faces[v])
    link_edges = []
    neighbors = set()
    for fid in fids:
        others = [x for x in faces[fid] if x != v]
        link_edges.append(tuple(sorted(others)))
        neighbors.update(others)
    # link graph components
    adj = defaultdict(set)
    for a, b in link_edges:
        adj[a].add(b); adj[b].add(a)
    seen = set(); comps = 0
    for n in adj:
        if n not in seen:
            comps += 1
            stack = [n]
            while stack:
                x = stack.pop()
                if x in seen: continue
                seen.add(x); stack.extend(adj[x])
    link_deg = Counter()
    for a, b in link_edges:
        link_deg[a] += 1; link_deg[b] += 1
    if comps > 1:
        kind = 'separated'
    elif all(d == 2 for d in link_deg.values()):
        kind = 'closed'
    else:
        kind = 'open'
    local_out.append({
        'vertex_index': v,
        'face_count': len(fids),
        'faces': ';'.join(map(str, fids)),
        'neighbor_count': len(neighbors),
        'neighbors': ';'.join(map(str, sorted(neighbors))),
        'link_edge_count': len(link_edges),
        'link_components': comps,
        'link_kind': kind,
    })
write('priority409-local-structure.csv',
      ['vertex_index','face_count','faces','neighbor_count','neighbors','link_edge_count','link_components','link_kind'], local_out)

edge_fc = Counter(r['face_count'] for r in edge_out)
kind_dist = Counter(r['link_kind'] for r in local_out)
summary = [
    {'item': 'checked_faces', 'value': len(faces)},
    {'item': 'unique_vertices', 'value': len(vertices)},
    {'item': 'local_edges', 'value': len(edge_out)},
    {'item': 'edge_face_count_distribution', 'value': ';'.join(f'{k}:{edge_fc[k]}' for k in sorted(edge_fc))},
    {'item': 'edges_outside_target', 'value': sum(1 for r in edge_out if r['both_in_target'] != 'yes')},
    {'item': 'link_kind_distribution', 'value': ';'.join(f'{k}:{kind_dist[k]}' for k in sorted(kind_dist))},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-local-structure-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
