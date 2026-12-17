"""First step of the search for the signals of plan B: negotiated-congestion A* (PathFinder) on a 0.05 mm grid, layers Top / L3 / L4 /
Bottom, exact geometry for the obstacles.  It only proposes; signals.py holds the final lines.
python -B route.py --out OUT.json [--iters N] [--stub F] [--order NET,NET,...]     nets, pins and ripped base copper: nets.py"""
import heapq
import json
import math
import os
import sys
import time

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
MX = os.path.dirname(HERE)
for p in (HERE, MX, MX + '/lib'):
    sys.path.insert(0, p)
import build as BLD  # noqa: E402
import geo as G  # noqa: E402
import power as W  # noqa: E402

X0, Y0, X1, Y1, S = 0.0, 3.9, 18.2, 21.8, 0.05
NX, NY = int(round((X1 - X0) / S)) + 1, int(round((Y1 - Y0) / S)) + 1
RL = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
WT = 0.0762
TRK = 0.10 + WT / 2                                                  # centre line to foreign copper
VIAT = {(0, 1): (('Top Layer', 'L2-GND', 'L3-SIG'), 0.15), (1, 2): (('L3-SIG', 'L4-SIG'), 0.135),
        (2, 3): (('L4-SIG', 'L5-VCC3V3', 'Bottom Layer'), 0.15)}
XX, YY = np.meshgrid(X0 + S * np.arange(NX), Y0 + S * np.arange(NY))
INF = 1e9
VB = {(0, 1): 1.5, (1, 2): 1.5, (2, 3): 1.5}                       # price of a layer change, mm
SLACK, STUB = 6.0, 1.6                                               # extra mm searched for a pull-up branch, price of branch copper


def inwin(k, o, m=0.6):
    b = G.bbox(k, o)
    return b[0] < X1 + m and b[2] > X0 - m and b[1] < Y1 + m and b[3] > Y0 - m


def dist(k, o, XX=XX, YY=YY):
    if k == 't':
        x1, y1, x2, y2 = G.seg(o)
        dx, dy = x2 - x1, y2 - y1
        L = dx * dx + dy * dy
        t = 0 if L == 0 else np.clip(((XX - x1) * dx + (YY - y1) * dy) / L, 0, 1)
        return np.hypot(XX - x1 - t * dx, YY - y1 - t * dy) - o['w'] / 2
    if k == 'v':
        return np.hypot(XX - o['x'], YY - o['y']) - o['size'] / 2
    if G.C.pad_round(o):
        return np.hypot(XX - o['x'], YY - o['y']) - min(o['w'], o['h']) / 2
    return np.hypot(np.maximum(np.abs(XX - o['x']) - o['w'] / 2, 0), np.maximum(np.abs(YY - o['y']) - o['h'] / 2, 0))


def paint(F, k, o, reach=0.45):
    """lower the distance fields F[layer] by one object, only in its neighbourhood"""
    b = G.bbox(k, o)
    i0, i1 = max(0, int((b[0] - reach - X0) / S)), min(NX, int((b[2] + reach - X0) / S) + 2)
    j0, j1 = max(0, int((b[1] - reach - Y0) / S)), min(NY, int((b[3] + reach - Y0) / S) + 2)
    if i0 >= i1 or j0 >= j1:
        return
    d = dist(k, o, XX[j0:j1, i0:i1], YY[j0:j1, i0:i1])
    for l in G.layers_of(k, o):
        a = F[l][j0:j1, i0:i1]
        np.minimum(a, d, out=a)


def fields():
    return {l: np.full((NY, NX), 9.0, np.float32) for l in G.STACK}


def holes(M):
    """distance to every hole wall, per layer"""
    F = fields()
    for k, o in [('v', v) for v in M['vias']] + [('p', p) for p in M['pads'] if p['drill'] > 0]:
        if inwin(k, o):
            h = {'x': o['x'], 'y': o['y'], 'size': o['hole'] if k == 'v' else o['drill'], 'span': o['span'] if k == 'v' else G.STACK}
            paint(F, 'v', h)
    return F


def nodes(layer, test):
    """flat node numbers on a routing layer (index) where test(x, y) holds"""
    l = RL.index(layer)
    j, i = np.nonzero(test(XX, YY))
    return [l * NX * NY + int(b) * NX + int(a) for a, b in zip(i, j)]


def at_via(x, y, r, *layers):
    return [n for l in layers for n in nodes(l, lambda X, Y: np.hypot(X - x, Y - y) <= r)]


def in_pad(M, ref, pad, inset=0.02):
    p = next(q for q in M['pads'] if (q['ref'], q['pad']) == (ref, pad))
    f = lambda X, Y: (np.abs(X - p['x']) <= p['w'] / 2 - inset) & (np.abs(Y - p['y']) <= p['h'] / 2 - inset)
    if G.C.pad_round(p):
        f = lambda X, Y: np.hypot(X - p['x'], Y - p['y']) <= p['w'] / 2 - 0.05
    return [n for l in RL if l in G.pad_layers(p) for n in nodes(l, f)]


class Grid:
    def __init__(self, M, nets, areas):
        self.M = M
        self.fixed, self.own = fields(), {n: fields() for n in nets}
        for k, o in G.objs(M):
            if inwin(k, o):
                paint(self.own[o['net']] if o.get('net') in nets else self.fixed, k, o)
        for b in areas:
            paint(self.fixed, 'p', dict(G.box_pad(b), net='', layers=['Top Layer'], drill=0.0))
        self.hole = holes(M)
        self.edge = np.minimum(XX, YY)
        self.hist = [np.zeros((NY, NX), np.float32) for _ in RL]
        self.vhist = {k: np.zeros((NY, NX), np.float32) for k in VIAT}

    def blocked(self, net, ends=()):
        loose = np.zeros((NY, NX), bool)                            # round the pins the bare rule (0.09) counts, the base sits there
        for q in ends:
            x, y = xy(q)
            loose |= np.hypot(XX - x, YY - y) < 0.15
        D = {l: np.minimum.reduce([self.fixed[l]] + [f[l] for m, f in self.own.items() if m != net]) for l in G.STACK}
        trk = [(D[l] < np.where(loose, 0.0901 + WT / 2, TRK)) | (self.edge < 0.40 + WT / 2) for l in RL]
        via = {}
        for q, (ls, r) in VIAT.items():
            bad = (self.edge < 0.40 + r)
            for l in ls:
                bad = bad | (D[l] < 0.10 + r) | (self.hole[l] < 0.24 + 0.075)
            via[q] = bad
        return trk, via


def crowded(prev, n, q):
    """would a via at q stand closer than the hole rule to another via of the path that leads to n?"""
    N, k = NX * NY, 0
    while n in prev and k < 12:
        p = prev[n]
        if p // N != n // N and p % N != q and math.hypot(p % N % NX - q % NX, p % N // NX - q // NX) * S < 0.39 - 1e-9:
            return True
        n, k = p, k + 1
    return False


def search(trk, via, src, dst, vcost, tmax=20.0):
    """A* over flat nodes; trk = 4 cost lists (INF blocked), via = {(a, b): cost list}"""
    N = NX * NY
    ds = set(dst)
    xs, ys = [n % N % NX for n in dst], [n % N // NX for n in dst]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    R2 = math.sqrt(2) - 1

    def h(q):
        i, j = q % NX, q // NX
        a = bx0 - i if i < bx0 else i - bx1 if i > bx1 else 0
        b = by0 - j if j < by0 else j - by1 if j > by1 else 0
        return S * (a + R2 * b if a > b else b + R2 * a) * 0.999
    step = [(1, S), (-1, S), (NX, S), (-NX, S), (NX + 1, S * math.sqrt(2)), (NX - 1, S * math.sqrt(2)), (-NX + 1, S * math.sqrt(2)),
            (-NX - 1, S * math.sqrt(2))]
    g, prev, pq = {}, {}, []
    for n in src:
        if trk[n // N][n % N] < INF:
            g[n] = 0.0
            heapq.heappush(pq, (h(n % N), 0.0, n))
    t0, pops, done = time.time(), 0, set()
    while pq:
        f, gn, n = heapq.heappop(pq)
        if n in done:
            continue
        done.add(n)
        if n in ds:
            out = [n]
            while n in prev:
                n = prev[n]
                out.append(n)
            return out[::-1], gn
        pops += 1
        if pops % 20000 == 0 and time.time() - t0 > tmax:
            return None, 'time'
        l, q = divmod(n, N)
        i = q % NX
        C = trk[l]
        for d, c in step:
            r = q + d
            if r < 0 or r >= N or abs(r % NX - i) > 1:
                continue
            w = C[r]
            if w >= INF:
                continue
            m = l * N + r
            ng = gn + c * w
            if ng < g.get(m, 1e18) - 1e-9:
                g[m] = ng
                prev[m] = n
                heapq.heappush(pq, (ng + h(r), ng, m))
        for b in (l - 1, l + 1):
            if 0 <= b < 4:
                w = via[(min(l, b), max(l, b))][q]
                if w >= INF or trk[b][q] >= INF or crowded(prev, n, q):
                    continue
                m = b * N + q
                ng = gn + vcost[(min(l, b), max(l, b))] + w
                if ng < g.get(m, 1e18) - 1e-9:
                    g[m] = ng
                    prev[m] = n
                    heapq.heappush(pq, (ng + h(q), ng, m))
    return None, 'none'


def flood(trk, via, src, vcost, limit):
    """cheapest cost from src to every node up to limit -> (cost, previous node)"""
    N, r2 = NX * NY, math.sqrt(2) * S
    step = [(1, S), (-1, S), (NX, S), (-NX, S), (NX + 1, r2), (NX - 1, r2), (-NX + 1, r2), (-NX - 1, r2)]
    g, prev, pq, done = {}, {}, [], set()
    for n in src:
        if trk[n // N][n % N] < INF:
            g[n] = 0.0
            pq.append((0.0, n))
    heapq.heapify(pq)
    while pq:
        gn, n = heapq.heappop(pq)
        if n in done:
            continue
        if gn > limit:
            break
        done.add(n)
        l, q = divmod(n, N)
        i, C = q % NX, trk[l]
        for d, c in step:
            r = q + d
            if 0 <= r < N and -2 < r % NX - i < 2:
                w = C[r]
                if w < INF:
                    m, ng = l * N + r, gn + c * w
                    if ng < g.get(m, 1e18) - 1e-9:
                        g[m], prev[m] = ng, n
                        heapq.heappush(pq, (ng, m))
        for b in (l - 1, l + 1):
            if 0 <= b < 4 and trk[b][q] < INF:
                k = (l, b) if l < b else (b, l)
                w = via[k][q]
                if w < INF and not crowded(prev, n, q):
                    m, ng = b * N + q, gn + vcost[k] + w
                    if ng < g.get(m, 1e18) - 1e-9:
                        g[m], prev[m] = ng, n
                        heapq.heappush(pq, (ng, m))
    return {n: g[n] for n in done}, prev


def back(prev, n):
    out = [n]
    while n in prev:
        n = prev[n]
        out.append(n)
    return out


def xy(n):
    q = n % (NX * NY)
    return round(X0 + S * (q % NX), 4), round(Y0 + S * (q // NX), 4)


def to_copper(net, path):
    """runs of one layer become 45-degree tracks, layer changes become stacks"""
    N = NX * NY
    t, v, pts = [], [], []
    cur = path[0] // N
    pts = [xy(path[0])]
    for a, b in zip(path, path[1:]):
        if a // N != b // N:
            t += poly(net, RL[cur], pts)
            v += W.stack(net, *xy(a), RL[min(a // N, b // N)], RL[max(a // N, b // N)])
            cur, pts = b // N, [xy(b)]
        else:
            pts.append(xy(b))
    return t + poly(net, RL[cur], pts), v


def poly(net, layer, pts):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[i], pts[i + 1]
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
            out.append(b)
    out.append(pts[-1])
    return W.line(net, layer, WT, *[p for i, p in enumerate(out) if i == 0 or p != out[i - 1]]) if len(out) > 1 else []


# ------------------------------------------------------------------------------------------------ negotiation
def main():
    import nets as NT
    import pattern as PT
    opt = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    global STUB
    iters, refine, STUB, out = opt('--iters', 25), opt('--refine', 3), opt('--stub', STUB), opt('--out', '')
    assert out, 'give --out FILE'
    order = opt('--order', ','.join(NT.ORDER)).split(',')
    base = BLD.base()
    rt, rv = NT.rip(base)
    sig = {'rip_t': {G.tk(t) for t in rt}, 'rip_v': {G.vk(v) for v in rv}, 'tracks': [], 'vias': []}
    P = BLD.plan(base, sig)
    M, Bd = BLD.apply(base, P)
    grid = Grid(M, order, Bd['ko'])
    pins = NT.pins(M)
    near_q = fields()
    for t in M['tracks']:
        if t['net'] in NT.QUIET and inwin('t', t):
            paint(near_q, 't', t)
    static = {n: grid.blocked(n, [q for c in (pins[n][0], pins[n][1], pins[n][3]) if c for q in (c[0], c[-1])]) for n in order}
    routes, copper = {}, {}
    RF = {}
    N = NX * NY

    def field_of(tr, vi):
        F, H = fields(), fields()
        for t in tr:
            paint(F, 't', t)
        for v in vi:
            w = dict(v, span=G.span(v))
            paint(F, 'v', w)
            paint(H, 'v', dict(w, size=w['hole']))
        return F, H
    t0, pres, cost_of = time.time(), 0.6, {}

    def total(legs):
        """price of a routed net: mm, layer changes, branch copper dearer"""
        c, seen = 0.0, set()
        for k, q in enumerate(legs):
            for a, b in zip(q, q[1:]):
                if a // N != b // N:
                    e = (a % N, min(a // N, b // N))
                    c += 0 if e in seen else VB[(e[1], e[1] + 1)]
                    seen.add(e)
                else:
                    c += math.hypot(a % N % NX - b % N % NX, a % N // NX - b % N // NX) * S * (STUB if k else 1.0)
        return c
    best = None
    hard, left, bad = False, iters, None
    for it in range(iters + refine):
        if hard and it >= left:
            break
        for n in order:
            if not hard and it > 5 and it % 3 and bad and not any(n in b for b in bad) and n in routes:
                continue
            keep_n = (routes.pop(n, None), RF.pop(n, None), cost_of.get(n))
            lc = NT.layer_cost(n)
            trk0, via0 = static[n]
            others = [f for m, f in RF.items() if m != n]
            D = {l: np.minimum.reduce([fields()[l]] + [f[0][l] for f in others]) for l in G.STACK}
            H = {l: np.minimum.reduce([fields()[l]] + [f[1][l] for f in others]) for l in G.STACK}
            T3, V3 = [], {}
            for i, l in enumerate(RL):
                c = np.full((NY, NX), lc[i], np.float64)
                if l == 'L4-SIG' or l == 'Bottom Layer':
                    c += 0.6 * (near_q[l] < 0.25)
                c += (D[l] < TRK - 1e-6) * INF if hard else grid.hist[i] + (D[l] < TRK - 1e-6) * pres * 4
                c[trk0[i]] = INF
                T3.append(c.ravel().tolist())
            vb = VB
            for q, (ls, r) in VIAT.items():
                c = grid.vhist[q].astype(np.float64) * (not hard)
                for l in ls:
                    c += ((D[l] < 0.10 + r - 1e-6) | (H[l] < 0.315 - 1e-6)) * (INF if hard else pres * 1.5)
                c[via0[q]] = INF
                V3[q] = c.ravel().tolist()
            src, dst, exact, pull = pins[n]
            path, cost = search(T3, V3, src, dst, vb)
            if path is None:
                print('it %d %s: no path (%s)' % (it, n, cost), flush=True)
                if hard:
                    routes[n], RF[n] = keep_n[:2]
                continue
            legs = [path]
            if pull:
                g1, p1 = flood(T3, V3, src, vb, cost + SLACK)
                g2, p2 = flood(T3, V3, dst, vb, cost + SLACK)
                g3, p3 = flood(T3, V3, pull, vb, 3 * SLACK)
                both = [(g1[q] + g2[q] + STUB * c, q) for q, c in g3.items() if q in g1 and q in g2]
                if not both:
                    print('it %d %s: pull-up not reached' % (it, n), flush=True)
                    continue
                m = min(both)[1]
                legs = [back(p1, m)[::-1] + back(p2, m)[1:], back(p3, m)]
            tr, vi = [], []
            for k, q in enumerate(legs):
                a, b = to_copper(n, q)
                if k == 0 and exact and xy(q[-1]) != exact:
                    a += W.line(n, RL[q[-1] // N], WT, xy(q[-1]), exact)
                tr += a
                have = {G.vk(v) for v in vi}
                vi += [v for v in b if G.vk(v) not in have]
            c = total(legs)
            if hard and keep_n[0] and c > cost_of[n] - 1e-3:
                routes[n], RF[n] = keep_n[:2]
                continue
            routes[n], cost_of[n] = (tr, vi), c
            RF[n] = field_of(tr, vi)
        bad = set()
        for i, a in enumerate(order):
            for b in order[i + 1:]:
                if a in routes and b in routes:
                    for k1, o1 in [('t', t) for t in routes[a][0]] + [('v', dict(v, span=G.span(v))) for v in routes[a][1]]:
                        for k2, o2 in [('t', t) for t in routes[b][0]] + [('v', dict(v, span=G.span(v))) for v in routes[b][1]]:
                            if set(G.layers_of(k1, o1)) & set(G.layers_of(k2, o2)) and G.gap(k1, o1, k2, o2) < 0.0899:
                                bad.add((a, b))
        for n in routes:                                             # history where two nets want the same place
            O = {l: np.minimum.reduce([f[0][l] for m, f in RF.items() if m != n]) for l in G.STACK} if len(RF) > 1 else None
            if O is None:
                continue
            for i, l in enumerate(RL):
                grid.hist[i] += 0.35 * ((RF[n][0][l] < 0.02) & (O[l] < TRK - 1e-6))
            for q, (ls, r) in VIAT.items():
                for l in ls:
                    grid.vhist[q] += 0.10 * ((RF[n][0][l] < 0.02) & (O[l] < 0.10 + r - 1e-6))
        ln = {n: round(sum(G.tlen(t) for t in routes[n][0]), 1) for n in routes}
        print('it %2d %5.1f s %sconflicts %d %s  %s  steps %s' % (it, time.time() - t0, 'refine ' if hard else '', len(bad), sorted(bad)[:3], ln,
                                                              {n: len(routes[n][1]) for n in routes}), flush=True)
        score = (len(order) - len(routes), len(bad), round(sum(cost_of[n] for n in routes), 2))
        if best is None or score < best[0]:
            best = (score, {n: (list(a), list(b)) for n, (a, b) in routes.items()})
        if not bad and len(routes) == len(order) and not hard:
            hard, left = True, it + 1 + refine
        pres = min(pres * 1.35, 12)
    sig['tracks'] = [t for n in order for t in best[1].get(n, ([], []))[0]]
    sig['vias'] = [v for n in order for v in best[1].get(n, ([], []))[1]]
    dump = lambda s: sorted([list(q) for q in s], key=str)
    with open(out, 'w', newline='\n') as f:
        json.dump({'rip_t': dump(sig['rip_t']), 'rip_v': dump(sig['rip_v']), 'tracks': sig['tracks'], 'vias': sig['vias']}, f, indent=0)
    print('best', best[0])


if __name__ == '__main__':
    main()
