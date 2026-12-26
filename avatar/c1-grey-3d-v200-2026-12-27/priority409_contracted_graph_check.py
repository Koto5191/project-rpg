import csv, sys
from collections import Counter, defaultdict, deque
sys.setrecursionlimit(10000)

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

# OBJ face count check
obj_faces = 0
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        if line.startswith('f '):
            obj_faces += 1
assert obj_faces == 37574, obj_faces

# Rebuild simple graph from v169 pair relation
pairs = rows('priority409-pair-adjacent-relation.csv')
connections = defaultdict(list)  # frozenset pair -> records
for idx, r in enumerate(pairs):
    face = int(r['face'])
    for side in ('first', 'second'):
        adj_face = int(r[f'{side}_adjacent_face'])
        record = f"{idx}:{side}:{r[f'{side}_point']}:{r[f'{side}_edge']}"
        connections[tuple(sorted((face, adj_face)))].append(record)
edges = sorted(connections)
assert len(edges) == 410, len(edges)
adj = defaultdict(list)
for eid, (a, b) in enumerate(edges):
    adj[a].append((b, eid)); adj[b].append((a, eid))
faces = sorted(adj)
assert len(faces) == 412

# original components via union-find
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

# bridges via DFS lowlink
disc = {}; low = {}; bridge_ids = set(); timer = [0]
def dfs(u, parent_eid):
    timer[0] += 1; disc[u] = low[u] = timer[0]
    for v, eid in adj[u]:
        if eid == parent_eid:
            continue
        if v in disc:
            low[u] = min(low[u], disc[v])
        else:
            dfs(v, eid)
            low[u] = min(low[u], low[v])
            if low[v] > disc[u]:
                bridge_ids.add(eid)
for f in faces:
    if f not in disc:
        dfs(f, -1)
bridges = [edges[eid] for eid in sorted(bridge_ids)]
assert len(bridges) == 10, len(bridges)
# order bridges as in v174 bridge-contracted-edges (component, face_a, face_b as stored)
stored = rows('priority409-bridge-contracted-edges.csv')
bridge_order = [(int(r['face_a']), int(r['face_b'])) for r in stored]
assert set(map(lambda p: tuple(sorted(p)), bridge_order)) == set(bridges)

# contracted components: remove bridges, sort by min face
bridge_set = set(bridges)
cadj = defaultdict(list)
for a, b in edges:
    if (a, b) not in bridge_set:
        cadj[a].append(b); cadj[b].append(a)
unseen = set(faces); contracted = []
while unseen:
    start = min(unseen); q = deque([start]); unseen.remove(start); part = []
    while q:
        x = q.popleft(); part.append(x)
        for y in cadj[x]:
            if y in unseen:
                unseen.remove(y); q.append(y)
    contracted.append(sorted(part))
contracted.sort(key=min)
cindex = {}
for i, part in enumerate(contracted, 1):
    for f in part:
        cindex[f] = i

# contracted graph
nodes = list(range(1, len(contracted) + 1))
gadj = defaultdict(list)
for i, (a, b) in enumerate(bridge_order, 1):
    ca, cb = cindex[a], cindex[b]
    gadj[ca].append((cb, i)); gadj[cb].append((ca, i))
seen = set(); comp_of = {}; comp_nodes = []
for start in nodes:
    if start in seen: continue
    stack = [start]; seen.add(start); part = []
    while stack:
        x = stack.pop(); part.append(x)
        for y, _ in gadj[x]:
            if y not in seen:
                seen.add(y); stack.append(y)
    part.sort(); idx = len(comp_nodes) + 1
    comp_nodes.append(part)
    for x in part: comp_of[x] = idx

def distances(start):
    dist = {start: 0}; q = deque([start])
    while q:
        x = q.popleft()
        for y, _ in gadj[x]:
            if y not in dist:
                dist[y] = dist[x] + 1; q.append(y)
    return dist

expected = {}
node_rows = []
for i, part in enumerate(contracted, 1):
    internal = [e for e in edges if e not in bridge_set and cindex[e[0]] == i]
    node_rows.append({
        'contracted_index': str(i), 'degree': str(len(gadj[i])),
        'bridge_ids': ';'.join(map(str, sorted(b for _, b in gadj[i]))),
        'contracted_component': str(comp_of[i]),
        'faces': str(len(part)), 'simple_edges': str(len(internal)),
        'original_components': ';'.join(map(str, sorted({orig_of[f] for f in part}))),
    })
expected['priority409-contracted-graph-nodes.csv'] = node_rows

comp_rows = []
for idx, part in enumerate(comp_nodes, 1):
    part_edges = [(a, b) for a, b in bridge_order if comp_of[cindex[a]] == idx]
    degrees = Counter(len(gadj[n]) for n in part)
    diameter = 0; dpairs = []
    for a in part:
        dist = distances(a)
        for b in part:
            if b > a:
                if dist[b] > diameter:
                    diameter = dist[b]; dpairs = [(a, b)]
                elif dist[b] == diameter:
                    dpairs.append((a, b))
    if len(part) == 1:
        diameter = 0; dpairs = [(part[0], part[0])]
    is_tree = len(part_edges) == len(part) - 1
    comp_rows.append({
        'contracted_component': str(idx), 'nodes': str(len(part)),
        'edges': str(len(part_edges)),
        'node_list': ';'.join(map(str, part)),
        'degree_distribution': ';'.join(f'{d}:{degrees[d]}' for d in sorted(degrees)),
        'degree_one_nodes': str(degrees.get(1, 0)),
        'max_degree': str(max(len(gadj[n]) for n in part)),
        'diameter': str(diameter),
        'diameter_pairs': ';'.join(f'{a}-{b}' for a, b in dpairs),
        'connected': 'yes', 'has_cycle': 'no' if is_tree else 'yes',
        'nodes_minus_edges': str(len(part) - len(part_edges)),
        'unique_simple_paths': 'yes' if is_tree else 'no',
        'is_tree': 'yes' if is_tree else 'no',
    })
expected['priority409-contracted-graph-components.csv'] = comp_rows

bridge_rows = []
for i, (a, b) in enumerate(bridge_order, 1):
    recs = connections[tuple(sorted((a, b)))]
    bridge_rows.append({
        'bridge_id': str(i), 'face_a': str(a), 'face_b': str(b),
        'connection_records': ';'.join(sorted(recs, key=lambda s: (int(s.split(':')[0]), s))),
        'original_component': str(orig_of[a]),
        'contracted_a': str(cindex[a]), 'contracted_b': str(cindex[b]),
        'degree_a': str(len(gadj[cindex[a]])), 'degree_b': str(len(gadj[cindex[b]])),
        'contracted_component': str(comp_of[cindex[a]]),
        'connection_count': str(len(recs)),
    })
expected['priority409-contracted-graph-bridges.csv'] = bridge_rows

expected['priority409-contracted-graph-summary.csv'] = [
    {'item': 'nodes', 'value': str(len(nodes))},
    {'item': 'edges', 'value': str(len(bridge_order))},
    {'item': 'contracted_components', 'value': str(len(comp_nodes))},
    {'item': 'tree_components', 'value': str(sum(1 for r in comp_rows if r['is_tree'] == 'yes'))},
    {'item': 'max_degree', 'value': str(max(len(gadj[n]) for n in nodes))},
    {'item': 'max_diameter', 'value': str(max(int(r['diameter']) for r in comp_rows))},
]

ok = True
for name, exp in expected.items():
    actual = rows(name)
    # connection_records order-insensitive comparison
    def norm(rs):
        out = []
        for r in rs:
            r = dict(r)
            if 'connection_records' in r:
                r['connection_records'] = ';'.join(sorted(r['connection_records'].split(';')))
            out.append(tuple(sorted(r.items())))
        return out
    exp_n, act_n = norm(exp), norm(actual)
    missing = len([x for x in exp_n if x not in act_n])
    extra = len([x for x in act_n if x not in exp_n])
    mismatches = 0
    if len(exp) == len(actual):
        for e, a in zip(exp, actual):
            for k in e:
                ev, av = e[k], a.get(k, '')
                if k == 'connection_records':
                    if sorted(ev.split(';')) != sorted(av.split(';')):
                        mismatches += 1
                elif ev != av:
                    mismatches += 1
    duplicates = len(act_n) - len(set(act_n))
    print(name, 'missing', missing, 'extra', extra, 'mismatches', mismatches, 'duplicate_rows', duplicates)
    if missing or extra or mismatches or duplicates:
        ok = False
print('MATCH' if ok else 'MISMATCH')
sys.exit(0 if ok else 1)
