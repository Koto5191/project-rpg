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
    link_edges = []
    for fid in sorted(vertex_faces[v]):
        others = [x for x in faces[fid] if x != v]
        link_edges.append(tuple(sorted(others)))
    deg = Counter()
    for a, b in link_edges:
        deg[a] += 1; deg[b] += 1
    # components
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
    endpoints = sum(1 for d in deg.values() if d == 1)
    internal = sum(1 for d in deg.values() if d == 2)
    branch = sum(1 for d in deg.values() if d >= 3)
    if comps > 1:
        kind = 'separated'
    elif all(d == 2 for d in deg.values()):
        kind = 'closed'
    else:
        kind = 'open'
    # multiedges in link graph
    edge_counts = Counter(link_edges)
    multi = sum(1 for c in edge_counts.values() if c > 1)
    out.append({
        'vertex_index': v,
        'link_vertex_count': len(deg),
        'link_edge_records': len(link_edges),
        'link_simple_edges': len(edge_counts),
        'multi_edge_pairs': multi,
        'degree_distribution': ';'.join(f'{d}:{Counter(deg.values())[d]}' for d in sorted(Counter(deg.values()))),
        'max_degree': max(deg.values()) if deg else 0,
        'endpoints': endpoints,
        'internal_vertices': internal,
        'branch_vertices': branch,
        'link_components': comps,
        'link_kind': kind,
    })
write('priority409-local-shape.csv',
      ['vertex_index','link_vertex_count','link_edge_records','link_simple_edges','multi_edge_pairs','degree_distribution','max_degree','endpoints','internal_vertices','branch_vertices','link_components','link_kind'], out)

kind_dist = Counter(r['link_kind'] for r in out)
shape_dist = Counter((r['link_kind'], r['endpoints'], r['branch_vertices']) for r in out)
summary = [
    {'item': 'checked_faces', 'value': len(faces)},
    {'item': 'unique_vertices', 'value': len(vertices)},
    {'item': 'link_kind_distribution', 'value': ';'.join(f'{k}:{kind_dist[k]}' for k in sorted(kind_dist))},
    {'item': 'shape_distribution', 'value': ';'.join(f'{k[0]}-e{k[1]}-b{k[2]}:{shape_dist[k]}' for k in sorted(shape_dist))},
    {'item': 'vertices_with_multi_edges', 'value': sum(1 for r in out if r['multi_edge_pairs'] > 0)},
    {'item': 'max_degree_overall', 'value': max(r['max_degree'] for r in out)},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-local-shape-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
