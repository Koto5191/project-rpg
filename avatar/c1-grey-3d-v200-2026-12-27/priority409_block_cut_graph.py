import csv
from collections import Counter, defaultdict, deque

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

blocks = rows('priority409-block-cut-blocks.csv')
articulations = rows('priority409-block-cut-articulations.csv')
connections = rows('priority409-block-cut-connections.csv')
biconnected = rows('priority409-graph-biconnected.csv')
contracted_bridges = rows('priority409-contracted-graph-bridges.csv')

block_nodes = [f"B{r['biconnected_index']}" for r in blocks]
art_nodes = [f"A{r['face']}" for r in articulations]
nodes = block_nodes + art_nodes
adj = defaultdict(list)
for r in connections:
    b = f"B{r['biconnected_index']}"; a = f"A{r['face']}"
    adj[b].append(a); adj[a].append(b)

seen = set(); comp_of = {}; comp_nodes = []
for start in nodes:
    if start in seen: continue
    q = deque([start]); seen.add(start); part = []
    while q:
        x = q.popleft(); part.append(x)
        for y in adj[x]:
            if y not in seen:
                seen.add(y); q.append(y)
    part.sort(key=lambda s: (s[0], int(s[1:])))
    idx = len(comp_nodes) + 1
    comp_nodes.append(part)
    for x in part: comp_of[x] = idx

def distances(start):
    dist = {start: 0}; q = deque([start])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if y not in dist:
                dist[y] = dist[x] + 1; q.append(y)
    return dist

node_rows = []
for r in blocks:
    n = f"B{r['biconnected_index']}"
    node_rows.append({'node': n, 'kind': 'block', 'degree': len(adj[n]),
                      'component': comp_of[n], 'original_component': r['component_index'],
                      'faces': r['faces'], 'simple_edges': r['simple_edges']})
for r in articulations:
    n = f"A{r['face']}"
    orig = sorted({c['component_index'] for c in connections if c['face'] == r['face']})
    node_rows.append({'node': n, 'kind': 'articulation', 'degree': len(adj[n]),
                      'component': comp_of[n], 'original_component': ';'.join(orig),
                      'faces': '', 'simple_edges': ''})
write('priority409-block-cut-graph-nodes.csv',
      ['node','kind','degree','component','original_component','faces','simple_edges'], node_rows)

comp_rows = []
for idx, part in enumerate(comp_nodes, 1):
    part_edges = [c for c in connections if comp_of[f"B{c['biconnected_index']}"] == idx]
    degrees = Counter(len(adj[n]) for n in part)
    diameter = 0; pairs = []
    for i, a in enumerate(part):
        dist = distances(a)
        for b in part[i+1:]:
            if dist[b] > diameter:
                diameter = dist[b]; pairs = [(a, b)]
            elif dist[b] == diameter:
                pairs.append((a, b))
    if len(part) == 1:
        diameter = 0; pairs = [(part[0], part[0])]
    is_tree = len(part_edges) == len(part) - 1
    comp_rows.append({
        'component': idx, 'nodes': len(part), 'edges': len(part_edges),
        'block_nodes': sum(1 for n in part if n[0] == 'B'),
        'articulation_nodes': sum(1 for n in part if n[0] == 'A'),
        'node_list': ';'.join(part),
        'degree_distribution': ';'.join(f'{d}:{degrees[d]}' for d in sorted(degrees)),
        'diameter': diameter,
        'diameter_pairs': ';'.join(f'{a}-{b}' for a, b in pairs),
        'connected': 'yes', 'has_cycle': 'no' if is_tree else 'yes',
        'nodes_minus_edges': len(part) - len(part_edges),
        'unique_simple_paths': 'yes' if is_tree else 'no',
        'is_tree': 'yes' if is_tree else 'no',
    })
write('priority409-block-cut-graph-components.csv',
      ['component','nodes','edges','block_nodes','articulation_nodes','node_list','degree_distribution','diameter','diameter_pairs','connected','has_cycle','nodes_minus_edges','unique_simple_paths','is_tree'],
      comp_rows)

# bridge -> block correspondence
block_by_edge = {}
for r in biconnected:
    for e in r['edge_list'].split(';'):
        pair, count = e.rsplit(':', 1)
        a, b = map(int, pair.split('-'))
        block_by_edge[tuple(sorted((a, b)))] = r
art_faces = {int(r['face']) for r in articulations}
bridge_rows = []
used_blocks = []
for r in contracted_bridges:
    a, b = int(r['face_a']), int(r['face_b'])
    blk = block_by_edge[tuple(sorted((a, b)))]
    bid = blk['biconnected_index']
    used_blocks.append(bid)
    connected_arts = [c['face'] for c in connections if c['biconnected_index'] == bid]
    bridge_rows.append({
        'bridge_id': r['bridge_id'], 'face_a': a, 'face_b': b,
        'block_id': bid, 'block_faces': blk['face_list'], 'block_edges': blk['edge_list'],
        'connected_articulations': ';'.join(connected_arts),
        'endpoint_articulations': ';'.join(str(x) for x in (a, b) if x in art_faces),
        'component': comp_of[f'B{bid}'],
        'original_component': r['original_component'],
        'connection_count': r['connection_count'],
        'connection_records': r['connection_records'],
        'contracted_component': r['contracted_component'],
    })
write('priority409-block-cut-bridge-blocks.csv',
      ['bridge_id','face_a','face_b','block_id','block_faces','block_edges','connected_articulations','endpoint_articulations','component','original_component','connection_count','connection_records','contracted_component'],
      bridge_rows)

cross = [
    {'item': 'bridges', 'value': len(bridge_rows)},
    {'item': 'unique_bridge_blocks', 'value': len(set(used_blocks))},
    {'item': 'original_components_match', 'value': sum(1 for r in bridge_rows if block_by_edge[tuple(sorted((r['face_a'], r['face_b'])))]['component_index'] == r['original_component'])},
    {'item': 'articulation_endpoints', 'value': sum(len(r['endpoint_articulations'].split(';')) if r['endpoint_articulations'] else 0 for r in bridge_rows)},
]
write('priority409-block-cut-crosscheck.csv', ['item','value'], cross)

summary = [
    {'item': 'block_nodes', 'value': len(block_nodes)},
    {'item': 'articulation_nodes', 'value': len(art_nodes)},
    {'item': 'connection_edges', 'value': len(connections)},
    {'item': 'components', 'value': len(comp_nodes)},
    {'item': 'tree_components', 'value': sum(1 for r in comp_rows if r['is_tree'] == 'yes')},
    {'item': 'max_degree', 'value': max(len(adj[n]) for n in nodes)},
    {'item': 'max_diameter', 'value': max(r['diameter'] for r in comp_rows)},
]
write('priority409-block-cut-graph-summary.csv', ['item','value'], summary)
print('block_nodes', len(block_nodes))
print('articulation_nodes', len(art_nodes))
print('connection_edges', len(connections))
print('components', len(comp_nodes))
print('tree_components', summary[4]['value'])
