"""Independent review: minimum hole-edge to hole-edge among drills that share a copper layer (vias, X2/X1 pad holes)."""
import json, math, sys
from collections import defaultdict
m = json.load(open(sys.argv[1]))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
H = [(v['x'], v['y'], v['hole'], set(v['span']), 'via %s-%s' % (v['span'][0], v['span'][-1])) for v in m['vias']]
H += [(p['x'], p['y'], p['drill'], set(STACK), 'pad %s-%s' % (p['ref'], p['pad'])) for p in m['pads'] if p['drill'] > 0 and p['drill'] < 2.4 and p['ref'] != 'X1']  # X1 MH1/MH2 are slots (checked by fab_facts)
best = (9, None)
by = defaultdict(lambda: 9.0)
for i in range(len(H)):
    for j in range(i + 1, len(H)):
        a, b = H[i], H[j]
        if abs(a[0] - b[0]) > 1.5 or abs(a[1] - b[1]) > 1.5 or not (a[3] & b[3]):
            continue
        d = math.hypot(a[0] - b[0], a[1] - b[1])
        if d < 1e-6: continue
        e = d - (a[2] + b[2]) / 2
        if e < best[0]: best = (round(e, 4), a[4], b[4], (a[0], a[1]))
print('min hole-to-hole sharing a layer:', best)
