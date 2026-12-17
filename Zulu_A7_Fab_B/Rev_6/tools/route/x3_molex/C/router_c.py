"""Negotiated-congestion router for the signals of plan C (window only, 0.025 mm grid, scipy Dijkstra).

Static copper is a hard wall measured exactly (distance of every grid point to every foreign object); the routes of the other nets of
the job are soft walls whose price rises from round to round until no two of them conflict.  Layers Top, L3, L4, Bottom; steps between
them: laser stack Top-L2-L3, buried L3-L4, laser stack L4-L5-Bottom, through via (only for the nets that ask for it)."""
import math
import os
import sys
import time
sys.dont_write_bytecode = True
ME = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
H = os.path.dirname(ME)
sys.path[:0] = [ME, H, H + '/lib']
import numpy as np  # noqa: E402
from scipy import sparse  # noqa: E402
from scipy.sparse.csgraph import dijkstra  # noqa: E402
import geo as G  # noqa: E402
import pattern as P  # noqa: E402

LAY = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
W0, CLR, PAD = 0.0762, 0.09, 0.0005
LAND = {'top': 0.15, 'bur': 0.135, 'bot': 0.15, 'thr': 0.175}
HOLE = {'top': 0.075, 'bur': 0.075, 'bot': 0.075, 'thr': 0.10}
SPAN = {'top': G.STACK[0:3], 'bur': G.STACK[2:4], 'bot': G.STACK[3:6], 'thr': G.STACK}
ENDS = {'top': (0, 1), 'bur': (1, 2), 'bot': (2, 3)}


class Router:
    def __init__(self, M, win, ko, g=0.025, edge=0.40):
        self.M, self.win, self.g, self.ko = M, win, g, ko
        self.nx, self.ny = int(round((win[2] - win[0]) / g)) + 1, int(round((win[3] - win[1]) / g)) + 1
        self.X, self.Y = win[0] + np.arange(self.nx) * g, win[1] + np.arange(self.ny) * g
        self.N = self.nx * self.ny
        self.edge = edge
        self.soft = 1.5
        self.hist = [np.zeros((self.ny, self.nx), np.float32) for _ in LAY]
        self.routes = {}

    # ------------------------------------------------------------ rasters
    def box(self, b, r):
        g, w = self.g, self.win
        i0, i1 = max(0, int(math.floor((b[0] - r - w[0]) / g))), min(self.nx, int(math.ceil((b[2] + r - w[0]) / g)) + 1)
        j0, j1 = max(0, int(math.floor((b[1] - r - w[1]) / g))), min(self.ny, int(math.ceil((b[3] + r - w[1]) / g)) + 1)
        return (i0, i1, j0, j1) if i0 < i1 and j0 < j1 else None

    def dist(self, k, o, q):
        """copper distance of the grid points of box q to an object (negative inside is cut to <= 0)"""
        xx, yy = np.meshgrid(self.X[q[0]:q[1]], self.Y[q[2]:q[3]])
        if k == 't':
            dx, dy = o['x2'] - o['x1'], o['y2'] - o['y1']
            L2 = dx * dx + dy * dy
            s = 0.0 if L2 == 0 else np.clip(((xx - o['x1']) * dx + (yy - o['y1']) * dy) / L2, 0, 1)
            return np.hypot(xx - o['x1'] - s * dx, yy - o['y1'] - s * dy) - o['w'] / 2
        if k == 'v' or (k == 'p' and G.C.pad_round(o)):
            return np.hypot(xx - o['x'], yy - o['y']) - (o['size'] if k == 'v' else min(o['w'], o['h'])) / 2
        b = G.pbox(o) if k == 'p' else o
        return np.hypot(np.maximum(np.maximum(b[0] - xx, xx - b[2]), 0), np.maximum(np.maximum(b[1] - yy, yy - b[3]), 0))

    def walls(self, net, reach=0.45):
        """per layer of the stack: distance to foreign copper (clearance of SDRAM nets folded in); hole distance; SMD pad distance"""
        D = {l: np.full((self.ny, self.nx), 9.0, np.float32) for l in G.STACK}
        HO = {l: np.full((self.ny, self.nx), 9.0, np.float32) for l in G.STACK}
        S = np.full((self.ny, self.nx), 9.0, np.float32)
        for k, o in G.objs(self.M):
            q = self.box(G.bbox(k, o), reach)
            if not q:
                continue
            d = None
            s = (slice(q[2], q[3]), slice(q[0], q[1]))
            if o['net'] != net or not o['net']:
                d = self.dist(k, o, q)
                for l in G.layers_of(k, o):
                    e = G.R.clearance(o['net'], l) - CLR
                    D[l][s] = np.minimum(D[l][s], d - e)
            if k == 'v' or (k == 'p' and o['drill'] > 0):
                xx, yy = np.meshgrid(self.X[q[0]:q[1]], self.Y[q[2]:q[3]])
                h = np.hypot(xx - o['x'], yy - o['y']) - (o['hole'] if k == 'v' else o['drill']) / 2
                for l in G.layers_of(k, o):
                    HO[l][s] = np.minimum(HO[l][s], h)
            if k == 'p' and not o['drill']:
                S[s] = np.minimum(S[s], self.dist(k, o, q))
        for b in self.ko:
            q = self.box(b, reach)
            if q:
                s = (slice(q[2], q[3]), slice(q[0], q[1]))
                D['Top Layer'][s] = np.minimum(D['Top Layer'][s], self.dist('b', b, q))
        W, Hh = self.M['board']['w'], self.M['board']['h']
        xx, yy = np.meshgrid(self.X, self.Y)
        ed = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, Hh - yy)) - self.edge + CLR
        for l in LAY:
            D[l] = np.minimum(D[l], ed)
        return D, HO, S

    def prepare(self, net, layers=(1, 2), through=False, extra=None):
        """legal nodes and via cells of a net; layers = indexes it may use"""
        D, HO, S = self.walls(net)
        free = []
        self.near = getattr(self, 'near', {})
        self.near[net] = ([(D[l] < W0 / 2 + 0.1005).astype(np.float32) for l in LAY],
                          {v: sum(((D[l] < LAND[v] + 0.1005) | (HO[l] < HOLE[v] + 0.25)).astype(np.float32) for l in SPAN[v]) for v in SPAN})
        for n, l in enumerate(LAY):
            f = D[l] >= W0 / 2 + CLR - PAD
            if n not in layers:
                f[:] = False
            free.append(f)
        via = {}
        for v in ('top', 'bur', 'bot') + (('thr',) if through else ()):
            ok = np.ones((self.ny, self.nx), bool)
            for l in SPAN[v]:
                ok &= (D[l] >= LAND[v] + CLR - PAD) & (HO[l] >= HOLE[v] + 0.24 - PAD)
            if v == 'thr':
                ok &= S >= LAND[v] + 0.0762
            via[v] = ok
        self.free = getattr(self, 'free', {})
        self.free[net] = (free, via)
        return free, via

    def cell(self, x, y):
        return int(round((x - self.win[0]) / self.g)), int(round((y - self.win[1]) / self.g))

    def nid(self, l, x, y):
        i, j = self.cell(x, y)
        return l * self.N + j * self.nx + i

    # ------------------------------------------------------------ use of the other nets' routes
    def occupy(self, skip):
        oT = [np.zeros((self.ny, self.nx), np.float32) for _ in LAY]
        oV = {l: np.zeros((self.ny, self.nx), np.float32) for l in G.STACK}
        for m, r in self.routes.items():
            if m == skip:
                continue
            for l, x1, y1, x2, y2 in r['seg']:
                o = dict(x1=x1, y1=y1, x2=x2, y2=y2, w=W0)
                q = self.box(G.bbox('t', o), 0.35)
                d = self.dist('t', o, q)
                s = (slice(q[2], q[3]), slice(q[0], q[1]))
                oT[l][s] = np.maximum(oT[l][s], d < CLR + W0 / 2 - PAD)
                oV[LAY[l]][s] = np.maximum(oV[LAY[l]][s], d < CLR + 0.15 - PAD)
            for v, x, y in r['via']:
                o = dict(x=x, y=y, size=2 * LAND[v])
                q = self.box(G.bbox('v', o), 0.35)
                d = self.dist('v', o, q)
                s = (slice(q[2], q[3]), slice(q[0], q[1]))
                for l in SPAN[v]:
                    if l in LAY:
                        n = LAY.index(l)
                        oT[n][s] = np.maximum(oT[n][s], d < CLR + W0 / 2 - PAD)
                    oV[l][s] = np.maximum(oV[l][s], d < CLR + 0.15 - PAD)
        return oT, oV

    def graph(self, net, pres, cost, vcost):
        free, via = self.free[net]
        oT, oV = self.occupy(net)
        nx, N = self.nx, self.N
        idx = np.arange(N).reshape(self.ny, nx)
        A, B, V = [], [], []
        g = self.g
        for l in range(4):
            f = free[l]
            if not f.any():
                continue
            c = cost[l] * (1.0 + self.hist[l] + self.soft * self.near[net][0][l]) + pres * oT[l]
            for dj, di, ln in ((0, 1, g), (1, 0, g), (1, 1, g * math.sqrt(2)), (1, -1, g * math.sqrt(2))):
                a = (slice(0, self.ny - dj), slice(max(0, -di), nx - max(0, di)))
                b = (slice(dj, self.ny), slice(max(0, di), nx + min(0, di)))
                m = f[a] & f[b]
                A.append((idx[a][m] + l * N).astype(np.int32))
                B.append((idx[b][m] + l * N).astype(np.int32))
                V.append((0.5 * (c[a][m] + c[b][m]) * ln).astype(np.float32))
        for v, (p, q) in ENDS.items():
            m = via[v] & free[p] & free[q]
            o = sum(oV[l] for l in SPAN[v])
            A.append((idx[m] + p * N).astype(np.int32))
            B.append((idx[m] + q * N).astype(np.int32))
            V.append((vcost[v] + pres * 0.4 * o[m] + 0.4 * self.soft * self.near[net][1][v][m]).astype(np.float32))
        if 'thr' in via:
            o = sum(oV[l] for l in G.STACK)
            for p, q in ((0, 1), (0, 2), (0, 3), (1, 3), (1, 2), (2, 3)):
                m = via['thr'] & free[p] & free[q]
                A.append((idx[m] + p * N).astype(np.int32))
                B.append((idx[m] + q * N).astype(np.int32))
                V.append((vcost['thr'] + 0.001 * (q - p) + pres * 0.4 * o[m]).astype(np.float32))
        a, b, v = np.concatenate(A), np.concatenate(B), np.concatenate(V)
        return sparse.csr_matrix((np.concatenate([v, v]), (np.concatenate([a, b]), np.concatenate([b, a]))), shape=(4 * N, 4 * N))

    def xy(self, n):
        l, r = divmod(int(n), self.N)
        j, i = divmod(r, self.nx)
        return l, round(self.win[0] + i * self.g, 4), round(self.win[1] + j * self.g, 4)

    def route(self, net, groups, pres, cost, vcost, thr=False):
        """groups = [[node ids] ...]: first group is the start, each further group is joined to what is there already"""
        W = self.graph(net, pres, cost, vcost)
        tree, segs, vias, tot = set(groups[0]), [], [], 0.0
        for tgt in groups[1:]:
            d, pr, _ = dijkstra(W, directed=True, indices=sorted(tree), min_only=True, return_predecessors=True)
            t = min(tgt, key=lambda n: d[n])
            if not np.isfinite(d[t]):
                return None
            tot += float(d[t])
            path = [t]
            while pr[path[-1]] >= 0:
                path.append(int(pr[path[-1]]))
            path.reverse()
            tree |= set(path) | set(tgt)
            segs_, vias_ = self.trace(path, thr)
            segs.append(segs_)
            vias += vias_
        return {'legs': segs, 'via': vias, 'cost': tot, 'seg': [s for leg in segs for s in self.flat(leg)]}

    def trace(self, path, thr=False):
        """node path -> [(layer, [points])] with straight runs merged, and the via list"""
        runs, vias = [], []
        cur = None
        for n in path:
            l, x, y = self.xy(n)
            if cur is None or cur[0] != l:
                if cur is not None:
                    px, py = cur[1][-1]
                    pl = cur[0]
                    lo, hi = min(pl, l), max(pl, l)
                    if hi - lo == 1 and not (thr and self.free_thr_only(x, y)):
                        vias.append(({(0, 1): 'top', (1, 2): 'bur', (2, 3): 'bot'}[(lo, hi)], x, y))
                    else:
                        vias.append(('thr', x, y))
                cur = (l, [(x, y)])
                runs.append(cur)
            else:
                cur[1].append((x, y))
        out = []
        for l, pts in runs:
            q = [pts[0]]
            for a, b, c in zip(pts, pts[1:], pts[2:]):
                if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
                    q.append(b)
            if len(pts) > 1:
                q.append(pts[-1])
            out.append((l, q))
        return out, vias

    def free_thr_only(self, x, y):
        return False

    @staticmethod
    def flat(leg):
        return [(l, a[0], a[1], b[0], b[1]) for l, pts in leg for a, b in zip(pts, pts[1:])]

    def conflicts(self):
        """pairs of nets whose routes are too close: [(a, b, layer, x, y)]"""
        out = []
        names = list(self.routes)
        ob = {}
        for n in names:
            r = self.routes[n]
            ob[n] = [('t', {LAY[l]}, dict(x1=a, y1=b, x2=c, y2=d, w=W0, net=n)) for l, a, b, c, d in r['seg']] + \
                    [('v', set(SPAN[v]), dict(x=x, y=y, size=2 * LAND[v], net=n)) for v, x, y in r['via']]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                for ka, la, oa in ob[a]:
                    ba = G.bbox(ka, oa)
                    for kb, lb, ob_ in ob[b]:
                        if la & lb and G.box_box(ba, G.bbox(kb, ob_)) < CLR and G.gap(ka, oa, kb, ob_) < CLR - 1e-3:
                            x = oa.get('x', (oa.get('x1', 0) + oa.get('x2', 0)) / 2)
                            y = oa.get('y', (oa.get('y1', 0) + oa.get('y2', 0)) / 2)
                            out.append((a, b, sorted(la & lb)[0], round(x, 2), round(y, 2)))
        return out

    def punish(self, by):
        """history: cells where a route lies in another route's way"""
        for n in self.routes:
            oT, oV = self.occupy(n)
            for l, x1, y1, x2, y2 in self.routes[n]['seg']:
                m = max(1, int(round(max(abs(x2 - x1), abs(y2 - y1)) / self.g)))
                i, j = self.cell(x1, y1)
                i2, j2 = self.cell(x2, y2)
                ii, jj = np.linspace(i, i2, m + 1).round().astype(int), np.linspace(j, j2, m + 1).round().astype(int)
                hit = oT[l][jj, ii] > 0
                self.hist[l][jj[hit], ii[hit]] += by
            for v, x, y in self.routes[n]['via']:
                i, j = self.cell(x, y)
                for l in SPAN[v]:
                    if oV[l][j, i] > 0 and l in LAY:
                        self.hist[LAY.index(l)][max(0, j - 4):j + 5, max(0, i - 4):i + 5] += by
