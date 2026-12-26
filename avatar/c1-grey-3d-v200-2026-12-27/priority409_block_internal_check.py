import csv, sys
from collections import defaultdict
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

def components(vertices, edgelist):
    # union-find route, different from generation BFS
    p = {v: v for v in vertices}
    def fnd(x):
        while p[x] != x:
            p[x] = p[p[x]]; x = p[x]
        return x
    vset = set(vertices)
    for a, b in edgelist:
        if a in vset and b in vset:
            p[fnd(a)] = fnd(b)
    groups2 = defaultdict(list)
    for v in vertices:
        groups2[fnd(v)].append(v)
    return list(groups2.values())

expected = {}
block_rows = []; deletion_rows = []
for blk in blocks:
    parts = components(blk['faces'], blk['edges'])
    kind = 'bridge_block' if len(blk['faces']) == 2 and len(blk['edges']) == 1 else 'biconnected_block'
    block_rows.append({
        'block_id': str(blk['id']), 'kind': kind, 'original_component': str(blk['component']),
        'vertices': str(len(blk['faces'])), 'edges': str(len(blk['edges'])),
        'face_list': ';'.join(map(str, blk['faces'])),
        'edge_list': ';'.join(f'{a}-{b}' for a, b in blk['edges']),
        'internal_components': str(len(parts)),
        'isolated_vertices': str(sum(1 for p in parts if len(p) == 1 and len(blk['faces']) > 1)),
        'duplicate_edges': str(len(blk['edges']) - len(set(blk['edges']))),
    })
    for v in blk['faces']:
        rest = [x for x in blk['faces'] if x != v]
        rest_edges = [(a, b) for a, b in blk['edges'] if a != v and b != v]
        parts2 = components(rest, rest_edges) if rest else []
        verdict = 'bridge_block_separate' if kind == 'bridge_block' else (
            'connected' if len(parts2) == 1 else 'disconnected')
        deletion_rows.append({
            'block_id': str(blk['id']), 'kind': kind, 'removed_vertex': str(v),
            'remaining_vertices': str(len(rest)), 'remaining_edges': str(len(rest_edges)),
            'components_after': str(len(parts2)),
            'largest_component_vertices': str(max((len(p) for p in parts2), default=0)),
            'isolated_vertices': str(sum(1 for p in parts2 if len(p) == 1 and len(rest) > 1)),
            'verdict': verdict,
        })
expected['priority409-block-internal.csv'] = block_rows
expected['priority409-block-vertex-deletion.csv'] = deletion_rows

art_blocks = defaultdict(list)
for blk in blocks:
    for f in articulations:
        if f in blk['faces']:
            art_blocks[f].append(blk['id'])
by_id = {b['id']: b for b in blocks}
max_rows = []
for art in sorted(art_blocks):
    for b1, b2 in combinations(sorted(art_blocks[art]), 2):
        verts = sorted(set(by_id[b1]['faces']) | set(by_id[b2]['faces']))
        bedges = sorted(set(by_id[b1]['edges']) | set(by_id[b2]['edges']))
        s1, s2 = set(by_id[b1]['faces']), set(by_id[b2]['faces'])
        between = [(a, b) for a, b in bedges
                   if (a in s1 and b in s2 and a not in s2 and b not in s1)
                   or (a in s2 and b in s1 and a not in s1 and b not in s2)]
        rest = [x for x in verts if x != art]
        parts = components(rest, [(a, b) for a, b in bedges if a != art and b != art])
        combinable = all(len(components([x for x in verts if x != v],
                                        [(a, b) for a, b in bedges if a != v and b != v])) == 1
                         for v in verts)
        max_rows.append({
            'shared_articulation': str(art), 'block_a': str(b1), 'block_b': str(b2),
            'combined_vertices': str(len(verts)), 'combined_edges': str(len(bedges)),
            'edges_between_blocks': str(len(between)),
            'components_after_shared_removal': str(len(parts)),
            'largest_component_vertices': str(max((len(p) for p in parts), default=0)),
            'combinable': 'yes' if combinable else 'no',
        })
expected['priority409-block-maximality.csv'] = max_rows
expected['priority409-block-internal-summary.csv'] = [
    {'item': 'blocks', 'value': str(len(blocks))},
    {'item': 'articulations', 'value': str(len(articulations))},
    {'item': 'connections', 'value': str(sum(len(v) for v in art_blocks.values()))},
    {'item': 'bridge_blocks', 'value': str(sum(1 for r in block_rows if r['kind'] == 'bridge_block'))},
    {'item': 'bridge_correspondences', 'value': '10'},
    {'item': 'deletion_rows', 'value': str(len(deletion_rows))},
    {'item': 'disconnected_deletions', 'value': str(sum(1 for r in deletion_rows if r['verdict'] == 'disconnected'))},
    {'item': 'maximality_pairs', 'value': str(len(max_rows))},
    {'item': 'combinable_pairs', 'value': str(sum(1 for r in max_rows if r['combinable'] == 'yes'))},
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
