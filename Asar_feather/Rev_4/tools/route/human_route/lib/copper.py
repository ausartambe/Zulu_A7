"""copper.py (Asar Rev 4 port of Fab B Rev 7 x3_molex/lib/copper.py; stack from the PcbDoc) -- path lengths and DC resistance of one net's real copper (tracks, vias, pads), planes excluded.

Graph    nodes = pad centres, via centres and points on track centrelines; two objects that touch on a shared layer are joined
         at the foot point, at the cost of the distance to it, so overlaps and T-joints are neither free nor missed.  Used for
         the FPGA-ball-to-contact lengths, the stubs and the narrowest width of a supply path.
Field    the resistance itself: every layer's copper of the net is painted on a 0.025 mm grid with edge coverage, neighbouring
         cells are sheet resistors (outer 35 um, inner 18 um, rho 17.2 nOhm m), vias are barrel resistors between the layers, and
         the sparse conductance matrix is solved with 1 A spread over the two pads.  A grid and not one resistor per track,
         because this board's base draws many supply tracks twice or side by side: counted one by one they would make the base
         look better than it is and fail an honest plan.
"""
import heapq
import math
from collections import defaultdict

import numpy as np
from scipy import sparse
from scipy.sparse import csgraph
from scipy.sparse.linalg import splu

import geo as G

C = G.C
RHO = 1.72e-5                                  # ohm mm at 20 C
# Asar Rev 4 (2026-12-23): copper and dielectric thicknesses of the PcbDoc's own V9 layer stack (lib/facts.py, Board6), the PCBWay
# build of docs/outer_prepreg.md: outer 0.035, L2 / L5 0.018, L3 / L4 0.015 (Fab B used 0.018 for every inner layer); prepregs
# 0.071 / 0.0714 / core 1.065 / 0.0711 / 0.071.
THICK = {L: round(t, 4) for L, t in G.FACTS['stack']['thick'].items()}
DIEL = [round(h, 4) for h in G.FACTS['stack']['diel']]
T_OUTER = THICK['Top Layer']
PLATE = 0.020                                  # mm barrel plating of through and buried vias; lasers are copper filled.  NOT in any
                                               # Asar file: Fab B's figure (IPC class 2 average 20 um), kept as an assumption


def thick(layer):
    return THICK.get(layer, T_OUTER)


def net_objects(M, net):
    return [p for p in M['pads'] if p['net'] == net], [t for t in M['tracks'] if t['net'] == net], \
        [v for v in M['vias'] if v['net'] == net]


# ------------------------------------------------------------------------------------------------ graph
def foot(t, x, y):
    L = G.tlen(t)
    if L < 1e-12:
        return 0.0
    return max(0.0, min(L, ((x - t['x1']) * (t['x2'] - t['x1']) + (y - t['y1']) * (t['y2'] - t['y1'])) / L))


def at(t, s):
    L = G.tlen(t) or 1.0
    return t['x1'] + (t['x2'] - t['x1']) * s / L, t['y1'] + (t['y2'] - t['y1']) * s / L


def cross(a, b):
    """parameter on a (mm) of the crossing point of two segments, or None"""
    ax, ay, bx, by = a['x2'] - a['x1'], a['y2'] - a['y1'], b['x2'] - b['x1'], b['y2'] - b['y1']
    d = ax * by - ay * bx
    if abs(d) < 1e-12:
        return None
    s = ((b['x1'] - a['x1']) * by - (b['y1'] - a['y1']) * bx) / d
    u = ((b['x1'] - a['x1']) * ay - (b['y1'] - a['y1']) * ax) / d
    return s * G.tlen(a) if 0 <= s <= 1 and 0 <= u <= 1 else None


class Net:
    def __init__(self, M, net):
        self.P, self.T, self.V = net_objects(M, net)
        self.xy, self.kind = [], []                    # node -> position, ('p' | 'v' | 't', index)
        self.adj = defaultdict(list)                   # node -> [(node, length, width, layer, object)]
        P, T, V = self.P, self.T, self.V
        self.pn = [self.node(p['x'], p['y'], ('p', i)) for i, p in enumerate(P)]
        self.vn = [self.node(v['x'], v['y'], ('v', i)) for i, v in enumerate(V)]
        on = [[(0.0, None), (G.tlen(t), None)] for t in T]             # (position on the track, (other node, cost))
        for i, t in enumerate(T):
            s = G.seg(t)
            for j, v in enumerate(V):
                if t['layer'] in v['span']:
                    d = C.seg_dist(*s, v['x'], v['y'])
                    if d <= (t['w'] + v['size']) / 2 + 1e-4:
                        on[i].append((foot(t, v['x'], v['y']), (self.vn[j], d)))
            for j, p in enumerate(P):
                if t['layer'] in G.pad_layers(p) and C.pad_seg(p, s) <= t['w'] / 2 + 1e-4:
                    L = G.tlen(t)
                    cand = [foot(t, p['x'], p['y']), 0.0, L] + [L * q / 40.0 for q in range(1, 40)]
                    cand = [(math.hypot(x - p['x'], y - p['y']), q) for q in cand for x, y in (at(t, q),)
                            if C.pad_point(p, x, y) <= t['w'] / 2 + 1e-4]
                    if cand:
                        d, q = min(cand)
                        on[i].append((q, (self.pn[j], d)))
        links = []
        for i, a in enumerate(T):
            for j in range(i + 1, len(T)):
                b = T[j]
                if a['layer'] != b['layer']:
                    continue
                lim = (a['w'] + b['w']) / 2 + 1e-4
                if C.seg_seg(G.seg(a), G.seg(b)) > lim:
                    continue
                sa = cross(a, b)
                if sa is not None:
                    links.append((i, sa, j, foot(b, *at(a, sa)), 0.0))
                for q in (0.0, G.tlen(a)):
                    x, y = at(a, q)
                    d = C.seg_dist(*G.seg(b), x, y)
                    if d <= lim:
                        links.append((i, q, j, foot(b, x, y), d))
                for q in (0.0, G.tlen(b)):
                    x, y = at(b, q)
                    d = C.seg_dist(*G.seg(a), x, y)
                    if d <= lim:
                        links.append((i, foot(a, x, y), j, q, d))
        pos = [defaultdict(list) for _ in T]
        for i, lst in enumerate(on):
            for q, e in lst:
                pos[i][round(q, 6)].append(e)
        for i, sa, j, sb, d in links:
            pos[i][round(sa, 6)].append(None)
            pos[j][round(sb, 6)].append(None)
        tn = [{} for _ in T]
        for i, t in enumerate(T):
            prev = None
            for q in sorted(pos[i]):
                n = self.node(*at(t, q), ('t', i))
                tn[i][q] = n
                if prev is not None:
                    self.edge(prev[1], n, q - prev[0], t['w'], t['layer'], ('t', i))
                for e in pos[i][q]:
                    if e:
                        self.edge(n, e[0], e[1], t['w'], t['layer'], ('t', i))
                prev = (q, n)
        for i, sa, j, sb, d in links:
            self.edge(tn[i][round(sa, 6)], tn[j][round(sb, 6)], d, min(T[i]['w'], T[j]['w']), T[i]['layer'], ('t', i))
        for i, v in enumerate(V):
            for j in range(i + 1, len(V)):
                o = V[j]
                d = math.hypot(v['x'] - o['x'], v['y'] - o['y'])
                if set(v['span']) & set(o['span']) and d <= (v['size'] + o['size']) / 2 + 1e-4:
                    self.edge(self.vn[i], self.vn[j], d, min(v['size'], o['size']), 'via', ('v', i))
            for j, p in enumerate(P):
                if set(v['span']) & set(G.pad_layers(p)) and C.pad_point(p, v['x'], v['y']) <= v['size'] / 2 + 1e-4:
                    self.edge(self.vn[i], self.pn[j], math.hypot(v['x'] - p['x'], v['y'] - p['y']), v['size'], 'pad', ('p', j))

    def node(self, x, y, k):
        self.xy.append((x, y))
        self.kind.append(k)
        return len(self.xy) - 1

    def edge(self, a, b, d, w, layer, obj):
        self.adj[a].append((b, d, w, layer, obj))
        self.adj[b].append((a, d, w, layer, obj))

    def pad(self, ref, pad):
        for i, p in enumerate(self.P):
            if (p['ref'], p['pad']) == (ref, pad):
                return self.pn[i]
        return None

    def dijkstra(self, src, cost):
        dist, prev, pq = {s: 0.0 for s in src}, {}, [(0.0, s) for s in src]
        heapq.heapify(pq)
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for e in self.adj[u]:
                nd = d + cost(e)
                if nd < dist.get(e[0], 1e18) - 1e-12:
                    dist[e[0]], prev[e[0]] = nd, (u, e)
                    heapq.heappush(pq, (nd, e[0]))
        return dist, prev

    def path(self, a, b, by='len'):
        """shortest ('len') or least-resistance ('res') path: {mm, vias, min_w, at, layers, nodes} or None"""
        cost = (lambda e: e[1]) if by == 'len' else (lambda e: e[1] / max(e[2], 1e-3) / thick(e[3] if e[3] in G.STACK else 'Top Layer')
                                                     + (0.05 if e[3] in ('via', 'pad') else 0.0))
        if a is None or b is None:
            return None
        dist, prev = self.dijkstra([a], cost)
        if b not in dist:
            return None
        n, nodes, es = b, [b], []
        while n != a:
            u, e = prev[n]
            es.append(e)
            nodes.append(u)
            n = u
        runs = defaultdict(float)
        for e in es:
            if e[4][0] == 't' and e[1] > 1e-6:
                runs[(e[3], e[2])] += e[1]
        trk = [(e[2], e) for e in es if e[4][0] == 't' and e[1] > 0.02]
        w = min(trk, key=lambda r: r[0]) if trk else (None, None)
        return {'mm': sum(e[1] for e in es), 'vias': len({(round(self.V[self.kind[q][1]]['x'], 3), round(self.V[self.kind[q][1]]['y'], 3))
                                                         for q in nodes if self.kind[q][0] == 'v'}),
                'min_w': w[0], 'at': G.desc('t', self.T[w[1][4][1]]) if w[1] else '', 'runs': dict(runs), 'nodes': nodes}

    def stubs(self, path):
        """copper that hangs off the path: [(mm to the far end, where it ends)], longest first"""
        dist, prev = self.dijkstra(path['nodes'], lambda e: e[1])
        root = {}

        def rt(n):
            chain = []
            while n in prev and n not in root:
                chain.append(n)
                n = prev[n][0]
            r = root.get(n, n)
            for c in chain:
                root[c] = r
            return r
        best = {}
        for n, d in dist.items():
            if d > 0.05:
                r = rt(n)
                if r not in best or d > best[r][0]:
                    k, i = self.kind[n]
                    end = '%s-%s' % (self.P[i]['ref'], self.P[i]['pad']) if k == 'p' else '(%.2f,%.2f)' % self.xy[n]
                    best[r] = (round(d, 3), end)
        return sorted(best.values(), reverse=True)


def blocks(adj, n, root):
    """biconnected components (Tarjan, iterative) reached from root: list of sets of edge numbers; adj[u] = [(v, edge)]"""
    num, low, out, stack = {root: 0}, {root: 0}, [], []
    work = [(root, -1, iter(adj[root]))]
    while work:
        u, pe, it = work[-1]
        step = next(it, None)
        if step is None:
            work.pop()
            if work:
                w = work[-1][0]
                low[w] = min(low[w], low[u])
                if low[u] >= num[w]:
                    comp = set()
                    while True:
                        e = stack.pop()
                        comp.add(e)
                        if e == pe:
                            break
                    out.append(comp)
            continue
        v, e = step
        if e == pe:
            continue
        if v not in num:
            stack.append(e)
            num[v] = low[v] = len(num)
            work.append((v, e, iter(adj[v])))
        elif num[v] < num[u]:
            stack.append(e)
            low[u] = min(low[u], num[v])
    return out


def idle(M, net, plane=None):
    """copper that lies on no path between two pads (or pad and plane) of the net: {'t' tracks, 'v' vias} as (mm idle, object).
    Finds what prune_stubs cannot: closed loops on a stub, and stubs whose duplicate tracks hold each other up."""
    g = Net(M, net)
    S = len(g.xy)
    ends = list(g.pn) + [g.vn[i] for i, v in enumerate(g.V) if plane in v['span']]
    adj, E = defaultdict(list), []
    for u in list(g.adj):
        for e in g.adj[u]:
            if u < e[0] or (u == e[0]):
                adj[u].append((e[0], len(E)))
                adj[e[0]].append((u, len(E)))
                E.append((u, e))
    for t in ends:
        adj[S].append((t, len(E)))
        adj[t].append((S, len(E)))
        E.append((S, None))
    live = set()
    for comp in blocks(adj, S + 1, S):
        if any(E[i][1] is None for i in comp) and len(comp) > 1:
            live |= comp
    rest, used = defaultdict(float), set()
    for i, (u, e) in enumerate(E):
        if e is None:
            continue
        if i in live:
            used |= {g.kind[u], g.kind[e[0]]}
            continue
        if e[4][0] == 't' and g.kind[u][0] == g.kind[e[0]][0] == 't' and e[3] in G.STACK:
            a, b = g.xy[u], g.xy[e[0]]
            if not any(e[3] in G.pad_layers(p) and C.pad_point(p, *a) < 1e-4 and C.pad_point(p, *b) < 1e-4 for p in g.P):
                rest[e[4][1]] += e[1]
    return {'t': sorted(((round(mm, 3), g.T[i]) for i, mm in rest.items() if mm > 0.25 or ('t', i) not in used and mm > 1e-3),
                        key=lambda r: -r[0]),
            'v': [(0.0, g.V[i]) for i in range(len(g.V)) if ('v', i) not in used and not (plane in g.V[i]['span'] and g.adj[g.vn[i]])]}


def carried(M, net):
    """largest share of a pad-to-pad current that each track carries (resistor network of the graph): [(share, track)]"""
    g = Net(M, net)
    n = len(g.xy)
    ra, rb, val, own = [], [], [], []
    for u in list(g.adj):
        for b, d, w, layer, obj in g.adj[u]:
            if u < b:
                c = w * thick(layer) / (RHO * max(d, 1e-3)) if layer in G.STACK else 5e3
                ra.append(u)
                rb.append(b)
                val.append(c)
                own.append(obj[1] if obj[0] == 't' and g.kind[u][0] == g.kind[b][0] == 't' else -1)
    ra, rb, val, own = np.array(ra), np.array(rb), np.array(val), np.array(own)
    W = sparse.coo_matrix((np.concatenate([val, val]), (np.concatenate([ra, rb]), np.concatenate([rb, ra]))), shape=(n, n)).tocsr()
    lu = splu((sparse.diags(np.asarray(W.sum(axis=1)).ravel() + 1e-9) - W).tocsc())
    best = np.zeros(len(g.T))
    for i in range(1, len(g.pn)):
        for j in range(i):
            rhs = np.zeros(n)
            rhs[g.pn[i]], rhs[g.pn[j]] = 1.0, -1.0
            x = lu.solve(rhs)
            q = own >= 0
            np.maximum.at(best, own[q], np.abs((x[ra] - x[rb]) * val)[q])
    return [(float(best[i]), t) for i, t in enumerate(g.T)]


# ------------------------------------------------------------------------------------------------ field
def barrel(size_hole, filled, h):
    a = math.pi * (size_hole / 2) ** 2 if filled else math.pi * (size_hole - PLATE) * PLATE
    return a / (RHO * h)                                                   # siemens


class Field:
    def __init__(self, M, net, g=0.025):
        P, T, V = net_objects(M, net)
        self.P, self.g = P, g
        items = defaultdict(list)
        for p in P:
            for l in G.pad_layers(p):
                items[l].append(('p', p))
        for t in T:
            items[t['layer']].append(('t', t))
        for v in V:
            for l in v['span']:
                items[l].append(('v', v))
        rows, cols, val, n = [], [], [], 0
        self.lay = {}
        for l in G.STACK:
            if not items[l]:
                continue
            bb = [G.bbox(k, o) for k, o in items[l]]
            x0, y0 = min(b[0] for b in bb) - 2 * g, min(b[1] for b in bb) - 2 * g
            nx, ny = int((max(b[2] for b in bb) - x0) / g) + 3, int((max(b[3] for b in bb) - y0) / g) + 3
            cov = np.zeros((ny, nx))
            for (k, o), b in zip(items[l], bb):
                i0, i1 = max(0, int((b[0] - x0) / g) - 1), min(nx, int((b[2] - x0) / g) + 3)
                j0, j1 = max(0, int((b[1] - y0) / g) - 1), min(ny, int((b[3] - y0) / g) + 3)
                xx, yy = np.meshgrid(x0 + np.arange(i0, i1) * g, y0 + np.arange(j0, j1) * g)
                if k == 't':
                    dx, dy = o['x2'] - o['x1'], o['y2'] - o['y1']
                    L2 = dx * dx + dy * dy
                    s = 0.0 if L2 == 0 else np.clip(((xx - o['x1']) * dx + (yy - o['y1']) * dy) / L2, 0, 1)
                    sd = np.hypot(xx - o['x1'] - s * dx, yy - o['y1'] - s * dy) - o['w'] / 2
                elif k == 'v' or C.pad_round(o):
                    sd = np.hypot(xx - o['x'], yy - o['y']) - (o['size'] if k == 'v' else min(o['w'], o['h'])) / 2
                else:
                    sd = np.maximum(np.abs(xx - o['x']) - o['w'] / 2, np.abs(yy - o['y']) - o['h'] / 2)
                cov[j0:j1, i0:i1] = np.maximum(cov[j0:j1, i0:i1], np.clip(0.5 - sd / g, 0, 1))
            idx = np.full(cov.shape, -1, np.int64)
            m = cov > 0.02
            idx[m] = np.arange(n, n + int(m.sum()))
            n += int(m.sum())
            sh = thick(l) / RHO
            for a, b, ca, cb in ((idx[:, :-1], idx[:, 1:], cov[:, :-1], cov[:, 1:]), (idx[:-1], idx[1:], cov[:-1], cov[1:])):
                q = (a >= 0) & (b >= 0)
                rows.append(a[q])
                cols.append(b[q])
                val.append(sh * 0.5 * (ca[q] + cb[q]))
            self.lay[l] = (x0, y0, idx, cov)
        extra = []
        for o, hole, filled in [(v, v['hole'], v['hole'] < 0.16 and v['span'] != ['L3-SIG', 'L4-SIG']) for v in V] + \
                [(p, p['drill'], False) for p in P if p['drill'] > 0]:
            ls = o['span'] if 'span' in o else G.pad_layers(o)
            last = None
            for l in ls:
                node, n = n, n + 1
                for c in self.cells(l, o['x'], o['y'], hole / 2):
                    extra.append((node, c, 1e6))
                if last is not None:
                    extra.append((last[0], node, barrel(hole, filled, sum(DIEL[G.STACK.index(last[1]):G.STACK.index(l)]))))
                last = (node, l)
        a = np.concatenate(rows + [np.array([e[0] for e in extra], np.int64)])
        b = np.concatenate(cols + [np.array([e[1] for e in extra], np.int64)])
        v = np.concatenate(val + [np.array([e[2] for e in extra], float)])
        self.n = n
        W = sparse.coo_matrix((np.concatenate([v, v]), (np.concatenate([a, b]), np.concatenate([b, a]))), shape=(n, n)).tocsr()
        self.comp = csgraph.connected_components(W, directed=False)[1]
        self.W = W
        self.lu = {}

    def cells(self, l, x, y, r):
        x0, y0, idx, cov = self.lay[l]
        i, j, q = int(round((x - x0) / self.g)), int(round((y - y0) / self.g)), int(r / self.g) + 1
        out = []
        for jj in range(max(0, j - q), min(idx.shape[0], j + q + 1)):
            for ii in range(max(0, i - q), min(idx.shape[1], i + q + 1)):
                if idx[jj, ii] >= 0 and math.hypot(x0 + ii * self.g - x, y0 + jj * self.g - y) <= r:
                    out.append(int(idx[jj, ii]))
        return out or ([int(idx[j, i])] if idx[j, i] >= 0 else [])

    def weights(self, ref, pad):
        """the pad's own cells of its outer layer, weighted by coverage (sum 1)"""
        p = next((p for p in self.P if (p['ref'], p['pad']) == (ref, pad)), None)
        if p is None:
            return None
        l = 'Bottom Layer' if G.pad_layers(p) == ['Bottom Layer'] else 'Top Layer'
        x0, y0, idx, cov = self.lay[l]
        b = G.pbox(p)
        i0, i1 = int(round((b[0] - x0) / self.g)), int(round((b[2] - x0) / self.g))
        j0, j1 = int(round((b[1] - y0) / self.g)), int(round((b[3] - y0) / self.g))
        ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
        if C.pad_round(p):
            q = np.hypot(x0 + ii * self.g - p['x'], y0 + jj * self.g - p['y']) <= min(p['w'], p['h']) / 2
            ii, jj = ii[q], jj[q]
        k, c = idx[jj, ii].ravel(), cov[jj, ii].ravel()
        q = k >= 0
        return k[q], c[q] / c[q].sum()

    def resistance(self, a, b):
        """milliohm between two pads given as (ref, pad); inf when the copper does not join them"""
        wa, wb = self.weights(*a), self.weights(*b)
        if wa is None or wb is None:
            return float('nan')
        c = self.comp[wa[0][0]]
        if self.comp[wb[0][0]] != c:
            return float('inf')
        if c not in self.lu:
            ids = np.flatnonzero(self.comp == c)
            loc = np.full(self.n, -1, np.int64)
            loc[ids] = np.arange(len(ids))
            W = self.W[ids][:, ids]
            L = sparse.diags(np.asarray(W.sum(axis=1)).ravel()) - W
            self.lu[c] = (loc, splu(L.tocsc()[1:, 1:], permc_spec='MMD_AT_PLUS_A', options={'SymmetricMode': True}, diag_pivot_thresh=0.0), len(ids))
        loc, lu, n = self.lu[c]
        rhs = np.zeros(n)
        np.add.at(rhs, loc[wa[0]], wa[1])
        np.add.at(rhs, loc[wb[0]], -wb[1])
        x = np.concatenate([[0.0], lu.solve(rhs[1:])])
        return float(rhs @ x) * 1000.0


def supply(M, net, src=None, plane=None):
    """milliohm per pad of one supply net, on a model held in memory (judge.py's power gate, 2026-12-23 review F02).  The same two
    solves as human_route/power.py job(), which works from file names and is not imported here:
      src   = (ref, pad): Field at 0.025 mm, source pad to every other pad of the net (inf = not joined)
      plane = pour layer: own copper only at 0.04 mm, every cell of the net on the pour layer tied to ground (the pour), pad to pour
    -> {'REF-PAD': mOhm}"""
    out = {}
    if src is not None:
        F = Field(M, net, 0.025)
        for p in M['pads']:
            if p['net'] == net and (p['ref'], p['pad']) != tuple(src):
                out['%s-%s' % (p['ref'], p['pad'])] = F.resistance(tuple(src), (p['ref'], p['pad']))
        return out
    M = dict(M, pads=[p for p in M['pads'] if p['net'] == net], vias=[v for v in M['vias'] if v['net'] == net],
             tracks=[t for t in M['tracks'] if t['net'] == net])
    F = Field(M, net, 0.04)
    gnd = np.zeros(F.n)
    x0, y0, idx, cov = F.lay[plane]
    for q in idx[idx >= 0]:
        gnd[q] = 1e6
    W = F.W
    L = (sparse.diags(np.asarray(W.sum(axis=1)).ravel() + gnd + 1e-12) - W).tocsc()
    lu = splu(L, permc_spec='MMD_AT_PLUS_A', options={'SymmetricMode': True}, diag_pivot_thresh=0.0)
    for p in M['pads']:
        w = F.weights(p['ref'], p['pad'])
        if w is None or not len(w[0]):
            continue
        rhs = np.zeros(F.n)
        np.add.at(rhs, w[0], w[1])
        out['%s-%s' % (p['ref'], p['pad'])] = float(rhs @ lu.solve(rhs)) * 1000
    return out
