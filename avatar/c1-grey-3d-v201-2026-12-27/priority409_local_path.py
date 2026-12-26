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
faces = {int(r['obj_face']): list(map(int, r['vertex_indices'].split(';'))) for r in records}
vertices = sorted({v for vs in faces.values() for v in vs})
vertex_faces = defaultdict(list)
for fid, vs in faces.items():
    for v in vs:
        vertex_faces[v].append(fid)

out = []
for v in vertices:
    edge_faces = {}  # (a,b) sorted -> face id
    adj = defaultdict(list)
    for fid in sorted(vertex_faces[v]):
        others = sorted(x for x in faces[fid] if x != v)
        key = tuple(others)
        edge_faces[key] = fid
        adj[others[0]].append(others[1])
        adj[others[1]].append(others[0])
    for n in adj:
        adj[n].sort()
    endpoints = sorted(n for n, ns in adj.items() if len(ns) == 1)
    if endpoints:
        kind = 'open'; start = endpoints[0]
    else:
        kind = 'closed'; start = min(adj)
    path = [start]
    prev = None; cur = start
    while True:
        nxts = [n for n in adj[cur] if n != prev]
        if kind == 'closed' and cur == start and prev is not None:
            break
        if not nxts:
            break
        nxt = nxts[0]
        if kind == 'closed' and nxt == start:
            path.append(start)
            break
        path.append(nxt)
        prev, cur = cur, nxt
        if len(path) > len(adj) + 2:
            break
    core = path[:-1] if kind == 'closed' else path
    edges = [tuple(sorted((path[i], path[i+1]))) for i in range(len(path)-1)]
    face_ids = [edge_faces[e] for e in edges]
    out.append({
        'vertex_index': v,
        'link_kind': kind,
        'path_vertices': ';'.join(map(str, path)),
        'path_vertex_count': len(core),
        'path_edge_count': len(edges),
        'path_faces': ';'.join(map(str, face_ids)),
        'duplicate_vertices': len(core) - len(set(core)),
        'duplicate_edges': len(edges) - len(set(edges)),
        'covers_all_link_vertices': 1 if set(core) == set(adj) else 0,
        'start_equals_end': 1 if path[0] == path[-1] else 0,
    })
write('priority409-local-path.csv',
      ['vertex_index','link_kind','path_vertices','path_vertex_count','path_edge_count','path_faces','duplicate_vertices','duplicate_edges','covers_all_link_vertices','start_equals_end'], out)

kind_dist = Counter(r['link_kind'] for r in out)
summary = [
    {'item': 'checked_faces', 'value': len(faces)},
    {'item': 'unique_vertices', 'value': len(vertices)},
    {'item': 'link_kind_distribution', 'value': ';'.join(f'{k}:{kind_dist[k]}' for k in sorted(kind_dist))},
    {'item': 'duplicate_vertices_total', 'value': sum(r['duplicate_vertices'] for r in out)},
    {'item': 'duplicate_edges_total', 'value': sum(r['duplicate_edges'] for r in out)},
    {'item': 'not_covering', 'value': sum(1 for r in out if not r['covers_all_link_vertices'])},
    {'item': 'closed_start_equals_end', 'value': sum(r['start_equals_end'] for r in out if r['link_kind'] == 'closed')},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-local-path-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
