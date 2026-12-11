"""fastroute.py -- planner B: tools/router.py's A* with the via test precomputed as per-kind masks.

router.Router.route() calls via_ok() for every via kind at every expanded cell, and via_ok() walks every via on the
board (hole-to-hole) -- about 2000 Python iterations per kind per cell, so A* runs out of time on a 25 mm branch.
FastRouter.route() is the same search (same costs, same free test, same via rules: land clearance on every occupied
layer, hole-to-hole 0.24 to every via whose span shares a layer and to every TH hole) with the via test turned into one
boolean mask per kind for the window, painted once per call.  Output goes through the unchanged commit() / pull().
"""
import heapq
import math
import os
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib  # noqa: E402,F401
import router as R  # noqa: E402

G = R.G
THRU_SMD_GAP = float(os.environ.get('THRU_SMD_GAP', '0.25'))


class FastRouter(R.Router):
    def via_masks(self, D, win, kinds):
        i0, i1, j0, j1 = win
        h, w = i1 - i0, j1 - j0
        out = {}
        for kind in kinds:
            objs, occ, _ = R.VIAS[kind]
            land = max(o[2] for o in objs) / 2
            m = np.ones((h, w), bool)
            for l in occ:
                m &= D[l] >= land + R.MARGIN
            hole = max(o[3] for o in objs) / 2
            occs = set(occ)
            disks = [(vx, vy, R.HOLE_HOLE + hole + vh / 2 + 0.001) for vx, vy, vh, vspan, vnet in self.B.vias if vspan & occs]
            disks += [(hx, hy, R.HOLE_HOLE + hole + hd / 2) for hx, hy, hd in self.B.holes]
            for cx, cy, r in disks:
                ci, cj = cy / G - i0, cx / G - j0
                rc = r / G
                a0, a1 = max(0, int(math.floor(ci - rc))), min(h, int(math.ceil(ci + rc)) + 1)
                b0, b1 = max(0, int(math.floor(cj - rc))), min(w, int(math.ceil(cj + rc)) + 1)
                if a0 >= a1 or b0 >= b1:
                    continue
                yy, xx = np.mgrid[a0:a1, b0:b1]
                dd = np.hypot((yy + i0) * G - cy, (xx + j0) * G - cx)
                m[a0:a1, b0:b1] &= ~((dd > 1e-6) & (dd < r))
            if kind == 'through' and THRU_SMD_GAP > 0:
                # planner preference: a new through via keeps its land THRU_SMD_GAP from every SMD pad (either side)
                r = max(o[2] for o in objs) / 2 + THRU_SMD_GAP
                for p in self.B.M['pads']:
                    if p['drill'] or not p['layers'] or p['ref'] == 'KO':
                        continue
                    a0 = max(0, int(math.floor((p['y'] - p['h'] / 2 - r) / G)) - i0)
                    a1 = min(h, int(math.ceil((p['y'] + p['h'] / 2 + r) / G)) - i0 + 1)
                    b0 = max(0, int(math.floor((p['x'] - p['w'] / 2 - r) / G)) - j0)
                    b1 = min(w, int(math.ceil((p['x'] + p['w'] / 2 + r) / G)) - j0 + 1)
                    if a0 >= a1 or b0 >= b1:
                        continue
                    yy, xx = np.mgrid[a0:a1, b0:b1]
                    dx = np.maximum(np.abs((xx + j0) * G - p['x']) - p['w'] / 2, 0)
                    dy = np.maximum(np.abs((yy + i0) * G - p['y']) - p['h'] / 2, 0)
                    m[a0:a1, b0:b1] &= np.hypot(dx, dy) >= r
            out[kind] = m
        return out

    def route(self, net, src, dst, win, plane=None, base=False, kinds=None):
        D = self.dist(net, win, base)
        self.last = (D, win)
        i0, i1, j0, j1 = win
        h, w = i1 - i0, j1 - j0
        free = {}
        for l in R.ROUTE:
            free[l] = D[l] >= R.width(net, l) / 2 + R.MARGIN
        kinds = kinds or [k for k in R.VIAS if k in R.VIA_COST and not k.startswith(('uvia', 'stack_tie'))]
        VM = self.via_masks(D, win, kinds)
        tgt = {l: dst[l] for l in R.ROUTE if l in dst}
        anyt = np.zeros((h, w), bool)
        for m in tgt.values():
            anyt |= m
        if not anyt.any():
            self.why = 'notarget'
            return None
        Hd = (ndimage.distance_transform_edt(~anyt) * G).astype(np.float32) * getattr(self, 'hw', 1.0)
        own = np.zeros((h, w), bool)
        L = {l: k for k, l in enumerate(R.ROUTE)}
        lc = self.layer_cost.get(net, {})
        mult = [lc.get(l, 1.0) for l in R.ROUTE]
        g = np.full((4, h, w), 1e18, np.float32)
        came = {}
        pq = []
        for l, m in src.items():
            if l not in L:
                continue
            own |= m
            for i, j in np.argwhere(m & free[l]):
                g[L[l], i, j] = 0
                heapq.heappush(pq, (float(Hd[i, j]), 0.0, L[l], int(i), int(j)))
        steps = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142),
                 (1, 1, 1.4142)]
        vk = [(kind, R.VIAS[kind][2], R.VIA_COST[kind]) for kind in kinds]
        pops = 0
        while pq:
            f, gc, k, i, j = heapq.heappop(pq)
            if gc > g[k, i, j]:
                continue
            pops += 1
            self.pops = pops
            if pops > self.max_pops:
                self.why = 'budget'
                return None
            l = R.ROUTE[k]
            x, y = (j + j0) * G, (i + i0) * G
            t = tgt.get(l)
            if t is not None and t[i, j]:
                return self._trace(came, (k, i, j), win), None
            fl = free[l]
            gk = g[k]
            for di, dj, c in steps:
                ni, nj = i + di, j + dj
                if 0 <= ni < h and 0 <= nj < w and fl[ni, nj]:
                    ng = gc + c * G * mult[k]
                    if ng < gk[ni, nj]:
                        gk[ni, nj] = ng
                        came[(k, ni, nj)] = (k, i, j, None)
                        heapq.heappush(pq, (ng + float(Hd[ni, nj]), ng, k, ni, nj))
            for kind, joins, cost in vk:
                if l not in joins or not VM[kind][i, j]:
                    continue
                if kind == 'through' and own[i, j]:
                    continue
                for l2 in joins:
                    if l2 == l or not free[l2][i, j]:
                        continue
                    k2 = L[l2]
                    ng = gc + cost
                    if ng < g[k2, i, j] and not self.recent_via(came, (k, i, j), x, y, win):
                        g[k2, i, j] = ng
                        came[(k2, i, j)] = (k, i, j, kind)
                        heapq.heappush(pq, (ng + float(Hd[i, j]), ng, k2, i, j))
        self.why = 'nopath'
        return None
