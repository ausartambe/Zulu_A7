"""final_check geometry: capsules (tracks, vias, round pads) and convex polygons (rect pads, body boxes), with exact
analytic distances. Rect pads are their full rectangle (rounded corners ignored), so copper is over-estimated:
clearances and keepout radii computed here are conservative (never larger than the true value)."""
import math


def ps(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def seg_inter(a, b, c, d):
    d1, d2, d3, d4 = _cross(c, d, a), _cross(c, d, b), _cross(a, b, c), _cross(a, b, d)
    return d1 * d2 < 0 and d3 * d4 < 0


def ss(a, b, c, d):
    if seg_inter(a, b, c, d):
        return 0.0
    return min(ps(a[0], a[1], c[0], c[1], d[0], d[1]), ps(b[0], b[1], c[0], c[1], d[0], d[1]),
               ps(c[0], c[1], a[0], a[1], b[0], b[1]), ps(d[0], d[1], a[0], a[1], b[0], b[1]))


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


class Cap:
    """segment a-b grown by r (a == b: a disc)"""
    def __init__(self, a, b, r):
        self.a, self.b, self.r = tuple(a), tuple(b), r
        self.bb = (min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r)


class Poly:
    """convex polygon (list of points), optionally grown by r"""
    def __init__(self, pts, r=0.0):
        self.p, self.r = [tuple(q) for q in pts], r
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        self.bb = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)

    def edges(self):
        n = len(self.p)
        return [(self.p[i], self.p[(i + 1) % n]) for i in range(n)]


def dist(A, B):
    """edge-to-edge distance; <= 0 means touching/overlapping (overlap depth not measured: returns -1e-9 or less)"""
    if isinstance(A, Poly) and isinstance(B, Cap):
        A, B = B, A
    if isinstance(A, Cap) and isinstance(B, Cap):
        return ss(A.a, A.b, B.a, B.b) - A.r - B.r
    if isinstance(A, Cap):
        if pip(A.a, B.p) or pip(A.b, B.p):
            return -1.0
        return min(ss(A.a, A.b, p, q) for p, q in B.edges()) - A.r - B.r
    for q in A.p:
        if pip(q, B.p):
            return -1.0
    for q in B.p:
        if pip(q, A.p):
            return -1.0
    return min(ss(p, q, c, d) for p, q in A.edges() for c, d in B.edges()) - A.r - B.r


def rect(cx, cy, w, h, rot=0.0, grow=0.0):
    w, h = w / 2 + grow, h / 2 + grow
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]


def pad_shape(x, y, w, h, shape, rot, grow=0.0):
    """Altium pad: shape 1 round/obround (capsule), anything else a rectangle (round-rect corners ignored)"""
    if shape == 1:
        r = min(w, h) / 2
        L = (max(w, h) - min(w, h)) / 2
        ang = rot if w >= h else rot + 90
        dx, dy = L * math.cos(math.radians(ang)), L * math.sin(math.radians(ang))
        return Cap((x - dx, y - dy), (x + dx, y + dy), r + grow)
    return Poly(rect(x, y, w, h, rot, grow))


def bbox_gap(a, b):
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])


def point_dist(px, py, S):
    return dist(Cap((px, py), (px, py), 0.0), S)
