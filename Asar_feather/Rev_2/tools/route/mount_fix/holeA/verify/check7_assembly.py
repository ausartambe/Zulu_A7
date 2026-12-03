"""Check 7 (assembly / electrical lens): per moved 2-terminal part, what copper attaches to each pad (tracks with
width, in-pad vias, plane-connected vias), land protrusion of in-pad lasers beyond the pad edge (exposed / masked),
and the touched nets' path lengths base vs after."""
import math
import numpy as np
from geo import Cap, dist, grow_poly_rect
import world as W

def attach(objs, vias, ref):
    pads = [o for o in objs if o.kind == 'pad' and o.ref == ref and o.layer == 'Top Layer']
    out = {}
    for p in pads:
        tr = [(round(o.r * 2, 4), o.layer) for o in objs if o.kind == 'track' and o.layer == 'Top Layer' and o.net == p.net and dist(o, p, cap=0.01) <= 1e-4]
        vs = []
        for v in vias:
            if v['span'][0] != 'Top Layer' or v['net'] != p.net:
                continue
            land = Cap((v['x'], v['y']), (v['x'], v['y']), v['size'] / 2)
            if dist(land, p, cap=0.01) <= 1e-4:
                # land area outside the pad copper, and the part of it inside the mask opening (raster 2 um)
                g = 0.002
                xs = np.arange(v['x'] - v['size'] / 2, v['x'] + v['size'] / 2, g) + g / 2
                X, Y = np.meshgrid(xs, np.arange(v['y'] - v['size'] / 2, v['y'] + v['size'] / 2, g) + g / 2)
                inl = np.hypot(X - v['x'], Y - v['y']) <= v['size'] / 2
                x0, y0, x1, y1 = p.bb
                inp = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
                e = 0.05
                inm = (X >= x0 - e) & (X <= x1 + e) & (Y >= y0 - e) & (Y <= y1 + e)
                out_pad = (inl & ~inp).sum() * g * g
                exposed = (inl & ~inp & inm).sum() * g * g
                plane = 'L2-GND' in v['span'] and v['net'] == 'GND'
                vs.append(('(%.3f,%.3f) %s-%s' % (v['x'], v['y'], v['span'][0], v['span'][-1]), 'centre-in' if p.inside((v['x'], v['y'])) else 'edge',
                           'outside-pad %.4f mm2 (exposed %.4f)' % (out_pad, exposed), 'PLANE' if plane else ''))
        out[p.pad] = (p.net, tr, vs)
    return out

base, _, bv = W.build(False)
after, _, av = W.build(True)
for ref in ('LD3', 'LD4', 'LD5', 'R136'):
    for name, objs, vias in (('base', base, bv), ('after', after, av)):
        a = attach(objs, vias, ref)
        for pad, (net, tr, vs) in sorted(a.items()):
            print('%-5s %-5s %-2s %-13s tracks %s vias %s' % (ref, name, pad, net, tr, vs))
    print()

def length(objs, net, layers=None):
    return sum(math.hypot(o.b[0] - o.a[0], o.b[1] - o.a[1]) for o in objs if o.kind == 'track' and o.net == net and (layers is None or o.layer in layers))
for net in ('PWR_PGOODALL', 'PWR_CHRG', 'LD4_A', 'NetLD5_A', 'NetLD6_A', 'VU'):
    print('net %-13s total track length base %.3f after %.3f mm' % (net, length(base, net), length(after, net)))
