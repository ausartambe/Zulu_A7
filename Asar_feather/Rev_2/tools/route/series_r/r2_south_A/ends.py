"""Every end of every plan track (judge ends.py rule): it must sit exactly on a same-net track centreline/end, inside a
same-net via land on that layer, or inside a same-net pad; else 'offset joint' / 'edge-only overlap' / 'DANGLING'.
Also: plan track ends on a via must be within the land (no gap between a track end and its via).
    python ends.py model_placed.json plan.json"""
import math, collections
from common import *
import route_conn as C
M = load(sys.argv[1]); P = load(sys.argv[2])
newk = {(t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3)) for t in P['tracks']}
cat = collections.Counter(); ex = []
for i, t in enumerate(M['tracks']):
    if (t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3)) not in newk: continue
    for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
        best = 9; exact = False
        for j, u in enumerate(M['tracks']):
            if j == i or u['net'] != t['net'] or u['layer'] != t['layer']: continue
            d = C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y)
            if min(math.hypot(u['x1'] - x, u['y1'] - y), math.hypot(u['x2'] - x, u['y2'] - y)) < 1e-3 or d < 1e-3: exact = True
            best = min(best, d - u['w'] / 2)
        for v in M['vias']:
            if v['net'] == t['net'] and t['layer'] in v['span'] and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + 1e-3: exact = True
        for p in M['pads']:
            if p['net'] == t['net'] and (t['layer'] in (p['layers'] or STACK) or p['drill']) and C.pad_point(p, x, y) <= 1e-3: exact = True
        if exact: cat['on centreline / via / pad'] += 1
        elif best <= 0: cat['inside other copper (offset joint)'] += 1; ex.append((round(best, 3), t['net'], t['layer'], x, y))
        elif best < t['w'] / 2: cat['overlap by edge only'] += 1; ex.append((round(best, 3), t['net'], t['layer'], x, y))
        else: cat['TRUE DANGLING'] += 1; ex.append(('DANGLE', round(best, 3), t['net'], t['layer'], x, y))
print('plan track ends:', dict(cat))
for e in ex: print('  ', e)
# plan vias: each must be reached by a same-net track end or pad on at least one of its layers... (stack members by each other)
nv = 0
for v in P['vias']:
    sp = vspan(v); hit = False
    for t in M['tracks']:
        if t['net'] == v['net'] and t['layer'] in sp:
            for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                if math.hypot(x - v['x'], y - v['y']) < 1e-3: hit = True
    nv += not hit
    if not hit: print('  via without a track ending at its centre:', v['net'], v['x'], v['y'], sp[0], sp[-1])
print('plan vias without a centred track end on their own layers: %d of %d (stacked partner lasers are joined by the stack)' % (nv, len(P['vias'])))
bad = cat['inside other copper (offset joint)'] + cat['overlap by edge only'] + cat['TRUE DANGLING']
print('ENDS: %s' % ('PASS' if not bad else 'FAIL %d' % bad))
sys.exit(1 if bad else 0)
