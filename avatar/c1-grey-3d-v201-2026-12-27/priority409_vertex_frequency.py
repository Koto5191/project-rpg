import csv
from collections import defaultdict

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

mapping = rows('priority409-vertex-record-mapping.csv')
by_vertex = defaultdict(list)
for r in mapping:
    by_vertex[int(r['vertex_index'])].append(r)

out = []
for idx in sorted(by_vertex):
    refs = by_vertex[idx]
    coords = {r['coord_strings'] for r in refs}
    scaled = {r['scaled_coords'] for r in refs}
    out.append({
        'vertex_index': idx,
        'reference_count': len(refs),
        'referencing_faces': ';'.join(r['obj_face'] for r in refs),
        'coord_strings': refs[0]['coord_strings'],
        'scaled_coords': refs[0]['scaled_coords'],
        'coord_variants': len(coords),
        'scaled_variants': len(scaled),
    })
write('priority409-vertex-frequency.csv',
      ['vertex_index','reference_count','referencing_faces','coord_strings','scaled_coords','coord_variants','scaled_variants'], out)

# duplicate coordinates among distinct vertex indices (exact, no approximation)
by_coord = defaultdict(list)
for r in out:
    by_coord[r['coord_strings']].append(r['vertex_index'])
dup_groups = {c: v for c, v in by_coord.items() if len(v) > 1}
dup_out = [{'coord_strings': c, 'vertex_indices': ';'.join(map(str, v)), 'vertex_count': len(v)}
           for c, v in sorted(dup_groups.items(), key=lambda kv: kv[1][0])]
write('priority409-vertex-duplicate-coords.csv',
      ['coord_strings','vertex_indices','vertex_count'], dup_out)

from collections import Counter
freq_dist = Counter(r['reference_count'] for r in out)
summary = [
    {'item': 'checked_faces', 'value': 412},
    {'item': 'vertex_references', 'value': len(mapping)},
    {'item': 'unique_vertices', 'value': len(out)},
    {'item': 'coord_variant_vertices', 'value': sum(1 for r in out if r['coord_variants'] != 1)},
    {'item': 'scaled_variant_vertices', 'value': sum(1 for r in out if r['scaled_variants'] != 1)},
    {'item': 'duplicate_coord_groups', 'value': len(dup_out)},
    {'item': 'duplicate_coord_vertices', 'value': sum(r['vertex_count'] for r in dup_out)},
    {'item': 'frequency_distribution', 'value': ';'.join(f'{k}:{freq_dist[k]}' for k in sorted(freq_dist))},
    {'item': 'blocks', 'value': 18},
    {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153},
    {'item': 'edges', 'value': 410},
]
write('priority409-vertex-frequency-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
