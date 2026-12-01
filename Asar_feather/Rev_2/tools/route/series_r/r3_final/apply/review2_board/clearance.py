"""Exact copper clearance of every changed copper object on the saved board (and of the repoured L2/L5 pours
against everything), with the board's Clearance rules from Rules6. U1/U3 lands are ROUND."""
import collections
import math
import pickle
import sys

import numpy as np

import rd

S, B = pickle.load(open('boards.pkl', 'rb'))
COPPER = rd.STACK
NEWR = {'R%d' % n for n in range(119, 135)}
EPS = 1e-5

cls = {c.get('NAME'): set(rd.members(c)) for c in S['classes']}
SDRAM = cls['SDRAM_DATA'] | cls['SDRAM_ADDR'] | cls['SDRAM_CTRL']
print('SDRAM nets: DATA %d ADDR %d CTRL %d' % (len(cls['SDRAM_DATA']), len(cls['SDRAM_ADDR']), len(cls['SDRAM_CTRL'])))


# ---------------------------------------------------------------- shapes
class Obj(object):
    __slots__ = ('kind', 'net', 'layer', 'core', 'r', 'desc', 'bb', 'isvia', 'thru', 'npth')

    def __init__(self, kind, net, layer, core, r, desc, isvia=False, thru=False, npth=False):
        self.kind, self.net, self.layer, self.core, self.r, self.desc = kind, net, layer, core, r, desc
        self.isvia, self.thru, self.npth = isvia, thru, npth
        xs = [p[0] for p in core]
        ys = [p[1] for p in core]
        self.bb = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)


def seg_seg(p1, p2, q1, q2):
    def pd(p, a, b):
        ax, ay, bx, by = a[0], a[1], b[0], b[1]
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L))
        return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)

    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if p1 != p2 and q1 != q2:
        o1, o2, o3, o4 = orient(p1, p2, q1), orient(p1, p2, q2), orient(q1, q2, p1), orient(q1, q2, p2)
        if o1 * o2 < 0 and o3 * o4 < 0:
            return 0.0
    return min(pd(p1, q1, q2), pd(p2, q1, q2), pd(q1, p1, p2), pd(q2, p1, p2))


def inside_convex(pt, poly):
    s = None
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        c = (b[0] - a[0]) * (pt[1] - a[1]) - (b[1] - a[1]) * (pt[0] - a[0])
        if abs(c) < 1e-12:
            continue
        if s is None:
            s = c > 0
        elif (c > 0) != s:
            return False
    return True


def edges(o):
    c = o.core
    if len(c) == 1:
        return [(c[0], c[0])]
    if len(c) == 2:
        return [(c[0], c[1])]
    return [(c[i], c[(i + 1) % len(c)]) for i in range(len(c))]


def core_dist(a, b):
    if len(a.core) > 2 and any(inside_convex(p, a.core) for p in b.core):
        return 0.0
    if len(b.core) > 2 and any(inside_convex(p, b.core) for p in a.core):
        return 0.0
    return min(seg_seg(e[0], e[1], f[0], f[1]) for e in edges(a) for f in edges(b))


def gap(a, b):
    return core_dist(a, b) - a.r - b.r


def rect_core(x, y, w, h, rot, rad=0.0):
    hx, hy = w / 2.0 - rad, h / 2.0 - rad
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for dx, dy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
        pts.append((x + dx * c - dy * s, y + dx * s + dy * c))
    return pts


LID = {'Top Layer': 0, 'L2-GND': 1, 'L3-SIG': 2, 'L4-SIG': 3, 'L5-VCC3V3': 4, 'Bottom Layer': 31}


def pad_objs(p, tag):
    out = []
    if p['layer'] == 'Multi':
        layers = COPPER
    elif p['layer'] in COPPER:
        layers = [p['layer']]
    else:
        return out
    for L in layers:
        if p['layer'] == 'Multi':
            size = p['top'] if L == 'Top Layer' else p['bot'] if L == 'Bottom Layer' else p['mid']
            shape = p['shapes'][0 if L == 'Top Layer' else 2 if L == 'Bottom Layer' else 1]
        else:
            size, shape = p['top'], p['shapes'][0]
        w, h = size
        desc = '%s-%s[%s]%s' % (p['ref'], p['pad'], p['net'], tag)
        npth = p['hole'] > 0 and not p['plated']
        if w <= 0 or h <= 0:
            if p['hole'] > 0:
                out.append(Obj('hole', p['net'], L, [(p['x'], p['y'])], p['hole'] / 2.0, desc + '(hole)', npth=npth))
            continue
        alt = p.get('alt_shape')
        if p['ref'] in ('U1', 'U3') and p['layer'] != 'Multi':
            out.append(Obj('pad', p['net'], L, [(p['x'], p['y'])], min(w, h) / 2.0, desc, npth=npth))
        elif shape == 1 and abs(w - h) < 1e-9:
            out.append(Obj('pad', p['net'], L, [(p['x'], p['y'])], w / 2.0, desc, npth=npth))
        elif shape == 1:       # oblong
            rr = min(w, h) / 2.0
            L2 = (max(w, h) - min(w, h)) / 2.0
            c, s = math.cos(math.radians(p['rot'])), math.sin(math.radians(p['rot']))
            if w >= h:
                d = (L2 * c, L2 * s)
            else:
                d = (-L2 * s, L2 * c)
            out.append(Obj('pad', p['net'], L, [(p['x'] - d[0], p['y'] - d[1]), (p['x'] + d[0], p['y'] + d[1])], rr, desc,
                           npth=npth))
        else:
            rad = 0.0
            if alt and alt[LID[L]] == 9:
                rad = p['corner'][LID[L]] / 100.0 * min(w, h) / 2.0
            out.append(Obj('pad', p['net'], L, rect_core(p['x'], p['y'], w, h, p['rot'], rad), rad, desc, npth=npth))
    return out


def all_objs(X):
    objs = []
    for t in X['tracks']:
        if t['layer'] in COPPER:
            objs.append(Obj('track', t['net'], t['layer'], [(t['x1'], t['y1']), (t['x2'], t['y2'])], t['w'] / 2.0,
                            'track[%s] %s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'])))
    for v in X['vias']:
        thru = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        for L in v['span']:
            objs.append(Obj('via', v['net'], L, [(v['x'], v['y'])], v['size'] / 2.0,
                            'via[%s] (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0], v['span'][-1]),
                            isvia=True, thru=thru))
    for p in X['pads']:
        objs.extend(pad_objs(p, ''))
    return objs


def required(a, b):
    """Altium: highest-priority clearance rule whose scope matches the pair (either order)."""
    L = a.layer
    def inner_sdram(o):
        return o.net in SDRAM and L in ('L3-SIG', 'L4-SIG')

    def clk(o):
        return o.net == 'SDRAM-CLK' and L in ('L3-SIG', 'L4-SIG')

    def npth_pad(o):
        return o.kind in ('pad', 'hole') and o.desc.split('-')[0] in ('X1', 'X2') and o.desc.split('-')[1].startswith('[')

    def trk(o):
        return o.kind in ('track', 'via')
    if (trk(a) and npth_pad(b)) or (trk(b) and npth_pad(a)):
        return 0.127, 'Clearance_NPTH_Track'
    if clk(a) or clk(b):
        return 0.2, 'Clearance_SDRAM_CLK'
    if inner_sdram(a) or inner_sdram(b):
        return 3.937 * 0.0254, 'Clearance_SDRAM_INNER'
    return 0.0762, 'Clearance'


def grid_index(objs, G=1.0):
    g = collections.defaultdict(list)
    for i, o in enumerate(objs):
        for gx in range(int(math.floor(o.bb[0] / G)), int(math.floor(o.bb[2] / G)) + 1):
            for gy in range(int(math.floor(o.bb[1] / G)), int(math.floor(o.bb[3] / G)) + 1):
                g[(o.layer, gx, gy)].append(i)
    return g


def changed_keys():
    """keys of changed copper: added tracks/vias (vs backup), new R pads, R83 pads, re-netted U3 balls."""
    R4 = lambda v: round(v, 4)  # noqa: E731
    tk = lambda t: (t['net'], t['layer'], R4(t['w']), tuple(sorted([(R4(t['x1']), R4(t['y1'])), (R4(t['x2']), R4(t['y2']))])))  # noqa
    vk = lambda v: (v['net'], R4(v['x']), R4(v['y']), R4(v['size']), R4(v['hole']), tuple(v['span']))  # noqa
    bt = collections.Counter(tk(t) for t in B['tracks'] if t['layer'] in COPPER)
    bv = collections.Counter(vk(v) for v in B['vias'])
    newt, newv = [], []
    for t in S['tracks']:
        if t['layer'] in COPPER:
            k = tk(t)
            if bt[k] > 0:
                bt[k] -= 1
            else:
                newt.append(t)
    for v in S['vias']:
        k = vk(v)
        if bv[k] > 0:
            bv[k] -= 1
        else:
            newv.append(v)
    bpad = {(p['ref'], p['pad']): p for p in B['pads']}
    newp = []
    for p in S['pads']:
        o = bpad.get((p['ref'], p['pad']))
        if o is None or o['net'] != p['net'] or abs(o['x'] - p['x']) > 1e-6 or abs(o['y'] - p['y']) > 1e-6:
            newp.append(p)
    return newt, newv, newp


def main():
    objs = all_objs(S)
    newt, newv, newp = changed_keys()
    print('changed: tracks %d vias %d pads %d (%s)' % (len(newt), len(newv), len(newp),
                                                      dict(collections.Counter(p['ref'] if p['ref'] != 'U3' else 'U3' for p in newp))))
    ch = []
    for t in newt:
        ch.append(Obj('track', t['net'], t['layer'], [(t['x1'], t['y1']), (t['x2'], t['y2'])], t['w'] / 2.0,
                      'track[%s] %s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'])))
    for v in newv:
        thru = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        for L in v['span']:
            ch.append(Obj('via', v['net'], L, [(v['x'], v['y'])], v['size'] / 2.0,
                          'via[%s] (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0], v['span'][-1]),
                          isvia=True, thru=thru))
    for p in newp:
        ch.extend(pad_objs(p, ''))
    g = grid_index(objs)
    viol, worst = [], {}
    seen = set()
    for a in ch:
        cand = set()
        for gx in range(int(math.floor((a.bb[0] - 0.3))), int(math.floor((a.bb[2] + 0.3))) + 1):
            for gy in range(int(math.floor((a.bb[1] - 0.3))), int(math.floor((a.bb[3] + 0.3))) + 1):
                cand.update(g.get((a.layer, gx, gy), ()))
        for j in cand:
            b = objs[j]
            if b.net == a.net and a.net is not None:
                continue
            if b.desc == a.desc:
                continue
            if b.bb[0] > a.bb[2] + 0.25 or b.bb[2] < a.bb[0] - 0.25 or b.bb[1] > a.bb[3] + 0.25 or b.bb[3] < a.bb[1] - 0.25:
                continue
            need, rule = required(a, b)
            d = gap(a, b)
            key = tuple(sorted([a.desc, b.desc])) + (a.layer,)
            if key in seen:
                continue
            seen.add(key)
            m = d - need
            w = worst.get(rule)
            if w is None or m < w[0]:
                worst[rule] = (m, d, a.desc, b.desc, a.layer)
            if m < -EPS:
                viol.append((m, d, need, rule, a.layer, a.desc, b.desc))
    print('pairs checked %d' % len(seen))
    for rule, w in sorted(worst.items()):
        print('  tightest under %-22s margin %+.4f (gap %.4f) %s | %s | %s' % (rule, w[0], w[1], w[4], w[2], w[3]))
    print('CLEARANCE VIOLATIONS (changed copper): %d' % len(viol))
    for v in sorted(viol)[:60]:
        print('  margin %+.4f gap %.4f need %.4f %s %s: %s | %s' % v)
    # ---- pours: region copper vs every object on L2/L5 (other net)
    pnet = {p['LAYER']: S['nets'][int(p['NET'])] for p in S['polys']}
    LMAP = {'MID3': 'L2-GND', 'MID4': 'L5-VCC3V3'}
    for reg in S['regions']['Regions6']:
        if reg['poly'] == 65535:
            continue
        L = reg['layer']
        net = pnet[[k for k, v in LMAP.items() if v == L][0]]
        rings = [reg['outline']] + reg['holes']
        E = []
        for ring in rings:
            n = len(ring)
            for i in range(n):
                E.append((ring[i][0], ring[i][1], ring[(i + 1) % n][0], ring[(i + 1) % n][1]))
        E = np.array(E)
        ex0, ey0, ex1, ey1 = E[:, 0], E[:, 1], E[:, 2], E[:, 3]
        def pip(x, y):
            c = False
            for ring in rings:
                xs = np.array([q[0] for q in ring])
                ys = np.array([q[1] for q in ring])
                xs2, ys2 = np.roll(xs, -1), np.roll(ys, -1)
                cr = ((ys > y) != (ys2 > y)) & (x < (xs2 - xs) * (y - ys) / np.where(ys2 - ys == 0, 1e-30, ys2 - ys) + xs)
                c ^= bool(np.count_nonzero(cr) % 2)
            return c
        nv, worstp = [], None
        for o in objs:
            if o.layer != L or o.net == net:
                continue
            sel = (np.minimum(ex0, ex1) <= o.bb[2] + 0.3) & (np.maximum(ex0, ex1) >= o.bb[0] - 0.3) & \
                  (np.minimum(ey0, ey1) <= o.bb[3] + 0.3) & (np.maximum(ey0, ey1) >= o.bb[1] - 0.3)
            idx = np.nonzero(sel)[0]
            cx, cy = o.core[0]
            inside = pip(cx, cy)
            if len(idx) == 0 and not inside:
                continue
            d = min([seg_seg(e1, e2, (E[i, 0], E[i, 1]), (E[i, 2], E[i, 3])) for i in idx for (e1, e2) in edges(o)] + [9.9])
            d = (-1.0 if inside else d) - o.r
            if o.isvia and o.thru:
                need, rule = 6.8898 * 0.0254, 'Clearance_Plane_ThruVia'
            elif o.kind in ('pad', 'hole') and o.desc.split('-')[0] in ('X1', 'X2') and o.desc.split('-')[1].startswith('['):
                need, rule = 9.8425 * 0.0254, 'Clearance_Plane_NPTH'
            else:
                need, rule = 0.0762, 'Clearance'
            m = d - need
            if worstp is None or m < worstp[0]:
                worstp = (m, d, rule, o.desc)
            if m < -EPS:
                nv.append((m, d, need, rule, o.desc))
        print('pour %s (%s): objects of other nets below their rule: %d; tightest %s' % (L, net, len(nv), worstp))
        for v in sorted(nv)[:20]:
            print('   margin %+.4f gap %.4f need %.4f %s %s' % v)
    return 0


if __name__ == '__main__':
    sys.exit(main())
