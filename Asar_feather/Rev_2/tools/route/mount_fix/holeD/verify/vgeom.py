"""Verifier's own geometry (hole D check, 2026-12-02).  Board-relative mm, y up.

Shapes: ('cap', ax, ay, bx, by, r)  -- a track / via land / round pad (segment swept by r)
        ('box', x0, y0, x1, y1)    -- an axis-aligned rectangle (router-model pads are bounding boxes)
dist(A, B) = edge-to-edge gap, <= 0 when touching / overlapping (overlap depth is not computed, 0 or -1 returned).
"""
import math

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def pseg(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L))
    return math.hypot(px - ax - t * vx, py - ay - t * vy)


def _orient(ax, ay, bx, by, cx, cy):
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def segs_cross(a, b, c, d):
    d1 = _orient(*c, *d, *a); d2 = _orient(*c, *d, *b)
    d3 = _orient(*a, *b, *c); d4 = _orient(*a, *b, *d)
    return d1 * d2 < 0 and d3 * d4 < 0


def segseg(a, b, c, d):
    if segs_cross(a, b, c, d):
        return 0.0
    return min(pseg(*a, *c, *d), pseg(*b, *c, *d), pseg(*c, *a, *b), pseg(*d, *a, *b))


def in_box(px, py, B):
    return B[1] <= px <= B[3] and B[2] <= py <= B[4]


def box_edges(B):
    _, x0, y0, x1, y1 = B
    return [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]


def seg_box(a, b, B):
    if in_box(*a, B) or in_box(*b, B):
        return 0.0
    return min(segseg(a, b, p, q) for p, q in box_edges(B))


def dist(A, B):
    if A[0] == 'box' and B[0] == 'cap':
        A, B = B, A
    if A[0] == 'cap' and B[0] == 'cap':
        return segseg((A[1], A[2]), (A[3], A[4]), (B[1], B[2]), (B[3], B[4])) - A[5] - B[5]
    if A[0] == 'cap':
        return seg_box((A[1], A[2]), (A[3], A[4]), B) - A[5]
    dx = max(A[1] - B[3], B[1] - A[3])
    dy = max(A[2] - B[4], B[2] - A[4])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def point_dist(px, py, S):
    """distance from a point to the nearest point of shape S (0 inside)"""
    if S[0] == 'cap':
        return max(0.0, pseg(px, py, S[1], S[2], S[3], S[4]) - S[5])
    dx = max(S[1] - px, 0, px - S[3])
    dy = max(S[2] - py, 0, py - S[4])
    return math.hypot(dx, dy)


def bbox(S):
    if S[0] == 'cap':
        return (min(S[1], S[3]) - S[5], min(S[2], S[4]) - S[5], max(S[1], S[3]) + S[5], max(S[2], S[4]) + S[5])
    return S[1:5]


def grow(S, g):
    if S[0] == 'cap':
        return ('cap', S[1], S[2], S[3], S[4], S[5] + g)
    return ('box', S[1] - g, S[2] - g, S[3] + g, S[4] + g)


def pad_shape(p, dx=0.0, dy=0.0):
    x, y = p['x'] + dx, p['y'] + dy
    if p['shape'] == 'circle':
        return ('cap', x, y, x, y, p['w'] / 2)
    return ('box', x - p['w'] / 2, y - p['h'] / 2, x + p['w'] / 2, y + p['h'] / 2)


def track_shape(t):
    return ('cap', t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2)


def via_shape(v):
    return ('cap', v['x'], v['y'], v['x'], v['y'], v['size'] / 2)


def objects(M):
    """every copper object of a router model, one entry per (object, layer)"""
    out = []
    for i, p in enumerate(M['pads']):
        if not p['layers']:
            continue          # NPTH: handled as a hole
        for L in p['layers']:
            out.append(dict(kind='pad', id=('pad', i), layer=L, net=p['net'], shape=pad_shape(p),
                            desc='pad %s-%s [%s] %s' % (p['ref'], p['pad'], p['net'], L), ref=p['ref'], pad=p['pad']))
    for i, t in enumerate(M['tracks']):
        out.append(dict(kind='track', id=('track', i), layer=t['layer'], net=t['net'], shape=track_shape(t),
                        desc='track [%s] %s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (t['net'], t['layer'], t['x1'], t['y1'],
                                                                             t['x2'], t['y2'], t['w'])))
    for i, v in enumerate(M['vias']):
        for L in v['span']:
            out.append(dict(kind='via', id=('via', i), layer=L, net=v['net'], shape=via_shape(v),
                            desc='via [%s] (%.4f,%.4f) %.2f/%.2f %s..%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'],
                                                                         v['span'][0], v['span'][-1])))
    return out


class Grid:
    def __init__(self, objs, cell=0.5):
        self.c = cell
        self.g = {}
        for k, o in enumerate(objs):
            x0, y0, x1, y1 = bbox(o['shape'])
            for i in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                for j in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                    self.g.setdefault((o['layer'], i, j), []).append(k)

    def near(self, layer, bb, margin):
        c = self.c
        out = set()
        for i in range(int(math.floor((bb[0] - margin) / c)), int(math.floor((bb[2] + margin) / c)) + 1):
            for j in range(int(math.floor((bb[1] - margin) / c)), int(math.floor((bb[3] + margin) / c)) + 1):
                out.update(self.g.get((layer, i, j), ()))
        return out
