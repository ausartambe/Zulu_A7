"""fastlane.py -- the router5 A* as ONE compiled shortest-path call (scipy csgraph Dijkstra): same raster, same clearance, via and
hole rules, the true optimum of  track length + via cost + (soft) price of crossing movable copper,  in a few seconds.
Used by alib.Design.search().  route(rr, net, src, dst, win, cost, layer_mult) returns router5's path format
[(layer, x, y, via kind taken to arrive | None), ...] or None (rr.why says why)."""
import math

import numpy as np
from scipy import ndimage
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

import router5 as R

PAIRS = [('stack_top', 0, 1), ('stack_bot', 2, 3), ('buried', 1, 2)] + [('through', a, b) for a in range(4) for b in range(a + 1, 4)]


def via_mask(rr, net, kind, D, win, base=False):
    """bool array: router5.via_ok for every cell of the window"""
    i0, i1, j0, j1 = win
    G = R.G
    objs, occ, _ = R.VIAS[kind]
    land, hole = max(o[2] for o in objs) / 2, max(o[3] for o in objs) / 2
    ok = np.ones((i1 - i0, j1 - j0), bool)
    for l in occ:
        ok &= D[l] >= land + R.MARGIN

    def disc(x, y, r, keep_centre):
        a0, a1 = max(i0, int((y - r) / G) - 1), min(i1, int((y + r) / G) + 2)
        b0, b1 = max(j0, int((x - r) / G) - 1), min(j1, int((x + r) / G) + 2)
        if a0 >= a1 or b0 >= b1:
            return
        yy, xx = np.mgrid[a0:a1, b0:b1]
        d = np.hypot(xx * G - x, yy * G - y)
        bad = d < r
        if keep_centre:
            bad &= d > 1e-6
        ok[a0 - i0:a1 - i0, b0 - j0:b1 - j0] &= ~bad
    for x, y, h, span, _ in (rr.B.base_vias if base else rr.B.vias):
        if span & set(occ):
            disc(x, y, R.HOLE_HOLE + hole + h / 2 + 0.001, True)
    for x, y, h in rr.B.holes:
        disc(x, y, R.HOLE_HOLE + hole + h / 2, False)
    inpad = np.zeros_like(ok)                        # microvia land over an SMD pad of a layer it touches: allowed, priced
    if True:
        m = land + 0.005
        for p in rr.B.smd:
            if kind != 'through' and not set(p['layers']) & set(occ):
                continue
            x0, x1, y0, y1 = p['x'] - p['w'] / 2 - m, p['x'] + p['w'] / 2 + m, p['y'] - p['h'] / 2 - m, p['y'] + p['h'] / 2 + m
            a0, a1, b0, b1 = max(i0, int(y0 / G)), min(i1, int(y1 / G) + 2), max(j0, int(x0 / G)), min(j1, int(x1 / G) + 2)
            if a0 < a1 and b0 < b1:
                yy, xx = np.mgrid[a0:a1, b0:b1]
                dx, dy = np.maximum(abs(xx * G - p['x']) - p['w'] / 2, 0), np.maximum(abs(yy * G - p['y']) - p['h'] / 2, 0)
                (ok if kind == 'through' else inpad)[a0 - i0:a1 - i0, b0 - j0:b1 - j0] ^= (
                    (np.hypot(dx, dy) < m) & (ok if kind == 'through' else ~inpad)[a0 - i0:a1 - i0, b0 - j0:b1 - j0])
    return ok, inpad


def route(rr, net, src, dst, win, cost=None, layer_mult=None, base=False, keepout=(), pad_via=4.0):
    """pad_via: extra price (mm) of a microvia over an SMD pad (gate WARN).  dst None: no path, returns the cost field (4, h, w).
    base=True + rr.soft > 0: copper painted after the Board was built (rippable) may be crossed at rr.soft per cell.
    keepout: [(layer | None, x0, y0, x1, y1)] boxes the new net must not enter (None = every layer)"""
    i0, i1, j0, j1 = win
    h, w = i1 - i0, j1 - j0
    n = h * w
    G = R.G
    cost = dict(R.VIA_COST, **(cost or {}))
    lm = layer_mult or {}
    D = rr.dist(net, win, base)
    rr.last = (D, win)
    soft = bool(base and rr.soft > 0)
    Dl = rr.dist(net, win, False) if soft else None
    free, pen = [], []
    for l in R.ROUTE:
        need = R.width(net, l) / 2 + R.MARGIN
        f = D[l] >= need
        for kl, x0, y0, x1, y1 in keepout:
            if kl in (None, l):
                f[max(0, int(y0 / G) - i0):max(0, int(y1 / G) + 1 - i0), max(0, int(x0 / G) - j0):max(0, int(x1 / G) + 1 - j0)] = False
        free.append(f)
        pen.append(np.where(Dl[l] >= need, 0.0, rr.soft) if soft else np.zeros((h, w)))
    rows, cols, dat = [], [], []
    idx = np.arange(n).reshape(h, w)
    for k, l in enumerate(R.ROUTE):
        f, m = free[k], lm.get(l, 1.0)
        for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            a = (slice(max(0, -di), h - max(0, di)), slice(max(0, -dj), w - max(0, dj)))
            b = (slice(max(0, di), h + min(0, di)), slice(max(0, dj), w + min(0, dj)))
            ok = f[a] & f[b]
            rows.append(idx[a][ok] + k * n)
            cols.append(idx[b][ok] + k * n)
            dat.append((math.hypot(di, dj) * G * m + pen[k][b][ok]).astype(np.float64))
    own = np.zeros((h, w), bool)
    for m in src.values():
        own |= m
    masks = {}
    for kind, a, b in PAIRS:
        if cost[kind] >= 900:
            continue
        if kind not in masks:
            masks[kind] = (via_mask(rr, net, kind, D, win, base), via_mask(rr, net, kind, Dl, win, False) if soft else None)
        (ok, inpad), hard = masks[kind]
        ok = ok & free[a] & free[b]
        if kind == 'through':
            ok = ok & ~own
        q = np.flatnonzero(ok)
        c = np.full(q.size, float(cost[kind])) + np.where(inpad.ravel()[q], pad_via, 0.0)
        if soft:
            c += np.where(hard[0].ravel()[q], 0.0, rr.soft * 12)
        for s, t in ((a, b), (b, a)):
            rows.append(q + s * n)
            cols.append(q + t * n)
            dat.append(c)
    S = 4 * n                                         # virtual source
    s = [np.flatnonzero((m & free[R.ROUTE.index(l)]).ravel()) + R.ROUTE.index(l) * n for l, m in src.items() if l in R.ROUTE]
    s = np.concatenate(s) if s else np.array([], int)
    if not s.size:
        rr.why = 'source blocked'
        return None
    rows.append(np.full(s.size, S))
    cols.append(s)
    dat.append(np.full(s.size, 1e-9))
    A = csr_matrix((np.concatenate(dat), (np.concatenate(rows), np.concatenate(cols))), shape=(S + 1, S + 1))
    dist, pred = dijkstra(A, directed=True, indices=S, return_predecessors=True)
    if dst is None:
        return dist[:S].reshape(4, h, w)
    t = [np.flatnonzero((m & free[R.ROUTE.index(l)]).ravel()) + R.ROUTE.index(l) * n for l, m in dst.items() if l in R.ROUTE]
    t = np.concatenate(t) if t else np.array([], int)
    if not t.size:
        rr.why = 'target blocked'
        return None
    e = t[np.argmin(dist[t])]
    if not np.isfinite(dist[e]):
        rr.why = 'nopath'
        return None
    rr.reach = np.isfinite(dist[:S]).reshape(4, h, w)
    rr.total = float(dist[e])
    seq = []
    while e != S:
        seq.append(int(e))
        e = pred[e]
    seq.reverse()
    path, prev = [], None
    for q in seq:
        k, r = divmod(q, n)
        i, j = divmod(r, w)
        kind = None
        if prev is not None and prev != k:
            kind = min((c, kd) for kd, a, b in PAIRS for c in (cost[kd],) if {a, b} == {prev, k} and kd in masks and masks[kd][0][0][i, j])[1]
        path.append((R.ROUTE[k], (j + j0) * G, (i + i0) * G, kind))
        prev = k
    return path, None
