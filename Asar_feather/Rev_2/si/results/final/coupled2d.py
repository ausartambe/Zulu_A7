"""coupled2d.py -- 2-conductor field solve for edge-coupled traces on the Asar fab stack (si/spice/fieldsolve.py
geometry, NOT edited: its layer_geometry() supplies the slabs, this file only places two traces instead of one).

Same finite-difference method as fieldsolve.capacitance (non-uniform tensor grid, energy form), vectorised assembly,
three excitations (1,0), (0,1), (1,1) per dielectric setting:
    C11 = 2 W(1,0)/1, C22 = 2 W(0,1), C11 + C22 + 2 C12 = 2 W(1,1)   (Maxwell matrix, C12 < 0)
with and without dielectrics; inductance L = mu0 eps0 inv(C0). Per-mm results:
    L11, L22, Lm (nH/mm); Cg1 = C11 + C12, Cg2 = C22 + C12 (to ground), Cm = -C12 (mutual) (pF/mm).
Results are cached in coupled_cache.json keyed by (stack, layer, w1, w2, gap rounded to 0.001 mm)."""
import json, os, sys
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'spice'))
import fieldsolve as F

EPS0, C_LIGHT = F.EPS0, F.C_LIGHT
CACHE = os.path.join(HERE, 'coupled_cache.json')
_cache = None


def _solve(slabs, traces, H_top_open, vacuum):
    """traces: [(zb, t, xc, w)]; returns 2x2 Maxwell C (F/m)."""
    zb, t = traces[0][0], traces[0][1]
    H = sum(s[0] for s in slabs)
    wmin = min(tr[3] for tr in traces)
    span = max(abs(tr[2]) + tr[3] / 2 for tr in traces)
    half = span + max(10 * wmin, 8 * H if not H_top_open else 6 * H, 1.5)
    fine = min(t / 4.0, wmin / 160.0)
    coarse = max(wmin, H) / F.COARSE_DIV
    zbreaks = [0.0]
    acc = 0.0
    for th, _ in slabs:
        acc += th
        zbreaks.append(acc)
    zbreaks += [zb, zb + t]
    xbreaks = [-half, half, 0.0]
    for (_, _, xc, w) in traces:
        xbreaks += [xc - w / 2, xc + w / 2]
    x = F._axis(xbreaks, fine, coarse=coarse, grow=F.GROW)
    z = F._axis(zbreaks, fine, coarse=coarse, grow=F.GROW)
    nx, nz = len(x), len(z)
    dx, dz = np.diff(x), np.diff(z)
    zc = 0.5 * (z[:-1] + z[1:])
    eps_z = np.ones(nz - 1)
    if not vacuum:
        acc = 0.0
        for th, er in slabs:
            eps_z[(zc >= acc) & (zc < acc + th)] = er
            acc += th
    eps = np.tile(eps_z, (nx - 1, 1))
    idx = np.arange(nx * nz).reshape(nx, nz)
    # x-edges (i,j)-(i+1,j): weight sum of half cells above/below
    ex = np.zeros((nx - 1, nz))
    ex[:, 1:] += eps * dz[None, :] / 2
    ex[:, :-1] += eps * dz[None, :] / 2
    Gx = ex / dx[:, None]
    ez = np.zeros((nx, nz - 1))
    ez[1:, :] += eps * dx[:, None] / 2
    ez[:-1, :] += eps * dx[:, None] / 2
    Gz = ez / dz[None, :]
    n1 = np.concatenate([idx[:-1, :].ravel(), idx[:, :-1].ravel()])
    n2 = np.concatenate([idx[1:, :].ravel(), idx[:, 1:].ravel()])
    G = np.concatenate([Gx.ravel(), Gz.ravel()])
    N = nx * nz
    A = sp.coo_matrix((np.concatenate([G, G, -G, -G]), (np.concatenate([n1, n2, n1, n2]),
                                                       np.concatenate([n1, n2, n2, n1]))), shape=(N, N)).tocsr()
    masks = []
    for (zb_, t_, xc, w) in traces:
        m = (x[:, None] >= xc - w / 2 - 1e-12) & (x[:, None] <= xc + w / 2 + 1e-12) & \
            (z[None, :] >= zb_ - 1e-12) & (z[None, :] <= zb_ + t_ + 1e-12)
        masks.append(m)
    fixed = masks[0] | masks[1]
    fixed[:, 0] = True
    fixed[:, -1] = True
    fx = fixed.ravel()
    free = ~fx
    Aff = A[free][:, free].tocsc()
    Afx = A[free][:, fx]
    lu = spl.splu(Aff)
    W = {}
    for exc in ((1, 0), (0, 1), (1, 1)):
        val = np.zeros((nx, nz))
        val[masks[0]] = exc[0]
        val[masks[1]] = exc[1]
        vf = val.ravel()
        phi = vf.copy()
        phi[free] = lu.solve(-(Afx @ vf[fx]))
        W[exc] = EPS0 * np.sum(G * (phi[n1] - phi[n2]) ** 2)
    C11, C22 = W[(1, 0)], W[(0, 1)]
    C12 = (W[(1, 1)] - C11 - C22) / 2
    return np.array([[C11, C12], [C12, C22]])


def pair(layer, w1, w2, gap, stack='fab'):
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    key = '%s|%s|%.4f|%.4f|%.3f' % (stack, layer, w1, w2, gap)
    if key in _cache:
        return _cache[key]
    slabs, tr, pb, pt = F.layer_geometry(layer, max(w1, w2), stack)
    zb, t = tr[0], tr[1]
    s = gap + (w1 + w2) / 2
    traces = [(zb, t, -s / 2, w1), (zb, t, s / 2, w2)]
    open_top = not pt
    C = _solve(slabs, traces, open_top, False)
    C0 = _solve(slabs, traces, open_top, True)
    L = np.linalg.inv(C0) / C_LIGHT ** 2          # H/m  (mu0 eps0 = 1/c^2)
    r = dict(L11=L[0, 0] * 1e6, L22=L[1, 1] * 1e6, Lm=L[0, 1] * 1e6,                  # nH/mm
             Cg1=(C[0, 0] + C[0, 1]) * 1e9, Cg2=(C[1, 1] + C[0, 1]) * 1e9, Cm=-C[0, 1] * 1e9,  # pF/mm
             kL=L[0, 1] / np.sqrt(L[0, 0] * L[1, 1]), kC=-C[0, 1] / np.sqrt(C[0, 0] * C[1, 1]))
    r = {k: float(v) for k, v in r.items()}
    _cache[key] = r
    try:
        tmp = CACHE + '.%d.tmp' % os.getpid()
        disk = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
        disk.update(_cache)
        json.dump(disk, open(tmp, 'w'), indent=0)
        os.replace(tmp, CACHE)
    except OSError:
        pass
    return r


if __name__ == '__main__':
    import time
    for layer, w in (('Top Layer', 0.0762), ('L3-SIG', 0.1), ('L4-SIG', 0.1)):
        s1 = F.zulu_line(layer, w)
        print('%-10s w %.4f single: Z0 %.2f  L %.4f nH/mm  C %.4f pF/mm' % (layer, w, s1['Z0'], s1['L_nH_per_mm'],
                                                                         s1['C_pF_per_mm']))
        for g in (0.079, 0.10, 0.125, 2.0):
            t0 = time.time()
            r = pair(layer, w, w, g)
            print('   gap %.3f: L11 %.4f Lm %.4f (kL %.3f)  Cg %.4f Cm %.4f (kC %.3f)  Z0 %.2f  %.1fs' % (
                g, r['L11'], r['Lm'], r['kL'], r['Cg1'], r['Cm'], r['kC'],
                np.sqrt(r['L11'] * 1e-9 / ((r['Cg1'] + r['Cm']) * 1e-12)), time.time() - t0))
