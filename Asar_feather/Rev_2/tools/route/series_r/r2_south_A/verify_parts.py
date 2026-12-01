"""model_parts.json == round-1 merged model_parts + U3 D2/D1 re-netted SDRAM-D9/SDRAM-D10 + R128/R129 pads + R83 pads moved;
tracks / vias identical to model_base (the plan carries every copper change)."""
from common import *
M = load(os.path.join(HERE, 'model_parts.json')); R1 = load(os.path.join(SR, 'merged', 'model_parts.json')); B = load(os.path.join(SR, 'model_base.json'))
key = lambda p: (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4))
d = sorted({key(p) for p in M['pads']} ^ {key(p) for p in R1['pads']})
for x in d: print('  ', 'now ' if x in {key(p) for p in M['pads']} else 'was ', x)
print('tracks == model_base: %s, vias == model_base: %s' % (M['tracks'] == B['tracks'], M['vias'] == B['vias']))
