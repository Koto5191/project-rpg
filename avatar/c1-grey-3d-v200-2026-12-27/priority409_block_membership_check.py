import csv, sys
from collections import Counter, defaultdict
from itertools import combinations
sys.setrecursionlimit(10000)

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

obj_faces = sum(1 for line in open('c1-grey-3d-v200.obj') if line.startswith('f '))
assert obj_faces == 37574

pairs = rows('priority409-pair-adjacent-relation.csv')
edge_set = set()
for r in pairs:
    face = int(r['face'])
    for side in ('first', 'second'):
        edge_set.add(tuple(sorted((face, int(r[f'{side}_adjacent_face'])))))
edges = sorted(edge_set)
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

disc = {}; low = {}; timer = [0]; stack = []; blocks_edges = []; articulations = set()
def dfs(u, parent_eid):
    timer[0] += 1; disc[u] = low[u] = timer[0]; children = 0
    for v, eid in adj[u]:
        if eid == parent_eid:
            continue
        if v in disc and disc[v] < disc[u]:
            stack.append(eid); low[u] = min(low[u], disc[v])
        elif v not in disc:
            children += 1; stack.append(eid); dfs(v, eid)
            low[u] = min(low[u], low[v])
            if parent_eid == -1 and children > 1:
                articulations.add(u)
            if parent_eid != -1 and low[v] >= disc[u]:
                articulations.add(u)
            if low[v] >= disc[u]:
                comp = []
                while True:
                    e = stack.pop(); comp.append(e)
                    if e == eid: break
                blocks_edges.append(comp)
for f in faces:
    if f not in disc:
        dfs(f, -1)

blocks = []
for eids in blocks_edges:
    bedges = sorted(edges[e] for e in eids)
    bfaces = sorted({x for e in bedges for x in e})
    blocks.append({'faces': bfaces, 'edges': bedges, 'component': orig_of[bfaces[0]]})
blocks.sort(key=lambda b: (b['component'], -len(b['faces']), min(b['faces'])))
for i, b in enumerate(blocks, 1):
    b['id'] = i
assert len(blocks) == 18 and len(articulations) == 8

vertex_blocks = defaultdict(list)
for blk in blocks:
    for f in blk['faces']:
        vertex_blocks[f].append(blk['id'])

expected = {}
expected['priority409-block-vertex-membership.csv'] = [
    {'vertex': str(v), 'block_count': str(len(sorted(vertex_blocks[v]))),
     'block_ids': ';'.join(map(str, sorted(vertex_blocks[v]))),
     'is_articulation': 'yes' if v in articulations else 'no'}
    for v in sorted(vertex_blocks)
]
pair_rows = []
for b1, b2 in combinations(blocks, 2):
    shared = sorted(set(b1['faces']) & set(b2['faces']))
    pair_rows.append({
        'block_a': str(b1['id']), 'block_b': str(b2['id']),
        'shared_vertices': str(len(shared)),
        'shared_vertex_list': ';'.join(map(str, shared)),
        'shared_non_articulation': str(sum(1 for v in shared if v not in articulations)),
    })
expected['priority409-block-pair-sharing.csv'] = pair_rows

edge_blocks = defaultdict(list)
for blk in blocks:
    for e in blk['edges']:
        edge_blocks[e].append(blk['id'])
edge_rows = []
for (a, b) in sorted(edge_blocks):
    ids = sorted(edge_blocks[(a, b)])
    contained = all(a in blocks[i-1]['faces'] and b in blocks[i-1]['faces'] for i in ids)
    edge_rows.append({
        'face_a': str(a), 'face_b': str(b), 'block_count': str(len(ids)),
        'block_ids': ';'.join(map(str, ids)),
        'endpoints_contained': 'yes' if contained else 'no',
    })
expected['priority409-block-edge-membership.csv'] = edge_rows

dist = Counter(len(v) for v in vertex_blocks.values())
expected['priority409-block-membership-summary.csv'] = [
    {'item': 'blocks', 'value': str(len(blocks))},
    {'item': 'vertices', 'value': str(len(vertex_blocks))},
    {'item': 'vertices_in_1_block', 'value': str(dist.get(1, 0))},
    {'item': 'vertices_in_2_blocks', 'value': str(dist.get(2, 0))},
    {'item': 'vertices_in_3_or_more_blocks', 'value': str(sum(c for k, c in dist.items() if k >= 3))},
    {'item': 'articulations', 'value': str(len(articulations))},
    {'item': 'shared_vertices_are_articulations', 'value': str(sum(1 for v, ids in vertex_blocks.items() if len(ids) > 1 and v in articulations))},
    {'item': 'block_pairs', 'value': str(len(pair_rows))},
    {'item': 'pairs_sharing_non_articulation', 'value': str(sum(1 for r in pair_rows if int(r['shared_non_articulation']) > 0))},
    {'item': 'edges', 'value': str(len(edge_blocks))},
    {'item': 'edges_in_1_block', 'value': str(sum(1 for ids in edge_blocks.values() if len(ids) == 1))},
    {'item': 'edges_not_contained', 'value': str(sum(1 for r in edge_rows if r['endpoints_contained'] == 'no'))},
]

ok = True
for name, exp in expected.items():
    actual = rows(name)
    exp_n = [tuple(sorted(r.items())) for r in exp]
    act_n = [tuple(sorted(r.items())) for r in actual]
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
