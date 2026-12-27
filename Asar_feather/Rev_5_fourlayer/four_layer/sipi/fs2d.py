"""Small 2D electrostatic field solver for multi-conductor PCB cross-sections (quasi-TEM).

Finite differences (finite-volume form) on a non-uniform tensor grid:  div(eps grad phi) = 0.
- z = 0 is a ground plane (the reference plane under the stack, e.g. L2).
- z = Ztop is a far grounded lid (put >= 3 mm of air above an open surface to make it negligible).
- x = +-X are zero-flux side walls (make X >= 10x the structure).
- Dielectric: horizontal slabs [(z0, z1, er)], the cell centre decides. Anything above the last slab is air.
- Conductors: rectangles {'x0','x1','z0','z1','name','gnd'}; gnd=True means held at 0 V (e.g. a Bottom GND fill).

Returns the Maxwell capacitance matrix (F/m) of the signal conductors; solving once with the real dielectrics (C)
and once in vacuum (C0) gives the inductance matrix L = C0^-1 / c^2, modal impedances and coupling factors.
Checked against closed-form microstrip / stripline cases in sipi_calc.py (self-test section).
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

EPS0 = 8.854187817e-12
C0 = 299792458.0


def _axis(breaks, fine, coarse, grow=1.2):
    breaks = sorted(set(round(b, 9) for b in breaks))
    pts = [breaks[0]]
    for a, b in zip(breaks[:-1], breaks[1:]):
        left, right, h = [a], [b], fine
        while True:
            nl, nr = left[-1] + h, right[-1] - h
            if nl >= nr - 0.5 * h:
                break
            left.append(nl); right.append(nr); h = min(h * grow, coarse)
        seg = sorted(set(round(s, 9) for s in left + right[::-1]))
        clean = [seg[0]]
        for s in seg[1:]:
            if s - clean[-1] > fine * 0.3:
                clean.append(s)
        clean[-1] = b
        pts.extend(clean[1:])
    return np.array(pts)


def cap_matrix(slabs, conductors, X=None, Ztop=None, fine=None, vacuum=False, bottom_plane=True):
    sig = [c for c in conductors if not c.get('gnd')]
    if X is None:
        X = max(3.0, 12 * max(abs(c['x0']) for c in conductors), 12 * max(abs(c['x1']) for c in conductors))
    zmax_struct = max([s[1] for s in slabs] + [c['z1'] for c in conductors])
    if Ztop is None:
        Ztop = zmax_struct + 4.0
    if fine is None:
        fine = min(min(c['z1'] - c['z0'] for c in conductors) / 4, min(c['x1'] - c['x0'] for c in conductors) / 12, 0.004)
    xb = [-X, X, 0.0]; zb = [0.0, Ztop]
    for c in conductors:
        xb += [c['x0'], c['x1']]; zb += [c['z0'], c['z1']]
    for s in slabs:
        zb += [s[0], s[1]]
    coarse = max(0.05, X / 40)
    x = _axis([b for b in xb if -X <= b <= X], fine, coarse)
    z = _axis([b for b in zb if 0 <= b <= Ztop], fine, max(0.05, Ztop / 40))
    nx, nz = len(x), len(z)
    dx, dz = np.diff(x), np.diff(z)
    zc = 0.5 * (z[:-1] + z[1:])
    epsz = np.ones(nz - 1)
    if not vacuum:
        for z0, z1, er in slabs:
            epsz[(zc >= z0) & (zc < z1)] = er
    eps = np.broadcast_to(epsz, (nx - 1, nz - 1))
    idx = np.arange(nx * nz).reshape(nx, nz)
    # x-edges (i,j)-(i+1,j): flux area from the cells below (j-1) and above (j)
    epad = np.zeros((nx - 1, nz + 1)); epad[:, 1:-1] = eps * dz[None, :]
    Gx = (0.5 * (epad[:, :-1] + epad[:, 1:])) / dx[:, None]          # (nx-1, nz)
    epad2 = np.zeros((nx + 1, nz - 1)); epad2[1:-1, :] = eps * dx[:, None]
    Gz = (0.5 * (epad2[:-1, :] + epad2[1:, :])) / dz[None, :]         # (nx, nz-1)
    n1 = np.concatenate([idx[:-1, :].ravel(), idx[:, :-1].ravel()])
    n2 = np.concatenate([idx[1:, :].ravel(), idx[:, 1:].ravel()])
    G = np.concatenate([Gx.ravel(), Gz.ravel()])
    N = nx * nz
    A = sp.coo_matrix((np.concatenate([G, G, -G, -G]), (np.concatenate([n1, n2, n1, n2]), np.concatenate([n1, n2, n2, n1]))), shape=(N, N)).tocsr()
    owner = -np.ones((nx, nz), int)          # -1 free, -2 ground, k = signal conductor k
    if bottom_plane:
        owner[:, 0] = -2
    owner[:, -1] = -2
    for c in conductors:
        m = (x[:, None] >= c['x0'] - 1e-12) & (x[:, None] <= c['x1'] + 1e-12) & (z[None, :] >= c['z0'] - 1e-12) & (z[None, :] <= c['z1'] + 1e-12)
        owner[m] = -2 if c.get('gnd') else sig.index(c)
    own = owner.ravel()
    free = own == -1
    fixed = ~free
    Aff = A[free][:, free].tocsc()
    Afc = A[free][:, fixed]
    lu = spl.splu(Aff)
    ns = len(sig)
    Cm = np.zeros((ns, ns))
    own_fixed = own[fixed]
    for k in range(ns):
        vf = (own_fixed == k).astype(float)
        phi = np.zeros(N)
        phi[fixed] = vf
        phi[free] = lu.solve(-(Afc @ vf))
        q = (A @ phi)[fixed] * EPS0            # charge per metre on each fixed node (grid in mm cancels: G is dimensionless)
        for j in range(ns):
            Cm[j, k] = q[own_fixed == j].sum()
    return Cm


def lines(slabs, conductors, **kw):
    C = cap_matrix(slabs, conductors, **kw)
    Cv = cap_matrix(slabs, conductors, vacuum=True, **kw)
    L = np.linalg.inv(Cv) / C0 ** 2
    out = {'C': C, 'L': L}
    n = C.shape[0]
    if n == 1:
        out['Z0'] = float(np.sqrt(L[0, 0] / C[0, 0]))
        out['td_ps_mm'] = float(np.sqrt(L[0, 0] * C[0, 0]) * 1e9)
        out['eeff'] = float(C[0, 0] / Cv[0, 0])
    if n == 2:
        Ls, Lm, Cs, Cmu = L[0, 0], L[0, 1], C[0, 0], -C[0, 1]
        out['Z0'] = float(np.sqrt(Ls / Cs))                 # in presence of the quiet neighbour
        out['Zodd'] = float(np.sqrt((Ls - Lm) / (Cs + Cmu)))
        out['Zeven'] = float(np.sqrt((Ls + Lm) / (Cs - Cmu)))
        out['Zdiff'] = 2 * out['Zodd']
        out['Kb'] = float(0.25 * (Lm / Ls + Cmu / Cs))       # saturated backward (near-end) coefficient
        out['kf'] = float(0.5 * (Cmu / Cs - Lm / Ls))        # forward coefficient per unit time-of-flight
        out['td_ps_mm'] = float(np.sqrt(Ls * Cs) * 1e9)
        out['k_L'] = float(Lm / Ls); out['k_C'] = float(Cmu / Cs)
    return out
