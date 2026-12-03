"""Verifier's own 2-D geometry: capsules (tracks, via lands, circles) and polygons with holes (pads, pours, bodies).
dist(A, B) is the edge-to-edge gap in mm; <= 0 means touching or overlapping (overlap returns a negative number,
-depth where cheap to get, else -1e-3)."""
import math


def ps(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)


def _o(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segx(a, b, c, d):
    d1, d2, d3, d4 = _o(c, d, a), _o(c, d, b), _o(a, b, c), _o(a, b, d)
    return d1 * d2 < 0 and d3 * d4 < 0


def ss(a, b, c, d):
    if segx(a, b, c, d):
        return 0.0
    return min(ps(a[0], a[1], c[0], c[1], d[0], d[1]), ps(b[0], b[1], c[0], c[1], d[0], d[1]),
               ps(c[0], c[1], a[0], a[1], b[0], b[1]), ps(d[0], d[1], a[0], a[1], b[0], b[1]))


def pip_ring(pt, ring):
    x, y = pt
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


class Cap:
    def __init__(self, a, b, r, **kw):
        self.a = (float(a[0]), float(a[1]))
        self.b = (float(b[0]), float(b[1]))
        self.r = float(r)
        self.__dict__.update(kw)
        self.bb = (min(self.a[0], self.b[0]) - r, min(self.a[1], self.b[1]) - r,
                   max(self.a[0], self.b[0]) + r, max(self.a[1], self.b[1]) + r)

    def moved(self, f, **kw):
        d = dict(self.__dict__)
        for k in ('a', 'b', 'r', 'bb'):
            d.pop(k)
        d.update(kw)
        return Cap(f(self.a), f(self.b), self.r, **d)


class Poly:
    """One outline with optional holes (rings of (x, y)), optionally grown by r (rounded grow)."""

    def __init__(self, outline, holes=(), r=0.0, **kw):
        self.outline = [tuple(map(float, p)) for p in outline]
        self.holes = [[tuple(map(float, p)) for p in h] for h in holes]
        self.r = float(r)
        self.__dict__.update(kw)
        xs = [p[0] for p in self.outline]
        ys = [p[1] for p in self.outline]
        self.bb = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)
        self.edges = []
        for g in [self.outline] + self.holes:
            n = len(g)
            self.edges += [(g[i], g[(i + 1) % n]) for i in range(n)]

    def inside(self, pt):
        if not pip_ring(pt, self.outline):
            return False
        return not any(pip_ring(pt, h) for h in self.holes)

    def moved(self, f, **kw):
        d = dict(self.__dict__)
        for k in ('outline', 'holes', 'r', 'bb', 'edges'):
            d.pop(k)
        d.update(kw)
        return Poly([f(p) for p in self.outline], [[f(p) for p in h] for h in self.holes], self.r, **d)


def bbgap(A, B):
    return max(A.bb[0] - B.bb[2], B.bb[0] - A.bb[2], A.bb[1] - B.bb[3], B.bb[1] - A.bb[3])


def dist(A, B, cap=None):
    """Edge gap; cap: return early (>= cap) when the bounding boxes are already farther apart than cap."""
    if cap is not None:
        g = bbgap(A, B)
        if g > cap:
            return g
    if isinstance(A, Poly) and isinstance(B, Cap):
        A, B = B, A
    if isinstance(A, Cap) and isinstance(B, Cap):
        return ss(A.a, A.b, B.a, B.b) - A.r - B.r
    if isinstance(A, Cap):
        if B.inside(A.a) or B.inside(A.b):
            return -1e-3 - A.r
        d = min(ss(A.a, A.b, p, q) for p, q in B.edges)
        return d - A.r - B.r
    for p in A.outline:
        if B.inside(p):
            return -1e-3
    for p in B.outline:
        if A.inside(p):
            return -1e-3
    d = min(ss(p, q, c, e) for p, q in A.edges for c, e in B.edges)
    return d - A.r - B.r


def point_dist(pt, B):
    return dist(Cap(pt, pt, 0.0), B)


def rect(cx, cy, w, h, grow=0.0):
    w = w / 2 + grow
    h = h / 2 + grow
    return [(cx - w, cy - h), (cx + w, cy - h), (cx + w, cy + h), (cx - w, cy + h)]


def rot_about(o, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))

    def f(p):
        x, y = p[0] - o[0], p[1] - o[1]
        return (o[0] + x * c - y * s, o[1] + x * s + y * c)
    return f


def translate(dx, dy):
    return lambda p: (p[0] + dx, p[1] + dy)


def compose(*fs):
    def f(p):
        for g in fs:
            p = g(p)
        return p
    return f


def grow_poly_rect(P, e):
    """Sharp-corner grow of an axis-aligned-ish convex polygon by e (mask opening model for rectangles):
    offsets every edge outward by e and intersects neighbours.  Works for convex CCW/CW rings."""
    pts = P.outline
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) / 2
    sgn = 1 if area > 0 else -1
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        if L < 1e-9:
            continue
        nx, ny = (y2 - y1) / L * sgn, -(x2 - x1) / L * sgn
        lines.append(((x1 + nx * e, y1 + ny * e), (x2 + nx * e, y2 + ny * e)))
    out = []
    m = len(lines)
    for i in range(m):
        (p1, p2), (p3, p4) = lines[i - 1], lines[i]
        d = (p1[0] - p2[0]) * (p3[1] - p4[1]) - (p1[1] - p2[1]) * (p3[0] - p4[0])
        if abs(d) < 1e-12:
            out.append(p3)
            continue
        t = ((p1[0] - p3[0]) * (p3[1] - p4[1]) - (p1[1] - p3[1]) * (p3[0] - p4[0])) / d
        out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
    d = dict(P.__dict__)
    for k in ('outline', 'holes', 'r', 'bb', 'edges'):
        d.pop(k)
    return Poly(out, [], 0.0, **d)
