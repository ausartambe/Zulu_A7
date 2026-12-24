"""Turn a route.py result into clean 45-degree copper:  python -B C/clean.py CONFIG ROUTES.json OUT.json

Every run between two fixed points (via, pad, tail, junction) is redrawn as the cheapest chain of 45-degree segments through points of
the routed path, checked exactly against all foreign copper: length + a price per corner, no corner sharper than 135 degrees where
that is possible.  Repeated over all nets until nothing gets shorter.  First with 0.10 clearance, 0.09 where 0.10 does not fit."""
import json
import math
import os
import sys
sys.dont_write_bytecode = True
ME = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
H = os.path.dirname(ME)
sys.path[:0] = [ME, H, H + '/lib']
import numpy as np  # noqa: E402
import make_plan as MP  # noqa: E402
import geo as G  # noqa: E402
import router_c as RC  # noqa: E402
import configs  # noqa: E402

W0 = RC.W0
CORNER, SHARP, TEE = 0.12, 0.6, 0.5


class Shapes:
    """foreign copper of one net on one layer as boxes with radius and as segments with radius: exact segment distance, vectorised"""

    def __init__(self, seg, box):
        self.s = np.array(seg, float).reshape(-1, 6)                     # x1 y1 x2 y2 radius need
        self.b = np.array(box, float).reshape(-1, 5)                     # x0 y0 x1 y1 need

    @staticmethod
    def seg_pts(ax, ay, bx, by, px, py):
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = np.where(L2 > 0, np.clip(((px - ax) * dx + (py - ay) * dy) / np.where(L2 > 0, L2, 1), 0, 1), 0)
        return np.hypot(px - ax - t * dx, py - ay - t * dy)

    def ok(self, p, q, r, soft):
        """segment p-q of half width r keeps 'need + soft' from everything"""
        s = self.s
        if len(s):
            lo, hi = np.minimum(p, q) - r - 0.4, np.maximum(p, q) + r + 0.4
            m = (np.maximum(s[:, 0], s[:, 2]) + s[:, 4] >= lo[0]) & (np.minimum(s[:, 0], s[:, 2]) - s[:, 4] <= hi[0]) & \
                (np.maximum(s[:, 1], s[:, 3]) + s[:, 4] >= lo[1]) & (np.minimum(s[:, 1], s[:, 3]) - s[:, 4] <= hi[1])
            s = s[m]
        if len(s):
            d = np.minimum.reduce([self.seg_pts(p[0], p[1], q[0], q[1], s[:, 0], s[:, 1]), self.seg_pts(p[0], p[1], q[0], q[1], s[:, 2], s[:, 3]),
                                   self.seg_pts(s[:, 0], s[:, 1], s[:, 2], s[:, 3], p[0], p[1]), self.seg_pts(s[:, 0], s[:, 1], s[:, 2], s[:, 3], q[0], q[1])])
            c = lambda ax, ay, bx, by, cx, cy: (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            x = (c(p[0], p[1], q[0], q[1], s[:, 0], s[:, 1]) * c(p[0], p[1], q[0], q[1], s[:, 2], s[:, 3]) < 0) & \
                (c(s[:, 0], s[:, 1], s[:, 2], s[:, 3], p[0], p[1]) * c(s[:, 0], s[:, 1], s[:, 2], s[:, 3], q[0], q[1]) < 0)
            d[x] = 0
            if (d - s[:, 4] - r < s[:, 5] + soft - 1e-6).any():
                return False
        for b in self.b:
            if max(p[0], q[0]) < b[0] - 0.4 or min(p[0], q[0]) > b[2] + 0.4 or max(p[1], q[1]) < b[1] - 0.4 or min(p[1], q[1]) > b[3] + 0.4:
                continue
            if G.C.pad_seg(G.box_pad(b[:4]), (p[0], p[1], q[0], q[1])) - r < b[4] + soft - 1e-6:
                return False
        return True


def shapes(M, net, layer, ko, routes):
    seg, box = [], []
    for k, o in G.objs(M):
        if (o['net'] == net and net) or layer not in G.layers_of(k, o):
            continue
        need = max(G.R.clearance(o['net'], layer), G.R.clearance(net, layer))
        if k == 't':
            seg.append((o['x1'], o['y1'], o['x2'], o['y2'], o['w'] / 2, need))
        elif k == 'v':
            seg.append((o['x'], o['y'], o['x'], o['y'], o['size'] / 2, need))
        elif G.C.pad_round(o):
            seg.append((o['x'], o['y'], o['x'], o['y'], min(o['w'], o['h']) / 2, need))
        else:
            box.append(G.pbox(o) + (need,))
    for m, r in routes.items():
        if m == net:
            continue
        for l, pts in r['runs']:
            if RC.LAY[l] == layer:
                seg += [(a[0], a[1], b[0], b[1], W0 / 2, 0.09) for a, b in zip(pts, pts[1:])]
        for v, x, y in r['via']:
            if layer in RC.SPAN[v]:
                seg.append((x, y, x, y, RC.LAND[v], 0.09))
    if layer == 'Top Layer':
        box += [tuple(b) + (0.09,) for b in ko]
    return Shapes(seg, box)


def octi(a, b):
    """the one or two 45-degree chains between two points"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ax, ay = abs(dx), abs(dy)
    if ax < 1e-9 or ay < 1e-9 or abs(ax - ay) < 1e-6:
        return [[a, b]]
    m = min(ax, ay)
    sx, sy = math.copysign(m, dx), math.copysign(m, dy)
    r = lambda p: (round(p[0], 4), round(p[1], 4))
    return [[a, r((a[0] + sx, a[1] + sy)), b], [a, r((b[0] - sx, b[1] - sy)), b]]


def direction(a, b):
    return int(round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) / 45.0)) % 8


def redraw(pts, sh, soft, at0=(), at1=()):
    """cheapest 45-degree chain through a subset of the path's own points (state = point and incoming direction)"""
    P = [pts[0]]
    for a, b in zip(pts, pts[1:]):                                        # corners plus points every 0.35 mm
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.35))
        for k in range(1, n + 1):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            q = (round(round(x / 0.025) * 0.025, 4), round(round(y / 0.025) * 0.025, 4)) if k < n else b
            if q != P[-1]:
                P.append(q)
    N = len(P)
    best = {(0, None): (0.0, None, None)}
    by = [dict() for _ in range(N)]
    by[0][None] = (0.0, None)
    memo = {}

    def ok(a, b):
        if (a, b) not in memo:
            memo[(a, b)] = sh.ok(np.array(a), np.array(b), W0 / 2, soft)
        return memo[(a, b)]
    for i in range(N):
        if not by[i]:
            continue
        for j in range(i + 1, N):
            for ch in octi(P[i], P[j]):
                if any(a == b for a, b in zip(ch, ch[1:])) or not all(ok(a, b) for a, b in zip(ch, ch[1:])):
                    continue
                ds = [direction(a, b) for a, b in zip(ch, ch[1:])]
                ln = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(ch, ch[1:]))
                for d0, (c0, _) in list(by[i].items()):
                    c = c0 + ln
                    seq = ([d0] if d0 is not None else []) + ds
                    if i == 0:
                        c += sum(TEE for a in at0 if min((ds[0] - a) % 8, (a - ds[0]) % 8) < 2)
                    if j == N - 1:
                        c += sum(TEE for a in at1 if min((ds[-1] + 4 - a) % 8, (a - ds[-1] - 4) % 8) < 2)
                    for u, v in zip(seq, seq[1:]):
                        t = min((u - v) % 8, (v - u) % 8)
                        c += 0 if t == 0 else CORNER if t == 1 else SHARP if t == 2 else 9
                    e = by[j].get(ds[-1])
                    if e is None or c < e[0] - 1e-9:
                        by[j][ds[-1]] = (c, (i, d0, ch))
    if not by[N - 1]:
        return None, None
    d, (c, back) = min(by[N - 1].items(), key=lambda q: q[1][0])
    out = []
    while back:
        i, d0, ch = back
        out = ch[:-1] + out
        c_, back = by[i][d0]
    out.append(P[-1])
    q = [out[0]]
    for a, b, e in zip(out, out[1:], out[2:]):
        if direction(a, b) != direction(b, e):
            q.append(b)
    q.append(out[-1])
    return q, c


def split(route):
    """legs -> runs between fixed points: junctions of later legs cut the earlier runs"""
    legs = [[(l, [tuple(p) for p in pts]) for l, pts in leg] for leg in route['legs']]
    runs = []
    for leg in legs:
        for l, pts in leg:
            for k, (m, q) in enumerate(list(runs)):
                if m != l:
                    continue
                for end in (pts[0], pts[-1]):
                    for a, b in zip(q, q[1:]):
                        if G.C.seg_dist(a[0], a[1], b[0], b[1], end[0], end[1]) < 1e-6 and end not in (q[0], q[-1]):
                            i = q.index(a)
                            u = q[:i + 1] + ([end] if end != a else [])
                            v = [end] + q[i + 1:]
                            runs[k] = (m, u)
                            runs.append((m, v))
                            q = u
                            break
            if len(pts) > 1:
                runs.append((l, pts))
    return runs


def away(runs, k, base):
    """directions in which the other copper of the net leaves the two ends of run k on its layer"""
    l, pts = runs[k]
    out = []
    for e in (pts[0], pts[-1]):
        d = []
        for m, (l2, q) in enumerate(runs):
            if m != k and l2 == l:
                d += [direction(q[0], q[1])] if q[0] == e else []
                d += [direction(q[-1], q[-2])] if q[-1] == e else []
        for t in base:
            if t['layer'] == RC.LAY[l]:
                a, b = (t['x1'], t['y1']), (t['x2'], t['y2'])
                d += [direction(a, b)] if math.dist(a, e) < 0.01 else [direction(b, a)] if math.dist(b, e) < 0.01 else []
        out.append(d)
    return out


def main():
    cf = configs.CONFIGS[sys.argv[1]]
    with open(sys.argv[2]) as f:
        J = json.load(f)
    rt, rv, at, av, B = MP.compose(cf['drop'], cf.get('keep', ()), cf.get('tracks', ()), cf.get('vias', ()))
    M = MP.model(rt, rv, at, av)
    R = {n: {'runs': split(r), 'via': [tuple(v) for v in r['via']]} for n, r in J['routes'].items()}
    ln = lambda: sum(math.hypot(b[0] - a[0], b[1] - a[1]) for r in R.values() for _, p in r['runs'] for a, b in zip(p, p[1:]))
    nc = lambda: sum(len(p) - 2 for r in R.values() for _, p in r['runs'])
    print('before %.2f mm, %d corners' % (ln(), nc()))
    for rnd in range(4):
        for n, r in R.items():
            for k, (l, pts) in enumerate(r['runs']):
                sh = shapes(M, n, RC.LAY[l], B['ko'], R)
                a0, a1 = away(r['runs'], k, [t for t in M['tracks'] if t['net'] == n])
                for soft in (0.0105, 0.0):
                    q, c = redraw(pts, sh, soft, a0, a1)
                    if q:
                        break
                if q is None:
                    print('  %s %s run %s..%s cannot be redrawn' % (n, RC.LAY[l], pts[0], pts[-1]))
                else:
                    r['runs'][k] = (l, q)
        print('round %d: %.2f mm, %d corners' % (rnd, ln(), nc()), flush=True)
    tracks, vias = [], []
    import power as PW
    for n, r in R.items():
        for l, pts in r['runs']:
            tracks += PW.T(n, RC.LAY[l], W0, *pts)
        for v, x, y in r['via']:
            s = RC.SPAN[v]
            vias += PW.through(n, x, y) if v == 'thr' else PW.stack(n, x, y, s[0], s[-1])
    with open(sys.argv[3], 'w', newline='\n') as f:
        json.dump({'tracks': tracks, 'vias': vias}, f, indent=0)


if __name__ == '__main__':
    main()
