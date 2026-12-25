"""slots.py -- air slivers between the poured copper and copper of its OWN net that the pour did not join (read-only).

    python -B slots.py [LIMIT_mm]       (default 0.10)
Exact vector distance from every fill piece (GND_TOP, GND_BOTTOM, V1_MID) to every same-net track, via land and pad of its
layer; prints the pairs with 0 < gap < LIMIT (a gap that narrow is below the 3 mil (0.076 mm) etch space or close to it: a
CAM sliver flag, a resist sliver, and an acid-trap slot).  Different-net gaps are left to Altium DRC (it passed).
"""
import math
import sys

sys.dont_write_bytecode = True
import rd  # noqa: E402

LIM = float(sys.argv[1]) if len(sys.argv) > 1 else 0.10
B = rd.load(rd.SAVED)


def segseg(a, b, c, d):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cross(c, d, a), cross(c, d, b), cross(a, b, c), cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(rd.seg_pt(c[0], c[1], d[0], d[1], *a), rd.seg_pt(c[0], c[1], d[0], d[1], *b),
               rd.seg_pt(a[0], a[1], b[0], b[1], *c), rd.seg_pt(a[0], a[1], b[0], b[1], *d))


def poly_seg(rings, a, b):
    """distance from segment ab to the copper of a polygon with holes (0 if it touches or lies inside)"""
    if rd.ring_pt_dist(rings, *a) == 0 or rd.ring_pt_dist(rings, *b) == 0:
        return 0.0
    return min(segseg(p, q, a, b) for ring in rings for p, q in zip(ring, ring[1:] + ring[:1]))


out = []
for r in B['regions']:
    if r['pname'] not in ('GND_TOP', 'GND_BOTTOM', 'V1_MID'):
        continue
    L, net = r['layer'], r['net']
    xs = [p[0] for p in r['pts']]
    ys = [p[1] for p in r['pts']]
    bx = (min(xs) - .5, min(ys) - .5, max(xs) + .5, max(ys) + .5)
    rings = [r['pts']] + r['holes']
    inb = lambda x, y: bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3]
    for t in B['tracks']:
        if t['layer'] == L and t['net'] == net and (inb(t['x1'], t['y1']) or inb(t['x2'], t['y2'])):
            g = poly_seg(rings, (t['x1'], t['y1']), (t['x2'], t['y2'])) - t['w'] / 2
            if 1e-4 < g < LIM:
                out.append((round(g, 4), r['pname'], 'track w%.2f (%.3f,%.3f)-(%.3f,%.3f)' % (t['w'], t['x1'], t['y1'], t['x2'], t['y2'])))
    for v in B['vias']:
        if L in v['span'] and v['net'] == net and inb(v['x'], v['y']):
            g = rd.ring_pt_dist(rings, v['x'], v['y']) - v['size'] / 2
            if 1e-4 < g < LIM:
                out.append((round(g, 4), r['pname'], 'via %.2f (%.3f,%.3f) %s-%s' % (v['size'], v['x'], v['y'], v['span'][0][:3], v['span'][-1][:3])))
    for p in B['pads']:
        q = rd.pad_poly(p, L)
        if q and p['net'] == net and inb(p['x'], p['y']):
            g = min(poly_seg(rings, a, b) for a, b in zip(q, q[1:] + q[:1]))
            if 1e-4 < g < LIM:
                out.append((round(g, 4), r['pname'], 'pad %s-%s (%.3f,%.3f)' % (p['ref'], p['pad'], p['x'], p['y'])))
print('same-net air gaps between the fill and unjoined own-net copper, 0 < gap < %.3f mm: %d' % (LIM, len(out)))
for z in sorted(out):
    print('  %.4f %-10s %s' % z)
