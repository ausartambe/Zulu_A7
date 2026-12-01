"""How close does BASE copper come to U1 lands if they were squares? (Altium DRC 0 on base => lands are round)"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
B = json.load(open(os.path.join(SR, 'model_base.json')))
def segpt(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1; L2 = dx*dx + dy*dy
    t = 0 if L2 < 1e-18 else max(0, min(1, ((px-x1)*dx + (py-y1)*dy)/L2))
    return math.hypot(px-(x1+t*dx), py-(y1+t*dy))
def seg_sq(t, p):   # sampled distance segment->square
    best = 9
    for k in range(201):
        x = t['x1'] + (t['x2']-t['x1'])*k/200; y = t['y1'] + (t['y2']-t['y1'])*k/200
        best = min(best, math.hypot(max(abs(x-p['x'])-p['w']/2, 0), max(abs(y-p['y'])-p['h']/2, 0)))
    return best - t['w']/2
u1 = [p for p in B['pads'] if p['ref'] == 'U1']
print('U1 pad shapes in model:', {p['shape'] for p in u1}, {(p['w'], p['h']) for p in u1})
sq = []; rd = []
for t in B['tracks']:
    if t['layer'] != 'Top Layer': continue
    for p in u1:
        if p['net'] == t['net'] or abs(p['x']-t['x1']) > 1 or abs(p['y']-t['y1']) > 1: continue
        s = seg_sq(t, p); r = segpt(p['x'], p['y'], t['x1'], t['y1'], t['x2'], t['y2']) - p['w']/2 - t['w']/2
        if s < 0.0762: sq.append((round(s, 4), round(r, 4), t['net'], p['pad']))
print('BASE Top tracks under 0.0762 from a U1 land if SQUARE: %d; min square %.4f; the same pairs as ROUND min %.4f' % (
    len(sq), min(a[0] for a in sq), min(a[1] for a in sq)))
print(sorted(sq)[:6])
