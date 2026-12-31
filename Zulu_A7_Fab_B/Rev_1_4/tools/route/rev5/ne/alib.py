"""alib.py -- shared hand-routing library of the NE study (from stemma/A/alib.py): composes hand-drawn polylines and router5 searches into a plan for
gate_ne.py.  Reads the shared harness only; writes nothing itself."""
import json
import math
import os
import sys
sys.dont_write_bytecode = True
ST = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ST + '/harness')
sys.path.insert(0, ST)
import numpy as np  # noqa: E402
import r5lib as L  # noqa: E402
import router5 as R  # noqa: E402
import fastlane as F  # noqa: E402
import prune_stubs as PS  # noqa: E402
JL = L.JL
R.INFL, R.OCTI = 0.012, True
MARGIN = 0.002                    # raster allowance on top of `clear`
COST = {'stack_top': 4.0, 'stack_bot': 4.0, 'buried': 2.0, 'through': 2.0}      # mm: 2 per hole
T, L3, L4, B = R.ROUTE
W = 0.0762
VT = {'top': [(T, 'L2-GND', .30, .15)], 'stop': [(T, 'L2-GND', .30, .15), ('L2-GND', L3, .30, .15)], 'bur': [(L3, L4, .27, .15)],
      'sbot': [(L4, 'L5-VCC3V3', .30, .15), ('L5-VCC3V3', B, .30, .15)], 'bot': [('L5-VCC3V3', B, .30, .15)], 'thru': [(T, B, .35, .20)]}


class Design:
    def __init__(self, spec):
        self.spec = spec
        self.b = L.build(spec)
        self.M = self.b['base_moved']
        self.tr = list(self.M['tracks'])
        self.vi = list(self.M['vias'])
        self.nt, self.nv = [], []

    def drop(self, net, box=None):
        inb = lambda x, y: box is None or (box[0] - 1e-6 <= x <= box[2] + 1e-6 and box[1] - 1e-6 <= y <= box[3] + 1e-6)  # noqa: E731
        a = len(self.tr) + len(self.vi)
        self.tr = [t for t in self.tr if not (t['net'] == net and inb(t['x1'], t['y1']) and inb(t['x2'], t['y2']))]
        self.vi = [v for v in self.vi if not (v['net'] == net and inb(v['x'], v['y']))]
        return a - len(self.tr) - len(self.vi)

    def cut(self, net, layer, p, q):
        """remove exactly one base track given by its ends"""
        f = lambda t: t['net'] == net and t['layer'] == layer and {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} == {  # noqa: E731
            (round(p[0], 3), round(p[1], 3)), (round(q[0], 3), round(q[1], 3))}
        n = len(self.tr)
        self.tr = [t for t in self.tr if not f(t)]
        assert n - len(self.tr) == 1, (net, layer, p, q, n - len(self.tr))

    def cutvia(self, net, x, y):
        n = len(self.vi)
        self.vi = [v for v in self.vi if not (v['net'] == net and math.hypot(v['x'] - x, v['y'] - y) < .002)]
        assert n > len(self.vi), (net, x, y)

    def line(self, net, layer, *pts, w=W):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if math.hypot(x1 - x2, y1 - y2) > 1e-6:
                self.nt.append({'net': net, 'layer': layer, 'w': w, 'x1': round(x1, 4), 'y1': round(y1, 4), 'x2': round(x2, 4), 'y2': round(y2, 4)})

    def via(self, net, kind, x, y):
        for a, z, s, h in VT[kind]:
            self.nv.append({'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': a, 'to': z})

    def model(self):
        return dict(self.M, tracks=self.tr + self.nt, vias=self.vi + [dict(v, span=JL.span(v)) for v in self.nv])

    def prune(self, *nets):
        """take dead base tracks / vias of these nets out (name the nets you cut; the whole board takes a minute)"""
        sel = lambda o: not nets or o['net'] in nets  # noqa: E731
        while True:
            M = self.model()
            M = dict(M, pads=[p for p in M['pads'] if sel(p)], tracks=[t for t in M['tracks'] if sel(t)], vias=[v for v in M['vias'] if sel(v)])
            dt, dv, _, _ = PS.analyse(M)
            kt, kv = {JL.tk(t) for t in dt}, {JL.vk(v) for v in dv}
            n = len(self.tr) + len(self.vi)
            self.tr = [t for t in self.tr if JL.tk(t) not in kt]
            self.vi = [v for v in self.vi if JL.vk(v) not in kv]
            if n == len(self.tr) + len(self.vi):
                return

    def plan(self, ack=()):
        base = L.load_base()
        kt, kv = {JL.tk(t) for t in self.tr}, {JL.vk(v) for v in self.vi}
        P = {'moves': [], 'remove': [t for t in base['tracks'] if JL.tk(t) not in kt], 'remove_vias': [v for v in base['vias'] if JL.vk(v) not in kv],
             'tracks': self.nt, 'vias': self.nv}
        if ack:
            P['pin_ack'] = list(ack)
        return P

    # ---- search: net from pad / island a to pad b
    def search(self, net, src, dst, win, layers=None, commit=True, cost=None, w=None, clear=0.10, margin=None, keepout=()):
        """src / dst: list of ('pad', ref, pad) or ('pt', layer, x, y); win (x0, y0, x1, y1) mm.  Returns (length, via objects,
        text) or None (self.why).  clear: clearance aimed at (0.10 = the study's aim; 0.09 = the rule).  cost: mm per via kind
        (stack_top / stack_bot = 2 lasers each, buried, through; >= 900 forbids).  layers: {layer: length multiplier}.
        keepout: [(layer | None, x0, y0, x1, y1)]."""
        R.CLEAR = clear
        R.MARGIN = MARGIN if margin is None else margin
        for k, v in (cost or COST).items():
            R.VIA_COST[k] = v
        M = self.model()
        bd = R.Board(M)
        bd.nid.setdefault(net, len(bd.nid) + 1)
        bd.net_by_nid = {i: n for n, i in bd.nid.items()}
        rr = R.Router(bd, 1)
        G = R.G
        wi = (int(win[1] / G), min(bd.H, int(win[3] / G) + 1), int(win[0] / G), min(bd.W, int(win[2] / G) + 1))

        def mask(items):
            ids, out = [], {}
            for it in items:
                if it[0] == 'pad':
                    ids += [i for i, p in enumerate(M['pads']) if p['ref'] == it[1] and p['pad'] == it[2]]
            out = R.island_mask(bd, M, {'pads': ids, 'tracks': [], 'vias': []}, wi)
            if any(it[0] == 'pad' for it in items):        # pads: centre cells only -> tracks end on pad centres
                for l in out:
                    out[l][:] = False
                for i in ids:
                    p = M['pads'][i]
                    for l in p['layers']:
                        if l in out:
                            out[l][int(round(p['y'] / G)) - wi[0], int(round(p['x'] / G)) - wi[2]] = True
            for it in items:
                if it[0] == 'pt':
                    a = out.setdefault(it[1], np.zeros((wi[1] - wi[0], wi[3] - wi[2]), bool))
                    a[int(round(it[3] / G)) - wi[0], int(round(it[2] / G)) - wi[2]] = True
            return out
        r = F.route(rr, net, mask(src), mask(dst), wi, layer_mult=layers, keepout=keepout)
        self.why, self.rr = rr.why, rr
        R.CLEAR = 0.09
        if not r:
            return None
        path = r[0]
        segs, vias, cur = [], [], [path[0]]
        for q in path[1:]:
            if q[3]:
                vias.append((q[3], q[1], q[2]))
                segs.append(cur)
                cur = [q]
            else:
                cur.append(q)
        segs.append(cur)
        snap = [M['pads'][i] for it in src + dst if it[0] == 'pad' for i, p in enumerate(M['pads']) if p['ref'] == it[1] and p['pad'] == it[2]]
        ln, desc, adds = 0.0, [], []
        for s in segs:
            l = s[0][0]
            pts = self.clean(rr, net, l, [(q[1], q[2]) for q in s])
            for e in (0, -1):                                # exact pad centre
                for p in snap:
                    if 0 < math.hypot(p['x'] - pts[e][0], p['y'] - pts[e][1]) < G and l in p['layers']:
                        pts[e] = (p['x'], p['y'])
                        if len(pts) > 2:                     # keep the neighbour octilinear: slide it along
                            k = 1 if e == 0 else -2
                            (ax, ay), (bx, by) = pts[e], pts[k]
                            if abs(bx - ax) < G and abs(by - ay) > G:
                                pts[k] = (ax, by)
                            elif abs(by - ay) < G and abs(bx - ax) > G:
                                pts[k] = (bx, ay)
            adds.append((l, pts))
            d = sum(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(pts, pts[1:]))
            ln += d
            desc.append('%s %s' % (l[:3], ' '.join('%.3f,%.3f' % p for p in pts)))
        for k, q in enumerate(vias):
            desc.insert(2 * k + 1, '<%s>' % q[0])
        if commit:
            for l, pts in adds:
                self.line(net, l, *pts, w=w or R.width(net, l))
            for kind, x, y in vias:
                for fr, to, s, h in R.VIAS[kind][0]:
                    v = {'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': fr, 'to': to}
                    if v not in self.nv:
                        self.nv.append(v)
        return round(ln, 2), sum(len(R.VIAS[k[0]][0]) for k in vias), ' '.join(desc)

    def clean(self, rr, net, l, pts):
        """fewest-segment 0/45/90 polyline through the free field: greedy farthest octilinear dogleg"""
        out, i = [pts[0]], 0
        c = pts
        while i < len(c) - 1:
            best = None
            for j in range(len(c) - 1, i, -1):
                a, b = c[i], c[j]
                dx, dy = b[0] - a[0], b[1] - a[1]
                ax, ay = abs(dx), abs(dy)
                m = min(ax, ay)
                sx, sy = math.copysign(1, dx), math.copysign(1, dy)
                cand = [[a, b]] if m < 1e-9 or abs(ax - ay) < 1e-9 else []
                k1 = (a[0] + sx * m, a[1] + sy * m)
                k2 = (b[0] - sx * m, b[1] - sy * m)
                cand = cand or [[a, k1, b], [a, k2, b]]
                for q in cand:
                    if all(rr.line_free(net, l, u, v) for u, v in zip(q, q[1:])):
                        best = (j, q)
                        break
                if best:
                    break
            if not best:
                j = i + 1
                best = (j, [c[i], c[j]])
            out += best[1][1:]
            i = best[0]
        return rr.merge(out) if len(out) > 1 else out
