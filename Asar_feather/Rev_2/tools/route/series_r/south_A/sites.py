"""Free-site map for one R0201 against FIXED obstacles (rippable nets' copper ignored, listed separately)."""
import json, math, sys
from geom import *
M = json.load(open(sys.argv[1]))
parts = body_check.build(M, COMPS)['Top']
bodies = [(r, b) for r, d in parts.items() for b in d['body']]
bodiest = [(r, b) for r, d in parts.items() for b in d['bodyt']]
tpads = [p for p in M['pads'] if p['drill'] or 'Top Layer' in p['layers']]
vias = [v for v in M['vias'] if 'Top Layer' in v['span'] and v['net'] not in RIPPABLE]
tracks = [t for t in M['tracks'] if t['layer'] == 'Top Layer']

def check(cx, cy, rot, verbose=False):
    why = []
    pb = [rbox(x, y, PADW, PADW) for x, y in r_pads(cx, cy, rot)]
    bn, bt = r_body(cx, cy, rot), r_body(cx, cy, rot, 0.63, 0.33)
    for r, b in bodies:
        g = bgap(bn, b)
        if g < 0.26: why.append('body %s %.3f' % (r, g))
        for q in pb:
            if bgap(q, b) < 0.10: why.append('padUnderBody %s' % r)
    for r, b in bodiest:
        if bgap(bt, b) < 0: why.append('bodymax %s' % r)
    for p in tpads:
        if p['x'] < cx - 2 or p['x'] > cx + 2 or p['y'] < cy - 2 or p['y'] > cy + 2: continue
        for q in pb:
            if p['ref'] in ('U1', 'U3'):
                g = pt_box(p['x'], p['y'], q) - p['w'] / 2
            else:
                g = bgap(q, rbox(p['x'], p['y'], p['w'], p['h']))
            if g < 0.15: why.append('pad %s-%s %.3f' % (p['ref'], p['pad'], g))
        if bgap(bn, rbox(p['x'], p['y'], p['w'], p['h'])) < 0.10: why.append('bodyOverPad %s' % p['ref'])
    for v in vias:
        if abs(v['x'] - cx) > 1.5 or abs(v['y'] - cy) > 1.5: continue
        thr = v['span'][-1] == 'Bottom Layer'
        need = max(v['size'] / 2 + 0.0762, v['hole'] / 2 + 0.05 + 0.10) if thr else v['size'] / 2 + 0.0762
        for q in pb:
            if pt_box(v['x'], v['y'], q) < need: why.append('via %s %.2f,%.2f' % (v['net'], v['x'], v['y']))
    for q in pb:
        g = silk_gap(q)
        if g < 0.26: why.append('silk %.3f' % g)
    return why

def soft(cx, cy, rot):
    out = set()
    pb = [rbox(x, y, PADW, PADW) for x, y in r_pads(cx, cy, rot)]
    for t in tracks:
        if min(abs(t['x1'] - cx), abs(t['x2'] - cx)) > 3 and min(abs(t['y1'] - cy), abs(t['y2'] - cy)) > 3: continue
        for q in pb:
            if seg_box((t['x1'], t['y1'], t['x2'], t['y2']), q, 0.01) < t['w'] / 2 + 0.0762: out.add(t['net'])
    return out

if __name__ == '__main__':
    x0, x1, y0, y1 = 29.4, 37.0, 5.2, 10.0
    for rot in (0, 90):
        print('rot', rot, ' x from %.2f step 0.1; # = free (fixed obstacles), letters = rippable/own track conflict' % x0)
        y = y1
        while y >= y0 - 1e-9:
            row = ''
            x = x0
            while x <= x1 + 1e-9:
                w = check(x, y, rot)
                row += '.' if w else ('#' if not soft(x, y, rot) else '+')
                x += 0.1
            print('%5.2f %s' % (y, row))
            y -= 0.05
