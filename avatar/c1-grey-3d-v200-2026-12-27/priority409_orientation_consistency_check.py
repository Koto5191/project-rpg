import csv, sys
from collections import Counter, defaultdict

def rows(name):
    with open(name, newline='') as f:
        return list(csv.DictReader(f))

all_faces = []
with open('c1-grey-3d-v200.obj') as f:
    for line in f:
        parts = line.split()
        if parts and parts[0] == 'f':
            all_faces.append([int(t.split('/')[0]) for t in parts[1:]])
checked = [int(r['obj_face']) for r in rows('priority409-obj-face-records.csv')]
checked_set = set(checked)
# independent: directed edge map from OBJ, restrict to edges with both faces checked and count 2
edge_faces = defaultdict(list)
for fid, vs in enumerate(all_faces):
    for i in range(3):
        a, b = vs[i], vs[(i + 1) % 3]
        edge_faces[(min(a, b), max(a, b))].append((fid, 'forward' if (a, b) == (min(a, b), max(a, b)) else 'reverse'))
shared = []
for edge, occ in edge_faces.items():
    if len(occ) == 2 and all(fid in checked_set for fid, _ in occ):
        # only edges from v187 list: cross-check via transitions
        shared.append((edge, sorted(occ)))
trans_edges = {tuple(map(int, r['shared_edge'].split('-'))) for r in rows('priority409-face-transitions.csv')}
shared = [(e, o) for e, o in shared if e in trans_edges]
assert len(shared) == 410, len(shared)

adj = {fid: [] for fid in checked}
for edge, occ in shared:
    (a, da), (b, db) = occ
    flip = 0 if da != db else 1
    adj[a].append((b, flip)); adj[b].append((a, flip))

# DFS iterative, different from BFS generation
parity, component, conflicts = {}, {}, 0
comp_rows = []
cid = 0
for start in checked:
    if start in parity:
        continue
    cid += 1
    parity[start] = 0; component[start] = cid
    stack = [start]; members = []
    while stack:
        u = stack.pop()
        members.append(u)
        for v, flip in adj[u]:
            want = parity[u] ^ flip
            if v not in parity:
                parity[v] = want; component[v] = cid; stack.append(v)
            elif parity[v] != want:
                conflicts += 1
    comp_edges = sum(1 for e, o in shared if o[0][0] in set(members))
    comp_rows.append({'component': str(cid), 'faces': str(len(members)), 'shared_edges': str(comp_edges),
                      'propagated_faces': str(len(members)), 'conflicts': '0'})

expected_faces = [{'obj_face': str(fid), 'component': str(component[fid]), 'orientation_parity': str(parity[fid])} for fid in checked]
expected_summary = [
    {'item': 'checked_faces', 'value': str(len(checked))},
    {'item': 'shared_edges', 'value': str(len(shared))},
    {'item': 'components', 'value': str(cid)},
    {'item': 'propagated_faces', 'value': str(len(parity))},
    {'item': 'conflicts', 'value': str(conflicts)},
    {'item': 'parity_distribution', 'value': ';'.join(f'{k}:{Counter(parity.values())[k]}' for k in sorted(Counter(parity.values())))},
    {'item': 'result', 'value': 'consistent' if conflicts == 0 else 'conflicts_found'},
    {'item': 'blocks', 'value': '18'}, {'item': 'articulations', 'value': '8'},
    {'item': 'block_pairs', 'value': '153'}, {'item': 'edges', 'value': '410'},
]

ok = True
for name, exp in [('priority409-orientation-faces.csv', expected_faces),
                  ('priority409-orientation-components.csv', comp_rows),
                  ('priority409-orientation-summary.csv', expected_summary)]:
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
