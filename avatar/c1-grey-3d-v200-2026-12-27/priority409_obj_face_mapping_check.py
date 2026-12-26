import csv, sys

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

# Independent: parse OBJ face lines into a dict keyed by ordinal
obj = {}
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        if line.startswith('f '):
            obj[len(obj)] = line.split()[1:]
assert len(obj) == 37574

pairs = rows('priority409-pair-adjacent-relation.csv')
v169 = {}
for r in pairs:
    for key in ('face', 'first_adjacent_face', 'second_adjacent_face'):
        v169[int(r[key])] = True

edge_map = {}
for r in pairs:
    face = int(r['face'])
    for side in ('first', 'second'):
        edge_map[tuple(sorted((face, int(r[f'{side}_adjacent_face']))))] = True
edges = sorted(edge_map)
vertices = sorted({x for e in edges for x in e})

expected = {}
expected['priority409-obj-vertex-mapping.csv'] = [
    {'vertex': str(v), 'obj_face': str(v),
     'in_obj_range': 'yes' if v in obj else 'no',
     'in_v169': 'yes' if v in v169 else 'no'} for v in vertices
]
expected['priority409-obj-edge-mapping.csv'] = [
    {'face_a': str(a), 'face_b': str(b),
     'face_a_in_obj_range': 'yes' if a in obj else 'no',
     'face_b_in_obj_range': 'yes' if b in obj else 'no'} for a, b in edges
]
membership = rows('priority409-block-vertex-membership.csv')
pair_sharing = rows('priority409-block-pair-sharing.csv')
expected['priority409-obj-mapping-summary.csv'] = [
    {'item': 'obj_faces', 'value': str(len(obj))},
    {'item': 'v169_face_ids', 'value': str(len(v169))},
    {'item': 'graph_vertices', 'value': str(len(vertices))},
    {'item': 'vertices_out_of_obj_range', 'value': str(sum(1 for v in vertices if v not in obj))},
    {'item': 'vertices_missing_from_v169', 'value': str(sum(1 for v in vertices if v not in v169))},
    {'item': 'v169_ids_out_of_obj_range', 'value': str(sum(1 for v in v169 if v not in obj))},
    {'item': 'duplicate_vertices', 'value': str(len(vertices) - len(set(vertices)))},
    {'item': 'edges', 'value': str(len(edges))},
    {'item': 'edges_with_endpoint_out_of_range', 'value': str(sum(1 for a, b in edges if a not in obj or b not in obj))},
    {'item': 'blocks', 'value': '18'},
    {'item': 'articulations', 'value': str(sum(1 for r in membership if r['is_articulation'] == 'yes'))},
    {'item': 'block_pairs', 'value': str(len(pair_sharing))},
]

ok = True
for name, exp in expected.items():
    actual = rows(name)
    exp_n = [tuple(sorted(r.items())) for r in exp]
    act_n = [tuple(sorted(r.items())) for r in actual]
    missing = len([x for x in exp_n if x not in act_n])
    extra = len([x for x in act_n if x not in exp_n])
    mismatches = sum(sum(1 for k in e if e[k] != a.get(k, '')) for e, a in zip(exp, actual)) if len(exp) == len(actual) else -1
    duplicates = len(act_n) - len(set(act_n))
    print(name, 'missing', missing, 'extra', extra, 'mismatches', mismatches, 'duplicate_rows', duplicates)
    if missing or extra or mismatches or duplicates:
        ok = False
print('MATCH' if ok else 'MISMATCH')
sys.exit(0 if ok else 1)
