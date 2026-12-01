"""Scan legal Top sites for R83 (R0402 footprint as placed: two 0.7 x 0.9 pads at 1.3 mm centres; body 1.05 x 0.55
max-tolerance box). Copper of LED1 / N$LD1A is ignored (re-routed). Rules: pad to other-net copper >= 0.10 (margin
over 0.0762), pad to other parts' pads >= 0.15, body >= 0.26 to other Top bodies, pads >= 0.26 to silk, through-via
land clear of pad + 0.05 mask + hole edge >= 0.10, 0.3 mm board edge.
    python sites83.py [x0 x1 y0 y1]"""
import sys
from common import *
import body_check
import route_conn as C
from common import *
from design import model_parts, final

M, parts = model_parts()
F = final()
silk = load(os.path.join(HERE, 'silk.json')) if os.path.exists(os.path.join(HERE, 'silk.json')) else load(os.path.join(HERE, 'silk_orig.json'))
D = load(os.path.join(SR, 'merged', 'comps_merged.json'))
D['comps'] += [{'ref': p['ref'], 'layer': 'TOP', 'rot': float(p['rot']), 'pattern': 'R0201'} for p in parts]
top = body_check.build(M, D)['Top']
IGN = {'LED1', 'N$LD1A'}
pads = [p for p in M['pads'] if p['ref'] != 'R83' and T in (p['layers'] or [T])]
trks = [t for t in F['tracks'] if t['layer'] == T and t['net'] not in IGN]
vias = [v for v in F['vias'] if T in v['span'] and v['net'] not in IGN]
thru = [v for v in F['vias'] if v['span'][0] == T and v['span'][-1] == 'Bottom Layer']
bodies = [(r, b) for r, d in top.items() if r != 'R83' for b in d['body']]


def bx(x, y, w, h):
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def bgap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2]); dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0: return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def pt_box(x, y, b):
    return math.hypot(max(b[0] - x, x - b[2], 0), max(b[1] - y, y - b[3], 0))


def seg_box(s, b):
    x1, y1, x2, y2 = s
    if pt_box(x1, y1, b) == 0 or pt_box(x2, y2, b) == 0: return 0.0
    if (b[0] <= x1 <= b[2] or b[0] <= x2 <= b[2] or min(x1, x2) <= b[0] <= max(x1, x2)) and False: pass
    e = [(b[0], b[1], b[2], b[1]), (b[2], b[1], b[2], b[3]), (b[2], b[3], b[0], b[3]), (b[0], b[3], b[0], b[1])]
    d = min(C.seg_seg(s, q) for q in e)
    # segment fully crossing the box without touching edges is impossible for a straight segment; ok
    return d


def pad_box(p):
    if p['shape'] == 'circle' or p['shape'] == 'round':
        return None
    return bx(p['x'], p['y'], p['w'], p['h'])


def check(cx, cy, rot, verbose=False):
    d = 0.65
    if rot == 0:
        P = [(cx + d, cy), (cx - d, cy)]; pw, ph = 0.7, 0.9; body = bx(cx, cy, 1.05, 0.55)
    else:
        P = [(cx, cy + d), (cx, cy - d)]; pw, ph = 0.9, 0.7; body = bx(cx, cy, 0.55, 1.05)
    worst = []
    if cx - 1.0 < 0.3 or cx + 1.0 > 50.5 or cy - 1.0 < 0.3 or cy + 1.0 > 22.56: return None
    for r, b in bodies:
        g = bgap(body, b)
        if g < 0.26: return None
    for (x, y) in P:
        pb = bx(x, y, pw, ph)
        for p in pads:
            if abs(p['x'] - x) > 2 or abs(p['y'] - y) > 2: continue
            if p['shape'] in ('circle', 'round'):
                g = pt_box(p['x'], p['y'], pb) - p['w'] / 2
            else:
                g = bgap(pb, bx(p['x'], p['y'], p['w'], p['h']))
            need = 0.15 if p['net'] not in IGN else 0.15
            if g < need: return None
        for t in trks:
            if min(t['x1'], t['x2']) > x + 1.5 or max(t['x1'], t['x2']) < x - 1.5 or min(t['y1'], t['y2']) > y + 1.5 or max(t['y1'], t['y2']) < y - 1.5: continue
            g = seg_box((t['x1'], t['y1'], t['x2'], t['y2']), pb) - t['w'] / 2
            if g < 0.10: return None
        for v in vias:
            if abs(v['x'] - x) > 1.5 or abs(v['y'] - y) > 1.5: continue
            g = pt_box(v['x'], v['y'], pb) - v['size'] / 2
            if g < 0.10: return None
        for v in thru:
            g = pt_box(v['x'], v['y'], bx(x, y, pw + 0.1, ph + 0.1)) - v['hole'] / 2
            if g < 0.10: return None
        for s in silk:
            b = s['box']
            if bgap(b, pb) > 1: continue
            if s['kind'] == 'track':
                q = s['seg']; g = seg_box(tuple(q[:4]), pb) - q[4] / 2
            else:
                g = bgap(b, pb)
            if g < 0.26: return None
    return P


if __name__ == '__main__':
    x0, x1, y0, y1 = [float(v) for v in sys.argv[1:5]] if len(sys.argv) > 4 else (24, 42, 3.0, 8.0)
    out = []
    x = x0
    while x <= x1:
        y = y0
        while y <= y1:
            for rot in (0, 90):
                P = check(round(x, 3), round(y, 3), rot)
                if P: out.append((round(x, 3), round(y, 3), rot))
            y += 0.05
        x += 0.05
    print(len(out), 'sites')
    save(out, os.path.join(HERE, 'sites83.json'))
    # cluster summary
    import collections
    cl = collections.defaultdict(list)
    for s in out: cl[(round(s[0]), round(s[1]), s[2])].append(s)
    for k in sorted(cl): print(k, len(cl[k]), cl[k][0], cl[k][-1])
