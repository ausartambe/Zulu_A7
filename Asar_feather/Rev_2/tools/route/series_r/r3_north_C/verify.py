"""Provenance: model_parts == r2_merged/model_placed - S1 dead FPGA-CCLK stack + U3's 8 north DQ balls re-netted SDRAM-D0..7
+ R119-R126 pads (tracks/vias otherwise identical); model_placed == model_parts + plan (exact)."""
import copy
from common import *
M = load(os.path.join(HERE, 'model_parts.json')); B = load(START)
P = load(os.path.join(HERE, 'model_placed.json')); plan = load(os.path.join(HERE, 'plan.json'))
key = lambda p: (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4))
d = sorted({key(p) for p in M['pads']} ^ {key(p) for p in B['pads']})
for x in d: print('  ', 'now ' if x in {key(p) for p in M['pads']} else 'was ', x)
fix = {vk(v) for v in load(S1FIX)['remove_vias_add']}
print('pads changed/added: %d rows; tracks == start: %s; vias == start - S1 (%d): %s' % (
    len(d), M['tracks'] == B['tracks'], len(fix), M['vias'] == [v for v in B['vias'] if vk(v) not in fix]))
A = apply(copy.deepcopy(M), plan)
tk2 = lambda t: (t['net'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4), round(t['w'], 4))
vk2 = lambda v: (v['net'], round(v['x'], 4), round(v['y'], 4), tuple(vspan(v)), v['size'], v['hole'])
print('model_placed == model_parts + plan: tracks sym-diff %d, vias sym-diff %d, pads equal %s' % (
    len({tk2(t) for t in A['tracks']} ^ {tk2(t) for t in P['tracks']}), len({vk2(v) for v in A['vias']} ^ {vk2(v) for v in P['vias']}), A['pads'] == P['pads']))
rk = {tk(t) for t in plan['remove']}
print('plan removes matched in model_parts: %d of %d; remove_vias matched: %d of %d; dup tracks %d' % (
    sum(1 for t in M['tracks'] if tk(t) in rk), len(plan['remove']),
    sum(1 for v in M['vias'] if vk(v) in {vk(r) for r in plan['remove_vias']}), len(plan['remove_vias']),
    len(plan['tracks']) - len({tk(t) for t in plan['tracks']})))
