"""r2_merged: build the ONE deliverable set from the judged halves.
north: pick none (no part, no copper, no silk edit); south: r2_south_B (judge: every gate PASS).
Builds model_parts.json INDEPENDENTLY from model_base (U3 balls re-netted for the placed bits only, R pads from
parts.json, R83 pads moved per moves.json), checks it equals south_B's, applies plan.json, checks the result equals
south_B's model_placed.json, and writes every deliverable here.  Also fixes moves.json R83 rotation (see below).
    python merge.py"""
import copy, json, math, os
from collections import Counter
from common import HERE, SR, apply, vspan, tk

SRC = os.path.join(HERE, 'src_south_B')
BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9',
        8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
ld = lambda p: json.load(open(p))


def dump(o, name, indent=None):
    json.dump(o, open(os.path.join(HERE, name), 'w'), indent=indent)


base = ld(os.path.join(SR, 'model_base.json'))
halves = {'north': {'parts': [], 'moves': [], 'silk_edits': [], 'plan': {'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}},
          'south': {'parts': ld(os.path.join(SRC, 'parts.json')), 'moves': ld(os.path.join(SRC, 'moves.json')),
                    'silk_edits': ld(os.path.join(SRC, 'silk_edits.json')), 'plan': ld(os.path.join(SRC, 'plan.json'))}}

# ---- parts / moves / silk edits combined
parts = halves['north']['parts'] + halves['south']['parts']
refs = [q['ref'] for q in parts]
assert len(refs) == len(set(refs)), 'duplicate part refs between halves'
moves = []
for h in ('north', 'south'):
    for m in halves[h]['moves']:
        assert m['ref'] not in {x['ref'] for x in moves}, 'both halves move %s' % m['ref']
        moves.append(copy.deepcopy(m))
# R83 rotation: Altium R0402 footprint has pad 1 at -x at rot 0 (base: rot 180 puts pad 1 at +x, 34.85 > centre 34.20).
# south_B's move keeps pad 1 (LED1) at x 28.60 < centre 29.25, i.e. pad 1 at -x -> rot 0, not 180 as its file says.
for m in moves:
    c = ((m['pad1'][0] + m['pad2'][0]) / 2, (m['pad1'][1] + m['pad2'][1]) / 2)
    assert abs(c[0] - m['x']) < 1e-6 and abs(c[1] - m['y']) < 1e-6
    v = (m['pad1'][0] - c[0], m['pad1'][1] - c[1])  # pad-1 direction
    rot = {(-1, 0): 0, (0, -1): 90, (1, 0): 180, (0, 1): 270}[(int(math.copysign(1, v[0])) if abs(v[0]) > 1e-6 else 0,
                                                              int(math.copysign(1, v[1])) if abs(v[1]) > 1e-6 else 0)]
    if rot != m['rot']:
        print('moves: %s rot %s -> %d (pad 1 %s of centre; R0402 pad 1 is at -x at rot 0)' % (m['ref'], m['rot'], rot, v))
        m['rot_south_B_file'] = m['rot']; m['rot'] = rot
# R0201 rotation check the same way (pad 1 at -x at rot 0, from R6 rot 0 / R135 rot 90 in model_base)
for q in parts:
    v = (q['pad1'][0] - q['cx'], q['pad1'][1] - q['cy'])
    rot = {(-1, 0): 0, (0, -1): 90, (1, 0): 180, (0, 1): 270}[(round(v[0] / 0.3), round(v[1] / 0.3))]
    assert rot == q['rot'], (q['ref'], rot, q['rot'])
edits = halves['north']['silk_edits'] + halves['south']['silk_edits']
fk = Counter(tuple(round(v, 3) for v in e['from']) for e in edits)
assert all(n == 1 for n in fk.values()), 'two halves edit the same silk segment'

# ---- model_parts from model_base
M = copy.deepcopy(base)
placed_bits = sorted(int(q['ref'][1:]) - 119 for q in parts)
for p in M['pads']:
    if p['ref'] == 'U3':
        for n in placed_bits:
            if p['pad'] == BALL[n]:
                assert p['net'] == 'D%d' % n, p
                p['net'] = 'SDRAM-D%d' % n
for q in parts:
    n = int(q['ref'][1:]) - 119
    assert q['net1'] == 'SDRAM-D%d' % n and q['net2'] == 'D%d' % n
    for i, (xy, net) in enumerate(((q['pad1'], q['net1']), (q['pad2'], q['net2']))):
        M['pads'].append({'ref': q['ref'], 'pad': str(i + 1), 'net': net, 'x': xy[0], 'y': xy[1], 'shape': 'rect',
                          'w': 0.3, 'h': 0.3, 'layers': ['Top Layer'], 'drill': 0.0, 'plated': False})
for m in moves:
    for p in M['pads']:
        if p['ref'] == m['ref']:
            p['x'], p['y'] = m['pad' + p['pad']]
            assert p['net'] == m['net' + p['pad']]

pk = lambda p: (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4), tuple(p['layers']))
SB = ld(os.path.join(SRC, 'model_parts.json'))
print('model_parts vs south_B: pad sym-diff %d, tracks equal %s, vias equal %s' % (
    len(set(map(pk, M['pads'])) ^ set(map(pk, SB['pads']))), M['tracks'] == SB['tracks'], M['vias'] == SB['vias']))
print('model_parts vs model_base: tracks equal %s, vias equal %s, pads %d -> %d' % (
    M['tracks'] == base['tracks'], M['vias'] == base['vias'], len(base['pads']), len(M['pads'])))

# ---- plan: both halves, removes must not collide, adds must not duplicate
plan = {'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}
for h in ('north', 'south'):
    for k in plan: plan[k] += copy.deepcopy(halves[h]['plan'].get(k, []))
vk = lambda v: (v['net'], round(v['x'], 3), round(v['y'], 3), tuple(vspan(v)))
for k, f in (('remove', tk), ('tracks', tk), ('remove_vias', vk), ('vias', vk)):
    c = Counter(f(x) for x in plan[k]); d = sum(n - 1 for n in c.values() if n > 1)
    print('plan %-11s %4d entries, duplicates %d' % (k, len(plan[k]), d)); assert d == 0
# every remove must hit the model exactly once, no add may already be in the model
mt = Counter(tk(t) for t in M['tracks']); mv = Counter(vk(v) for v in M['vias'])
print('removes unmatched %d, via removes unmatched %d, adds already present %d, via adds already present %d' % (
    sum(1 for t in plan['remove'] if mt[tk(t)] == 0), sum(1 for v in plan['remove_vias'] if mv[vk(v)] == 0),
    sum(1 for t in plan['tracks'] if mt[tk(t)] and tk(t) not in {tk(r) for r in plan['remove']}),
    sum(1 for v in plan['vias'] if mv[vk(v)])))
P = apply(copy.deepcopy(M), plan)
SP = ld(os.path.join(SRC, 'model_placed.json'))
tk2 = lambda t: (t['net'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4), round(t['w'], 4))
vk2 = lambda v: (v['net'], round(v['x'], 4), round(v['y'], 4), tuple(vspan(v)), v['size'], v['hole'])
print('model_placed vs south_B model_placed: tracks sym-diff %d, vias sym-diff %d, pads sym-diff %d' % (
    len(set(map(tk2, P['tracks'])) ^ set(map(tk2, SP['tracks']))), len(set(map(vk2, P['vias'])) ^ set(map(vk2, SP['vias']))),
    len(set(map(pk, P['pads'])) ^ set(map(pk, SP['pads'])))))

# ---- silk: original (south_A/silk.json) + combined edits
O = ld(os.path.join(SR, 'south_A', 'silk.json'))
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
assert used == len(edits), (used, len(edits))
SS = ld(os.path.join(SRC, 'silk.json'))
key = lambda s: (s['kind'], sk(s['seg']) if s['kind'] == 'track' else tuple(round(v, 3) for v in s['box']))
print('silk: %d edits matched; merged silk.json vs south_B silk.json: sym-diff %d' % (used, len(set(map(key, S)) ^ set(map(key, SS)))))
east = [s['seg'] for s in O if s['kind'] == 'track' and abs(s['seg'][0] - 39.15) < 0.01 and abs(s['seg'][2] - 39.15) < 0.01]
print('U3 east silk edge in the original silk (untouched by any edit):', [[round(v, 3) for v in e] for e in east])

# ---- comps (bodies) for body_check: south_B comps with R83 rotation corrected
D = ld(os.path.join(SRC, 'comps_r2b.json'))
for m in moves:
    for x in D['comps']:
        if x['ref'] == m['ref']: x['rot'] = float(m['rot'])
have = {x['ref'] for x in D['comps']}
assert all(q['ref'] in have for q in parts)

# ---- hole_gate input: model_parts with the plan's remove_vias taken out (hole_gate adds the plan's vias itself)
H = copy.deepcopy(M); rv = {vk(v) for v in plan['remove_vias']}
H['vias'] = [dict(v, **{'from': vspan(v)[0], 'to': vspan(v)[-1]}) for v in H['vias'] if vk(v) not in rv]
H = {'vias': H['vias']}  # hole_gate reads only vias (same layout as r2_south_B/hole_in.json)
print('hole_in: %d vias (model_parts %d - removed %d)' % (len(H['vias']), len(M['vias']), len(M['vias']) - len(H['vias'])))
print('hole_in vs r2_south_B hole_in equal:', H == ld(os.path.join(SR, 'r2_south_B', 'hole_in.json')))

dump(M, 'model_parts.json'); dump(plan, 'plan.json'); dump(P, 'model_placed.json'); dump(H, 'hole_in.json')
dump(parts, 'parts.json', 1); dump(moves, 'moves.json', 1); dump(edits, 'silk_edits.json', 1); dump(S, 'silk.json', 0)
dump(O, 'silk_orig.json', 0); dump(D, 'comps_merged.json')
dump({'north': 'none (judge: neither candidate places a resistor; blocked, owner decision needed)',
      'south': 'r2_south_B', 'bits_placed': placed_bits, 'bits_missing': [n for n in range(16) if n not in placed_bits]},
     'halves.json', 1)
print('bits placed', placed_bits)
