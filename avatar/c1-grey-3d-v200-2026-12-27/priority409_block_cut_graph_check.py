import csv, sys
from collections import Counter, defaultdict, deque
sys.setrecursionlimit(10000)

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

obj_faces = sum(1 for line in open('c1-grey-3d-v200.obj') if line.startswith('f '))
assert obj_faces == 37574

pairs = rows('priority409-pair-adjacent-relation.csv')
connections_map = defaultdict(list)
for idx, r in enumerate(pairs):
    face = int(r['face'])
    for side in ('first', 'second'):
        adj_face = int(r[f'{side}_adjacent_face'])
        connections_map[tuple(sorted((face, adj_face)))].append(
            f"{idx}:{side}:{r[f'{side}_point']}:{r[f'{side}_edge']}")
edges = sorted(connections_map)
adj = defaultdict(list)
for eid, (a, b) in enumerate(edges):
    adj[a].append((b, eid)); adj[b].append((a, eid))
faces = sorted(adj)

parent = {f: f for f in faces}
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
for a, b in edges:
    parent[find(a)] = find(b)
groups = defaultdict(list)
for f in faces:
    groups[find(f)].append(f)
orig_groups = sorted(groups.values(), key=min)
orig_of = {}
for i, g in enumerate(orig_groups, 1):
    for f in g:
        orig_of[f] = i

# biconnected components via DFS edge stack; articulations via lowlink
disc = {}; low = {}; timer = [0]; stack = []; blocks_edges = []; articulations = set()
def dfs(u, parent_eid):
    timer[0] += 1; disc[u] = low[u] = timer[0]; children = 0
    for v, eid in adj[u]:
        if eid == parent_eid:
            continue
        if v in disc and disc[v] < disc[u]:
            stack.append(eid)
            low[u] = min(low[u], disc[v])
        elif v not in disc:
            children += 1
            stack.append(eid)
            dfs(v, eid)
            low[u] = min(low[u], low[v])
            if parent_eid == -1 and children > 1:
                articulations.add(u)
            if parent_eid != -1 and low[v] >= disc[u]:
                articulations.add(u)
            if low[v] >= disc[u]:
                comp = []
                while True:
                    e = stack.pop(); comp.append(e)
                    if e == eid:
                        break
                blocks_edges.append(comp)
for f in faces:
    if f not in disc:
        dfs(f, -1)

block_info = []
for eids in blocks_edges:
    bedges = sorted(edges[e] for e in eids)
    bfaces = sorted({x for e in bedges for x in e})
    block_info.append({'edges': bedges, 'faces': bfaces,
                       'component': orig_of[bfaces[0]]})
block_info.sort(key=lambda b: (b['component'], -len(b['faces']), min(b['faces'])))
assert len(block_info) == 18
art_faces = sorted(articulations)
assert len(art_faces) == 8

block_nodes = [f'B{i}' for i in range(1, 19)]
art_nodes = [f'A{f}' for f in art_faces]
nodes = block_nodes + art_nodes
gadj = defaultdict(list)
conn_list = []
for i, blk in enumerate(block_info, 1):
    for f in art_faces:
        if f in blk['faces']:
            conn_list.append((i, f, blk['component']))
            gadj[f'B{i}'].append(f'A{f}'); gadj[f'A{f}'].append(f'B{i}')

seen = set(); comp_of = {}; comp_nodes = []
for start in nodes:
    if start in seen: continue
    stack2 = [start]; seen.add(start); part = []
    while stack2:
        x = stack2.pop(); part.append(x)
        for y in gadj[x]:
            if y not in seen:
                seen.add(y); stack2.append(y)
    part.sort(key=lambda s: (s[0], int(s[1:])))
    idx = len(comp_nodes) + 1
    comp_nodes.append(part)
    for x in part: comp_of[x] = idx

def distances(start):
    dist = {start: 0}; q = deque([start])
    while q:
        x = q.popleft()
        for y in gadj[x]:
            if y not in dist:
                dist[y] = dist[x] + 1; q.append(y)
    return dist

expected = {}
node_rows = []
for i, blk in enumerate(block_info, 1):
    n = f'B{i}'
    node_rows.append({'node': n, 'kind': 'block', 'degree': str(len(gadj[n])),
                      'component': str(comp_of[n]), 'original_component': str(blk['component']),
                      'faces': str(len(blk['faces'])), 'simple_edges': str(len(blk['edges']))})
for f in art_faces:
    n = f'A{f}'
    orig = sorted({c for _, ff, c in conn_list if ff == f})
    node_rows.append({'node': n, 'kind': 'articulation', 'degree': str(len(gadj[n])),
                      'component': str(comp_of[n]),
                      'original_component': ';'.join(map(str, orig)),
                      'faces': '', 'simple_edges': ''})
expected['priority409-block-cut-graph-nodes.csv'] = node_rows

comp_rows = []
for idx, part in enumerate(comp_nodes, 1):
    part_edges = [c for c in conn_list if comp_of[f'B{c[0]}'] == idx]
    degrees = Counter(len(gadj[n]) for n in part)
    diameter = 0; dpairs = []
    for i, a in enumerate(part):
        dist = distances(a)
        for b in part[i+1:]:
            if dist[b] > diameter:
                diameter = dist[b]; dpairs = [(a, b)]
            elif dist[b] == diameter:
                dpairs.append((a, b))
    if len(part) == 1:
        diameter = 0; dpairs = [(part[0], part[0])]
    is_tree = len(part_edges) == len(part) - 1
    comp_rows.append({
        'component': str(idx), 'nodes': str(len(part)), 'edges': str(len(part_edges)),
        'block_nodes': str(sum(1 for n in part if n[0] == 'B')),
        'articulation_nodes': str(sum(1 for n in part if n[0] == 'A')),
        'node_list': ';'.join(part),
        'degree_distribution': ';'.join(f'{d}:{degrees[d]}' for d in sorted(degrees)),
        'diameter': str(diameter),
        'diameter_pairs': ';'.join(f'{a}-{b}' for a, b in dpairs),
        'connected': 'yes', 'has_cycle': 'no' if is_tree else 'yes',
        'nodes_minus_edges': str(len(part) - len(part_edges)),
        'unique_simple_paths': 'yes' if is_tree else 'no',
        'is_tree': 'yes' if is_tree else 'no',
    })
expected['priority409-block-cut-graph-components.csv'] = comp_rows

contracted_bridges = rows('priority409-contracted-graph-bridges.csv')
block_by_edge = {}
for i, blk in enumerate(block_info, 1):
    for e in blk['edges']:
        block_by_edge[e] = (i, blk)
bridge_rows = []; used = []
for r in contracted_bridges:
    a, b = int(r['face_a']), int(r['face_b'])
    bid, blk = block_by_edge[tuple(sorted((a, b)))]
    used.append(bid)
    connected_arts = [str(f) for f in art_faces if f in blk['faces']]
    bridge_rows.append({
        'bridge_id': r['bridge_id'], 'face_a': str(a), 'face_b': str(b),
        'block_id': str(bid),
        'block_faces': ';'.join(map(str, blk['faces'])),
        'block_edges': ';'.join(f'{x}-{y}:{len(connections_map[(x, y)])}' for x, y in blk['edges']),
        'connected_articulations': ';'.join(connected_arts),
        'endpoint_articulations': ';'.join(str(x) for x in (a, b) if x in articulations),
        'component': str(comp_of[f'B{bid}']),
        'original_component': r['original_component'],
        'connection_count': r['connection_count'],
        'connection_records': r['connection_records'],
        'contracted_component': r['contracted_component'],
    })
expected['priority409-block-cut-bridge-blocks.csv'] = bridge_rows
expected['priority409-block-cut-crosscheck.csv'] = [
    {'item': 'bridges', 'value': str(len(bridge_rows))},
    {'item': 'unique_bridge_blocks', 'value': str(len(set(used)))},
    {'item': 'original_components_match',
     'value': str(sum(1 for r in bridge_rows
                      if str(block_by_edge[tuple(sorted((int(r['face_a']), int(r['face_b']))))][1]['component']) == r['original_component']))},
    {'item': 'articulation_endpoints',
     'value': str(sum(len(r['endpoint_articulations'].split(';')) if r['endpoint_articulations'] else 0 for r in bridge_rows))},
]
expected['priority409-block-cut-graph-summary.csv'] = [
    {'item': 'block_nodes', 'value': str(len(block_nodes))},
    {'item': 'articulation_nodes', 'value': str(len(art_nodes))},
    {'item': 'connection_edges', 'value': str(len(conn_list))},
    {'item': 'components', 'value': str(len(comp_nodes))},
    {'item': 'tree_components', 'value': str(sum(1 for r in comp_rows if r['is_tree'] == 'yes'))},
    {'item': 'max_degree', 'value': str(max(len(gadj[n]) for n in nodes))},
    {'item': 'max_diameter', 'value': str(max(int(r['diameter']) for r in comp_rows))},
]

ok = True
for name, exp in expected.items():
    actual = rows(name)
    def norm(rs):
        return [tuple(sorted(r.items())) for r in rs]
    exp_n, act_n = norm(exp), norm(actual)
    missing = len([x for x in exp_n if x not in act_n])
    extra = len([x for x in act_n if x not in exp_n])
    mismatches = 0
    if len(exp) == len(actual):
        for e, a in zip(exp, actual):
            mismatches += sum(1 for k in e if e[k] != a.get(k, ''))
    duplicates = len(act_n) - len(set(act_n))
    print(name, 'missing', missing, 'extra', extra, 'mismatches', mismatches, 'duplicate_rows', duplicates)
    if missing or extra or mismatches or duplicates:
        ok = False
print('MATCH' if ok else 'MISMATCH')
sys.exit(0 if ok else 1)
