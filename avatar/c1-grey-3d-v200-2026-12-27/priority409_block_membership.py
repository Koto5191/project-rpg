import csv
from collections import Counter, defaultdict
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
art_set = {int(r['face']) for r in articulations}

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

vertex_blocks = defaultdict(list)
for blk in blocks:
    for f in blk['faces']:
        vertex_blocks[f].append(blk['id'])

vertex_rows = []
for v in sorted(vertex_blocks):
    ids = sorted(vertex_blocks[v])
    vertex_rows.append({
        'vertex': v, 'block_count': len(ids),
        'block_ids': ';'.join(map(str, ids)),
        'is_articulation': 'yes' if v in art_set else 'no',
    })
write('priority409-block-vertex-membership.csv',
      ['vertex','block_count','block_ids','is_articulation'], vertex_rows)

pair_rows = []
for b1, b2 in combinations(blocks, 2):
    shared = sorted(set(b1['faces']) & set(b2['faces']))
    non_art = [v for v in shared if v not in art_set]
    pair_rows.append({
        'block_a': b1['id'], 'block_b': b2['id'],
        'shared_vertices': len(shared),
        'shared_vertex_list': ';'.join(map(str, shared)),
        'shared_non_articulation': len(non_art),
    })
write('priority409-block-pair-sharing.csv',
      ['block_a','block_b','shared_vertices','shared_vertex_list','shared_non_articulation'],
      pair_rows)

edge_blocks = defaultdict(list)
for blk in blocks:
    for e in blk['edges']:
        edge_blocks[e].append(blk['id'])
edge_rows = []
for (a, b) in sorted(edge_blocks):
    ids = sorted(edge_blocks[(a, b)])
    contained = all(a in blocks[i-1]['faces'] and b in blocks[i-1]['faces'] for i in ids)
    edge_rows.append({
        'face_a': a, 'face_b': b, 'block_count': len(ids),
        'block_ids': ';'.join(map(str, ids)),
        'endpoints_contained': 'yes' if contained else 'no',
    })
write('priority409-block-edge-membership.csv',
      ['face_a','face_b','block_count','block_ids','endpoints_contained'], edge_rows)

dist = Counter(len(v) for v in vertex_blocks.values())
summary = [
    {'item': 'blocks', 'value': len(blocks)},
    {'item': 'vertices', 'value': len(vertex_blocks)},
    {'item': 'vertices_in_1_block', 'value': dist.get(1, 0)},
    {'item': 'vertices_in_2_blocks', 'value': dist.get(2, 0)},
    {'item': 'vertices_in_3_or_more_blocks', 'value': sum(c for k, c in dist.items() if k >= 3)},
    {'item': 'articulations', 'value': len(art_set)},
    {'item': 'shared_vertices_are_articulations', 'value': sum(1 for v, ids in vertex_blocks.items() if len(ids) > 1 and v in art_set)},
    {'item': 'block_pairs', 'value': len(pair_rows)},
    {'item': 'pairs_sharing_non_articulation', 'value': sum(1 for r in pair_rows if r['shared_non_articulation'] > 0)},
    {'item': 'edges', 'value': len(edge_blocks)},
    {'item': 'edges_in_1_block', 'value': sum(1 for ids in edge_blocks.values() if len(ids) == 1)},
    {'item': 'edges_not_contained', 'value': sum(1 for r in edge_rows if r['endpoints_contained'] == 'no')},
]
write('priority409-block-membership-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
