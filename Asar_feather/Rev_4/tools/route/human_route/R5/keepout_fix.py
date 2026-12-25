"""R5 keepout fix (2026-12-24): the Altium release body gate found CHAN22's Top corner (45.75, 20.29) at 2.472 mm from mounting hole D
(48.26, 20.32), inside the 2.50 mm fastener keepout the referee did not check. Shift the vertical 0.10 mm west; both 45-degree legs keep
their lines, so the net length and the U4-8 clearance are unchanged.  python -B R5/keepout_fix.py IN.json OUT.json"""
import json, math, sys
M = json.load(open(sys.argv[1]))
OLD = {(46.445, 16.725, 45.75, 17.42): (46.445, 16.725, 45.65, 17.52),
       (45.75, 17.42, 45.75, 20.29): (45.65, 17.52, 45.65, 20.39),
       (45.75, 20.29, 44.45, 21.59): (45.65, 20.39, 44.45, 21.59)}
n = 0
for t in M['tracks']:
    k = (t['x1'], t['y1'], t['x2'], t['y2'])
    if t['net'] == 'CHAN22' and t['layer'] == 'Top Layer' and k in OLD:
        t['x1'], t['y1'], t['x2'], t['y2'] = OLD[k]; n += 1
assert n == 3, n
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
def sd(t, hx, hy):
    x1, y1, x2, y2 = t['x1'], t['y1'], t['x2'], t['y2']; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((hx - x1) * dx + (hy - y1) * dy) / L)); return math.hypot(x1 + u * dx - hx, y1 + u * dy - hy)
worst = min((sd(t, hx, hy) - t['w'] / 2, n_, t['net']) for t in M['tracks'] if t['layer'] in ('Top Layer', 'Bottom Layer') for n_, (hx, hy) in HOLES.items())
for v in M['vias']:
    for n_, (hx, hy) in HOLES.items():
        if 'Top Layer' in v['span'] or 'Bottom Layer' in v['span']:
            worst = min(worst, (math.hypot(v['x'] - hx, v['y'] - hy) - v['size'] / 2, n_, 'via ' + v['net']))
print('nearest outer track/via to a mounting hole: %.4f mm (hole %s, %s); keepout 2.50' % worst)
assert worst[0] >= 2.50
json.dump(M, open(sys.argv[2], 'w'))
