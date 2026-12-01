"""model_parts.json = r2_merged/model_placed.json + S1 fix (dead FPGA-CCLK stack removed) + U3 north balls re-netted
SDRAM-D0..7 + the 16 R119-R126 pads (place.py CHOSEN variant); parts.json for the 8 parts.
    python build_parts.py [variant]"""
import copy, sys
from common import *
import place

var = sys.argv[1] if len(sys.argv) > 1 else place.CHOSEN
M = load(START)
fix = load(S1FIX)['remove_vias_add']
n0 = len(M['vias'])
rv = {vk(v) for v in fix}
M['vias'] = [v for v in M['vias'] if vk(v) not in rv]
assert n0 - len(M['vias']) == 2, n0 - len(M['vias'])
for p in M['pads']:
    if p['ref'] == 'U3':
        for b, ball in BALL.items():
            if p['pad'] == ball:
                assert p['net'] == 'D%d' % b, p
                p['net'] = 'SDRAM-D%d' % b
P = place.parts(var)
parts = []
for ref in sorted(P):
    bit, rot, cx, cy = P[ref]
    p1, p2 = place.pad_xy(P, ref, 1), place.pad_xy(P, ref, 2)
    for n, xy, net in ((1, p1, 'SDRAM-D%d' % bit), (2, p2, 'D%d' % bit)):
        M['pads'].append({'ref': ref, 'pad': str(n), 'net': net, 'x': xy[0], 'y': xy[1], 'shape': 'rect', 'w': 0.3,
                          'h': 0.3, 'layers': ['Top Layer'], 'drill': 0.0, 'plated': False})
    parts.append({'ref': ref, 'bit': bit, 'rot': rot, 'cx': cx, 'cy': cy, 'pad1': list(p1), 'pad2': list(p2),
                  'net1': 'SDRAM-D%d' % bit, 'net2': 'D%d' % bit, 'side': 'Top', 'pattern': 'R0201', 'value': '22R',
                  'mpn': 'RC0201FR-0722RL'})
save(M, os.path.join(HERE, 'model_parts.json'))
save(parts, os.path.join(HERE, 'parts.json'), 1)
save([], os.path.join(HERE, 'moves.json'), 1)
print('variant', var, 'pads', len(M['pads']), 'tracks', len(M['tracks']), 'vias', len(M['vias']))
