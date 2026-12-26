import csv
from collections import Counter, defaultdict, deque

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

components = rows('priority409-bridge-contracted-components.csv')
edges = rows('priority409-bridge-contracted-edges.csv')
nodes = [int(r['contracted_index']) for r in components]
adj = defaultdict(list)
edge_rows = []
for i, r in enumerate(edges, 1):
    a, b = int(r['contracted_a']), int(r['contracted_b'])
    adj[a].append((b, i)); adj[b].append((a, i))
    edge_rows.append((i, a, b, r))

# connected components of contracted graph, BFS
seen = set(); comp_of = {}; comp_nodes = []
for start in nodes:
    if start in seen: continue
    q = deque([start]); seen.add(start); part = []
    while q:
        x = q.popleft(); part.append(x)
        for y, _ in adj[x]:
            if y not in seen:
                seen.add(y); q.append(y)
    part.sort()
    idx = len(comp_nodes) + 1
    comp_nodes.append(part)
    for x in part: comp_of[x] = idx

def distances(start):
    dist = {start: 0}; q = deque([start])
    while q:
        x = q.popleft()
        for y, _ in adj[x]:
            if y not in dist:
                dist[y] = dist[x] + 1; q.append(y)
    return dist

node_rows = []
for r in components:
    n = int(r['contracted_index'])
    bridges = sorted(i for _, i in adj[n])
    node_rows.append({
        'contracted_index': n,
        'degree': len(adj[n]),
        'bridge_ids': ';'.join(map(str, bridges)),
        'contracted_component': comp_of[n],
        'faces': r['faces'],
        'simple_edges': r['simple_edges'],
        'original_components': r['original_components'],
    })
write('priority409-contracted-graph-nodes.csv',
      ['contracted_index','degree','bridge_ids','contracted_component','faces','simple_edges','original_components'],
      node_rows)

comp_rows = []
for idx, part in enumerate(comp_nodes, 1):
    part_edges = [e for e in edge_rows if comp_of[e[1]] == idx]
    degrees = Counter(len(adj[n]) for n in part)
    diameter = 0; pairs = []
    for a in part:
        dist = distances(a)
        for b in part:
            if b > a:
                if dist[b] > diameter:
                    diameter = dist[b]; pairs = [(a, b)]
                elif dist[b] == diameter:
                    pairs.append((a, b))
    if len(part) == 1:
        diameter = 0; pairs = [(part[0], part[0])]
    # tree checks: connected by construction; cycle iff edges >= nodes
    is_tree = len(part_edges) == len(part) - 1
    comp_rows.append({
        'contracted_component': idx,
        'nodes': len(part),
        'edges': len(part_edges),
        'node_list': ';'.join(map(str, part)),
        'degree_distribution': ';'.join(f'{d}:{degrees[d]}' for d in sorted(degrees)),
        'degree_one_nodes': degrees.get(1, 0),
        'max_degree': max(len(adj[n]) for n in part),
        'diameter': diameter,
        'diameter_pairs': ';'.join(f'{a}-{b}' for a, b in pairs),
        'connected': 'yes',
        'has_cycle': 'no' if is_tree else 'yes',
        'nodes_minus_edges': len(part) - len(part_edges),
        'unique_simple_paths': 'yes' if is_tree else 'no',
        'is_tree': 'yes' if is_tree else 'no',
    })
write('priority409-contracted-graph-components.csv',
      ['contracted_component','nodes','edges','node_list','degree_distribution','degree_one_nodes','max_degree','diameter','diameter_pairs','connected','has_cycle','nodes_minus_edges','unique_simple_paths','is_tree'],
      comp_rows)

bridge_rows = []
for i, a, b, r in edge_rows:
    bridge_rows.append({
        'bridge_id': i,
        'face_a': r['face_a'], 'face_b': r['face_b'],
        'connection_records': r['connection_records'],
        'original_component': r['component_index'],
        'contracted_a': a, 'contracted_b': b,
        'degree_a': len(adj[a]), 'degree_b': len(adj[b]),
        'contracted_component': comp_of[a],
        'connection_count': r['connection_count'],
    })
write('priority409-contracted-graph-bridges.csv',
      ['bridge_id','face_a','face_b','connection_records','original_component','contracted_a','contracted_b','degree_a','degree_b','contracted_component','connection_count'],
      bridge_rows)

summary = [
    {'item': 'nodes', 'value': len(nodes)},
    {'item': 'edges', 'value': len(edge_rows)},
    {'item': 'contracted_components', 'value': len(comp_nodes)},
    {'item': 'tree_components', 'value': sum(1 for r in comp_rows if r['is_tree'] == 'yes')},
    {'item': 'max_degree', 'value': max(len(adj[n]) for n in nodes)},
    {'item': 'max_diameter', 'value': max(r['diameter'] for r in comp_rows)},
]
write('priority409-contracted-graph-summary.csv', ['item','value'], summary)
print('nodes', len(nodes))
print('edges', len(edge_rows))
print('contracted_components', len(comp_nodes))
print('tree_components', summary[3]['value'])
