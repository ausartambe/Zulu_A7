"""ck_mesh.py -- DC resistive mesh of one net's copper on all six layers, regions (fills, planes, supply areas, teardrops) included.
Same physics as human_route/lib/copper.py Field (sheet conductance t / rho per square with edge coverage, vias as barrels between
consecutive layers, lasers copper filled, buried / through barrels 20 um plated), plus: the PcbDoc's copper regions are painted, and the
mesh can be cut to a window.  Read-only.
"""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

import ck_common as K


class Mesh:
    def __init__(s, M, regs, net, win, g, layers=None, region_filter=None):
        s.G = K.Grid(win[0], win[1], win[2], win[3], g)
        s.net, s.M = net, M
        layers = layers or K.STACK
        s.lay = {}
        n = 0
        rows, cols, val = [], [], []
        for L in layers:
            cov = K.layer_copper(s.G, M, regs, L, net, region_filter=region_filter)
            idx = np.full(cov.shape, -1, np.int64)
            m = cov > 0.02
            idx[m] = np.arange(n, n + int(m.sum()))
            n += int(m.sum())
            sh = K.THICK[L] / K.RHO
            for a, b, ca, cb in ((idx[:, :-1], idx[:, 1:], cov[:, :-1], cov[:, 1:]), (idx[:-1], idx[1:], cov[:-1], cov[1:])):
                q = (a >= 0) & (b >= 0)
                rows.append(a[q]); cols.append(b[q]); val.append(sh * 0.5 * (ca[q] + cb[q]))
            s.lay[L] = (idx, cov)
        extra = []
        objs = [(v, v['hole'], K.is_filled(v), v['layers']) for v in M['vias'] if v['net'] == net] + \
               [(p, p['drill'], False, p['layers']) for p in M['pads'] if p['net'] == net and p['all']]
        for o, hole, filled, ls in objs:
            ls = [L for L in ls if L in s.lay]
            last = None
            for L in ls:
                cells = s.cells(L, o['x'], o['y'], max(hole / 2, 0.6 * s.G.g))
                if not cells:
                    last = None
                    continue
                node, n = n, n + 1
                for c in cells:
                    extra.append((node, c, 1e6))
                if last is not None:
                    extra.append((last[0], node, K.barrel_g(hole, filled, K.seg_h(last[1], L))))
                last = (node, L)
        a = np.concatenate(rows + [np.array([e[0] for e in extra], np.int64)])
        b = np.concatenate(cols + [np.array([e[1] for e in extra], np.int64)])
        v = np.concatenate(val + [np.array([e[2] for e in extra], float)])
        s.n = n
        s.W = sparse.coo_matrix((np.concatenate([v, v]), (np.concatenate([a, b]), np.concatenate([b, a]))), shape=(n, n)).tocsr()

    def cells(s, L, x, y, r):
        idx, cov = s.lay[L]
        G = s.G
        i0, i1 = int((x - r - G.x0) / G.g) - 1, int((x + r - G.x0) / G.g) + 2
        j0, j1 = int((y - r - G.y0) / G.g) - 1, int((y + r - G.y0) / G.g) + 2
        out = []
        for j in range(max(0, j0), min(G.ny, j1)):
            for i in range(max(0, i0), min(G.nx, i1)):
                cx, cy = G.xy(i, j)
                if idx[j, i] >= 0 and (cx - x) ** 2 + (cy - y) ** 2 <= r * r:
                    out.append(int(idx[j, i]))
        return out

    def pad_cells(s, p, L=None):
        """the pad's cells on its outer layer (or L), weights = coverage"""
        L = L or ('Bottom Layer' if p['layers'] == ['Bottom Layer'] else 'Top Layer')
        idx, cov = s.lay[L]
        G = s.G
        hw, hh = p['w'] / 2, p['h'] / 2
        i0, i1 = int((p['x'] - hw - G.x0) / G.g), int((p['x'] + hw - G.x0) / G.g) + 1
        j0, j1 = int((p['y'] - hh - G.y0) / G.g), int((p['y'] + hh - G.y0) / G.g) + 1
        k, w = [], []
        for j in range(max(0, j0), min(G.ny, j1)):
            for i in range(max(0, i0), min(G.nx, i1)):
                cx, cy = G.xy(i, j)
                inside = (abs(cx - p['x']) <= hw and abs(cy - p['y']) <= hh) if p['shape'] != 'circle' else (cx - p['x']) ** 2 + (cy - p['y']) ** 2 <= hw * hw
                if inside and idx[j, i] >= 0:
                    k.append(int(idx[j, i])); w.append(float(cov[j, i]))
        w = np.array(w)
        return np.array(k, np.int64), (w / w.sum() if len(w) else w)

    def resistance(s, A, B):
        """mOhm: current injected over A (cells, weights), B cells held at 0 V (equipotential sink); R = weighted mean potential of A"""
        ka, wa = A
        kb = np.unique(B[0])
        keep = np.ones(s.n, bool); keep[kb] = False
        loc = np.full(s.n, -1, np.int64); loc[keep] = np.arange(int(keep.sum()))
        Lp = (sparse.diags(np.asarray(s.W.sum(axis=1)).ravel() + 1e-9) - s.W).tocsr()
        Lr = Lp[keep][:, keep].tocsc()
        rhs = np.zeros(int(keep.sum()))
        np.add.at(rhs, loc[ka], wa)
        lu = splu(Lr, permc_spec='MMD_AT_PLUS_A')
        x = lu.solve(rhs)
        return float(np.dot(wa, x[loc[ka]])) * 1000.0, x, loc
