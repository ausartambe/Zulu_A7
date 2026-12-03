"""Verifier round 2 (hole B), own geometry + model library. Board-relative mm, y up. Read-only on every input."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import json
import math
import os

HB = _ASAR + 'Rev_2/tools/route/mount_fix/holeB'
REV = {
    2: dict(base=_ASAR + 'Rev_2/tools/route/mount_fix/model_base.json',
            pcb=_ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc',
            d=HB, comps=_ASAR + 'Rev_2/tools/route/body_gate/comps.json'),
    1: dict(base=_ASAR + 'Rev_1/tools/route/mount_fix/model_base.json',
            pcb=_ASAR + 'Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc',
            d=HB + '/rev1', comps=_ASAR + 'Rev_1/tools/route/body_gate/comps.json'),
}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
SH = {'Top Layer': 'Top', 'L2-GND': 'L2', 'L3-SIG': 'L3', 'L4-SIG': 'L4', 'L5-VCC3V3': 'L5', 'Bottom Layer': 'Bot'}
HOLE_B = (2.54, 20.32)
HOLES = [(2.54, 2.54), (2.54, 20.32), (48.26, 2.54), (48.26, 20.32)]


def jl(p):
    return json.load(open(p))


# ------------------------------------------------------------------ primitive geometry
def ps(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def seg_x(a, b, c, d):
    d1, d2, d3, d4 = _cross(c, d, a), _cross(c, d, b), _cross(a, b, c), _cross(a, b, d)
    return d1 * d2 < 0 and d3 * d4 < 0


def ss(a, b, c, d):
    if seg_x(a, b, c, d):
        return 0.0
    return min(ps(*a, *c, *d), ps(*b, *c, *d), ps(*c, *a, *b), ps(*d, *a, *b))


def pip(pt, poly):
    x, y = pt
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


class S:
    """A copper (or ink / body) shape: core = point, segment or polygon, inflated by r."""
    __slots__ = ('gk', 'pts', 'r', 'meta', 'bb')

    def __init__(self, pts, r, **meta):
        self.pts = [tuple(p) for p in pts]
        self.r = r
        self.gk = 'pt' if len(self.pts) == 1 else 'seg' if len(self.pts) == 2 else 'poly'
        self.meta = meta
        xs = [p[0] for p in self.pts]
        ys = [p[1] for p in self.pts]
        self.bb = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)

    def edges(self):
        P = self.pts
        if self.gk == 'pt':
            return [(P[0], P[0])]
        if self.gk == 'seg':
            return [(P[0], P[1])]
        return [(P[i], P[(i + 1) % len(P)]) for i in range(len(P))]

    def __getattr__(self, k):
        try:
            return self.meta[k]
        except KeyError:
            raise AttributeError(k)


def core_dist(A, B):
    if A.gk == 'poly' and any(pip(p, A.pts) for p in B.pts):
        return 0.0
    if B.gk == 'poly' and any(pip(p, B.pts) for p in A.pts):
        return 0.0
    return min(ss(a, b, c, d) for a, b in A.edges() for c, d in B.edges())


def dist(A, B):
    """edge-to-edge distance; <= 0 means touching / overlapping."""
    return core_dist(A, B) - A.r - B.r


def bbgap(A, B):
    dx = max(A.bb[0] - B.bb[2], B.bb[0] - A.bb[2], 0)
    dy = max(A.bb[1] - B.bb[3], B.bb[1] - A.bb[3], 0)
    return math.hypot(dx, dy)


def pt_dist(x, y, A):
    """distance from a point to the copper of A (<=0 inside)."""
    P = S([(x, y)], 0.0)
    return dist(P, A)


def rect_pts(cx, cy, w, h, grow=0.0):
    a, b = w / 2 + grow, h / 2 + grow
    return [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b)]


# ------------------------------------------------------------------ model -> shapes
def pad_shapes(p, grow=0.0):
    """one shape per copper layer of a model pad (bounding box for rect; circle for circle)."""
    out = []
    layers = p['layers'] if p['layers'] else ([] if not p['drill'] else STACK)
    for L in layers:
        if p['shape'] == 'circle':
            s = S([(p['x'], p['y'])], min(p['w'], p['h']) / 2 + grow)
        else:
            s = S(rect_pts(p['x'], p['y'], p['w'], p['h'], grow), 0.0)
        s.meta.update(kind='pad', layer=L, net=p['net'], ref=p['ref'], pad=p['pad'], o=p,
                      desc='pad %s-%s %s %s' % (p['ref'], p['pad'], p['net'] or '-', SH[L]))
        out.append(s)
    return out


def track_shape(t):
    s = S([(t['x1'], t['y1']), (t['x2'], t['y2'])], t['w'] / 2)
    s.meta.update(kind='track', layer=t['layer'], net=t['net'], o=t,
                  desc='track %s %s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (t['net'], SH[t['layer']], t['x1'], t['y1'], t['x2'], t['y2'], t['w']))
    return s


def via_shapes(v):
    out = []
    for L in v['span']:
        s = S([(v['x'], v['y'])], v['size'] / 2)
        s.meta.update(kind='via', layer=L, net=v['net'], o=v,
                      desc='via %s (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'], SH[v['span'][0]], SH[v['span'][-1]]))
        out.append(s)
    return out


def shapes(M):
    out = []
    for p in M['pads']:
        out += pad_shapes(p)
    for t in M['tracks']:
        out.append(track_shape(t))
    for v in M['vias']:
        out += via_shapes(v)
    return out


class Grid:
    def __init__(self, objs, cell=0.5):
        self.c = cell
        self.g = {}
        for o in objs:
            for k in self._keys(o.bb):
                self.g.setdefault(k, []).append(o)

    def _keys(self, bb):
        c = self.c
        for i in range(int(math.floor(bb[0] / c)), int(math.floor(bb[2] / c)) + 1):
            for j in range(int(math.floor(bb[1] / c)), int(math.floor(bb[3] / c)) + 1):
                yield (i, j)

    def near(self, o, R):
        bb = (o.bb[0] - R, o.bb[1] - R, o.bb[2] + R, o.bb[3] + R)
        seen = set()
        for k in self._keys(bb):
            for x in self.g.get(k, ()):
                if id(x) not in seen:
                    seen.add(id(x))
                    yield x


def key_t(t):
    return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted([(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))])))


def key_v(v):
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), tuple(v['span']))


def vtype(v):
    return (round(v['size'], 4), round(v['hole'], 4), v['span'][0], v['span'][-1])
