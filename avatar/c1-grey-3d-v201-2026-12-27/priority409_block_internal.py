import csv
from collections import defaultdict, deque
from itertools import combinations

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

biconnected = rows('priority409-graph-biconnected.csv')
articulations = rows('priority409-block-cut-articulations.csv')
connections = rows('priority409-block-cut-connections.csv')
bridge_blocks = rows('priority409-block-cut-bridge-blocks.csv')

blocks = []
for r in biconnected:
    faces = list(map(int, r['face_list'].split(';')))
    edges = []
    for e in r['edge_list'].split(';'):
        pair, count = e.rsplit(':', 1)
        a, b = map(int, pair.split('-'))
        edges.append((a, b))
    blocks.append({'id': int(r['biconnected_index']), 'component': r['component_index'],
                   'faces': faces, 'edges': edges})

def components(vertices, edges):
    adj = defaultdict(list)
    vset = set(vertices)
    for a, b in edges:
        if a in vset and b in vset:
            adj[a].append(b); adj[b].append(a)
    seen = set(); parts = []
    for start in vertices:
        if start in seen: continue
        q = deque([start]); seen.add(start); part = []
        while q:
            x = q.popleft(); part.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y); q.append(y)
        parts.append(part)
    return parts

block_rows = []
deletion_rows = []
for blk in blocks:
    parts = components(blk['faces'], blk['edges'])
    isolated = sum(1 for p in parts if len(p) == 1 and len(blk['faces']) > 1)
    dup = len(blk['edges']) - len(set(blk['edges']))
    kind = 'bridge_block' if len(blk['faces']) == 2 and len(blk['edges']) == 1 else 'biconnected_block'
    block_rows.append({
        'block_id': blk['id'], 'kind': kind, 'original_component': blk['component'],
        'vertices': len(blk['faces']), 'edges': len(blk['edges']),
        'face_list': ';'.join(map(str, blk['faces'])),
        'edge_list': ';'.join(f'{a}-{b}' for a, b in blk['edges']),
        'internal_components': len(parts), 'isolated_vertices': isolated,
        'duplicate_edges': dup,
    })
    for v in blk['faces']:
        rest = [x for x in blk['faces'] if x != v]
        rest_edges = [(a, b) for a, b in blk['edges'] if a != v and b != v]
        parts2 = components(rest, rest_edges) if rest else []
        isolated2 = sum(1 for p in parts2 if len(p) == 1 and len(rest) > 1)
        if kind == 'bridge_block':
            verdict = 'bridge_block_separate'
        else:
            verdict = 'connected' if len(parts2) == 1 else 'disconnected'
        deletion_rows.append({
            'block_id': blk['id'], 'kind': kind, 'removed_vertex': v,
            'remaining_vertices': len(rest), 'remaining_edges': len(rest_edges),
            'components_after': len(parts2),
            'largest_component_vertices': max((len(p) for p in parts2), default=0),
            'isolated_vertices': isolated2, 'verdict': verdict,
        })

write('priority409-block-internal.csv',
      ['block_id','kind','original_component','vertices','edges','face_list','edge_list','internal_components','isolated_vertices','duplicate_edges'],
      block_rows)
write('priority409-block-vertex-deletion.csv',
      ['block_id','kind','removed_vertex','remaining_vertices','remaining_edges','components_after','largest_component_vertices','isolated_vertices','verdict'],
      deletion_rows)

# maximality: adjacent block pairs sharing an articulation
art_blocks = defaultdict(list)
for c in connections:
    art_blocks[int(c['face'])].append(int(c['biconnected_index']))
by_id = {b['id']: b for b in blocks}
max_rows = []
for art in sorted(art_blocks):
    for b1, b2 in combinations(sorted(art_blocks[art]), 2):
        verts = sorted(set(by_id[b1]['faces']) | set(by_id[b2]['faces']))
        edges = sorted(set(by_id[b1]['edges']) | set(by_id[b2]['edges']))
        between = [(a, b) for a, b in edges
                   if (a in by_id[b1]['faces'] and b in by_id[b2]['faces'] and a not in by_id[b2]['faces'] and b not in by_id[b1]['faces'])
                   or (a in by_id[b2]['faces'] and b in by_id[b1]['faces'] and a not in by_id[b1]['faces'] and b not in by_id[b2]['faces'])]
        rest = [x for x in verts if x != art]
        rest_edges = [(a, b) for a, b in edges if a != art and b != art]
        parts = components(rest, rest_edges)
        # combinable as one biconnected component iff every single deletion stays connected
        combinable = all(len(components([x for x in verts if x != v],
                                        [(a, b) for a, b in edges if a != v and b != v])) == 1
                         for v in verts)
        max_rows.append({
            'shared_articulation': art, 'block_a': b1, 'block_b': b2,
            'combined_vertices': len(verts), 'combined_edges': len(edges),
            'edges_between_blocks': len(between),
            'components_after_shared_removal': len(parts),
            'largest_component_vertices': max((len(p) for p in parts), default=0),
            'combinable': 'yes' if combinable else 'no',
        })
write('priority409-block-maximality.csv',
      ['shared_articulation','block_a','block_b','combined_vertices','combined_edges','edges_between_blocks','components_after_shared_removal','largest_component_vertices','combinable'],
      max_rows)

cross = [
    {'item': 'blocks', 'value': len(blocks)},
    {'item': 'articulations', 'value': len(articulations)},
    {'item': 'connections', 'value': len(connections)},
    {'item': 'bridge_blocks', 'value': sum(1 for r in block_rows if r['kind'] == 'bridge_block')},
    {'item': 'bridge_correspondences', 'value': len(bridge_blocks)},
    {'item': 'deletion_rows', 'value': len(deletion_rows)},
    {'item': 'disconnected_deletions', 'value': sum(1 for r in deletion_rows if r['verdict'] == 'disconnected')},
    {'item': 'maximality_pairs', 'value': len(max_rows)},
    {'item': 'combinable_pairs', 'value': sum(1 for r in max_rows if r['combinable'] == 'yes')},
]
write('priority409-block-internal-summary.csv', ['item','value'], cross)
for r in cross:
    print(r['item'], r['value'])
