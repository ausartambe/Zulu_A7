"""Approach C: global negotiated-congestion routing (PathFinder) of every ripped north-corridor connection at once.

Base: tools/router.py (Board rasters, distance fields, clearance/width rules, via types) with --clear 0.077 and the
fix of r2_north_A/r3/negotiate_r3.py line 60 (a footprint is width/2 + clearance/2 per side, not the full clearance
twice).  Differences from negotiate_r3:
  * JOBS, not nets: a net with three terminals (SD-CMD) is two jobs; footprints of the same net never conflict.
  * per-job via-legality masks are precomputed (land vs foreign copper on every layer of the via, hole-to-hole 0.24
    vs every board via sharing a layer, PTH/NPTH holes): the A* no longer scans 1800 vias per expansion.
  * footprints get +G/2 so that two disjoint footprints are legal after rasterisation (no 1-cell squeeze).
  * a plane job (GND tie of C143-2): one full L2..Bottom stack chosen among candidate points in/near the pad.
  * no through vias (owner rule); CHAN20 (XADC) is restricted to L3 and gets no vias (one clean 3-mil track).
Board copper (everything not ripped, plus the hand seeds) is a hard obstacle.  The loop stops at 0 shared cells.
    python negotiate_c.py <model_route.json> <out.json> [--iters 60] [--pops 600000] [--ckpt ck.json]
"""
import argparse, heapq, json, math, os, sys, time
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import router as R  # noqa
import route_conn as C  # noqa
if os.environ.get('NEG_G'):                       # finer raster (e.g. 0.0125) and smaller raster allowance
    R.G = float(os.environ['NEG_G'])
    R.INFL = 0.71 * R.G
if os.environ.get('NEG_MARGIN'):
    R.MARGIN = float(os.environ['NEG_MARGIN'])

R.CLEAR = 0.077
del R.VIAS['through']
KINDS = ['stack_top', 'buried', 'stack_bot']
if os.environ.get('NEG_SMALL'):                   # the board's small laser family 0.25/0.10 (U1's via-in-pad lasers)
    R.add_small_lasers(0.25, 0.10, 0.3)
    KINDS += ['stack_top_s', 'stack_bot_s']
ROUTE = R.ROUTE
LI = {l: k for k, l in enumerate(ROUTE)}
G = R.G
STEPS = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142),
         (1, 1, 1.4142)]
GND_STACK = [('L2-GND', 'L3-SIG', 0.30, 0.15), ('L3-SIG', 'L4-SIG', 0.27, 0.15), ('L4-SIG', 'L5-VCC3V3', 0.30, 0.15),
             ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)]


def disk(r):
    c = int(math.ceil(r / G))
    return np.array([[(di * di + dj * dj) * G * G <= r * r for dj in range(-c, c + 1)] for di in range(-c, c + 1)])


class Neg:
    def __init__(self, M, jobs, win, log=print, pops=600000, keepout=(), hist_step=0.4, seed=0):
        self.M, self.log, self.pops = M, log, pops
        self.hist_step, self.seed = hist_step, seed
        self.B = R.Board(M)
        for l, x0, y0, x1, y1 in keepout:             # e.g. Top between the two pads of each new 0201 (no track under it)
            self.B._paint(l, None, lambda X, Y: (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1), x0, y0, x1, y1)
            self.B.base[l] = self.B.r[l].copy()
        self.Rt = R.Router(self.B, pops)
        self.win = win
        i0, i1, j0, j1 = win
        self.h, self.w = i1 - i0, j1 - j0
        self.jobs = jobs
        self.occ = np.zeros((4, self.h, self.w), np.int16)     # number of NETS whose footprint covers a cell
        self.hist = np.zeros((4, self.h, self.w), np.float32)
        self.netmask = {}
        self.via_r = {k: max(max(o[2] for o in R.VIAS[k][0]) / 2 + R.CLEAR / 2, (R.HOLE_HOLE + max(o[3] for o in R.VIAS[k][0])) / 2) + R.MARGIN / 2 + G / 2 for k in KINDS}
        for J in jobs:
            self.prep(J)

    # ---------------------------------------------------------------- per-job static data
    def prep(self, J):
        t0 = time.time()
        n, win = J['net'], self.win
        i0, i1, j0, j1 = win
        D = self.Rt.dist(n, win)
        J['D'] = D
        free = np.zeros((4, self.h, self.w), bool)
        for l in ROUTE:
            if J.get('layers') and l not in J['layers']:
                continue
            free[LI[l]] = D[l] >= R.width(n, l) / 2 + R.MARGIN
        yy, xx = np.mgrid[i0:i1, j0:j1]
        X, Y = xx * G, yy * G
        for bx0, bx1, by0, by1 in J.get('block', ()):        # job-specific no-go boxes (all layers)
            free[:, (X >= bx0) & (X <= bx1) & (Y >= by0) & (Y <= by1)] = False
        J['free'] = free
        own = np.zeros((self.h, self.w), bool)
        J['vok'] = {}
        for kind in KINDS:
            if J.get('novia'):
                J['vok'][kind] = np.zeros((self.h, self.w), bool)
                continue
            objs, occl, joins = R.VIAS[kind]
            land = max(o[2] for o in objs) / 2
            ok = np.ones((self.h, self.w), bool)
            for l in occl:
                ok &= D[l] >= land + R.MARGIN
            hole = max(o[3] for o in objs) / 2
            for vx, vy, vh, vspan, vnet in self.B.base_vias:
                if not (vspan & set(occl)):
                    continue
                rr = R.HOLE_HOLE + hole + vh / 2 + 0.001
                if not (j0 * G - rr < vx < j1 * G + rr and i0 * G - rr < vy < i1 * G + rr):
                    continue
                m = (X - vx) ** 2 + (Y - vy) ** 2 < rr * rr
                if vnet == n:
                    m &= (X - vx) ** 2 + (Y - vy) ** 2 > 1e-8
                ok &= ~m
            for hx, hy, hd in self.B.holes:
                rr = R.HOLE_HOLE + hole + hd / 2
                if j0 * G - rr < hx < j1 * G + rr and i0 * G - rr < hy < i1 * G + rr:
                    ok &= ~((X - hx) ** 2 + (Y - hy) ** 2 < rr * rr)
            J['vok'][kind] = ok
        if J.get('plane'):                                 # GND tie candidates
            cand = np.zeros((self.h, self.w), bool)
            x0, x1, y0, y1 = J['cbox']
            cand[(X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)] = True
            ok = cand.copy()
            for fr, to, size, hole in GND_STACK:
                for l in (fr, to):
                    ok &= D[l] >= size / 2 + R.MARGIN
            for vx, vy, vh, vspan, vnet in self.B.base_vias:
                rr = R.HOLE_HOLE + 0.15 / 2 + vh / 2 + 0.001
                if j0 * G - rr < vx < j1 * G + rr and i0 * G - rr < vy < i1 * G + rr:
                    ok &= ~((X - vx) ** 2 + (Y - vy) ** 2 < rr * rr)
            J['cand'] = np.argwhere(ok)
            cx, cy = J['ideal']
            J['cdist'] = np.hypot(J['cand'][:, 1] * G + j0 * G - cx, J['cand'][:, 0] * G + i0 * G - cy)
            self.log('job %-12s plane candidates %d (%.1fs)' % (J['name'], len(J['cand']), time.time() - t0))
            J['path'] = None
            J['mask'] = None
            return
        src = R.island_mask(self.B, self.M, J['src'], win)
        dst = R.island_mask(self.B, self.M, J['dst'], win)
        J['srcm'] = np.zeros((4, self.h, self.w), bool)
        J['tgt'] = np.zeros((4, self.h, self.w), bool)
        for l, m in src.items():
            if l in LI:
                J['srcm'][LI[l]] = m
                own |= m
        for l, m in dst.items():
            if l in LI:
                J['tgt'][LI[l]] = m
        J['own'] = own
        J['mine'] = J['srcm'] | J['tgt']
        anyt = J['tgt'].any(axis=0)
        J['Hd'] = (ndimage.distance_transform_edt(~anyt) * G).astype(np.float32)
        # footprint = half of the pair spacing; on L3/L4 every net uses the SDRAM 0.10 (a mixed pair needs the larger rule)
        J['fp'] = {l: disk(R.width(n, l) / 2 + max(R.clearance(n, l), 0.10 if l in R.INNER else 0.0) / 2 + R.MARGIN / 2 + G / 2)
                   for l in ROUTE}
        J['path'] = None
        J['mask'] = None
        ns = int((J['srcm'] & J['free']).sum())
        nt = int((J['tgt'] & J['free']).sum())
        self.log('job %-12s src cells %d (free %d) tgt cells %d (free %d) (%.1fs)' % (
            J['name'], int(J['srcm'].sum()), ns, int(J['tgt'].sum()), nt, time.time() - t0))

    # ---------------------------------------------------------------- footprints
    def footprint(self, J, path):
        i0, i1, j0, j1 = self.win
        m = np.zeros((4, self.h, self.w), bool)
        if J.get('plane'):
            i, j = path
            for l in ('L3-SIG', 'L4-SIG', 'Bottom Layer'):
                self._stamp(m[LI[l]], i, j, disk(self.via_r['stack_top']))
            return m
        cells = {l: np.zeros((self.h, self.w), bool) for l in ROUTE}
        for l, x, y, kind in path:
            i, j = int(round(y / G)) - i0, int(round(x / G)) - j0
            if not kind and J['mine'][LI[l], i, j]:
                continue
            if kind:
                for q in R.VIAS[kind][1]:
                    if q in LI:
                        self._stamp(m[LI[q]], i, j, disk(self.via_r[kind]))
            else:
                cells[l][i, j] = True
        for l in ROUTE:
            if cells[l].any():
                m[LI[l]] |= ndimage.binary_dilation(cells[l], structure=J['fp'][l])
        return m

    def _stamp(self, a, i, j, d):
        c = d.shape[0] // 2
        a0, a1, b0, b1 = max(0, i - c), min(self.h, i + c + 1), max(0, j - c), min(self.w, j + c + 1)
        a[a0:a1, b0:b1] |= d[a0 - i + c:a1 - i + c, b0 - j + c:b1 - j + c]

    def set_net_mask(self, net):
        new = np.zeros((4, self.h, self.w), bool)
        for J in self.jobs:
            if J['net'] == net and J['mask'] is not None:
                new |= J['mask']
        old = self.netmask.get(net)
        if old is not None:
            self.occ -= old
        self.occ += new
        self.netmask[net] = new

    # ---------------------------------------------------------------- search
    def astar(self, J, pres):
        i0, i1, j0, j1 = self.win
        own_net = self.netmask.get(J['net'])
        occx = (self.occ - (own_net if own_net is not None else 0)).astype(np.float32)
        # a centreline cell conflicts when ITS footprint meets another net's footprint: dilate the others' occupancy
        # and history by this job's own footprint (per layer for tracks, per via type for vias)
        if J.get('plane'):
            vd = disk(self.via_r['stack_top'])
            vc = np.zeros((self.h, self.w), np.float32)
            for l in ('L3-SIG', 'L4-SIG', 'Bottom Layer'):
                k = LI[l]
                vc += (1.0 + ndimage.grey_dilation(self.hist[k], footprint=vd)) *                       (1.0 + pres * ndimage.grey_dilation(occx[k], footprint=vd))
            best, bc = None, 1e18
            for (i, j), dd in zip(J['cand'], J['cdist']):
                c = dd * float(os.environ.get('NEG_GNDW', 4.0)) + float(vc[i, j])
                if c < bc:
                    best, bc = (int(i), int(j)), c
            return best
        cost = np.empty((4, self.h, self.w), np.float32)
        for l in ROUTE:
            k = LI[l]
            fp = J['fp'][l]
            cost[k] = (1.0 + ndimage.grey_dilation(self.hist[k], footprint=fp)) *                       (1.0 + pres * ndimage.grey_dilation(occx[k], footprint=fp))
        vcm = {}
        for kind in KINDS:
            vd = disk(self.via_r[kind])
            m = np.ones((self.h, self.w), np.float32)
            for q in R.VIAS[kind][1]:
                if q in LI:
                    k = LI[q]
                    m = np.maximum(m, (1.0 + ndimage.grey_dilation(self.hist[k], footprint=vd)) *
                                   (1.0 + pres * ndimage.grey_dilation(occx[k], footprint=vd)))
            vcm[kind] = m
        free, tgt, Hd, vok = J['free'], J['tgt'], J['Hd'], J['vok']
        lm = J.get('lmult', {})
        mult = np.array([lm.get(l, 1.0) for l in ROUTE], np.float32)[:, None, None]
        cost = cost * mult
        g = np.full((4, self.h, self.w), np.inf, np.float32)
        came = {}
        pq = []
        for k, i, j in np.argwhere(J['srcm'] & free):
            g[k, i, j] = 0
            heapq.heappush(pq, (float(Hd[i, j]), 0.0, int(k), int(i), int(j)))
        pops = 0
        vcost = J.get('vcost', 1.0)
        while pq:
            f, gc, k, i, j = heapq.heappop(pq)
            if gc > g[k, i, j]:
                continue
            pops += 1
            if pops > self.pops:
                return None
            if tgt[k, i, j]:
                return self.Rt._trace(came, (k, i, j), self.win)
            fk = free[k]
            ck = cost[k]
            for di, dj, c in STEPS:
                ni, nj = i + di, j + dj
                if 0 <= ni < self.h and 0 <= nj < self.w and fk[ni, nj]:
                    ng = gc + c * G * float(ck[ni, nj])
                    if ng < g[k, ni, nj]:
                        g[k, ni, nj] = ng
                        came[(k, ni, nj)] = (k, i, j, None)
                        heapq.heappush(pq, (ng + float(Hd[ni, nj]), ng, k, ni, nj))
            l = ROUTE[k]
            x, y = (j + j0) * G, (i + i0) * G
            for kind in KINDS:
                objs, occl, joins = R.VIAS[kind]
                if l not in joins or not vok[kind][i, j]:
                    continue
                for l2 in joins:
                    k2 = LI[l2]
                    if l2 == l or not free[k2, i, j]:
                        continue
                    vc = R.VIA_COST[kind] * vcost * float(vcm[kind][i, j])
                    ng = gc + vc
                    if ng < g[k2, i, j] and not self.Rt.recent_via(came, (k, i, j), x, y, self.win):
                        g[k2, i, j] = ng
                        came[(k2, i, j)] = (k, i, j, kind)
                        heapq.heappush(pq, (ng + float(Hd[i, j]), ng, k2, i, j))
        return None

    def warm(self, cks):
        """start from checkpointed paths (later checkpoints win per job)"""
        i0, _, j0, _ = self.win
        for ck in cks:
            for J in self.jobs:
                c = ck['jobs'].get(J['name'])
                if not c:
                    continue
                if J.get('plane'):
                    if c.get('xy'):
                        J['path'] = (int(round(c['xy'][1] / G)) - i0, int(round(c['xy'][0] / G)) - j0)
                elif c.get('path'):
                    J['path'] = [tuple(p) for p in c['path']]
        for J in self.jobs:
            if J['path'] is not None:
                J['mask'] = self.footprint(J, J['path'])
        for n in {J['net'] for J in self.jobs}:
            self.set_net_mask(n)
        self.log('warm start: shared cells %d' % int((self.occ > 1).sum()))

    def run(self, iters, ckpt=None, order=None):
        pres = float(os.environ.get('NEG_PRES0', 0.5))
        pmax = float(os.environ.get('NEG_PMAX', 60.0))
        conflict_only = int(os.environ.get('NEG_CONFLICT_ONLY', 0))   # from this iteration on, re-route only conflicting jobs
        over = (self.occ > 1) if any(J['path'] is not None for J in self.jobs) else None
        best, stale = None, 0
        hist_ok = None
        import random
        rnd = random.Random(self.seed)
        for it in range(iters):
            t0 = time.time()
            seq = list(order or self.jobs)
            if self.seed:
                rnd.shuffle(seq)
            for J in seq:
                if conflict_only and it >= conflict_only and over is not None and J['path'] is not None and                         J['mask'] is not None and not (J['mask'] & over).any() and rnd.random() > 0.1:
                    continue
                J['mask'] = None
                self.set_net_mask(J['net'])
                p = self.astar(J, pres)
                J['path'] = p
                J['mask'] = self.footprint(J, p) if p is not None else None
                self.set_net_mask(J['net'])
            over = self.occ > 1
            nover = int(over.sum())
            unr = [J['name'] for J in self.jobs if J['path'] is None]
            per = {}
            for J in self.jobs:
                if J['mask'] is not None:
                    s = int((J['mask'] & over).sum())
                    if s:
                        per[J['name']] = s
            self.log('it %d: shared cells %d, unrouted %d %s, pres %.2f, %.0fs  %s' % (
                it + 1, nover, len(unr), ' '.join(unr), pres, time.time() - t0, per))
            if ckpt:
                self.dump(ckpt, it + 1, nover, unr)
            if nover == 0 and not unr:
                return True
            score = (len(unr), nover)
            if best is None or score < best:
                best, stale = score, 0
            else:
                stale += 1
            self.hist[over] += self.hist_step
            pres = min(pres * 1.5, pmax)
        return False

    def dump(self, fn, it, nover, unr):
        out = {'it': it, 'shared': nover, 'unrouted': unr, 'jobs': {}}
        i0, _, j0, _ = self.win
        for J in self.jobs:
            if J.get('plane'):
                out['jobs'][J['name']] = {'net': J['net'], 'plane': True,
                                          'xy': None if J['path'] is None else [round((J['path'][1] + j0) * G, 4), round((J['path'][0] + i0) * G, 4)]}
            else:
                out['jobs'][J['name']] = {'net': J['net'], 'path': J['path']}
        json.dump(out, open(fn, 'w'))


def make_jobs(M, spec):
    """spec: list of dicts {name, net, src: (x, y, layer), dst: (x, y, layer), ...}: the islands touching those points"""
    I = C.islands(M)
    jobs = []
    for s in spec:
        if s.get('plane'):
            jobs.append(dict(s))
            continue
        isl = I[s['net']]

        def find(pt):
            x, y = pt[0], pt[1]
            for g in isl:
                for pi in g['pads']:
                    p = M['pads'][pi]
                    if C.pad_point(p, x, y) < 1e-3:
                        return g
                for ti in g['tracks']:
                    t = M['tracks'][ti]
                    if C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) < 1e-3:
                        return g
                for vi in g['vias']:
                    v = M['vias'][vi]
                    if math.hypot(v['x'] - x, v['y'] - y) < 1e-3:
                        return g
            raise SystemExit('no island of %s at %s' % (s['net'], pt))
        J = dict(s)
        J['src'], J['dst'] = find(s['src']), find(s['dst'])
        assert J['src'] is not J['dst'], s
        jobs.append(J)
    return jobs
