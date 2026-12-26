import csv

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

vertex_count = 0
face_lines = []
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        if line.startswith('v '):
            vertex_count += 1
        elif line.startswith('f '):
            face_lines.append(line.strip())

mapping = rows('priority409-obj-vertex-mapping.csv')
face_ids = sorted(int(r['obj_face']) for r in mapping)

record_rows = []
for fid in face_ids:
    tokens = face_lines[fid].split()[1:]
    indices = []
    syntax_ok = True
    for tok in tokens:
        head = tok.split('/')[0]
        try:
            indices.append(int(head))
        except ValueError:
            syntax_ok = False
    record_rows.append({
        'obj_face': fid,
        'token_count': len(tokens),
        'vertex_indices': ';'.join(map(str, indices)),
        'syntax_ok': 'yes' if syntax_ok and len(tokens) == 3 else 'no',
        'indices_in_range': 'yes' if all(1 <= i <= vertex_count for i in indices) else 'no',
        'duplicate_index_in_face': 'yes' if len(indices) != len(set(indices)) else 'no',
    })
write('priority409-obj-face-records.csv',
      ['obj_face','token_count','vertex_indices','syntax_ok','indices_in_range','duplicate_index_in_face'],
      record_rows)

edges = rows('priority409-obj-edge-mapping.csv')
face_set = set(face_ids)
summary = [
    {'item': 'obj_vertices', 'value': vertex_count},
    {'item': 'obj_faces', 'value': len(face_lines)},
    {'item': 'checked_faces', 'value': len(record_rows)},
    {'item': 'syntax_errors', 'value': sum(1 for r in record_rows if r['syntax_ok'] == 'no')},
    {'item': 'indices_out_of_range', 'value': sum(1 for r in record_rows if r['indices_in_range'] == 'no')},
    {'item': 'faces_with_duplicate_index', 'value': sum(1 for r in record_rows if r['duplicate_index_in_face'] == 'yes')},
    {'item': 'edges', 'value': len(edges)},
    {'item': 'edge_endpoints_not_in_checked_faces', 'value': sum(1 for r in edges if int(r['face_a']) not in face_set or int(r['face_b']) not in face_set)},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
]
write('priority409-obj-face-records-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
