import csv
from collections import defaultdict

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

obj_face_count = 0
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        if line.startswith('f '):
            obj_face_count += 1
obj_ids = set(range(obj_face_count))

pairs = rows('priority409-pair-adjacent-relation.csv')
v169_ids = set()
for r in pairs:
    v169_ids.add(int(r['face']))
    v169_ids.add(int(r['first_adjacent_face']))
    v169_ids.add(int(r['second_adjacent_face']))

edge_set = set()
for r in pairs:
    face = int(r['face'])
    for side in ('first', 'second'):
        edge_set.add(tuple(sorted((face, int(r[f'{side}_adjacent_face'])))))
edges = sorted(edge_set)
vertices = sorted({x for e in edges for x in e})

vertex_rows = [{
    'vertex': v,
    'obj_face': v,
    'in_obj_range': 'yes' if v in obj_ids else 'no',
    'in_v169': 'yes' if v in v169_ids else 'no',
} for v in vertices]
write('priority409-obj-vertex-mapping.csv',
      ['vertex','obj_face','in_obj_range','in_v169'], vertex_rows)

edge_rows = [{
    'face_a': a, 'face_b': b,
    'face_a_in_obj_range': 'yes' if a in obj_ids else 'no',
    'face_b_in_obj_range': 'yes' if b in obj_ids else 'no',
} for a, b in edges]
write('priority409-obj-edge-mapping.csv',
      ['face_a','face_b','face_a_in_obj_range','face_b_in_obj_range'], edge_rows)

membership = rows('priority409-block-vertex-membership.csv')
pair_sharing = rows('priority409-block-pair-sharing.csv')
summary = [
    {'item': 'obj_faces', 'value': obj_face_count},
    {'item': 'v169_face_ids', 'value': len(v169_ids)},
    {'item': 'graph_vertices', 'value': len(vertices)},
    {'item': 'vertices_out_of_obj_range', 'value': sum(1 for v in vertices if v not in obj_ids)},
    {'item': 'vertices_missing_from_v169', 'value': sum(1 for v in vertices if v not in v169_ids)},
    {'item': 'v169_ids_out_of_obj_range', 'value': sum(1 for v in v169_ids if v not in obj_ids)},
    {'item': 'duplicate_vertices', 'value': len(vertices) - len(set(vertices))},
    {'item': 'edges', 'value': len(edges)},
    {'item': 'edges_with_endpoint_out_of_range', 'value': sum(1 for a, b in edges if a not in obj_ids or b not in obj_ids)},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': sum(1 for r in membership if r['is_articulation'] == 'yes')},
    {'item': 'block_pairs', 'value': len(pair_sharing)},
]
write('priority409-obj-mapping-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
