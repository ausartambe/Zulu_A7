"""Independent review: copper distances from the 4 mounting-hole centres, per outer side and any layer, from a
route_model json (pads as extent boxes, tracks as capsules, vias as land circles on each layer of their span)."""
import json, math, sys
from collections import defaultdict
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
def seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)
def run(path):
    m = json.load(open(path))
    res = {}
    for h, (hx, hy) in HOLES.items():
        best = defaultdict(lambda: (99, ''))
        def upd(layer, d, what):
            if d < best[layer][0]:
                best[layer] = (d, what)
        for p in m['pads']:
            if p['drill'] >= 2.4:   # the NPTH holes themselves
                continue
            if p['shape'] == 'circle':
                d = math.hypot(p['x'] - hx, p['y'] - hy) - p['w'] / 2
            else:
                d = math.hypot(max(abs(hx - p['x']) - p['w'] / 2, 0), max(abs(hy - p['y']) - p['h'] / 2, 0))
            for l in p['layers']:
                upd(l, d, 'pad %s-%s %s' % (p['ref'], p['pad'], p['net']))
        for t in m['tracks']:
            d = seg(hx, hy, t['x1'], t['y1'], t['x2'], t['y2']) - t['w'] / 2
            upd(t['layer'], d, 'track %s w%.4g' % (t['net'], t['w']))
        for v in m['vias']:
            d = math.hypot(v['x'] - hx, v['y'] - hy) - v['size'] / 2
            for l in v['span']:
                upd(l, d, 'via %s (%.3f,%.3f) %s-%s' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1]))
        res[h] = dict(best)
    return res
for path in sys.argv[1:]:
    print('==', path.split('/')[-1])
    r = run(path)
    for h in 'ABCD':
        top = r[h].get('Top Layer'); bot = r[h].get('Bottom Layer')
        anyl = min(r[h].values())
        anyvia = min((v for v in r[h].values() if v[1].startswith('via')), default=None)
        print('%s Top %.4f (%s) | Bottom %.4f (%s) | any layer %.4f wall %.4f (%s)' % (h, top[0], top[1], bot[0], bot[1], anyl[0], anyl[0] - 1.25, anyl[1]))
    # global minima to the hole WALL by object kind
    for kind in ('pad', 'track', 'via'):
        mins = []
        for h in 'ABCD':
            for l, (d, w) in r[h].items():
                if w.startswith(kind):
                    mins.append((d - 1.25, h, l, w))
        print('  min %s to NPTH wall: %.4f  %s' % (kind, min(mins)[0], min(mins)[1:]))
