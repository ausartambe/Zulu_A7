"""r3_final: build the ONE final deliverable set for all 16 DQ series resistors (R119-R134).
  south = r2_merged (= r2_south_B: R127-R134, R83 moved, south U3 silk cut)   + review S1 fix (dead FPGA-CCLK stack)
  north = r3_north_C (judge pick: R119-R126, north corridor re-route, north U3 silk cut)
model_parts.json is built INDEPENDENTLY from model_base.json: all 16 U3 DQ balls re-netted Dn -> SDRAM-Dn, the 32 R pads
generated from parts.json (rot/centre checked), R83's pads moved per moves.json.  plan.json = r2_merged plan + S1 fix
(remove_vias) + r3_north_C plan, relative to that model; the three must be disjoint (checked).  model_placed.json =
model_parts + plan; it is checked against r3_north_C/model_placed.json (the judged board) and against the chain
r2_merged/model_placed -> S1 -> north.
    python merge3.py"""
import copy, json, math, os
from collections import Counter
from common import HERE, SR, apply, vspan, tk, vk, load, save

BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9',
        8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
OFF = {0: (-0.3, 0), 90: (0, -0.3), 180: (0.3, 0), 270: (0, 0.3)}   # R0201 pad-1 offset from centre per rotation
SOUTH = os.path.join(SR, 'r2_merged'); NORTH = os.path.join(SR, 'r3_north_C')
S1 = load(os.path.join(SR, 'r2_review', 'fix_cclk_dead_stack.json'))['remove_vias_add']
base = load(os.path.join(SR, 'model_base.json'))

# ---------------- parts / moves / silk edits
sp_parts, np_parts = load(os.path.join(SOUTH, 'parts.json')), load(os.path.join(NORTH, 'parts.json'))
parts = sorted(np_parts + sp_parts, key=lambda q: q['bit'])
assert [q['ref'] for q in parts] == ['R%d' % (119 + n) for n in range(16)], [q['ref'] for q in parts]
for q in parts:
    n = q['bit']
    assert q['ref'] == 'R%d' % (119 + n) and q['net1'] == 'SDRAM-D%d' % n and q['net2'] == 'D%d' % n
    o = OFF[q['rot']]
    assert abs(q['pad1'][0] - (q['cx'] + o[0])) < 1e-6 and abs(q['pad1'][1] - (q['cy'] + o[1])) < 1e-6, q['ref']
    assert abs(q['pad2'][0] - (q['cx'] - o[0])) < 1e-6 and abs(q['pad2'][1] - (q['cy'] - o[1])) < 1e-6, q['ref']
print('parts: %d (R119-R134), every pad pair agrees with its rot and centre' % len(parts))
moves = load(os.path.join(SOUTH, 'moves.json')) + load(os.path.join(NORTH, 'moves.json'))
assert len({m['ref'] for m in moves}) == len(moves)
print('moves:', [(m['ref'], m['x'], m['y'], m['rot']) for m in moves])
edits = load(os.path.join(SOUTH, 'silk_edits.json')) + load(os.path.join(NORTH, 'silk_edits.json'))
fk = Counter(tuple(round(v, 3) for v in e['from']) for e in edits)
assert all(c == 1 for c in fk.values()), 'two edits on one silk segment'
print('silk edits: %d (south U3 edge y 7.28, north U3 edge y 15.58)' % len(edits))

# ---------------- model_parts from model_base
M = copy.deepcopy(base)
renet = 0
for p in M['pads']:
    if p['ref'] == 'U3':
        for n, b in BALL.items():
            if p['pad'] == b:
                assert p['net'] == 'D%d' % n, p
                p['net'] = 'SDRAM-D%d' % n; renet += 1
assert renet == 16
for q in parts:
    for i, (xy, net) in enumerate(((q['pad1'], q['net1']), (q['pad2'], q['net2']))):
        M['pads'].append({'ref': q['ref'], 'pad': str(i + 1), 'net': net, 'x': xy[0], 'y': xy[1], 'shape': 'rect',
                          'w': 0.3, 'h': 0.3, 'layers': ['Top Layer'], 'drill': 0.0, 'plated': False})
for m in moves:
    k = 0
    for p in M['pads']:
        if p['ref'] == m['ref']:
            p['x'], p['y'] = m['pad' + p['pad']]; k += 1
            assert p['net'] == m['net' + p['pad']]
    assert k == 2
print('model_parts: %d U3 balls re-netted, %d R pads added, %d parts moved; tracks == base %s, vias == base %s' % (
    renet, 2 * len(parts), len(moves), M['tracks'] == base['tracks'], M['vias'] == base['vias']))

# ---------------- plan = south + S1 + north (disjoint)
ps, pn = load(os.path.join(SOUTH, 'plan.json')), load(os.path.join(NORTH, 'plan.json'))
s1 = [dict({k: v for k, v in x.items() if k != 'span'}) for x in S1]
plan = {'remove': ps['remove'] + pn['remove'], 'remove_vias': ps['remove_vias'] + s1 + pn['remove_vias'],
        'tracks': ps['tracks'] + pn['tracks'], 'vias': ps['vias'] + pn['vias']}
for k, f in (('remove', tk), ('tracks', tk), ('remove_vias', vk), ('vias', vk)):
    c = Counter(f(x) for x in plan[k]); d = sum(n - 1 for n in c.values() if n > 1)
    print('plan %-11s %4d = south %3d + S1 %d + north %3d; duplicates %d' % (
        k, len(plan[k]), len(ps[k]), len(s1) if k == 'remove_vias' else 0, len(pn[k]), d)); assert d == 0
mt = Counter(tk(t) for t in M['tracks']); mv = Counter(vk(v) for v in M['vias'])
un_t = sum(1 for t in plan['remove'] if mt[tk(t)] == 0); un_v = sum(1 for v in plan['remove_vias'] if mv[vk(v)] == 0)
pre_t = sum(1 for t in plan['tracks'] if mt[tk(t)]); pre_v = sum(1 for v in plan['vias'] if mv[vk(v)])
cross = len({tk(t) for t in plan['tracks']} & {tk(t) for t in plan['remove']}) + len({vk(v) for v in plan['vias']} & {vk(v) for v in plan['remove_vias']})
print('removes unmatched %d, via removes unmatched %d, adds already in model %d / %d, add-remove overlaps %d' % (un_t, un_v, pre_t, pre_v, cross))
assert un_t == un_v == pre_t == pre_v == cross == 0
P = apply(copy.deepcopy(M), plan)

tk2 = lambda t: (t['net'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4), round(t['w'], 4))
vk2 = lambda v: (v['net'], round(v['x'], 4), round(v['y'], 4), tuple(vspan(v)), v['size'], v['hole'])
pk = lambda p: (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4), tuple(p['layers']))


def cmp(A, B, label):
    ct = Counter(map(tk2, A['tracks'])); cb = Counter(map(tk2, B['tracks']))
    cv = Counter(map(vk2, A['vias'])); cw = Counter(map(vk2, B['vias']))
    cp = Counter(map(pk, A['pads'])); cq = Counter(map(pk, B['pads']))
    d = (sum(((ct - cb) + (cb - ct)).values()), sum(((cv - cw) + (cw - cv)).values()), sum(((cp - cq) + (cq - cp)).values()))
    print('%s: tracks %d/%d vias %d/%d pads %d/%d; multiset diff tracks %d vias %d pads %d' % (
        label, len(A['tracks']), len(B['tracks']), len(A['vias']), len(B['vias']), len(A['pads']), len(B['pads']), *d))
    return d == (0, 0, 0)


ok1 = cmp(P, load(os.path.join(NORTH, 'model_placed.json')), 'model_placed vs r3_north_C/model_placed (judged board)')
# chain: r2_merged placed -> S1 -> north C model_parts
C0 = load(os.path.join(SOUTH, 'model_placed.json')); fixk = {vk(v) for v in S1}
C0['vias'] = [v for v in C0['vias'] if vk(v) not in fixk]
NM = load(os.path.join(NORTH, 'model_parts.json'))
print('north C model_parts tracks/vias == r2_merged placed - S1: %s / %s' % (
    Counter(map(tk2, NM['tracks'])) == Counter(map(tk2, C0['tracks'])), Counter(map(vk2, NM['vias'])) == Counter(map(vk2, C0['vias']))))
SM = load(os.path.join(SOUTH, 'model_parts.json'))
print('south pads (model_parts minus R119-R126 / north re-net) == r2_merged model_parts pads: %s' % (
    Counter(pk(p) for p in M['pads'] if not (p['ref'] in {q['ref'] for q in np_parts}) and not (p['ref'] == 'U3' and p['pad'] in [BALL[n] for n in range(8)]))
    == Counter(pk(p) for p in SM['pads'] if not (p['ref'] == 'U3' and p['pad'] in [BALL[n] for n in range(8)]))))
assert ok1

# ---------------- silk: original + combined edits
O = load(os.path.join(SR, 'south_A', 'silk.json'))
sk = lambda s: tuple(round(v, 3) for v in s[:4])
S = []; used = 0
for s in O:
    if s['kind'] == 'track':
        e = [e for e in edits if sk(e['from']) == sk(s['seg'])]
        if e:
            used += 1
            for t in e[0]['to']:
                S.append({'kind': 'track', 'seg': list(t) + [s['seg'][4]],
                          'box': [min(t[0], t[2]) - s['seg'][4] / 2, min(t[1], t[3]) - s['seg'][4] / 2,
                                  max(t[0], t[2]) + s['seg'][4] / 2, max(t[1], t[3]) + s['seg'][4] / 2]})
            continue
    S.append(s)
assert used == len(edits)
NS = load(os.path.join(NORTH, 'silk.json'))
key = lambda s: (s['kind'], sk(s['seg']) if s['kind'] == 'track' else tuple(round(v, 3) for v in s['box']))
print('silk: %d edits matched in the original U3 silk; final silk.json vs r3_north_C silk.json sym-diff %d' % (
    used, len(set(map(key, S)) ^ set(map(key, NS)))))

# ---------------- comps (3D body gate): north C comps already = r2_merged comps (R83 rot 0) + R119-R126
D = load(os.path.join(NORTH, 'comps.json'))
have = {x['ref']: x for x in D['comps']}
for q in parts: assert have[q['ref']]['rot'] == float(q['rot']) and have[q['ref']]['pattern'] == 'R0201'
for m in moves: assert have[m['ref']]['rot'] == float(m['rot'])
print('comps_final: %d comps, all 16 R0201 + R83 rotations match' % len(D['comps']))

# ---------------- hole_gate input
rv = {vk(v) for v in plan['remove_vias']}
H = {'vias': [dict(v, **{'from': vspan(v)[0], 'to': vspan(v)[-1]}) for v in M['vias'] if vk(v) not in rv]}
print('hole_in: %d vias (model_parts %d - removed %d)' % (len(H['vias']), len(M['vias']), len(M['vias']) - len(H['vias'])))

save(M, os.path.join(HERE, 'model_parts.json')); save(plan, os.path.join(HERE, 'plan.json')); save(P, os.path.join(HERE, 'model_placed.json'))
save(H, os.path.join(HERE, 'hole_in.json')); save(parts, os.path.join(HERE, 'parts.json'), 1); save(moves, os.path.join(HERE, 'moves.json'), 1)
save(edits, os.path.join(HERE, 'silk_edits.json'), 1); save(S, os.path.join(HERE, 'silk.json'), 0); save(O, os.path.join(HERE, 'silk_orig.json'), 0)
save(D, os.path.join(HERE, 'comps_final.json'))
print('written: model_parts plan model_placed hole_in parts moves silk_edits silk silk_orig comps_final')
