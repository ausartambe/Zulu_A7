"""model_parts.json == model_base + U3's 8 south DQ balls re-netted SDRAM-Dn + R127-R134 pads + R83 pads moved;
tracks / vias identical to model_base (plan.json carries every copper change); model_placed == model_parts + plan."""
import copy
from common import *
M = load(os.path.join(HERE, 'model_parts.json')); B = load(os.path.join(SR, 'model_base.json'))
P = load(os.path.join(HERE, 'model_placed.json')); plan = load(os.path.join(HERE, 'plan.json'))
key = lambda p: (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4))
d = sorted({key(p) for p in M['pads']} ^ {key(p) for p in B['pads']})
for x in d: print('  ', 'now ' if x in {key(p) for p in M['pads']} else 'was ', x)
print('pads changed/added: %d rows; tracks == model_base: %s, vias == model_base: %s' % (len(d), M['tracks'] == B['tracks'], M['vias'] == B['vias']))
A = apply(copy.deepcopy(M), plan)
tk2 = lambda t: (t['net'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4), round(t['w'], 4))
vk2 = lambda v: (v['net'], round(v['x'], 4), round(v['y'], 4), tuple(vspan(v)), v['size'], v['hole'])
print('model_placed == model_parts + plan: tracks sym-diff %d, vias sym-diff %d, pads equal %s' % (
    len({tk2(t) for t in A['tracks']} ^ {tk2(t) for t in P['tracks']}), len({vk2(v) for v in A['vias']} ^ {vk2(v) for v in P['vias']}), A['pads'] == P['pads']))
