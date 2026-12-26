import csv
from collections import Counter, defaultdict

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, data):
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(data)

boundary = rows('priority409-boundary-edges.csv')
edge_component = {int(r['boundary_index']): int(r['component']) for r in rows('priority409-boundary-edge-components.csv')}

directed = {}
original = {}
for r in boundary:
    idx = int(r['boundary_index'])
    a, b = map(int, r['directed_in_face'].split('-'))
    original[idx] = (a, b)
    directed[idx] = (a, b) if int(r['parity']) == 0 else (b, a)

out_edges = defaultdict(list)
in_edges = defaultdict(list)
for idx, (a, b) in directed.items():
    out_edges[a].append(idx)
    in_edges[b].append(idx)
vertices = sorted(set(out_edges) | set(in_edges))

vertex_rows = []
for v in vertices:
    i, o = len(in_edges[v]), len(out_edges[v])
    state = 'balanced_1_1' if (i, o) == (1, 1) else f'in{i}_out{o}'
    vertex_rows.append({
        'vertex': v, 'in_degree': i, 'out_degree': o, 'direction_state': state,
        'in_boundary_indices': ';'.join(map(str, sorted(in_edges[v]))),
        'out_boundary_indices': ';'.join(map(str, sorted(out_edges[v]))),
    })
write('priority409-boundary-direction-vertices.csv',
      ['vertex','in_degree','out_degree','direction_state','in_boundary_indices','out_boundary_indices'], vertex_rows)

# order edges within each component following directed edges
by_component = defaultdict(list)
for idx in directed:
    by_component[edge_component[idx]].append(idx)

order_rows = []
component_rows = []
for cid in sorted(by_component):
    idxs = by_component[cid]
    remaining = set(idxs)
    start_edge = min(idxs)
    sequence = []
    current = start_edge
    while current in remaining:
        remaining.remove(current)
        sequence.append(current)
        nxt = [i for i in out_edges[directed[current][1]] if i in remaining]
        if not nxt:
            break
        current = nxt[0]
    closed = directed[sequence[-1]][1] == directed[sequence[0]][0]
    for pos, idx in enumerate(sequence):
        order_rows.append({
            'component': cid, 'position': pos, 'boundary_index': idx,
            'original_directed_edge': f'{original[idx][0]}-{original[idx][1]}',
            'propagated_directed_edge': f'{directed[idx][0]}-{directed[idx][1]}',
            'start_vertex': directed[idx][0], 'end_vertex': directed[idx][1],
        })
    comp_vertices = sorted({v for idx in idxs for v in directed[idx]})
    states = Counter(next(r['direction_state'] for r in vertex_rows if r['vertex'] == v) for v in comp_vertices)
    component_rows.append({
        'component': cid, 'edge_count': len(idxs), 'vertex_count': len(comp_vertices),
        'ordered_edges': len(sequence), 'unordered_edges': len(remaining),
        'start_vertex': directed[sequence[0]][0], 'end_vertex': directed[sequence[-1]][1],
        'sequence_closed': int(closed),
        'direction_state_distribution': ';'.join(f'{k}:{states[k]}' for k in sorted(states)),
    })
write('priority409-boundary-direction-order.csv',
      ['component','position','boundary_index','original_directed_edge','propagated_directed_edge','start_vertex','end_vertex'], order_rows)
write('priority409-boundary-direction-components.csv',
      ['component','edge_count','vertex_count','ordered_edges','unordered_edges','start_vertex','end_vertex','sequence_closed','direction_state_distribution'], component_rows)

states = Counter(r['direction_state'] for r in vertex_rows)
summary = [
    {'item': 'boundary_edges', 'value': len(boundary)},
    {'item': 'boundary_vertices', 'value': len(vertices)},
    {'item': 'components', 'value': len(component_rows)},
    {'item': 'direction_state_distribution', 'value': ';'.join(f'{k}:{states[k]}' for k in sorted(states))},
    {'item': 'closed_components', 'value': sum(r['sequence_closed'] for r in component_rows)},
    {'item': 'unordered_edges', 'value': sum(r['unordered_edges'] for r in component_rows)},
    {'item': 'blocks', 'value': 18}, {'item': 'articulations', 'value': 8},
    {'item': 'block_pairs', 'value': 153}, {'item': 'edges', 'value': 410},
]
write('priority409-boundary-direction-summary.csv', ['item','value'], summary)
for r in summary:
    print(r['item'], r['value'])
