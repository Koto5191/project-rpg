import csv
from collections import deque, Counter

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

boundary = rows('priority409-boundary-edges.csv')
adj = {}
edge_of = {}
for r in boundary:
    a, b = map(int, r['boundary_edge'].split('-'))
    idx = int(r['boundary_index'])
    edge_of[idx] = (a, b)
    adj.setdefault(a, []).append((b, idx))
    adj.setdefault(b, []).append((a, idx))

seen = set()
components = []
edge_component = {}
for start in sorted(adj):
    if start in seen:
        continue
    cid = len(components) + 1
    q = deque([start]); seen.add(start)
    vertices = []; edges = set()
    while q:
        u = q.popleft(); vertices.append(u)
        for v, idx in adj[u]:
            edges.add(idx); edge_component[idx] = cid
            if v not in seen:
                seen.add(v); q.append(v)
    components.append({'component': cid, 'vertices': sorted(vertices), 'edges': sorted(edges)})

comp_rows = []
for c in components:
    degrees = Counter(len(adj[v]) for v in c['vertices'])
    comp_rows.append({
        'component': c['component'],
        'edge_count': len(c['edges']),
        'vertex_count': len(c['vertices']),
        'boundary_indices': ';'.join(map(str, c['edges'])),
        'vertices': ';'.join(map(str, c['vertices'])),
        'degree_distribution': ';'.join(f'{k}:{degrees[k]}' for k in sorted(degrees)),
    })
write('priority409-boundary-components.csv',
      ['component','edge_count','vertex_count','boundary_indices','vertices','degree_distribution'], comp_rows)

edge_rows = [{'boundary_index': idx, 'boundary_edge': f'{edge_of[idx][0]}-{edge_of[idx][1]}',
              'component': edge_component[idx]} for idx in sorted(edge_of)]
write('priority409-boundary-edge-components.csv', ['boundary_index','boundary_edge','component'], edge_rows)

summary = [
    {'item': 'boundary_edges', 'value': len(boundary)},
    {'item': 'boundary_vertices', 'value': len(adj)},
    {'item': 'components', 'value': len(components)},
    {'item': 'component_edge_counts', 'value': ';'.join(str(len(c['edges'])) for c in components)},
    {'item': 'component_vertex_counts', 'value': ';'.join(str(len(c['vertices'])) for c in components)},
    {'item': 'degree_distribution', 'value': ';'.join(f'{k}:{Counter(len(v) for v in adj.values())[k]}' for k in sorted(Counter(len(v) for v in adj.values())))},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-boundary-components-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
