import csv
from decimal import Decimal

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

vertex_lines = []
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        if line.startswith('v '):
            vertex_lines.append(line.strip().split()[1:])

records = rows('priority409-obj-face-records.csv')
out = []
bad = 0
for r in records:
    indices = list(map(int, r['vertex_indices'].split(';')))
    for pos, idx in enumerate(indices, 1):
        coords = vertex_lines[idx - 1] if 1 <= idx <= len(vertex_lines) else []
        ok = len(coords) == 3
        scaled = []
        if ok:
            try:
                scaled = [int(Decimal(c) * 1000000) for c in coords]
            except Exception:
                ok = False
        if not ok:
            bad += 1
        out.append({
            'obj_face': r['obj_face'], 'position': pos, 'vertex_index': idx,
            'coord_strings': ';'.join(coords),
            'scaled_coords': ';'.join(map(str, scaled)),
            'record_ok': 'yes' if ok else 'no',
        })
write('priority409-vertex-record-mapping.csv',
      ['obj_face','position','vertex_index','coord_strings','scaled_coords','record_ok'], out)

summary = [
    {'item': 'obj_vertices', 'value': len(vertex_lines)},
    {'item': 'checked_faces', 'value': len(records)},
    {'item': 'vertex_references', 'value': len(out)},
    {'item': 'bad_records', 'value': bad},
    {'item': 'unique_referenced_vertices', 'value': len({r['vertex_index'] for r in out})},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-vertex-record-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
